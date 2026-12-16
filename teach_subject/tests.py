from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.models import Teachers

User = get_user_model()


class TeachSubjectApiTests(APITestCase):
    def setUp(self):
        self.teacher_user = User.objects.create_user(
            email='teacher@example.com',
            full_name='Teacher One',
            password='Password123!',
            is_teacher=True,
        )
        self.teacher = Teachers.objects.create(user_account=self.teacher_user, institute='SOICT')
        self.student_user = User.objects.create_user(
            email='student@example.com',
            full_name='Student One',
            password='Password123!',
            is_teacher=False,
        )

    def test_subjects_and_teacher_subjects(self):
        self.client.force_authenticate(user=self.teacher_user)

        create_subject = self.client.post('/teacher_subjects/subjects', {'name': 'Project II'}, format='json')
        self.assertEqual(create_subject.status_code, status.HTTP_201_CREATED)
        subject_id = create_subject.data['data']['id']

        assign_res = self.client.post('/teacher_subjects/', {'subject': subject_id}, format='json')
        self.assertEqual(assign_res.status_code, status.HTTP_201_CREATED)

        list_res = self.client.get('/teacher_subjects/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['data']), 1)
        self.assertEqual(list_res.data['data'][0]['subject_name'], 'Project II')

        self.client.force_authenticate(user=self.student_user)
        forbidden = self.client.get('/teacher_subjects/')
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)
        subjects_list = self.client.get('/teacher_subjects/subjects')
        self.assertEqual(subjects_list.status_code, status.HTTP_200_OK)
