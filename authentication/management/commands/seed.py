from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from authentication.enum import TeacherStatus
from authentication.models import StudentClasses, UserAccount
from authentication.permissions import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, sync_role_groups
from group.enums import StudentGroupStatus
from group.models import GroupMembers, ProjectTask, StudentGroups
from meetings.models import Meetings, Reports
from teach_subject.models import Subjects, TeacherSubjects


class Command(BaseCommand):
    help = "Seed admin/superadmin accounts and an initial record for every model."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="Admin@12345",
            help="Password for seeded accounts (default: Admin@12345)",
        )

    def _get_or_create_user(self, email, full_name, password, is_superuser=False, is_staff=False, **extra_fields):
        user = UserAccount.objects.filter(email=email).first()
        if user is not None:
            return user, False

        if is_superuser:
            user = UserAccount.objects.create_superuser(
                email=email,
                full_name=full_name,
                password=password,
                **extra_fields,
            )
        else:
            user = UserAccount.objects.create_user(
                email=email,
                full_name=full_name,
                password=password,
                is_staff=is_staff,
                **extra_fields,
            )
        return user, True

    def _sync_role_groups(self, admin_user, teacher_user, student_user):
        synced = sync_role_groups()
        admin_group, admin_group_created = synced[ROLE_ADMIN]
        teacher_group, teacher_group_created = synced[ROLE_TEACHER]
        student_group, student_group_created = synced[ROLE_STUDENT]

        admin_user.groups.add(admin_group)
        teacher_user.groups.add(teacher_group)
        student_user.groups.add(student_group)

        return [
            ('Group (Admin)', f'{admin_group.permissions.count()} permissions -> {admin_user.email}', admin_group_created),
            ('Group (Teacher)', f'{teacher_group.permissions.count()} permissions -> {teacher_user.email}', teacher_group_created),
            ('Group (Student)', f'{student_group.permissions.count()} permissions -> {student_user.email}', student_group_created),
        ]

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]

        student_class, class_created = StudentClasses.objects.get_or_create(
            major="Computer Science",
            generation=65,
            intake_year=2020,
            graduation_year=2024,
        )

        superadmin, sa_created = self._get_or_create_user(
            email="superadmin@example.com",
            full_name="Super Admin",
            password=password,
            is_superuser=True,
            is_staff=True,
        )
        admin_user, admin_created = self._get_or_create_user(
            email="admin@example.com",
            full_name="Admin User",
            password=password,
            is_superuser=False,
            is_staff=True,
        )
        teacher_user, teacher_user_created = self._get_or_create_user(
            email="teacher@example.com",
            full_name="Default Teacher",
            password=password,
            institute="School of Information and Communication Technology",
            joined_since=timezone.now(),
            status=TeacherStatus.ACTIVE,
        )
        student_user, student_user_created = self._get_or_create_user(
            email="student@example.com",
            full_name="Default Student",
            password=password,
            phone="0123456789",
            student_class=student_class,
        )

        subject, subject_created = Subjects.objects.get_or_create(
            name="Project 1",
        )

        teacher_subject, ts_created = TeacherSubjects.objects.get_or_create(
            subject=subject,
            teacher=teacher_user,
        )

        student_group, group_created = StudentGroups.objects.get_or_create(
            project_title="Graduation Project Management System",
            defaults={
                "description": "Initial seeded student group project.",
                "term": 20241,
                "status": StudentGroupStatus.ACTIVE,
                "tags": ["Web", "Django"],
                "teacher_subject": teacher_subject,
            },
        )

        group_member, gm_created = GroupMembers.objects.get_or_create(
            student=student_user,
            group=student_group,
        )

        project_task, task_created = ProjectTask.objects.get_or_create(
            name="Initial Setup",
            student_group=student_group,
            defaults={
                "description": "Set up repository and database schema.",
                "assignee": student_user,
                "reference_url": "https://example.com/docs",
            },
        )

        meeting, meeting_created = Meetings.objects.get_or_create(
            note="Initial kickoff meeting",
            student_group=student_group,
            defaults={
                "schedule_date": timezone.now(),
            },
        )

        report, report_created = Reports.objects.get_or_create(
            meeting=meeting,
            defaults={
                "cloud_url": "https://example.com/reports/1",
                "report": "Initial progress report for kickoff meeting.",
            },
        )

        group_results = self._sync_role_groups(admin_user, teacher_user, student_user)

        results = [
            ("UserAccount (superadmin)", superadmin.email, sa_created),
            ("UserAccount (admin)", admin_user.email, admin_created),
            ("UserAccount (teacher)", teacher_user.email, teacher_user_created),
            ("UserAccount (student)", student_user.email, student_user_created),
            *group_results,
            ("StudentClasses", f"{student_class.major} K{student_class.generation}", class_created),
            ("Subjects", subject.name, subject_created),
            ("TeacherSubjects", str(teacher_subject.id), ts_created),
            ("StudentGroups", student_group.project_title, group_created),
            ("GroupMembers", str(group_member.id), gm_created),
            ("ProjectTask", project_task.name, task_created),
            ("Meetings", meeting.note, meeting_created),
            ("Reports", str(report.id), report_created),
        ]

        for label, value, created in results:
            status = "CREATED" if created else "EXISTS"
            self.stdout.write(f"[{status}] {label}: {value}")
