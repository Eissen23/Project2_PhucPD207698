from django.urls import path

from teach_subject.views import SubjectsView

urlpatterns = [
    path('subjects', SubjectsView.as_view(), name='subjects'),
]
