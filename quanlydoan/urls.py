"""
URL configuration for quanlydoan project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from files.views import MediaFileListUploadView
from group.views import StudentGroupsView
from meetings.views import MeetingsView
from teach_subject.views import TeacherSubjectsView

urlpatterns = [
    # path("admin/", admin.site.urls), 
    path('auth/user/', include('authentication.urls')),
    path('admin/', admin.site.urls),
    # Api path for verified only
    path('token/', include('dj_rest_auth.urls')),
    path('teacher_subjects', TeacherSubjectsView.as_view(), name='teach_subject'),
    path('teacher_subjects/', include('teach_subject.urls')),
    path('meetings', MeetingsView.as_view()),
    path('meetings/', include('meetings.urls')),
    path('groups', StudentGroupsView.as_view(), name='student_groups'),
    path('groups/', include('group.urls')),
    path('files', MediaFileListUploadView.as_view(), name='media_file_list_upload'),
    path('files/', include('files.urls')),

    #Open api
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    # Optional UI:
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
