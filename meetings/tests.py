from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.permissions import ROLE_STUDENT, ROLE_TEACHER, assign_role_group
from group.models import GroupMembers, StudentGroups
from teach_subject.models import Subjects, TeacherSubjects

User = get_user_model()


class MeetingsApiTests(APITestCase):
    def setUp(self):
        self.teacher_user = User.objects.create_user(
            email='teacher@example.com',
            full_name='Teacher One',
            password='Password123!',
            institute='SOICT',
        )
        assign_role_group(self.teacher_user, ROLE_TEACHER)
        subject = Subjects.objects.create(name='Project I')
        teacher_subject = TeacherSubjects.objects.create(teacher=self.teacher_user, subject=subject)

        self.student_user = User.objects.create_user(
            email='student@example.com',
            full_name='Student One',
            password='Password123!',
            phone='0912345678',
        )
        assign_role_group(self.student_user, ROLE_STUDENT)

        self.group = StudentGroups.objects.create(
            project_title='AI Scheduler',
            term=20261,
            teacher_subject=teacher_subject,
        )
        GroupMembers.objects.create(group=self.group, student=self.student_user)

    def test_meetings_and_reports_flow(self):
        self.client.force_authenticate(user=self.teacher_user)

        meeting_res = self.client.post(
            '/meetings/',
            {
                'student_group': str(self.group.id),
                'schedule_date': '2026-12-20T09:00:00Z',
                'note': 'Sprint 1 review',
            },
            format='json',
        )
        self.assertEqual(meeting_res.status_code, status.HTTP_201_CREATED)
        meeting_id = meeting_res.data['data']['id']

        self.client.force_authenticate(user=self.student_user)
        report_res = self.client.post(
            '/meetings/reports',
            {
                'meeting': meeting_id,
                'cloud_url': 'https://example.com/report.pdf',
                'report': 'Completed initial models',
            },
            format='json',
        )
        self.assertEqual(report_res.status_code, status.HTTP_201_CREATED)
        report_id = report_res.data['data']['id']

        update_res = self.client.put(
            '/meetings/reports',
            {
                'id': report_id,
                'cloud_url': 'https://example.com/report-v2.pdf',
                'report': 'Completed models and views',
            },
            format='json',
        )
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['data']['cloud_url'], 'https://example.com/report-v2.pdf')

        self.client.force_authenticate(user=self.teacher_user)
        teacher_reports = self.client.get(f'/meetings/reports?meeting={meeting_id}')
        self.assertEqual(teacher_reports.status_code, status.HTTP_200_OK)
        self.assertEqual(len(teacher_reports.data['data']), 1)
