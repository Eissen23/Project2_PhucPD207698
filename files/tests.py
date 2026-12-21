import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from authentication.models import Students, Teachers
from files.models import MediaFile
from group.models import GroupMembers, ProjectTask, StudentGroups
from meetings.models import Meetings, Reports
from teach_subject.models import Subjects, TeacherSubjects

User = get_user_model()

VALID_PDF_BYTES = b'%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n'
VALID_PNG_BYTES = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4'
FAKE_EXE_BYTES = b'MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00'


class MediaFilesApiTests(APITestCase):
    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.temp_media.name, MAX_UPLOAD_FILE_SIZE=1024)
        self.override.enable()

        self.teacher_user = User.objects.create_user(
            email='teacher1@example.com',
            full_name='Teacher One',
            password='Password123!',
            is_teacher=True,
        )
        self.teacher = Teachers.objects.create(user_account=self.teacher_user, institute='SOICT')
        subject = Subjects.objects.create(name='Project I')
        teacher_subject = TeacherSubjects.objects.create(teacher=self.teacher, subject=subject)

        self.other_teacher_user = User.objects.create_user(
            email='teacher2@example.com',
            full_name='Teacher Two',
            password='Password123!',
            is_teacher=True,
        )
        Teachers.objects.create(user_account=self.other_teacher_user, institute='SOICT')

        self.student_user = User.objects.create_user(
            email='student1@example.com',
            full_name='Student One',
            password='Password123!',
            is_teacher=False,
        )
        self.student = Students.objects.create(user_account=self.student_user, phone='0912345678')

        self.other_student_user = User.objects.create_user(
            email='student2@example.com',
            full_name='Student Two',
            password='Password123!',
            is_teacher=False,
        )
        Students.objects.create(user_account=self.other_student_user, phone='0987654321')

        self.group = StudentGroups.objects.create(
            project_title='AI Scheduler',
            term=20261,
            teacher_subject=teacher_subject,
        )
        GroupMembers.objects.create(group=self.group, student=self.student)

        self.meeting = Meetings.objects.create(student_group=self.group, note='Week 1')
        self.report = Reports.objects.create(meeting=self.meeting, report='Initial progress')
        self.task = ProjectTask.objects.create(name='Design DB', student_group=self.group)

    def tearDown(self):
        self.override.disable()
        self.temp_media.cleanup()

    def test_upload_organization_guid_and_folder_structure(self):
        self.client.force_authenticate(user=self.student_user)
        pdf = SimpleUploadedFile('my_report.pdf', VALID_PDF_BYTES, content_type='application/pdf')

        res = self.client.post(
            '/files/',
            {'file': pdf, 'usage': 'report', 'report': str(self.report.id)},
            format='multipart',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        data = res.data['data']
        self.assertEqual(data['original_name'], 'my_report.pdf')
        self.assertEqual(data['mime_type'], 'application/pdf')
        self.assertEqual(str(data['student_group']), str(self.group.id))

        media_file = MediaFile.objects.get(id=data['id'])
        pattern = rf'^uploads/report/group_{self.group.id}/\d{{4}}/\d{{2}}/[0-9a-f]{{32}}\.pdf$'
        self.assertRegex(media_file.file.name, pattern)
        self.assertTrue(os.path.exists(media_file.file.path))

    def test_file_size_limit_enforced(self):
        self.client.force_authenticate(user=self.student_user)
        oversized = SimpleUploadedFile('big.txt', b'a' * 2048, content_type='text/plain')
        res = self.client.post('/files/', {'file': oversized, 'usage': 'general'}, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        empty = SimpleUploadedFile('empty.txt', b'', content_type='text/plain')
        res_empty = self.client.post('/files/', {'file': empty, 'usage': 'general'}, format='multipart')
        self.assertEqual(res_empty.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mime_type_validation_and_spoof_rejection(self):
        self.client.force_authenticate(user=self.student_user)

        disallowed = SimpleUploadedFile('app.exe', FAKE_EXE_BYTES, content_type='application/x-msdownload')
        res1 = self.client.post('/files/', {'file': disallowed, 'usage': 'general'}, format='multipart')
        self.assertEqual(res1.status_code, status.HTTP_400_BAD_REQUEST)

        spoofed = SimpleUploadedFile('fake.pdf', FAKE_EXE_BYTES, content_type='application/pdf')
        res2 = self.client.post('/files/', {'file': spoofed, 'usage': 'general'}, format='multipart')
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

        valid_png = SimpleUploadedFile('avatar.png', VALID_PNG_BYTES, content_type='image/png')
        res3 = self.client.post('/files/', {'file': valid_png, 'usage': 'avatar'}, format='multipart')
        self.assertEqual(res3.status_code, status.HTTP_201_CREATED)

    def test_role_and_permission_for_viewing_downloading_and_deleting(self):
        self.client.force_authenticate(user=self.student_user)
        task_pdf = SimpleUploadedFile('spec.pdf', VALID_PDF_BYTES, content_type='application/pdf')
        upload_res = self.client.post(
            '/files/',
            {'file': task_pdf, 'usage': 'task', 'project_task': str(self.task.id)},
            format='multipart',
        )
        self.assertEqual(upload_res.status_code, status.HTTP_201_CREATED)
        file_id = upload_res.data['data']['id']

        # Unauthenticated cannot view or download
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(f'/files/{file_id}/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(f'/files/{file_id}/download/').status_code, status.HTTP_401_UNAUTHORIZED)

        # Supervising teacher can view & download
        self.client.force_authenticate(user=self.teacher_user)
        self.assertEqual(self.client.get(f'/files/{file_id}/').status_code, status.HTTP_200_OK)
        dl_res = self.client.get(f'/files/{file_id}/download/')
        self.assertEqual(dl_res.status_code, status.HTTP_200_OK)
        self.assertEqual(b''.join(dl_res.streaming_content), VALID_PDF_BYTES)

        # Outsider student & outsider teacher are forbidden
        for outsider in (self.other_student_user, self.other_teacher_user):
            self.client.force_authenticate(user=outsider)
            self.assertEqual(self.client.get(f'/files/{file_id}/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.get(f'/files/{file_id}/download/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.delete(f'/files/{file_id}/').status_code, status.HTTP_403_FORBIDDEN)

        # Outsider cannot upload to another group
        self.client.force_authenticate(user=self.other_student_user)
        intruder_pdf = SimpleUploadedFile('intrude.pdf', VALID_PDF_BYTES, content_type='application/pdf')
        intrude_res = self.client.post(
            '/files/',
            {'file': intruder_pdf, 'usage': 'group', 'student_group': str(self.group.id)},
            format='multipart',
        )
        self.assertEqual(intrude_res.status_code, status.HTTP_403_FORBIDDEN)

        # Owner can soft-delete; physical file is preserved until hard_delete()
        media_obj = MediaFile.objects.get(id=file_id)
        disk_path = media_obj.file.path
        self.client.force_authenticate(user=self.student_user)
        del_res = self.client.delete(f'/files/{file_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(MediaFile.objects.filter(id=file_id).exists())
        self.assertTrue(MediaFile.all_objects.filter(id=file_id, is_deleted=True).exists())
        self.assertTrue(os.path.exists(disk_path))

        MediaFile.all_objects.get(id=file_id).hard_delete()
        self.assertFalse(os.path.exists(disk_path))

    def test_private_general_file_and_avatar_permissions(self):
        self.client.force_authenticate(user=self.student_user)
        private_txt = SimpleUploadedFile('notes.txt', b'private notes', content_type='text/plain')
        res_priv = self.client.post('/files/', {'file': private_txt, 'usage': 'general'}, format='multipart')
        priv_id = res_priv.data['data']['id']

        avatar_png = SimpleUploadedFile('me.png', VALID_PNG_BYTES, content_type='image/png')
        res_ava = self.client.post('/files/', {'file': avatar_png, 'usage': 'avatar'}, format='multipart')
        ava_id = res_ava.data['data']['id']

        # Another authenticated user cannot view private general file, but can view avatar
        self.client.force_authenticate(user=self.other_student_user)
        self.assertEqual(self.client.get(f'/files/{priv_id}/').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(f'/files/{ava_id}/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f'/files/{ava_id}/').status_code, status.HTTP_403_FORBIDDEN)
