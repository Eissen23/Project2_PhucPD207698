from django.urls import path

from teach_subject.views import SubjectsView, TeacherSubjectsView

urlpatterns = [
    path('', TeacherSubjectsView.as_view(), name='teach_subject'),
    path('subjects', SubjectsView.as_view(), name='subjects'),
]
