from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView

from authentication.permissions import is_admin, is_student, is_teacher
from common.responses import ApiResponse
from group.models import GroupMembers, ProjectTask, StudentGroups
from group.serializers import (
    GroupMembersSerializer,
    ProjectTaskSerializer,
    StudentGroupsSerializer,
)


def _user_can_access_group(user, group):
    if is_admin(user):
        return True
    if is_teacher(user):
        if group.teacher_subject is None:
            return group.created_by_id == user.id
        return group.teacher_subject.teacher_id == user.id

    return GroupMembers.objects.filter(group=group, student=user).exists()


class GroupMembersView(APIView):
    serializer_class = GroupMembersSerializer

    def get(self, request):
        group_id = request.query_params.get('group_id')
        queryset = GroupMembers.objects.select_related('group', 'student')

        if group_id:
            group = StudentGroups.objects.filter(id=group_id).first()
            if group is None:
                return ApiResponse.error('Student group not found', status_code=status.HTTP_404_NOT_FOUND)
            if not _user_can_access_group(request.user, group):
                return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)
            queryset = queryset.filter(group=group)
        elif is_admin(request.user):
            pass
        elif is_teacher(request.user):
            queryset = queryset.filter(group__teacher_subject__teacher=request.user)
        elif is_student(request.user):
            queryset = queryset.filter(student=request.user)
        else:
            return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)

        serializer = self.serializer_class(queryset, many=True)
        return ApiResponse.success(data=serializer.data)

    def post(self, request):
        if not (is_teacher(request.user) or is_admin(request.user)):
            return ApiResponse.error(
                'User does not have necessary permission',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid group member data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        group = serializer.validated_data['group']
        student = serializer.validated_data['student']
        group_member, created = GroupMembers.objects.get_or_create(group=group, student=student)

        return ApiResponse.success(
            data=self.serializer_class(group_member).data,
            message='Member added to group' if created else 'Member already in group',
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class StudentGroupsView(APIView):
    serializer_class = StudentGroupsSerializer

    def post(self, request):
        if not (is_teacher(request.user) or is_admin(request.user)):
            return ApiResponse.error(
                'User does not have necessary permission',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid student group data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        teacher_subject = serializer.validated_data.get('teacher_subject')
        if teacher_subject is not None and not is_admin(request.user):
            if teacher_subject.teacher_id != request.user.id:
                return ApiResponse.error(
                    'Teacher subject does not belong to current teacher',
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        student_group = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(student_group).data,
            message='Successfully added student group',
            status_code=status.HTTP_201_CREATED,
        )

    def get(self, request):
        user = request.user
        group_id = request.query_params.get('group_id')

        if group_id:
            student_group = StudentGroups.objects.filter(id=group_id).first()
            if student_group is None:
                return ApiResponse.error('Student group not found', status_code=status.HTTP_404_NOT_FOUND)
            if not _user_can_access_group(user, student_group):
                return ApiResponse.error(
                    'User does not have necessary permission',
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            return ApiResponse.success(data=self.serializer_class(student_group).data)

        if is_admin(user):
            groups = StudentGroups.objects.all()
        elif is_teacher(user):
            groups = StudentGroups.objects.filter(
                Q(teacher_subject__teacher=user) | Q(teacher_subject__isnull=True, created_by=user)
            ).distinct()
        elif is_student(user):
            groups = StudentGroups.objects.filter(groupmembers__student=user).distinct()
        else:
            return ApiResponse.error(
                'User does not have necessary permission',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return ApiResponse.success(data=self.serializer_class(groups, many=True).data)


class ProjectTaskView(APIView):
    serializer_class = ProjectTaskSerializer

    def get(self, request):
        student_group_id = request.query_params.get('student_group')
        tasks = ProjectTask.objects.all()

        if student_group_id:
            group = StudentGroups.objects.filter(id=student_group_id).first()
            if group is None:
                return ApiResponse.error('Student group not found', status_code=status.HTTP_404_NOT_FOUND)
            if not _user_can_access_group(request.user, group):
                return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)
            tasks = tasks.filter(student_group=group)
        elif is_admin(request.user):
            pass
        elif is_teacher(request.user):
            tasks = tasks.filter(student_group__teacher_subject__teacher=request.user)
        elif is_student(request.user):
            tasks = tasks.filter(student_group__groupmembers__student=request.user).distinct()
        else:
            return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)

        return ApiResponse.success(data=self.serializer_class(tasks, many=True).data)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid task data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        group = serializer.validated_data['student_group']
        if not _user_can_access_group(request.user, group):
            return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)

        task = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(task).data,
            message='Task created successfully',
            status_code=status.HTTP_201_CREATED,
        )

    def patch(self, request):
        task_id = request.data.get('id') or request.query_params.get('task_id')
        if not task_id:
            return ApiResponse.error('Task id is required', status_code=status.HTTP_400_BAD_REQUEST)

        task = ProjectTask.objects.filter(id=task_id).first()
        if task is None:
            return ApiResponse.error('Task not found', status_code=status.HTTP_404_NOT_FOUND)

        if not _user_can_access_group(request.user, task.student_group):
            return ApiResponse.error('User does not have necessary permission', status_code=status.HTTP_403_FORBIDDEN)

        serializer = self.serializer_class(task, data=request.data, partial=True)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid task data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        updated_task = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(updated_task).data,
            message='Task updated successfully',
        )
