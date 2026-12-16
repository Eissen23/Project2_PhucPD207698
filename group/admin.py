from django.contrib import admin

from group.models import GroupMembers, ProjectTask, StudentGroups

admin.site.register(StudentGroups)
admin.site.register(GroupMembers)
admin.site.register(ProjectTask)
