from django.contrib import admin

from common.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'action', 'content_type', 'object_id', 'object_repr', 'actor')
    list_filter = ('action', 'content_type', 'created_at')
    search_fields = ('object_id', 'object_repr', 'actor__email')
    readonly_fields = (
        'id',
        'action',
        'content_type',
        'object_id',
        'object_repr',
        'actor',
        'changes',
        'metadata',
        'created_at',
    )
    ordering = ('-created_at',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
