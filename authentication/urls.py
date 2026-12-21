from django.urls import path
from .views import (
    CustomLoginView,
    PermissionListView,
    ProfileCreateView,
    RetrieveUserView,
    SignupView,
    StudentClassesView,
    UserPermissionsView,
)

urlpatterns = [
    path('sign-up', SignupView.as_view()),
    path('login', CustomLoginView.as_view()),
    path('me', RetrieveUserView.as_view()),
    path('info', ProfileCreateView.as_view()),
    path('classes', StudentClassesView.as_view()),
    path('permissions', PermissionListView.as_view()),
    path('<uuid:user_id>/permissions', UserPermissionsView.as_view()),
]
