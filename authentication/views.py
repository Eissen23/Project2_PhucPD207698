import traceback

from dj_rest_auth.views import LoginView, LogoutView
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.forms import ValidationError
from rest_framework import permissions, status
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.views import APIView

from authentication.models import StudentClasses
from authentication.permissions import is_admin, is_teacher
from authentication.serializers import (
    CurrentUserSerializer,
    GroupSerializer,
    PermissionSerializer,
    ProfileCreateSerializer,
    SignupSerializer,
    StudentClassSerializer,
    UserPermissionUpdateSerializer,
)

from common.responses import ApiResponse

User = get_user_model()
class SignupView(APIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = SignupSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)

        if not serializer.is_valid():
            return ApiResponse.error(
                serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        serializer.save()

        return ApiResponse.success(
            message="Signup successful",
            data=serializer.data,
            status_code=status.HTTP_201_CREATED
        )


# The login view inherited from dj_rest_auth.LoginView
class CustomLoginView(LoginView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        response_data = {
            "access_token": response.data["access"],
            "access_expires": response.data["access_expiration"],
            "refresh_token": response.data["refresh"],
            "refresh_expires": response.data["refresh_expiration"],
            "user": response.data["user"]
        }

        return ApiResponse.success(message="Login successful", data=response_data)

class RetrieveUserView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CurrentUserSerializer

    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user)
        return ApiResponse.success(serializer.data)


class ProfileCreateView(CreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileCreateSerializer


class StudentClassesView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = StudentClassSerializer

    def get(self, request):
        classes = StudentClasses.objects.all()
        return ApiResponse.success(data=self.serializer_class(classes, many=True).data)

    def post(self, request):
        if not (is_teacher(request.user) or is_admin(request.user)):
            return ApiResponse.error(
                'Only teachers are allowed',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return ApiResponse.error(
                'Invalid class data',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        student_class = serializer.save()
        return ApiResponse.success(
            data=self.serializer_class(student_class).data,
            message='Student class created successfully',
            status_code=status.HTTP_201_CREATED,
        )


class PermissionListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = PermissionSerializer

    def get(self, request):
        permissions_qs = Permission.objects.select_related('content_type').order_by(
            'content_type__app_label', 'content_type__model', 'codename'
        )
        serializer = self.serializer_class(permissions_qs, many=True)
        return ApiResponse.success(data=serializer.data)


class UserPermissionsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = UserPermissionUpdateSerializer

    def _get_user(self, user_id):
        return User.objects.filter(id=user_id).prefetch_related('groups', 'user_permissions__content_type').first()

    def _serialize_user_permissions(self, user):
        return {
            'user_id': str(user.id),
            'email': user.email,
            'full_name': user.full_name,
            'groups': GroupSerializer(user.groups.all(), many=True).data,
            'user_permissions': PermissionSerializer(
                user.user_permissions.select_related('content_type').all(), many=True
            ).data,
            'all_permissions': sorted(user.get_all_permissions()),
        }

    def _validate_request(self, request, user_id):
        target_user = self._get_user(user_id)
        if target_user is None:
            return None, None, ApiResponse.error('User not found', status_code=status.HTTP_404_NOT_FOUND)

        if (target_user.is_staff or target_user.is_superuser) and not request.user.is_superuser:
            return None, None, ApiResponse.error(
                'Only superadmin can edit admin permissions',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return None, None, ApiResponse.error(
                'Invalid permission payload',
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        groups = serializer.validated_data.get('group_ids', [])
        if any(group.name == 'Admin' for group in groups) and not request.user.is_superuser:
            return None, None, ApiResponse.error(
                'Only superadmin can manage the Admin group',
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return target_user, serializer.validated_data, None

    def get(self, request, user_id):
        target_user = self._get_user(user_id)
        if target_user is None:
            return ApiResponse.error('User not found', status_code=status.HTTP_404_NOT_FOUND)
        return ApiResponse.success(data=self._serialize_user_permissions(target_user))

    def put(self, request, user_id):
        target_user, data, error_res = self._validate_request(request, user_id)
        if error_res is not None:
            return error_res

        if 'permission_ids' in data:
            target_user.user_permissions.set(data['permission_ids'])
        if 'group_ids' in data:
            target_user.groups.set(data['group_ids'])

        return ApiResponse.success(
            data=self._serialize_user_permissions(target_user),
            message='User permissions updated successfully',
        )

    def post(self, request, user_id):
        target_user, data, error_res = self._validate_request(request, user_id)
        if error_res is not None:
            return error_res

        if 'permission_ids' in data:
            target_user.user_permissions.add(*data['permission_ids'])
        if 'group_ids' in data:
            target_user.groups.add(*data['group_ids'])

        return ApiResponse.success(
            data=self._serialize_user_permissions(target_user),
            message='Permissions linked to user successfully',
        )

    def delete(self, request, user_id):
        target_user, data, error_res = self._validate_request(request, user_id)
        if error_res is not None:
            return error_res

        if 'permission_ids' in data:
            target_user.user_permissions.remove(*data['permission_ids'])
        if 'group_ids' in data:
            target_user.groups.remove(*data['group_ids'])

        return ApiResponse.success(
            data=self._serialize_user_permissions(target_user),
            message='Permissions unlinked from user successfully',
        )