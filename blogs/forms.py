from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # 作者和发布时间仅由服务器决定。
        fields = ["title", "text"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "给文章起一个标题"}),
            "text": forms.Textarea(attrs={"placeholder": "写下你想分享的内容…", "rows": 8}),
        }
        error_messages = {
            "title": {"required": "请填写标题。", "max_length": "标题不能超过 200 个字符。"},
            "text": {"required": "请填写正文。"},
        }
