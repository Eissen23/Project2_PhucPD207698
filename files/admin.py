from django.contrib import admin

from files.models import MediaFile


@admin.register(MediaFile)
class MediaFileAdmin(admin.ModelAdmin):
    list_display = ('original_name', 'usage', 'mime_type', 'size', 'owner', 'created_at')
    list_filter = ('usage', 'mime_type')
    search_fields = ('original_name', 'owner__email')
    readonly_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')
