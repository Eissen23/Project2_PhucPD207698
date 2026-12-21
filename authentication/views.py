from dj_rest_auth.views import LoginView
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import permissions, serializers, status
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.views import APIView

from authentication.models import StudentClasses
from authentication.permissions import is_admin, is_teacher
from authentication.serializers import (
    AuthenticateSerializer,
    CurrentUserSerializer,
    GroupSerializer,
    PermissionSerializer,
    ProfileCreateSerializer,
    SignupSerializer,
    StudentClassSerializer,
    UserPermissionUpdateSerializer,
)
from common.openapi import (
    PAGINATION_PARAMETERS,
    api_success_schema,
    error_response,
    paginated_schema,
)
from common.responses import ApiResponse, PaginatedResponse

User = get_user_model()
class SignupView(APIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = SignupSerializer

    @extend_schema(
        tags=['auth'],
        summary='Register a new user account',
        request=SignupSerializer,
        responses={
            201: api_success_schema('SignupResponse', SignupSerializer, message='Signup successful'),
            400: error_response('Validation error'),
        },
    )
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
    @extend_schema(
        tags=['auth'],
        summary='Authenticate user and obtain JWT tokens',
        request=AuthenticateSerializer,
        responses={
            200: api_success_schema(
                'LoginResponse',
                inline_serializer(
                    name='LoginTokenData',
                    fields={
                        'access_token': serializers.CharField(),
                        'access_expires': serializers.DateTimeField(),
                        'refresh_token': serializers.CharField(),
                        'refresh_expires': serializers.DateTimeField(),
                        'user': CurrentUserSerializer(),
                    },
                ),
                message='Login successful',
            ),
            400: error_response('Invalid credentials'),
        },
    )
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

    @extend_schema(
        tags=['auth'],
        summary='Get current authenticated user profile',
        responses={
            200: api_success_schema('CurrentUserResponse', CurrentUserSerializer),
            401: error_response('Authentication credentials were not provided or are invalid'),
        },
    )
    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user)
        return ApiResponse.success(serializer.data)


@extend_schema_view(
    post=extend_schema(
        tags=['auth'],
        summary='Create student or teacher profile for current user',
        request=ProfileCreateSerializer,
        responses={
            201: ProfileCreateSerializer,
            400: error_response('Invalid profile data'),
            401: error_response('Authentication required'),
        },
    )
)
class ProfileCreateView(CreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileCreateSerializer


class StudentClassesView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = StudentClassSerializer

    @extend_schema(
        tags=['auth'],
        summary='List student classes',
        parameters=PAGINATION_PARAMETERS,
        responses={
            200: paginated_schema('StudentClassListResponse', StudentClassSerializer),
            401: error_response('Authentication required'),
        },
    )
    def get(self, request):
        classes = StudentClasses.objects.all()
        return PaginatedResponse.paginate(classes, request, self.serializer_class)

    @extend_schema(
        tags=['auth'],
        summary='Create a student class',
        request=StudentClassSerializer,
        responses={
            201: api_success_schema(
                'StudentClassCreateResponse',
                StudentClassSerializer,
                message='Student class created successfully',
            ),
            400: error_response('Invalid class data'),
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

    @extend_schema(
        operation_id='auth_permissions_list',
        tags=['auth'],
        summary='List all system permissions',
        parameters=PAGINATION_PARAMETERS,
        responses={
            200: paginated_schema('PermissionListResponse', PermissionSerializer),
            403: error_response('Admin permission required'),
        },
    )
    def get(self, request):
        permissions_qs = Permission.objects.select_related('content_type').order_by(
            'content_type__app_label', 'content_type__model', 'codename'
        )
        return PaginatedResponse.paginate(permissions_qs, request, self.serializer_class)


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

    @extend_schema(
        operation_id='auth_user_permissions_retrieve',
        tags=['auth'],
        summary='Get user groups and permissions',
        parameters=[
            OpenApiParameter(
                name='user_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Target user UUID.',
            ),
        ],
        responses={
            200: api_success_schema(
                'UserPermissionsGetResponse',
                inline_serializer(
                    name='UserPermissionsData',
                    fields={
                        'user_id': serializers.UUIDField(),
                        'email': serializers.EmailField(),
                        'full_name': serializers.CharField(),
                        'groups': GroupSerializer(many=True),
                        'user_permissions': PermissionSerializer(many=True),
                        'all_permissions': serializers.ListField(child=serializers.CharField()),
                    },
                ),
            ),
            403: error_response('Admin permission required'),
            404: error_response('User not found'),
        },
    )
    def get(self, request, user_id):
        target_user = self._get_user(user_id)
        if target_user is None:
            return ApiResponse.error('User not found', status_code=status.HTTP_404_NOT_FOUND)
        return ApiResponse.success(data=self._serialize_user_permissions(target_user))

    @extend_schema(
        operation_id='auth_user_permissions_replace',
        tags=['auth'],
        summary='Replace user groups and permissions',
        parameters=[
            OpenApiParameter(
                name='user_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Target user UUID.',
            ),
        ],
        request=UserPermissionUpdateSerializer,
        responses={
            200: api_success_schema(
                'UserPermissionsPutResponse',
                inline_serializer(
                    name='UserPermissionsPutData',
                    fields={
                        'user_id': serializers.UUIDField(),
                        'email': serializers.EmailField(),
                        'full_name': serializers.CharField(),
                        'groups': GroupSerializer(many=True),
                        'user_permissions': PermissionSerializer(many=True),
                        'all_permissions': serializers.ListField(child=serializers.CharField()),
                    },
                ),
                message='User permissions updated successfully',
            ),
            400: error_response('Invalid permission payload'),
            403: error_response('Insufficient permission'),
            404: error_response('User not found'),
        },
    )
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

    @extend_schema(
        operation_id='auth_user_permissions_add',
        tags=['auth'],
        summary='Add groups and permissions to user',
        parameters=[
            OpenApiParameter(
                name='user_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Target user UUID.',
            ),
        ],
        request=UserPermissionUpdateSerializer,
        responses={
            200: api_success_schema(
                'UserPermissionsPostResponse',
                inline_serializer(
                    name='UserPermissionsPostData',
                    fields={
                        'user_id': serializers.UUIDField(),
                        'email': serializers.EmailField(),
                        'full_name': serializers.CharField(),
                        'groups': GroupSerializer(many=True),
                        'user_permissions': PermissionSerializer(many=True),
                        'all_permissions': serializers.ListField(child=serializers.CharField()),
                    },
                ),
                message='Permissions linked to user successfully',
            ),
            400: error_response('Invalid permission payload'),
            403: error_response('Insufficient permission'),
            404: error_response('User not found'),
        },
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

    @extend_schema(
        operation_id='auth_user_permissions_remove',
        tags=['auth'],
        summary='Remove groups and permissions from user',
        parameters=[
            OpenApiParameter(
                name='user_id',
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description='Target user UUID.',
            ),
        ],
        request=UserPermissionUpdateSerializer,
        responses={
            200: api_success_schema(
                'UserPermissionsDeleteResponse',
                inline_serializer(
                    name='UserPermissionsDeleteData',
                    fields={
                        'user_id': serializers.UUIDField(),
                        'email': serializers.EmailField(),
                        'full_name': serializers.CharField(),
                        'groups': GroupSerializer(many=True),
                        'user_permissions': PermissionSerializer(many=True),
                        'all_permissions': serializers.ListField(child=serializers.CharField()),
                    },
                ),
                message='Permissions unlinked from user successfully',
            ),
            400: error_response('Invalid permission payload'),
            403: error_response('Insufficient permission'),
            404: error_response('User not found'),
        },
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