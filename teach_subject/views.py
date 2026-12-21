from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView

from authentication.permissions import is_admin, is_teacher
from common.openapi import (
    PAGINATION_PARAMETERS,
    api_success_schema,
    error_response,
    paginated_schema,
)
from common.responses import ApiResponse, PaginatedResponse
from teach_subject.models import Subjects, TeacherSubjects
from teach_subject.serializers import SubjectSerializer, TeacherSubjectSerializer


class SubjectsView(APIView):
    serializer_class = SubjectSerializer

    @extend_schema(
        tags=['teacher_subjects'],
        summary='List all subjects',
        parameters=PAGINATION_PARAMETERS,
        responses={
            200: paginated_schema('SubjectListResponse', SubjectSerializer),
            401: error_response('Authentication required'),
        },
    )
    def get(self, request):
        subjects = Subjects.objects.all()
        return PaginatedResponse.paginate(subjects, request, self.serializer_class)

    @extend_schema(
        tags=['teacher_subjects'],
        summary='Create a subject',
        request=SubjectSerializer,
        responses={
            201: api_success_schema('SubjectCreateResponse', SubjectSerializer, message='Subject created successfully'),
            400: error_response('Invalid subject data'),
            403: error_response('Only teachers or admins are allowed'),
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
                'Invalid subject data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        subject = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(subject).data,
            message='Subject created successfully',
            status_code=status.HTTP_201_CREATED,
        )


class TeacherSubjectsView(APIView):
    serializer_class = TeacherSubjectSerializer

    @extend_schema(
        tags=['teacher_subjects'],
        summary='List teacher-subject assignments',
        parameters=PAGINATION_PARAMETERS,
        responses={
            200: paginated_schema('TeacherSubjectListResponse', TeacherSubjectSerializer),
            403: error_response('User does not have necessary permission'),
        },
    )
    def get(self, request):
        if is_admin(request.user):
            teacher_subjects = TeacherSubjects.objects.select_related('subject').all()
        elif is_teacher(request.user):
            teacher_subjects = TeacherSubjects.objects.filter(teacher=request.user).select_related('subject')
        else:
            return ApiResponse.error(
                'User does not have necessary permission',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return PaginatedResponse.paginate(teacher_subjects, request, self.serializer_class)

    @extend_schema(
        tags=['teacher_subjects'],
        summary='Assign current teacher to a subject',
        request=TeacherSubjectSerializer,
        responses={
            200: api_success_schema(
                'TeacherSubjectExistsResponse',
                TeacherSubjectSerializer,
                message='Teacher subject already exists',
            ),
            201: api_success_schema(
                'TeacherSubjectCreateResponse',
                TeacherSubjectSerializer,
                message='Teacher subject assigned successfully',
            ),
            400: error_response('Invalid teacher subject data'),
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
                'Invalid teacher subject data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        subject = serializer.validated_data.get('subject')
        if subject is None:
            return ApiResponse.error(
                'Subject is required',
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        teacher_subject, created = TeacherSubjects.objects.get_or_create(
            teacher=request.user,
            subject=subject,
        )
        return ApiResponse.success(
            data=self.serializer_class(teacher_subject).data,
            message='Teacher subject assigned successfully' if created else 'Teacher subject already exists',
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
