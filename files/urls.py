from django.urls import path

from files.views import MediaFileDetailView, MediaFileDownloadView, MediaFileListUploadView

urlpatterns = [
    path('', MediaFileListUploadView.as_view(), name='media_file_list_upload'),
    path('<uuid:file_id>/', MediaFileDetailView.as_view(), name='media_file_detail'),
    path('<uuid:file_id>/download/', MediaFileDownloadView.as_view(), name='media_file_download'),
]
