from django.db import models


class FileUsage(models.TextChoices):
    REPORT = 'report', 'Report'
    TASK = 'task', 'Task'
    GROUP = 'group', 'Group'
    AVATAR = 'avatar', 'Avatar'
    GENERAL = 'general', 'General'
