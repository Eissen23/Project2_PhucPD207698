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
from group.models import StudentGroups
from group.views import _user_can_access_group
from meetings.models import Meetings, Reports
from meetings.serializers import MeetingSerializer, ReportSerializer


def _accessible_groups_for_user(user):
    if is_admin(user):
        return StudentGroups.objects.all()
    if is_teacher(user):
        return StudentGroups.objects.filter(
            Q(teacher_subject__teacher=user) | Q(teacher_subject__isnull=True, created_by=user)
        ).distinct()
    if is_student(user):
        return StudentGroups.objects.filter(groupmembers__student=user).distinct()
    return StudentGroups.objects.none()


class MeetingsView(APIView):
    serializer_class = MeetingSerializer

    @extend_schema(
        tags=['meetings'],
        summary='Create a meeting',
        request=MeetingSerializer,
        responses={
            201: api_success_schema('MeetingCreateResponse', MeetingSerializer, message='Meeting created successfully'),
            400: error_response('Invalid meeting data'),
            403: error_response('User does not have necessary permission'),
        },
    )
    def post(self, request):
        if not (is_teacher(request.user) or is_admin(request.user)):
            return ApiResponse.error(
                'Only teachers are allowed',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid meeting data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        student_group = serializer.validated_data.get('student_group')
        if student_group is not None and not _user_can_access_group(request.user, student_group):
            return ApiResponse.error(
                'User does not have necessary permission',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        meeting = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(meeting).data,
            message='Meeting created successfully',
            status_code=status.HTTP_201_CREATED,
        )

    @extend_schema(
        tags=['meetings'],
        summary='List meetings',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='student_group',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter meetings by student group UUID.',
            ),
            OpenApiParameter(
                name='group_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Alias for `student_group` query parameter.',
            ),
        ],
        responses={
            200: paginated_schema('MeetingListResponse', MeetingSerializer),
            403: error_response('User does not have necessary permission'),
            404: error_response('Group not found'),
        },
    )
    def get(self, request):
        group_id = request.query_params.get('student_group') or request.query_params.get('group_id')

        if group_id:
            group = StudentGroups.objects.filter(id=group_id).first()
            if group is None:
                return ApiResponse.error('Group not found', status_code=status.HTTP_404_NOT_FOUND)
            if not _user_can_access_group(request.user, group):
                return ApiResponse.error(
                    'User does not have necessary permission',
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            meetings = Meetings.objects.filter(student_group=group)
        else:
            groups = _accessible_groups_for_user(request.user)
            meetings = Meetings.objects.filter(student_group__in=groups)

        return PaginatedResponse.paginate(meetings, request, self.serializer_class)


class ReportsView(APIView):
    serializer_class = ReportSerializer

    @extend_schema(
        tags=['meetings'],
        summary='Create a meeting report',
        request=ReportSerializer,
        responses={
            201: api_success_schema('ReportCreateResponse', ReportSerializer, message='Report created successfully'),
            400: error_response('Invalid report data'),
            403: error_response('Only students in the group are allowed'),
        },
    )
    def post(self, request):
        if not is_student(request.user):
            return ApiResponse.error(
                'Only students are allowed',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid report data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        meeting = serializer.validated_data.get('meeting')
        if meeting is not None and meeting.student_group is not None:
            if not _user_can_access_group(request.user, meeting.student_group):
                return ApiResponse.error(
                    'User does not have necessary permission',
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        report = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(report).data,
            message='Report created successfully',
            status_code=status.HTTP_201_CREATED,
        )

    @extend_schema(
        tags=['meetings'],
        summary='Update a meeting report',
        parameters=[
            OpenApiParameter(
                name='report_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Report UUID (can also be supplied as `id` in the request body).',
            ),
        ],
        request=ReportSerializer,
        responses={
            200: api_success_schema('ReportUpdateResponse', ReportSerializer, message='Report updated successfully'),
            400: error_response('Invalid report data or missing report id'),
            403: error_response('Only students in the group are allowed'),
            404: error_response('Report not found'),
        },
    )
    def put(self, request):
        if not is_student(request.user):
            return ApiResponse.error(
                'Only students are allowed',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        report_id = request.data.get('id') or request.query_params.get('report_id')
        if not report_id:
            return ApiResponse.error('Report id is required', status_code=status.HTTP_400_BAD_REQUEST)

        update_report = Reports.objects.filter(id=report_id).select_related('meeting__student_group').first()
        if update_report is None:
            return ApiResponse.error('Report not found', status_code=status.HTTP_404_NOT_FOUND)

        if update_report.meeting and update_report.meeting.student_group:
            if not _user_can_access_group(request.user, update_report.meeting.student_group):
                return ApiResponse.error(
                    'User does not have necessary permission',
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        serializer = self.serializer_class(update_report, data=request.data, partial=True)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid report data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        updated = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(updated).data,
            message='Report updated successfully',
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=['meetings'],
        summary='List meeting reports',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='meeting',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter reports by meeting UUID.',
            ),
            OpenApiParameter(
                name='meeting_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Alias for `meeting` query parameter.',
            ),
        ],
        responses={
            200: paginated_schema('ReportListResponse', ReportSerializer, message='Listing report successfully'),
            403: error_response('User does not have necessary permission'),
            404: error_response('Meeting not found'),
        },
    )
    def get(self, request):
        meeting_id = request.query_params.get('meeting') or request.query_params.get('meeting_id')

        if meeting_id:
            meeting = Meetings.objects.filter(id=meeting_id).select_related('student_group').first()
            if meeting is None:
                return ApiResponse.error('Meeting not found', status_code=status.HTTP_404_NOT_FOUND)
            if meeting.student_group is not None and not _user_can_access_group(request.user, meeting.student_group):
                return ApiResponse.error(
                    'User does not have necessary permission',
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            reports = Reports.objects.filter(meeting=meeting)
        else:
            groups = _accessible_groups_for_user(request.user)
            reports = Reports.objects.filter(meeting__student_group__in=groups)

        return PaginatedResponse.paginate(
            reports,
            request,
            self.serializer_class,
            message='Listing report successfully',
        )
