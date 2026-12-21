from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.views import APIView

from authentication.permissions import is_admin, is_student, is_teacher
from common.openapi import (
    PAGINATION_PARAMETERS,
    api_success_schema,
    error_response,
    paginated_schema,
)
from common.responses import ApiResponse, PaginatedResponse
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

    @extend_schema(
        tags=['groups'],
        summary='List group members',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='group_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter members by student group UUID.',
            ),
        ],
        responses={
            200: paginated_schema('GroupMemberListResponse', GroupMembersSerializer),
            403: error_response('User does not have necessary permission'),
            404: error_response('Student group not found'),
        },
    )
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

        return PaginatedResponse.paginate(queryset, request, self.serializer_class)

    @extend_schema(
        tags=['groups'],
        summary='Add a student to a group',
        request=GroupMembersSerializer,
        responses={
            200: api_success_schema('GroupMemberExistsResponse', GroupMembersSerializer, message='Member already in group'),
            201: api_success_schema('GroupMemberCreateResponse', GroupMembersSerializer, message='Member added to group'),
            400: error_response('Invalid group member data'),
            403: error_response('User does not have necessary permission'),
        },
    )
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

    @extend_schema(
        tags=['groups'],
        summary='Create a student group',
        request=StudentGroupsSerializer,
        responses={
            201: api_success_schema(
                'StudentGroupCreateResponse',
                StudentGroupsSerializer,
                message='Successfully added student group',
            ),
            400: error_response('Invalid student group data'),
            403: error_response('User does not have necessary permission'),
        },
    )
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

    @extend_schema(
        tags=['groups'],
        summary='List student groups or retrieve a single group',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='group_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Return a single student group by UUID instead of a paginated list.',
            ),
        ],
        responses={
            200: paginated_schema('StudentGroupListResponse', StudentGroupsSerializer),
            403: error_response('User does not have necessary permission'),
            404: error_response('Student group not found'),
        },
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

        return PaginatedResponse.paginate(groups, request, self.serializer_class)


class ProjectTaskView(APIView):
    serializer_class = ProjectTaskSerializer

    @extend_schema(
        tags=['groups'],
        summary='List project tasks',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='student_group',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter tasks by student group UUID.',
            ),
        ],
        responses={
            200: paginated_schema('ProjectTaskListResponse', ProjectTaskSerializer),
            403: error_response('User does not have necessary permission'),
            404: error_response('Student group not found'),
        },
    )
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

        return PaginatedResponse.paginate(tasks, request, self.serializer_class)

    @extend_schema(
        tags=['groups'],
        summary='Create a project task',
        request=ProjectTaskSerializer,
        responses={
            201: api_success_schema('ProjectTaskCreateResponse', ProjectTaskSerializer, message='Task created successfully'),
            400: error_response('Invalid task data'),
            403: error_response('User does not have necessary permission'),
        },
    )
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

    @extend_schema(
        tags=['groups'],
        summary='Partially update a project task',
        parameters=[
            OpenApiParameter(
                name='task_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Task UUID (can also be supplied as `id` in the request body).',
            ),
        ],
        request=ProjectTaskSerializer,
        responses={
            200: api_success_schema('ProjectTaskUpdateResponse', ProjectTaskSerializer, message='Task updated successfully'),
            400: error_response('Invalid task data or missing task id'),
            403: error_response('User does not have necessary permission'),
            404: error_response('Task not found'),
        },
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
