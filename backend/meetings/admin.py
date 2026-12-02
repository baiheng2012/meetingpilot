"""Django 管理后台注册：方便开发期直接查看/编辑数据。"""
from django.contrib import admin

from .models import ActionItem, Decision, Meeting


class ActionItemInline(admin.TabularInline):
    """在会议详情页内联显示待办。"""
    model = ActionItem
    extra = 0


class DecisionInline(admin.TabularInline):
    model = Decision
    extra = 0


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("title", "transcript")
    inlines = [ActionItemInline, DecisionInline]
