from typing import Any

from dj_rest_auth.serializers import LoginSerializer
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from authentication.models import StudentClasses, UserAccount
from authentication.permissions import (
    PUBLIC_SIGNUP_ROLES,
    ROLE_STUDENT,
    assign_role_group,
    is_student,
    is_teacher,
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = UserAccount
        fields = ('id', 'full_name', 'email', 'roles')

    def get_roles(self, obj) -> list[str]:
        return list(obj.groups.values_list('name', flat=True))


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAccount
        fields = ('id', 'phone', 'student_class')
        read_only_fields = ('id',)


class TeacherProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAccount
        fields = ('id', 'institute', 'joined_since', 'status')
        read_only_fields = ('id',)


class CurrentUserSerializer(serializers.Serializer):
    detail = serializers.SerializerMethodField()

    def to_representation(self, user):
        return {
            "user": UserSerializer(user).data,
            "detail": self.get_detail(user),
        }

    def get_detail(self, obj) -> dict[str, Any]:
        if is_teacher(obj):
            return TeacherProfileSerializer(obj).data
        if is_student(obj):
            return StudentProfileSerializer(obj).data
        return {}


class SignupSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(min_length=8, write_only=True, required=True)
    re_password = serializers.CharField(write_only=True, required=True)
    role = serializers.ChoiceField(choices=PUBLIC_SIGNUP_ROLES, default=ROLE_STUDENT, required=False)

    # Validate
    def validate(self, data):
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError("Email already exists")
        if data['password'] != data['re_password']:
            raise serializers.ValidationError({'re_password': 'Passwords do not match'})
        return data

    # Create data
    def create(self, data):
        user = UserAccount(
            full_name=data['full_name'],
            email=data['email'],
        )
        user.set_password(data['password'])
        user.save()
        assign_role_group(user, data.get('role', ROLE_STUDENT))

        return user


class AuthenticateSerializer(LoginSerializer):
    username = None

    def authenticate(self, **options):
        return authenticate(self.context["request"], **options)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            try:
                if  User.objects.filter(email=email).exists():
                    user = authenticate(email=email, password=password)
                else:
                    raise serializers.ValidationError({'email': 'Email address is not valid'}, code='authorization')
                if not user:
                    msg = "Invalid credentials."
                    raise serializers.ValidationError(msg, code="authorization")

            except ObjectDoesNotExist:
                    raise serializers.ValidationError('Invalid credential', code='authorization')
        else:
            msg = "No email provided."
            raise serializers.ValidationError(msg)
        attrs["user"] = user

        return attrs

class StudentClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClasses
        fields = ('id', 'major', 'generation', 'intake_year', 'graduation_year')
        read_only_fields = ('id',)


# info
class ProfileCreateSerializer(serializers.Serializer):
    # union of all possible fields
    phone = serializers.CharField(required=False)
    student_class = serializers.PrimaryKeyRelatedField(
        queryset=StudentClasses.objects.all(),
        required=False,
        allow_null=True,
    )
    institute = serializers.CharField(required=False)
    joined_since = serializers.DateTimeField(
        input_formats=['iso-8601', '%Y-%m-%d'],
        required=False,
    )
    status = serializers.CharField(required=False)

    def validate(self, attrs):
        user = self.context['request'].user

        if is_teacher(user):
            required = {'institute', 'joined_since', 'status'}
        else:
            required = {'phone'}

        missing = required - attrs.keys()
        if missing:
            raise serializers.ValidationError(
                {field: 'This field is required.' for field in missing}
            )

        return attrs

    def create(self, validated_data):
        user = self.context['request'].user

        if is_teacher(user):
            allowed_fields = {'institute', 'joined_since', 'status'}
        else:
            allowed_fields = {'phone', 'student_class'}

        for field, value in validated_data.items():
            if field in allowed_fields:
                setattr(user, field, value)

        user.save(update_fields=[f for f in validated_data.keys() if f in allowed_fields])
        return user

    def to_representation(self, instance):
        if is_teacher(instance):
            return TeacherProfileSerializer(instance).data
        return StudentProfileSerializer(instance).data


class PermissionSerializer(serializers.ModelSerializer):
    app_label = serializers.CharField(source='content_type.app_label', read_only=True)
    model = serializers.CharField(source='content_type.model', read_only=True)

    class Meta:
        model = Permission
        fields = ('id', 'name', 'codename', 'app_label', 'model')
        read_only_fields = fields


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ('id', 'name')
        read_only_fields = fields


class UserPermissionUpdateSerializer(serializers.Serializer):
    permission_ids = serializers.PrimaryKeyRelatedField(
        queryset=Permission.objects.all(),
        many=True,
        required=False,
    )
    group_ids = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True,
        required=False,
    )

    def validate(self, attrs):
        if 'permission_ids' not in attrs and 'group_ids' not in attrs:
            raise serializers.ValidationError(
                'Provide at least one of permission_ids or group_ids.'
            )
        return attrs