from django.conf import settings
from django.db import models

from common.models import Auditable

# TODO: What should i do with this?
class Subjects(Auditable):
    name = models.CharField(max_length=20, blank=True, null=True)

class TeacherSubjects(Auditable):
    subject = models.ForeignKey(Subjects, models.DO_NOTHING, blank=True, null=True)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        models.DO_NOTHING,
        blank=True,
        null=True,
        related_name='teacher_subjects',
    )
# Enum
