from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.models import StudentClasses, Students, Teachers

User = get_user_model()


class AuthenticationApiTests(APITestCase):
    def test_signup_login_profile_and_classes(self):
        signup_res = self.client.post(
            '/auth/user/sign-up',
            {
                'full_name': 'Dr. Ada Lovelace',
                'email': 'ada@example.com',
                'password': 'StrongPassword123',
                're_password': 'StrongPassword123',
                'is_teacher': True,
            },
            format='json',
        )
        self.assertEqual(signup_res.status_code, status.HTTP_201_CREATED)

        login_res = self.client.post(
            '/auth/user/login',
            {'email': 'ada@example.com', 'password': 'StrongPassword123'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        token = login_res.data['data']['access_token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        profile_res = self.client.post(
            '/auth/user/info',
            {
                'institute': 'SOICT',
                'joined_since': '2020-01-15',
                'status': 'ATV',
            },
            format='json',
        )
        self.assertEqual(profile_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Teachers.objects.count(), 1)

        me_res = self.client.get('/auth/user/me')
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['data']['user']['email'], 'ada@example.com')
        self.assertEqual(me_res.data['data']['detail']['institute'], 'SOICT')

        class_res = self.client.post(
            '/auth/user/classes',
            {
                'major': 'Computer Science',
                'generation': 66,
                'intake_year': 2021,
                'graduation_year': 2025,
            },
            format='json',
        )
        self.assertEqual(class_res.status_code, status.HTTP_201_CREATED)
        class_id = class_res.data['data']['id']

        student_user = User.objects.create_user(
            email='student@example.com',
            full_name='Grace Hopper',
            password='StrongPassword123',
            is_teacher=False,
        )
        self.client.force_authenticate(user=student_user)

        student_class_forbidden = self.client.post(
            '/auth/user/classes',
            {'generation': 67, 'intake_year': 2022, 'graduation_year': 2026},
            format='json',
        )
        self.assertEqual(student_class_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        student_profile = self.client.post(
            '/auth/user/info',
            {'phone': '0123456789', 'student_class': class_id},
            format='json',
        )
        self.assertEqual(student_profile.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Students.objects.get(user_account=student_user).student_class_id, StudentClasses.objects.first().id)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email='admin@example.com',
            full_name='Admin User',
            password='AdminPassword123',
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
