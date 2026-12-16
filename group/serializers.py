from rest_framework import serializers

from group.models import GroupMembers, ProjectTask, StudentGroups


class StudentGroupsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentGroups
        fields = (
            'id',
            'project_title',
            'description',
            'term',
            'status',
            'tags',
            'teacher_subject',
        )
        read_only_fields = ('id',)


class GroupMembersSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupMembers
        fields = ('id', 'group', 'student')
        read_only_fields = ('id',)


class ProjectTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectTask
        fields = (
            'id',
            'name',
            'description',
            'parent',
            'student_group',
            'assignee',
            'reference_url',
        )
        read_only_fields = ('id',)
