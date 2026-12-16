from django.urls import path

from group.views import GroupMembersView, ProjectTaskView, StudentGroupsView

urlpatterns = [
    path('member', GroupMembersView.as_view(), name='group_members'),
    path('tasks', ProjectTaskView.as_view(), name='project_tasks'),
    path('', StudentGroupsView.as_view(), name='student_groups'),
]
