from django.urls import path
from .views import (
    CustomLoginView,
    ProfileCreateView,
    RetrieveUserView,
    SignupView,
    StudentClassesView,
)

urlpatterns = [
    path('sign-up', SignupView.as_view()),
    path('login', CustomLoginView.as_view()),
    path('me', RetrieveUserView.as_view()),
    path('info', ProfileCreateView.as_view()),
    path('classes', StudentClassesView.as_view()),
]
