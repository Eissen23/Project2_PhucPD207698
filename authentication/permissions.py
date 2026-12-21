from django.contrib.auth.models import Group, Permission
from rest_framework.permissions import BasePermission

ROLE_ADMIN = 'Admin'
ROLE_TEACHER = 'Teacher'
ROLE_STUDENT = 'Student'
PUBLIC_SIGNUP_ROLES = (ROLE_STUDENT, ROLE_TEACHER)

TEACHER_PERMISSION_CODENAMES = [
    'view_studentclasses', 'add_studentclasses', 'change_studentclasses',
    'view_useraccount',
    'view_subjects', 'add_subjects', 'change_subjects',
    'view_teachersubjects', 'add_teachersubjects', 'change_teachersubjects',
    'view_studentgroups', 'add_studentgroups', 'change_studentgroups',
    'view_groupmembers', 'add_groupmembers', 'delete_groupmembers',
    'view_projecttask', 'add_projecttask', 'change_projecttask',
    'view_meetings', 'add_meetings', 'change_meetings',
    'view_reports',
]

STUDENT_PERMISSION_CODENAMES = [
    'view_studentclasses',
    'view_subjects',
    'view_studentgroups',
    'view_groupmembers',
    'view_projecttask', 'add_projecttask', 'change_projecttask',
    'view_meetings',
    'view_reports', 'add_reports', 'change_reports',
]


def is_admin(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.is_staff or user.groups.filter(name=ROLE_ADMIN).exists())
    )


def is_teacher(user) -> bool:
    return bool(user and user.is_authenticated and user.groups.filter(name=ROLE_TEACHER).exists())


def is_student(user) -> bool:
    return bool(user and user.is_authenticated and user.groups.filter(name=ROLE_STUDENT).exists())


def assign_role_group(user, role_name: str) -> Group:
    group, _ = Group.objects.get_or_create(name=role_name)
    user.groups.add(group)
    return group


def sync_role_groups():
    """Ensure Admin, Teacher, and Student auth.Group entries exist with their default permissions."""
    app_labels = ['authentication', 'teach_subject', 'group', 'meetings', 'files']
    app_permissions = Permission.objects.filter(content_type__app_label__in=app_labels)

    admin_permissions = app_permissions.exclude(
        content_type__model__in=['useraccount', 'group', 'permission'],
        codename__regex=r'^(add|change|delete)_',
    ) | Permission.objects.filter(
        content_type__app_label='auth',
        codename__in=['view_group', 'view_permission'],
    )
    admin_group, admin_created = Group.objects.get_or_create(name=ROLE_ADMIN)
    admin_group.permissions.set(admin_permissions.distinct())

    teacher_group, teacher_created = Group.objects.get_or_create(name=ROLE_TEACHER)
    teacher_group.permissions.set(app_permissions.filter(codename__in=TEACHER_PERMISSION_CODENAMES))

    student_group, student_created = Group.objects.get_or_create(name=ROLE_STUDENT)
    student_group.permissions.set(app_permissions.filter(codename__in=STUDENT_PERMISSION_CODENAMES))

    return {
        ROLE_ADMIN: (admin_group, admin_created),
        ROLE_TEACHER: (teacher_group, teacher_created),
        ROLE_STUDENT: (student_group, student_created),
    }


class IsTeacherGroup(BasePermission):
    message = 'Only teachers are allowed'

    def has_permission(self, request, view):
        return is_teacher(request.user) or is_admin(request.user)


class IsStudentGroup(BasePermission):
    message = 'Only students are allowed'

    def has_permission(self, request, view):
        return is_student(request.user)
