from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "date_added")
    list_filter = ("owner",)
    search_fields = ("title", "text")
    readonly_fields = ("owner", "date_added")
    fields = ("title", "text", "owner", "date_added")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or obj.owner_id == request.user.pk)

    def has_delete_permission(self, request, obj=None):
        # 本项目不开放删除，避免通过后台批量操作误删文章。
        return False
