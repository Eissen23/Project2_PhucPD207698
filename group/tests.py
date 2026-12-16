from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.models import Students, Teachers
from teach_subject.models import Subjects, TeacherSubjects

User = get_user_model()


class GroupApiTests(APITestCase):
    def setUp(self):
        self.teacher_user = User.objects.create_user(
            email='teacher@example.com',
            full_name='Teacher One',
            password='Password123!',
            is_teacher=True,
        )
        self.teacher = Teachers.objects.create(user_account=self.teacher_user, institute='SOICT')
        self.subject = Subjects.objects.create(name='Capstone')
        self.teacher_subject = TeacherSubjects.objects.create(teacher=self.teacher, subject=self.subject)

        self.student_user = User.objects.create_user(
            email='student@example.com',
            full_name='Student One',
            password='Password123!',
            is_teacher=False,
        )
        self.student = Students.objects.create(user_account=self.student_user, phone='0987654321')

    def test_group_membership_and_tasks_flow(self):
        self.client.force_authenticate(user=self.teacher_user)

        group_res = self.client.post(
            '/groups/',
            {
                'project_title': 'Smart Campus',
                'description': 'IoT platform',
                'term': 20261,
                'tags': ['IoT', 'Django'],
                'teacher_subject': str(self.teacher_subject.id),
            },
            format='json',
        )
        self.assertEqual(group_res.status_code, status.HTTP_201_CREATED)
        group_id = group_res.data['data']['id']

        member_res = self.client.post(
            '/groups/member',
            {'group': group_id, 'student': str(self.student.id)},
            format='json',
        )
        self.assertEqual(member_res.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.student_user)
        student_groups = self.client.get('/groups/')
        self.assertEqual(student_groups.status_code, status.HTTP_200_OK)
        self.assertEqual(len(student_groups.data['data']), 1)

        task_res = self.client.post(
            '/groups/tasks',
            {
                'name': 'Build API',
                'student_group': group_id,
                'assignee': str(self.student.id),
            },
            format='json',
        )
        self.assertEqual(task_res.status_code, status.HTTP_201_CREATED)
        task_id = task_res.data['data']['id']

        patch_res = self.client.patch(
            '/groups/tasks',
            {'id': task_id, 'description': 'Implement REST endpoints'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['data']['description'], 'Implement REST endpoints')
