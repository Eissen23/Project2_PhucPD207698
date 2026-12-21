from rest_framework import status
from rest_framework.views import APIView

from authentication.permissions import is_admin, is_teacher
from common.responses import ApiResponse
from teach_subject.models import Subjects, TeacherSubjects
from teach_subject.serializers import SubjectSerializer, TeacherSubjectSerializer


class SubjectsView(APIView):
    serializer_class = SubjectSerializer

    def get(self, request):
        subjects = Subjects.objects.all()
        serializer = self.serializer_class(subjects, many=True)
        return ApiResponse.success(data=serializer.data)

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

        serializer = self.serializer_class(teacher_subjects, many=True)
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
