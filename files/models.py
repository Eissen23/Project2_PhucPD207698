import os
import uuid

from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone

from common.models import Auditable, AuditLogMixin, SoftDeletable
from files.enums import FileUsage
from group.models import ProjectTask, StudentGroups
from meetings.models import Meetings, Reports


def media_upload_path(instance, filename):
    """
    Organize uploaded media into usage-based folders with a GUID filename:
    uploads/<usage>/<scope>/<YYYY>/<MM>/<guid><ext>
    """
    now = timezone.now()
    usage = instance.usage or FileUsage.GENERAL

    group = instance.get_effective_group()
    if group is not None:
        scope = f'group_{group.id}'
    elif instance.owner_id:
        scope = f'user_{instance.owner_id}'
    else:
        scope = 'shared'

    allowed_mimes = getattr(settings, 'ALLOWED_UPLOAD_MIME_TYPES', {})
    allowed_exts = allowed_mimes.get(instance.mime_type, [])
    original_ext = os.path.splitext(filename)[1].lower()
    if allowed_exts:
        ext = original_ext if original_ext in allowed_exts else allowed_exts[0]
    else:
        ext = original_ext

    guid_name = f'{uuid.uuid4().hex}{ext}'
    return f'uploads/{usage}/{scope}/{now:%Y}/{now:%m}/{guid_name}'


class MediaFile(Auditable, SoftDeletable, AuditLogMixin):
    file = models.FileField(upload_to=media_upload_path, max_length=500)
    original_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=127)
    size = models.PositiveBigIntegerField()
    usage = models.CharField(
        max_length=20,
        choices=FileUsage.choices,
        default=FileUsage.GENERAL,
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_files',
    )
    student_group = models.ForeignKey(
        StudentGroups,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='files',
    )
    meeting = models.ForeignKey(
        Meetings,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='files',
    )
    report = models.ForeignKey(
        Reports,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='files',
    )
    project_task = models.ForeignKey(
        ProjectTask,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='files',
    )

    def get_effective_group(self):
        """Resolve the associated StudentGroups instance from any linked entity."""
        if self.student_group_id:
            return self.student_group
        if self.meeting_id and self.meeting.student_group_id:
            return self.meeting.student_group
        if self.report_id and self.report.meeting_id and self.report.meeting.student_group_id:
            return self.report.meeting.student_group
        if self.project_task_id and self.project_task.student_group_id:
            return self.project_task.student_group
        return None

    def __str__(self):
        return f'{self.original_name} ({self.usage})'


@receiver(post_delete, sender=MediaFile)
def delete_media_file_on_disk(sender, instance, **kwargs):
    """Remove the physical file from local storage when the MediaFile record is deleted."""
    if instance.file:
        storage = instance.file.storage
        file_name = instance.file.name
        if file_name and storage.exists(file_name):
            storage.delete(file_name)
