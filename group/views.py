from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView

from authentication.models import Students, Teachers
from common.responses import ApiResponse
from group.models import GroupMembers, ProjectTask, StudentGroups
from group.serializers import (
    GroupMembersSerializer,
    ProjectTaskSerializer,
    StudentGroupsSerializer,
)


def _user_can_access_group(user, group):
    if user.is_teacher:
        if group.teacher_subject is None:
            return group.created_by_id == user.id
        teacher = Teachers.objects.filter(user_account=user).first()
        if teacher is None:
            return False
        return group.teacher_subject.teacher_id == teacher.id

    student = Students.objects.filter(user_account=user).first()
    if student is None:
        return False
    return GroupMembers.objects.filter(group=group, student=student).exists()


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
        elif request.user.is_teacher:
            teacher = Teachers.objects.filter(user_account=request.user).first()
            if teacher is None:
                return ApiResponse.error('Teacher profile not found', status_code=status.HTTP_404_NOT_FOUND)
            queryset = queryset.filter(group__teacher_subject__teacher=teacher)
        else:
            student = Students.objects.filter(user_account=request.user).first()
            if student is None:
                return ApiResponse.error('Student profile not found', status_code=status.HTTP_404_NOT_FOUND)
            queryset = queryset.filter(student=student)

        serializer = self.serializer_class(queryset, many=True)
        return ApiResponse.success(data=serializer.data)

    def post(self, request):
        if not request.user.is_teacher:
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
        if not request.user.is_teacher:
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
        if teacher_subject is not None:
            teacher = Teachers.objects.filter(user_account=request.user).first()
            if teacher is None or teacher_subject.teacher_id != teacher.id:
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

        if user.is_teacher:
            teacher = Teachers.objects.filter(user_account=user).first()
            if teacher is None:
                return ApiResponse.error('Teacher profile not found', status_code=status.HTTP_404_NOT_FOUND)
            groups = StudentGroups.objects.filter(
                Q(teacher_subject__teacher=teacher) | Q(teacher_subject__isnull=True, created_by=user)
            ).distinct()
        else:
            student = Students.objects.filter(user_account=user).first()
            if student is None:
                return ApiResponse.error('Student profile not found', status_code=status.HTTP_404_NOT_FOUND)
            groups = StudentGroups.objects.filter(groupmembers__student=student).distinct()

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
        elif request.user.is_teacher:
            teacher = Teachers.objects.filter(user_account=request.user).first()
            if teacher is None:
                return ApiResponse.error('Teacher profile not found', status_code=status.HTTP_404_NOT_FOUND)
            tasks = tasks.filter(student_group__teacher_subject__teacher=teacher)
        else:
            student = Students.objects.filter(user_account=request.user).first()
            if student is None:
                return ApiResponse.error('Student profile not found', status_code=status.HTTP_404_NOT_FOUND)
            tasks = tasks.filter(student_group__groupmembers__student=student).distinct()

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
