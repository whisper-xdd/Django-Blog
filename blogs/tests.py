"""针对公开阅读、发文、编辑和后台的功能回归测试。"""
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import BlogPostForm
from .models import BlogPost

User = get_user_model()


def edit_url(post):
    return reverse("blogs:edit_post", args=[post.pk])


class ReadingTests(TestCase):
    def test_empty_home(self):
        self.assertContains(self.client.get(reverse("blogs:home")), "还没有文章")

    def test_guest_reads_every_post_in_time_then_pk_order(self):
        alice = User.objects.create_user("alice")
        bob = User.objects.create_user("bob")
        first = BlogPost.objects.create(title="同一时刻甲", text="第一行\n第二行", owner=alice)
        second = BlogPost.objects.create(title="同一时刻乙", text="散步", owner=bob)
        early = BlogPost.objects.create(title="早一小时", text="海边", owner=bob)
        # 刻意让主键最大的文章最早，另两篇同一时刻发布。
        BlogPost.objects.filter(pk=second.pk).update(date_added=first.date_added)
        BlogPost.objects.filter(pk=early.pk).update(date_added=first.date_added - timedelta(hours=1))

        with self.assertNumQueries(1):
            response = self.client.get(reverse("blogs:home"))
        self.assertEqual(list(response.context["posts"]), [early, first, second])
        html = response.content.decode()
        self.assertLess(html.index(early.title), html.index(first.title))
        self.assertLess(html.index(first.title), html.index(second.title))
        self.assertContains(response, "第一行<br>第二行")
        self.assertContains(response, "bob")
        self.assertContains(response, "alice")
        self.assertNotContains(response, 'class="edit"')

    def test_only_own_post_has_an_edit_link(self):
        alice = User.objects.create_user("alice")
        bob = User.objects.create_user("bob")
        mine = BlogPost.objects.create(title="我的文章", text="甲", owner=alice)
        other = BlogPost.objects.create(title="他的文章", text="乙", owner=bob)
        self.client.force_login(alice)
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, other.title)
        self.assertContains(response, edit_url(mine))
        self.assertNotContains(response, edit_url(other))


class AccountTests(TestCase):
    def test_registration_logout_and_login_return_path(self):
        password = "Test-only-2R!gM7x"
        signup = {"username": "linqi", "password1": password, "password2": password}
        response = self.client.post(reverse("signup"), signup)
        self.assertRedirects(response, reverse("blogs:home"))
        writing = reverse("blogs:new_post")
        self.assertEqual(self.client.get(writing).status_code, 200)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("blogs:home"))
        self.assertRedirects(self.client.get(writing), f"{reverse('login')}?next={writing}")
        response = self.client.post(
            reverse("login"), {"username": "linqi", "password": password, "next": writing}
        )
        self.assertRedirects(response, writing)


class WritingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user("linqi")
        cls.reader = User.objects.create_user("xiaoyu")
        cls.post = BlogPost.objects.create(owner=cls.author, title="操场", text="橙色的云")
        cls.new = reverse("blogs:new_post")
        cls.edit = edit_url(cls.post)
        cls.data = {"title": "晚霞", "text": "粉色的云"}

    def assert_original(self):
        saved = BlogPost.objects.get()
        self.assertEqual(saved.pk, self.post.pk)
        self.assertEqual(saved.owner_id, self.author.pk)
        self.assertEqual(saved.date_added, self.post.date_added)
        self.assertEqual((saved.title, saved.text), ("操场", "橙色的云"))

    def test_guests_redirect_before_creating_or_editing(self):
        for url in (self.new, self.edit):
            for method in ("get", "post"):
                with self.subTest(path=url, method=method):
                    response = getattr(self.client, method)(url, self.data if method == "post" else {})
                    self.assertRedirects(response, f"{reverse('login')}?next={url}")
        self.assert_original()

    def test_only_title_and_body_are_editable(self):
        self.assertEqual(list(BlogPostForm().fields), ["title", "text"])

    def test_create_uses_current_user_and_redirects_to_the_new_post(self):
        self.client.force_login(self.reader)
        response = self.client.post(self.new, self.data)
        created = BlogPost.objects.get(title=self.data["title"])
        self.assertRedirects(response, f"{reverse('blogs:home')}#post-{created.pk}")
        self.assertEqual(created.owner, self.reader)
        self.assertEqual(created.text, self.data["text"])
        self.assertIsNotNone(created.date_added)
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_title_accepts_200_characters_and_rejects_201(self):
        self.client.force_login(self.author)
        for n, expected in ((200, 302), (201, 200)):
            with self.subTest(length=n):
                response = self.client.post(self.new, {"title": "春" * n, "text": "花开"})
                self.assertEqual(response.status_code, expected)
                if n == 201:
                    self.assertFormError(response.context["form"], "title", "标题不能超过 200 个字符。")
        self.assertEqual(len(BlogPost.objects.exclude(pk=self.post.pk).get().title), 200)

    def test_blank_fields_do_not_create_a_post(self):
        self.client.force_login(self.author)
        response = self.client.post(self.new, {"title": "   ", "text": "\n"})
        self.assertFormError(response.context["form"], "title", "请填写标题。")
        self.assertFormError(response.context["form"], "text", "请填写正文。")
        self.assert_original()

    def test_author_sees_saved_values_and_updates_the_same_record(self):
        self.client.force_login(self.author)
        form = self.client.get(self.edit).context["form"]
        self.assertEqual(form.initial, {"title": "操场", "text": "橙色的云"})
        response = self.client.post(self.edit, self.data)
        self.assertRedirects(response, f"{reverse('blogs:home')}#post-{self.post.pk}")
        saved = BlogPost.objects.get()
        self.assertEqual((saved.title, saved.text), ("晚霞", "粉色的云"))
        self.assertEqual(saved.pk, self.post.pk)
        self.assertEqual(saved.date_added, self.post.date_added)
        self.assertEqual(saved.owner_id, self.author.pk)

    def test_invalid_edit_keeps_the_original(self):
        self.client.force_login(self.author)
        response = self.client.post(self.edit, {"title": "修改", "text": ""})
        self.assertFormError(response.context["form"], "text", "请填写正文。")
        self.assert_original()

    def test_other_user_is_denied_before_form_construction(self):
        self.client.force_login(self.reader)
        with patch("blogs.views.BlogPostForm") as form:
            for method in ("get", "post"):
                with self.subTest(method=method):
                    response = getattr(self.client, method)(self.edit, self.data if method == "post" else {})
                    self.assertContains(response, "只有作者可以编辑这篇文章", status_code=403)
                    form.assert_not_called()
                    self.assert_original()

    def test_missing_post_returns_404_for_a_signed_in_user(self):
        self.client.force_login(self.author)
        missing = reverse("blogs:edit_post", args=[self.post.pk + 1])
        self.assertEqual(self.client.get(missing).status_code, 404)
        self.assertEqual(self.client.post(missing, self.data).status_code, 404)
        self.assert_original()


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.editor = User.objects.create_superuser(username="editor", email="editor@example.test")

    def test_admin_binds_editor_on_creation(self):
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("admin:blogs_blogpost_add"), {"title": "杜鹃山", "text": "石阶上有露水。"}
        )
        self.assertRedirects(response, reverse("admin:blogs_blogpost_changelist"))
        self.assertEqual(BlogPost.objects.get().owner, self.editor)

    def test_admin_does_not_edit_another_users_post(self):
        author = User.objects.create_user("linqi")
        post = BlogPost.objects.create(owner=author, title="操场", text="晚霞")
        self.client.force_login(self.editor)
        url = reverse("admin:blogs_blogpost_change", args=[post.pk])
        response = self.client.post(url, {"title": "新标题", "text": "新内容"})
        self.assertEqual(response.status_code, 403)
        post.refresh_from_db()
        self.assertEqual((post.title, post.text, post.owner), ("操场", "晚霞", author))
