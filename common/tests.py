import tempfile
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from authentication.models import StudentClasses, UserAccount
from common.audit import AuditLogConfig, register_audit_model, unregister_audit_model
from common.models import AuditAction, AuditLog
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
