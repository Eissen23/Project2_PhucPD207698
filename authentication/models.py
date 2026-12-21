from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from authentication.enum import TeacherStatus
from authentication.managers import UserAccountManager
from common.models import Auditable

class StudentClasses(Auditable):
    major = models.CharField(max_length=100, blank=True, null=True)
    generation = models.PositiveIntegerField()
    intake_year = models.PositiveIntegerField()
    graduation_year = models.PositiveIntegerField()

class UserAccount(AbstractBaseUser, PermissionsMixin, Auditable):
    email = models.EmailField(max_length=254, unique=True)
    full_name = models.CharField(max_length=254)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    # Student profile fields
    phone = models.CharField(max_length=10, blank=True, null=True)
    student_class = models.ForeignKey(
        StudentClasses,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='students',
    )

    # Teacher profile fields
    institute = models.CharField(max_length=100, blank=True, null=True)
    joined_since = models.DateTimeField(blank=True, null=True)
    status = models.CharField(
        max_length=3,
        blank=True,
        null=True,
        choices=TeacherStatus,
        default=TeacherStatus.ACTIVE,
    )

    objects = UserAccountManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    def has_role(self, role_name: str) -> bool:
        return self.groups.filter(name=role_name).exists()

    @property
    def is_teacher(self) -> bool:
        return self.has_role('Teacher')

    @property
    def is_student(self) -> bool:
        return self.has_role('Student')

    def __str__(self):
        return self.email
