from django.conf import settings
from django.db import models
from django.db.models.deletion import CASCADE
from django.dispatch import Signal
from django.utils import timezone

from common.threadlocals import get_current_user

post_soft_delete = Signal()
post_restore = Signal()


def _get_actor():
    user = get_current_user()
    if user and getattr(user, 'is_authenticated', False):
        return user
    return None


def _get_cascade_relations(model):
    """Return reverse FK/O2O relations with on_delete=CASCADE whose target is SoftDeletable."""
    relations = []
    for rel in model._meta.related_objects:
        if getattr(rel, 'on_delete', None) is CASCADE and issubclass(rel.related_model, SoftDeletable):
            relations.append(rel)
    return relations


class SoftDeleteQuerySet(models.QuerySet):
    """QuerySet supporting soft delete, cascading soft delete, restore, and hard delete."""

    def delete(self, cascade=True):
        """Soft-delete all records in the queryset (and CASCADE-related SoftDeletable children)."""
        now = timezone.now()
        actor = _get_actor()
        instances = list(self.filter(is_deleted=False))
        if not instances:
            return 0, {}

        total_deleted = 0
        breakdown = {}

        if cascade:
            for rel in _get_cascade_relations(self.model):
                child_qs = rel.related_model.objects.filter(
                    **{f'{rel.field.name}__in': instances}
                )
                child_count, child_breakdown = child_qs.delete(cascade=True)
                total_deleted += child_count
                for label, cnt in child_breakdown.items():
                    breakdown[label] = breakdown.get(label, 0) + cnt

        pks = [obj.pk for obj in instances]
        updated = self.model.all_objects.filter(pk__in=pks, is_deleted=False).update(
            is_deleted=True,
            deleted_at=now,
            deleted_by=actor,
        )

        for obj in instances:
            obj.is_deleted = True
            obj.deleted_at = now
            obj.deleted_by = actor
            post_soft_delete.send(sender=self.model, instance=obj, using=self.db)

        label = self.model._meta.label
        breakdown[label] = breakdown.get(label, 0) + updated
        total_deleted += updated
        return total_deleted, breakdown

    def hard_delete(self):
        """Permanently delete records from the database."""
        return super().delete()

    def restore(self):
        """Restore soft-deleted records in the queryset."""
        instances = list(self.model.all_objects.filter(pk__in=self.values('pk'), is_deleted=True))
        if not instances:
            return 0

        pks = [obj.pk for obj in instances]
        updated = self.model.all_objects.filter(pk__in=pks, is_deleted=True).update(
            is_deleted=False,
            deleted_at=None,
            deleted_by=None,
        )

        for obj in instances:
            obj.is_deleted = False
            obj.deleted_at = None
            obj.deleted_by = None
            post_restore.send(sender=self.model, instance=obj, using=self.db)

        return updated

    def alive(self):
        return self.filter(is_deleted=False)

    def deleted(self):
        return self.filter(is_deleted=True)


class SoftDeleteManager(models.Manager):
    """Default manager that excludes soft-deleted records."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(is_deleted=False)

    def hard_delete(self):
        return self.get_queryset().hard_delete()


class AllObjectsManager(models.Manager):
    """Manager that includes both active and soft-deleted records."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db)

    def deleted(self):
        return self.get_queryset().deleted()

    def alive(self):
        return self.get_queryset().alive()


class SoftDeletable(models.Model):
    """
    Abstract base class providing independent soft-delete capability.
    Does not depend on or integrate with Auditable.
    """

    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Indicates whether this record has been soft-deleted",
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when the record was soft-deleted",
    )
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_deleted",
        editable=False,
        help_text="User who soft-deleted this record",
    )

    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False, hard=False, cascade=True):
        """
        Soft-delete this instance unless hard=True.
        When cascade=True, recursively soft-deletes CASCADE-related SoftDeletable children.
        """
        if hard:
            return super().delete(using=using, keep_parents=keep_parents)

        if self.is_deleted:
            return 0, {}

        total_deleted = 0
        breakdown = {}

        if cascade:
            for rel in _get_cascade_relations(self.__class__):
                child_qs = rel.related_model.objects.filter(**{rel.field.name: self})
                child_count, child_breakdown = child_qs.delete(cascade=True)
                total_deleted += child_count
                for label, cnt in child_breakdown.items():
                    breakdown[label] = breakdown.get(label, 0) + cnt

        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = _get_actor()
        self._skip_audit_update = True
        try:
            self.save(using=using, update_fields=['is_deleted', 'deleted_at', 'deleted_by'])
        finally:
            self._skip_audit_update = False

        post_soft_delete.send(sender=self.__class__, instance=self, using=using)

        label = self._meta.label
        breakdown[label] = breakdown.get(label, 0) + 1
        total_deleted += 1
        return total_deleted, breakdown

    def hard_delete(self, using=None, keep_parents=False):
        """Permanently delete this instance from the database."""
        return super().delete(using=using, keep_parents=keep_parents)

    def restore(self, using=None, cascade=False):
        """
        Restore a soft-deleted instance.
        When cascade=True, also restores CASCADE-related SoftDeletable children.
        """
        if not self.is_deleted:
            return

        self.is_deleted = False
        self.deleted_at = None
        self.deleted_by = None
        self._skip_audit_update = True
        try:
            self.save(using=using, update_fields=['is_deleted', 'deleted_at', 'deleted_by'])
        finally:
            self._skip_audit_update = False

        post_restore.send(sender=self.__class__, instance=self, using=using)

        if cascade:
            for rel in _get_cascade_relations(self.__class__):
                child_qs = rel.related_model.all_objects.filter(
                    **{rel.field.name: self, 'is_deleted': True}
                )
                for child in child_qs:
                    child.restore(using=using, cascade=True)
