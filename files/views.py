from django.db.models import Q
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.openapi import (
    PAGINATION_PARAMETERS,
    api_success_schema,
    error_response,
    paginated_schema,
)
from common.responses import ApiResponse, PaginatedResponse
from files.enums import FileUsage
from files.models import MediaFile
from files.permissions import user_can_delete_file, user_can_view_file
from files.serializers import MediaFileSerializer, MediaFileUploadSerializer
from group.views import _user_can_access_group
from meetings.views import _accessible_groups_for_user


class MediaFileListUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    serializer_class = MediaFileUploadSerializer

    @extend_schema(
        operation_id='files_list',
        tags=['files'],
        summary='List accessible media files',
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter(
                name='usage',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                enum=[choice for choice, _ in FileUsage.choices],
                description='Filter by file usage category.',
            ),
            OpenApiParameter(
                name='student_group',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter by student group UUID.',
            ),
            OpenApiParameter(
                name='meeting',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter by meeting UUID.',
            ),
            OpenApiParameter(
                name='report',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter by report UUID.',
            ),
            OpenApiParameter(
                name='project_task',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter by project task UUID.',
            ),
        ],
        responses={
            200: paginated_schema('MediaFileListResponse', MediaFileSerializer),
            401: error_response('Authentication required'),
        },
    )
    def get(self, request):
        user = request.user
        queryset = MediaFile.objects.select_related(
            'student_group',
            'meeting__student_group',
            'report__meeting__student_group',
            'project_task__student_group',
        )

        if not (user.is_staff or user.is_superuser):
            accessible_groups = _accessible_groups_for_user(user)
            queryset = queryset.filter(
                Q(owner=user)
                | Q(usage=FileUsage.AVATAR)
                | Q(student_group__in=accessible_groups)
                | Q(meeting__student_group__in=accessible_groups)
                | Q(report__meeting__student_group__in=accessible_groups)
                | Q(project_task__student_group__in=accessible_groups)
            ).distinct()

        usage = request.query_params.get('usage')
        if usage:
            queryset = queryset.filter(usage=usage)

        student_group_id = request.query_params.get('student_group')
        if student_group_id:
            queryset = queryset.filter(student_group_id=student_group_id)

        meeting_id = request.query_params.get('meeting')
        if meeting_id:
            queryset = queryset.filter(meeting_id=meeting_id)

        report_id = request.query_params.get('report')
        if report_id:
            queryset = queryset.filter(report_id=report_id)

        project_task_id = request.query_params.get('project_task')
        if project_task_id:
            queryset = queryset.filter(project_task_id=project_task_id)

        return PaginatedResponse.paginate(
            queryset,
            request,
            MediaFileSerializer,
            serializer_context={'request': request},
        )

    @extend_schema(
        tags=['files'],
        summary='Upload a media file',
        request=MediaFileUploadSerializer,
        responses={
            201: api_success_schema('MediaFileUploadResponse', MediaFileSerializer, message='File uploaded successfully'),
            400: error_response('Invalid file upload'),
            403: error_response('User does not have permission to upload to this group'),
        },
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid file upload',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        student_group = serializer.validated_data.get('student_group')
        if student_group is not None and not (request.user.is_staff or request.user.is_superuser):
            if not _user_can_access_group(request.user, student_group):
                return ApiResponse.error(
                    'User does not have permission to upload to this group',
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        media_file = serializer.save()
        output = MediaFileSerializer(media_file, context={'request': request}).data
        return ApiResponse.success(
            data=output,
            message='File uploaded successfully',
            status_code=status.HTTP_201_CREATED,
        )


class MediaFileDetailView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MediaFileSerializer

    def _get_object(self, file_id):
        return (
            MediaFile.objects.select_related(
                'student_group',
                'meeting__student_group',
                'report__meeting__student_group',
                'project_task__student_group',
            )
            .filter(id=file_id)
            .first()
        )

    @extend_schema(
        operation_id='files_retrieve',
        tags=['files'],
        summary='Get media file metadata',
        parameters=[
            OpenApiParameter(
                name='file_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Media file UUID.',
            ),
        ],
        responses={
            200: api_success_schema('MediaFileDetailResponse', MediaFileSerializer),
            403: error_response('User does not have permission to view this file'),
            404: error_response('File not found'),
        },
    )
    def get(self, request, file_id):
        media_file = self._get_object(file_id)
        if media_file is None:
            return ApiResponse.error('File not found', status_code=status.HTTP_404_NOT_FOUND)
        if not user_can_view_file(request.user, media_file):
            return ApiResponse.error(
                'User does not have permission to view this file',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(media_file, context={'request': request})
        return ApiResponse.success(data=serializer.data)

    @extend_schema(
        tags=['files'],
        summary='Delete a media file',
        parameters=[
            OpenApiParameter(
                name='file_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Media file UUID.',
            ),
        ],
        responses={
            200: api_success_schema('MediaFileDeleteResponse', message='File deleted successfully'),
            403: error_response('User does not have permission to delete this file'),
            404: error_response('File not found'),
        },
    )
    def delete(self, request, file_id):
        media_file = self._get_object(file_id)
        if media_file is None:
            return ApiResponse.error('File not found', status_code=status.HTTP_404_NOT_FOUND)
        if not user_can_delete_file(request.user, media_file):
            return ApiResponse.error(
                'User does not have permission to delete this file',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        media_file.delete()
        return ApiResponse.success(message='File deleted successfully', status_code=status.HTTP_200_OK)


class MediaFileDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id='files_download',
        tags=['files'],
        summary='Download or view a media file',
        parameters=[
            OpenApiParameter(
                name='file_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Media file UUID.',
            ),
            OpenApiParameter(
                name='download',
                type=OpenApiTypes.BOOL,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Set to true or 1 to force Content-Disposition attachment download.',
            ),
        ],
        responses={
            200: OpenApiResponse(response=OpenApiTypes.BINARY, description='Raw file content'),
            403: error_response('User does not have permission to access this file'),
            404: error_response('File not found or missing from storage'),
        },
    )
    def get(self, request, file_id):
        media_file = (
            MediaFile.objects.select_related(
                'student_group',
                'meeting__student_group',
                'report__meeting__student_group',
                'project_task__student_group',
            )
            .filter(id=file_id)
            .first()
        )
        if media_file is None:
            return ApiResponse.error('File not found', status_code=status.HTTP_404_NOT_FOUND)
        if not user_can_view_file(request.user, media_file):
            return ApiResponse.error(
                'User does not have permission to access this file',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        if not media_file.file or not media_file.file.storage.exists(media_file.file.name):
            return ApiResponse.error('File missing from storage', status_code=status.HTTP_404_NOT_FOUND)

        as_attachment = request.query_params.get('download') in ('1', 'true', 'True')
        response = FileResponse(
            media_file.file.open('rb'),
            content_type=media_file.mime_type,
            as_attachment=as_attachment,
            filename=media_file.original_name,
        )
        response['X-Content-Type-Options'] = 'nosniff'
        return response
