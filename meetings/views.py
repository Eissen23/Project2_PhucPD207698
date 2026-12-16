from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView

from authentication.models import Students, Teachers
from common.responses import ApiResponse
from group.models import StudentGroups
from group.views import _user_can_access_group
from meetings.models import Meetings, Reports
from meetings.serializers import MeetingSerializer, ReportSerializer


def _accessible_groups_for_user(user):
    if user.is_teacher:
        teacher = Teachers.objects.filter(user_account=user).first()
        if teacher is None:
            return StudentGroups.objects.none()
        return StudentGroups.objects.filter(
            Q(teacher_subject__teacher=teacher) | Q(teacher_subject__isnull=True, created_by=user)
        ).distinct()

    student = Students.objects.filter(user_account=user).first()
    if student is None:
        return StudentGroups.objects.none()
    return StudentGroups.objects.filter(groupmembers__student=student).distinct()


class MeetingsView(APIView):
    serializer_class = MeetingSerializer

    def post(self, request):
        if not request.user.is_teacher:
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

        serializer = self.serializer_class(meetings, many=True)
        return ApiResponse.success(data=serializer.data)


class ReportsView(APIView):
    serializer_class = ReportSerializer

    def post(self, request):
        if request.user.is_teacher:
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

    def put(self, request):
        if request.user.is_teacher:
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

        serializer = self.serializer_class(reports, many=True)
        return ApiResponse.success(data=serializer.data, message='Listing report successfully')
