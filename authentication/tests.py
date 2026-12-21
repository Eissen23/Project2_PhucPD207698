from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.models import StudentClasses
from authentication.permissions import ROLE_STUDENT, ROLE_TEACHER, assign_role_group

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
                'role': ROLE_TEACHER,
            },
            format='json',
        )
        self.assertEqual(signup_res.status_code, status.HTTP_201_CREATED)
        ada = User.objects.get(email='ada@example.com')
        self.assertTrue(ada.groups.filter(name=ROLE_TEACHER).exists())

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
        ada.refresh_from_db()
        self.assertEqual(ada.institute, 'SOICT')

        me_res = self.client.get('/auth/user/me')
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['data']['user']['email'], 'ada@example.com')
        self.assertEqual(me_res.data['data']['user']['roles'], [ROLE_TEACHER])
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
        )
        assign_role_group(student_user, ROLE_STUDENT)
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
        student_user.refresh_from_db()
        self.assertEqual(student_user.student_class_id, StudentClasses.objects.first().id)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email='admin@example.com',
            full_name='Admin User',
            password='AdminPassword123',
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_list_and_link_user_permissions(self):
        admin = User.objects.create_superuser(
            email='super@example.com',
            full_name='Super Admin',
            password='AdminPassword123',
        )
        target_user = User.objects.create_user(
            email='member@example.com',
            full_name='Member User',
            password='MemberPassword123',
        )

        self.client.force_authenticate(user=target_user)
        forbidden_res = self.client.get('/auth/user/permissions')
        self.assertEqual(forbidden_res.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=admin)
        list_res = self.client.get('/auth/user/permissions')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertGreater(len(list_res.data['data']), 0)

        perm = Permission.objects.first()
        link_res = self.client.post(
            f'/auth/user/{target_user.id}/permissions',
            {'permission_ids': [perm.id]},
            format='json',
        )
        self.assertEqual(link_res.status_code, status.HTTP_200_OK)
        self.assertEqual(target_user.user_permissions.count(), 1)

        unlink_res = self.client.delete(
            f'/auth/user/{target_user.id}/permissions',
            {'permission_ids': [perm.id]},
            format='json',
        )
        self.assertEqual(unlink_res.status_code, status.HTTP_200_OK)
        self.assertEqual(target_user.user_permissions.count(), 0)

    def test_only_superadmin_can_edit_admin_and_admin_can_view_all_data(self):
        superadmin = User.objects.create_superuser(
            email='super2@example.com',
            full_name='Super Admin 2',
            password='AdminPassword123',
        )
        admin_a = User.objects.create_user(
            email='admin_a@example.com',
            full_name='Admin A',
            password='AdminPassword123',
            is_staff=True,
        )
        admin_b = User.objects.create_user(
            email='admin_b@example.com',
            full_name='Admin B',
            password='AdminPassword123',
            is_staff=True,
        )
        perm = Permission.objects.first()

        # Admin cannot edit another Admin's permissions
        self.client.force_authenticate(user=admin_a)
        admin_edit_res = self.client.post(
            f'/auth/user/{admin_b.id}/permissions',
            {'permission_ids': [perm.id]},
            format='json',
        )
        self.assertEqual(admin_edit_res.status_code, status.HTTP_403_FORBIDDEN)

        # Admin can view all domain data
        self.assertEqual(self.client.get('/groups/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/meetings/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/teacher_subjects/').status_code, status.HTTP_200_OK)

        # Superadmin can edit Admin's permissions
        self.client.force_authenticate(user=superadmin)
        super_edit_res = self.client.post(
            f'/auth/user/{admin_b.id}/permissions',
            {'permission_ids': [perm.id]},
            format='json',
        )
        self.assertEqual(super_edit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_b.user_permissions.count(), 1)
