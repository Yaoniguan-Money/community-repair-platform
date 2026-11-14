"""报修模块后台管理：工单与留言的维护入口。"""
from django.contrib import admin
from django.utils.html import format_html

from .models import RepairComment, RepairRequest


@admin.register(RepairRequest)
class RepairRequestAdmin(admin.ModelAdmin):
    """工单后台：状态徽标展示、多条件筛选与快速搜索。"""

    list_display = ('title', 'category', 'location', 'status_badge',
                    'priority', 'reporter', 'handler', 'created_at')
    list_filter = ('status', 'category', 'priority')
    search_fields = ('title', 'description', 'location', 'reporter__username')
    autocomplete_fields = ()  # 报修人数量小，直接使用下拉即可
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')
    date_hierarchy = 'created_at'
    list_per_page = 20

    @admin.display(description='状态')
    def status_badge(self, obj):
        color = {
            'pending': '#f59e0b', 'processing': '#3b82f6',
            'resolved': '#22c55e', 'closed': '#6b7280',
        }.get(obj.status, '#6b7280')
        return format_html('<span style="color:{};font-weight:bold;">{}</span>',
                           color, obj.get_status_display())


@admin.register(RepairComment)
class RepairCommentAdmin(admin.ModelAdmin):
    """留言后台：便于管理员巡查与清理违规内容。"""

    list_display = ('repair', 'author', 'content', 'created_at')
    search_fields = ('content', 'author__username', 'repair__title')
    list_per_page = 20
