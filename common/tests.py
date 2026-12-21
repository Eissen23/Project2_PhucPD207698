import tempfile
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework import serializers, status
from rest_framework.test import APIClient, APIRequestFactory

from authentication.models import StudentClasses, UserAccount
from common.audit import AuditLogConfig, register_audit_model, unregister_audit_model
from common.models import AuditAction, AuditLog
from common.responses import PaginatedResponse
from common.threadlocals import clear_current_user, set_current_user
from files.models import MediaFile
from meetings.models import Meetings, Reports


class SoftDeleteAndAuditLogTests(TestCase):
    def setUp(self):
        self.user = UserAccount.objects.create_user(
            email='tester@example.com',
            full_name='Test User',
            password='password123',
        )
        set_current_user(self.user)

    def tearDown(self):
        clear_current_user()

    def test_meeting_create_update_soft_delete_restore_hard_delete_and_audit(self):
        meeting = Meetings.objects.create(note='Initial note')
        ct = ContentType.objects.get_for_model(Meetings)

        created_log = AuditLog.objects.filter(
            content_type=ct, object_id=str(meeting.pk), action=AuditAction.CREATED
        ).first()
        self.assertIsNotNone(created_log)
        self.assertEqual(created_log.actor, self.user)
        self.assertEqual(created_log.changes.get('note'), 'Initial note')

        # No-op save should not create an UPDATED log
        meeting.save()
        self.assertEqual(
            AuditLog.objects.filter(
                content_type=ct, object_id=str(meeting.pk), action=AuditAction.UPDATED
            ).count(),
            0,
        )

        # Actual update should log diff
        meeting.note = 'Updated note'
        meeting.save()
        updated_log = AuditLog.objects.filter(
            content_type=ct, object_id=str(meeting.pk), action=AuditAction.UPDATED
        ).first()
        self.assertIsNotNone(updated_log)
        self.assertEqual(updated_log.changes['note'], {'old': 'Initial note', 'new': 'Updated note'})

        # Soft delete
        meeting.delete()
        self.assertFalse(Meetings.objects.filter(pk=meeting.pk).exists())
        self.assertTrue(Meetings.all_objects.filter(pk=meeting.pk, is_deleted=True).exists())
        deleted_obj = Meetings.all_objects.get(pk=meeting.pk)
        self.assertEqual(deleted_obj.deleted_by, self.user)
        self.assertIsNotNone(deleted_obj.deleted_at)

        soft_del_log = AuditLog.objects.filter(
            content_type=ct, object_id=str(meeting.pk), action=AuditAction.DELETED
        ).first()
        self.assertIsNotNone(soft_del_log)
        self.assertEqual(soft_del_log.metadata, {'soft_delete': True})

        # Restore
        deleted_obj.restore()
        self.assertTrue(Meetings.objects.filter(pk=meeting.pk).exists())
        restore_log = AuditLog.objects.filter(
            content_type=ct,
            object_id=str(meeting.pk),
            action=AuditAction.UPDATED,
            metadata__restored=True,
        ).first()
        self.assertIsNotNone(restore_log)

        # Hard delete
        deleted_obj.hard_delete()
        self.assertFalse(Meetings.all_objects.filter(pk=meeting.pk).exists())
        hard_del_log = AuditLog.objects.filter(
            content_type=ct,
            object_id=str(meeting.pk),
            action=AuditAction.DELETED,
            metadata__soft_delete=False,
        ).first()
        self.assertIsNotNone(hard_del_log)

    def test_cascading_soft_delete_from_meeting_to_reports_and_media_files(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                meeting = Meetings.objects.create(note='Cascade meeting')
                report = Reports.objects.create(meeting=meeting, report='Weekly report')
                uploaded = SimpleUploadedFile('hello.txt', b'hello world', content_type='text/plain')
                media = MediaFile.objects.create(
                    file=uploaded,
                    original_name='hello.txt',
                    mime_type='text/plain',
                    size=11,
                    owner=self.user,
                    report=report,
                )
                file_path = Path(media.file.path)
                self.assertTrue(file_path.exists())

                # Soft-deleting meeting should cascade to report and media
                total, _breakdown = meeting.delete()
                self.assertEqual(total, 3)

                self.assertFalse(Meetings.objects.filter(pk=meeting.pk).exists())
                self.assertFalse(Reports.objects.filter(pk=report.pk).exists())
                self.assertFalse(MediaFile.objects.filter(pk=media.pk).exists())

                self.assertTrue(Meetings.all_objects.filter(pk=meeting.pk, is_deleted=True).exists())
                self.assertTrue(Reports.all_objects.filter(pk=report.pk, is_deleted=True).exists())
                self.assertTrue(MediaFile.all_objects.filter(pk=media.pk, is_deleted=True).exists())

                # Physical file must still exist after soft delete
                self.assertTrue(file_path.exists())

                # Audit logs recorded for all 3 soft-deleted entities
                self.assertEqual(
                    AuditLog.objects.filter(
                        action=AuditAction.DELETED,
                        metadata__soft_delete=True,
                    ).count(),
                    3,
                )

                # Cascade restore brings all 3 back
                Meetings.all_objects.get(pk=meeting.pk).restore(cascade=True)
                self.assertTrue(Meetings.objects.filter(pk=meeting.pk).exists())
                self.assertTrue(Reports.objects.filter(pk=report.pk).exists())
                self.assertTrue(MediaFile.objects.filter(pk=media.pk).exists())

                # Hard delete removes physical file
                MediaFile.objects.get(pk=media.pk).hard_delete()
                self.assertFalse(file_path.exists())

    def test_queryset_bulk_soft_delete_and_restore(self):
        m1 = Meetings.objects.create(note='Bulk 1')
        m2 = Meetings.objects.create(note='Bulk 2')
        r1 = Reports.objects.create(meeting=m1, report='R1')

        count, _ = Meetings.objects.filter(pk__in=[m1.pk, m2.pk]).delete()
        self.assertEqual(count, 3)
        self.assertEqual(Meetings.objects.filter(pk__in=[m1.pk, m2.pk]).count(), 0)
        self.assertEqual(Reports.objects.filter(pk=r1.pk).count(), 0)

        restored = Meetings.all_objects.filter(pk__in=[m1.pk, m2.pk]).restore()
        self.assertEqual(restored, 2)
        self.assertEqual(Meetings.objects.filter(pk__in=[m1.pk, m2.pk]).count(), 2)

    def test_audit_log_configurability_and_independence(self):
        # StudentClasses does NOT inherit SoftDeletable or AuditLogMixin,
        # yet can be dynamically registered with custom AuditLogConfig.
        register_audit_model(
            StudentClasses,
            AuditLogConfig(
                events=frozenset({'CREATED', 'UPDATED'}),
                include_fields=frozenset({'major', 'generation'}),
            ),
        )
        try:
            sc = StudentClasses.objects.create(
                major='CS',
                generation=65,
                intake_year=2020,
                graduation_year=2024,
            )
            ct = ContentType.objects.get_for_model(StudentClasses)
            created_log = AuditLog.objects.get(
                content_type=ct, object_id=str(sc.pk), action=AuditAction.CREATED
            )
            self.assertEqual(set(created_log.changes.keys()), {'major', 'generation'})

            # Updating non-included field should NOT produce an UPDATED log
            sc.graduation_year = 2025
            sc.save()
            self.assertEqual(
                AuditLog.objects.filter(
                    content_type=ct, object_id=str(sc.pk), action=AuditAction.UPDATED
                ).count(),
                0,
            )

            # Deleting should NOT produce a DELETED log because 'DELETED' is excluded from events
            sc_pk = str(sc.pk)
            sc.delete()
            self.assertEqual(
                AuditLog.objects.filter(
                    content_type=ct, object_id=sc_pk, action=AuditAction.DELETED
                ).count(),
                0,
            )
        finally:
            unregister_audit_model(StudentClasses)

    @override_settings(AUDIT_LOG={'ENABLED': False})
    def test_audit_log_global_disable(self):
        m = Meetings.objects.create(note='Disabled audit')
        ct = ContentType.objects.get_for_model(Meetings)
        self.assertEqual(AuditLog.objects.filter(content_type=ct, object_id=str(m.pk)).count(), 0)


class _StudentClassTestSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClasses
        fields = ['id', 'major', 'generation']


class PaginatedResponseTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = UserAccount.objects.create_user(
            email='pager@example.com',
            full_name='Pager User',
            password='password123',
        )
        for i in range(1, 6):
            StudentClasses.objects.create(
                major=f'Major {i}',
                generation=60 + i,
                intake_year=2020 + i,
                graduation_year=2024 + i,
            )

    def _make_drf_request(self, path='/'):
        from rest_framework.request import Request

        return Request(self.factory.get(path))

    def test_pagination_metadata_across_pages(self):
        qs = StudentClasses.objects.order_by('id')

        # Page 1 of 3 (page_size=2, total_count=5)
        res1 = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=1&page_size=2'), _StudentClassTestSerializer)
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res1.data['data']), 2)
        self.assertEqual(
            res1.data['meta'],
            {
                'current_page': 1,
                'total_count': 5,
                'page_size': 2,
                'total_page': 3,
                'has_previous_page': False,
                'has_next_page': True,
            },
        )

        # Page 2 of 3
        res2 = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=2&page_size=2'), _StudentClassTestSerializer)
        self.assertEqual(len(res2.data['data']), 2)
        self.assertEqual(
            res2.data['meta'],
            {
                'current_page': 2,
                'total_count': 5,
                'page_size': 2,
                'total_page': 3,
                'has_previous_page': True,
                'has_next_page': True,
            },
        )

        # Last page (page 3 of 3)
        res3 = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=3&page_size=2'), _StudentClassTestSerializer)
        self.assertEqual(len(res3.data['data']), 1)
        self.assertEqual(
            res3.data['meta'],
            {
                'current_page': 3,
                'total_count': 5,
                'page_size': 2,
                'total_page': 3,
                'has_previous_page': True,
                'has_next_page': False,
            },
        )

    def test_empty_queryset_and_out_of_range_page(self):
        empty_qs = StudentClasses.objects.none()
        res_empty = PaginatedResponse.paginate(empty_qs, self._make_drf_request('/'), _StudentClassTestSerializer)
        self.assertEqual(res_empty.status_code, status.HTTP_200_OK)
        self.assertEqual(res_empty.data['data'], [])
        self.assertEqual(
            res_empty.data['meta'],
            {
                'current_page': 1,
                'total_count': 0,
                'page_size': PaginatedResponse.DEFAULT_PAGE_SIZE,
                'total_page': 1,
                'has_previous_page': False,
                'has_next_page': False,
            },
        )

        qs = StudentClasses.objects.order_by('id')
        res_oor = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=99&page_size=2'), _StudentClassTestSerializer)
        self.assertEqual(res_oor.status_code, status.HTTP_200_OK)
        self.assertEqual(res_oor.data['data'], [])
        self.assertEqual(
            res_oor.data['meta'],
            {
                'current_page': 99,
                'total_count': 5,
                'page_size': 2,
                'total_page': 3,
                'has_previous_page': True,
                'has_next_page': False,
            },
        )

    def test_invalid_page_and_page_size_and_max_cap(self):
        qs = StudentClasses.objects.order_by('id')

        res_bad_page = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=abc'), _StudentClassTestSerializer)
        self.assertEqual(res_bad_page.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res_bad_page.data['success'])

        res_zero_page = PaginatedResponse.paginate(qs, self._make_drf_request('/?page=0'), _StudentClassTestSerializer)
        self.assertEqual(res_zero_page.status_code, status.HTTP_400_BAD_REQUEST)

        res_bad_size = PaginatedResponse.paginate(qs, self._make_drf_request('/?page_size=-5'), _StudentClassTestSerializer)
        self.assertEqual(res_bad_size.status_code, status.HTTP_400_BAD_REQUEST)

        res_capped = PaginatedResponse.paginate(qs, self._make_drf_request('/?page_size=9999'), _StudentClassTestSerializer)
        self.assertEqual(res_capped.status_code, status.HTTP_200_OK)
        self.assertEqual(res_capped.data['meta']['page_size'], PaginatedResponse.MAX_PAGE_SIZE)

    def test_endpoint_returns_paginated_meta(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get('/auth/user/classes?page=1&page_size=2')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(len(response.data['data']), 2)
        self.assertEqual(
            response.data['meta'],
            {
                'current_page': 1,
                'total_count': 5,
                'page_size': 2,
                'total_page': 3,
                'has_previous_page': False,
                'has_next_page': True,
            },
        )
