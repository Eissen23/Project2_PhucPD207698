import datetime
import decimal
import uuid
from dataclasses import dataclass, field

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models.fields.files import FieldFile
from django.db.models.signals import class_prepared, post_delete, post_save, pre_save

from common.soft_delete import post_restore, post_soft_delete
from common.threadlocals import get_current_user

ALL_AUDIT_EVENTS = frozenset({'CREATED', 'UPDATED', 'DELETED'})


def _get_audit_settings():
    return getattr(settings, 'AUDIT_LOG', {})


def _is_audit_enabled():
    return bool(_get_audit_settings().get('ENABLED', True))


def _serialize_value(val):
    """Convert Django field values into JSON-serializable primitives."""
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, uuid.UUID):
        return str(val)
    if isinstance(val, (datetime.datetime, datetime.date, datetime.time)):
        return val.isoformat()
    if isinstance(val, decimal.Decimal):
        return str(val)
    if isinstance(val, FieldFile):
        return val.name or None
    if isinstance(val, (list, tuple)):
        return [_serialize_value(v) for v in val]
    if isinstance(val, dict):
        return {str(k): _serialize_value(v) for k, v in val.items()}
    return str(val)


@dataclass(frozen=True)
class AuditLogConfig:
    """Per-model configuration for AuditLog tracking."""

    events: frozenset[str] = field(default_factory=lambda: ALL_AUDIT_EVENTS)
    include_fields: frozenset[str] | None = None
    exclude_fields: frozenset[str] = field(default_factory=frozenset)
    snapshot_on_create: bool | None = None
    snapshot_on_delete: bool | None = None
    log_soft_delete_as_delete: bool | None = None

    def resolve_exclude_fields(self):
        defaults = set(_get_audit_settings().get('DEFAULT_EXCLUDE_FIELDS', []))
        return defaults | set(self.exclude_fields)

    def should_snapshot_on_create(self):
        if self.snapshot_on_create is not None:
            return self.snapshot_on_create
        return bool(_get_audit_settings().get('SNAPSHOT_ON_CREATE', True))

    def should_snapshot_on_delete(self):
        if self.snapshot_on_delete is not None:
            return self.snapshot_on_delete
        return bool(_get_audit_settings().get('SNAPSHOT_ON_DELETE', True))

    def should_log_soft_delete_as_delete(self):
        if self.log_soft_delete_as_delete is not None:
            return self.log_soft_delete_as_delete
        return bool(_get_audit_settings().get('LOG_SOFT_DELETE_AS_DELETE', True))


_AUDIT_REGISTRY: dict[type[models.Model], AuditLogConfig] = {}


def _get_tracked_fields(model, config: AuditLogConfig):
    """Return concrete model fields that should be tracked based on include/exclude config."""
    excluded = config.resolve_exclude_fields()
    tracked = []
    for f in model._meta.concrete_fields:
        if f.name in excluded or f.attname in excluded:
            continue
        if config.include_fields is not None:
            if f.name not in config.include_fields and f.attname not in config.include_fields:
                continue
        tracked.append(f)
    return tracked


def _extract_state(instance, config: AuditLogConfig):
    """Extract a dict of {field_name: serialized_value} for all tracked fields."""
    state = {}
    for f in _get_tracked_fields(instance.__class__, config):
        raw_val = getattr(instance, f.attname)
        state[f.name] = _serialize_value(raw_val)
    return state


def _get_actor():
    user = get_current_user()
    if user and getattr(user, 'is_authenticated', False):
        return user
    return None


def _write_audit_log(instance, action, changes=None, metadata=None):
    from common.models import AuditLog

    content_type = ContentType.objects.get_for_model(instance.__class__, for_concrete_model=False)
    AuditLog.objects.create(
        action=action,
        content_type=content_type,
        object_id=str(instance.pk),
        object_repr=str(instance)[:255],
        actor=_get_actor(),
        changes=changes or {},
        metadata=metadata or {},
    )


def _handle_pre_save(sender, instance, **kwargs):
    if not _is_audit_enabled():
        return
    config = _AUDIT_REGISTRY.get(sender)
    if not config or 'UPDATED' not in config.events:
        return
    if instance._state.adding or instance.pk is None:
        instance._audit_old_state = None
        return

    existing = sender._base_manager.filter(pk=instance.pk).first()
    instance._audit_old_state = _extract_state(existing, config) if existing else None


def _handle_post_save(sender, instance, created, **kwargs):
    if not _is_audit_enabled():
        return
    if getattr(instance, '_skip_audit_update', False):
        return

    config = _AUDIT_REGISTRY.get(sender)
    if not config:
        return

    if created:
        if 'CREATED' not in config.events:
            return
        changes = _extract_state(instance, config) if config.should_snapshot_on_create() else {}
        _write_audit_log(instance, 'CREATED', changes=changes)
        return

    if 'UPDATED' not in config.events:
        return

    old_state = getattr(instance, '_audit_old_state', None)
    if old_state is None:
        return

    new_state = _extract_state(instance, config)
    diffs = {}
    for key, new_val in new_state.items():
        old_val = old_state.get(key)
        if old_val != new_val:
            diffs[key] = {'old': old_val, 'new': new_val}

    if diffs:
        _write_audit_log(instance, 'UPDATED', changes=diffs)


def _handle_post_delete(sender, instance, **kwargs):
    if not _is_audit_enabled():
        return
    config = _AUDIT_REGISTRY.get(sender)
    if not config or 'DELETED' not in config.events:
        return

    changes = _extract_state(instance, config) if config.should_snapshot_on_delete() else {}
    _write_audit_log(instance, 'DELETED', changes=changes, metadata={'soft_delete': False})


def _handle_post_soft_delete(sender, instance, **kwargs):
    if not _is_audit_enabled():
        return
    config = _AUDIT_REGISTRY.get(sender)
    if not config or 'DELETED' not in config.events:
        return
    if not config.should_log_soft_delete_as_delete():
        return

    changes = _extract_state(instance, config) if config.should_snapshot_on_delete() else {}
    _write_audit_log(instance, 'DELETED', changes=changes, metadata={'soft_delete': True})


def _handle_post_restore(sender, instance, **kwargs):
    if not _is_audit_enabled():
        return
    config = _AUDIT_REGISTRY.get(sender)
    if not config or 'UPDATED' not in config.events:
        return

    _write_audit_log(
        instance,
        'UPDATED',
        changes={'is_deleted': {'old': True, 'new': False}},
        metadata={'restored': True},
    )


def register_audit_model(model_cls, config: AuditLogConfig | None = None):
    """Register a Django model class for AuditLog tracking with the given configuration."""
    if getattr(model_cls._meta, 'abstract', False):
        return
    if model_cls.__name__ == 'AuditLog' and model_cls._meta.app_label == 'common':
        return

    cfg = config or AuditLogConfig()
    already_registered = model_cls in _AUDIT_REGISTRY
    _AUDIT_REGISTRY[model_cls] = cfg

    if not already_registered:
        pre_save.connect(_handle_pre_save, sender=model_cls, weak=False)
        post_save.connect(_handle_post_save, sender=model_cls, weak=False)
        post_delete.connect(_handle_post_delete, sender=model_cls, weak=False)
        post_soft_delete.connect(_handle_post_soft_delete, sender=model_cls, weak=False)
        post_restore.connect(_handle_post_restore, sender=model_cls, weak=False)


def unregister_audit_model(model_cls):
    """Unregister a Django model class from AuditLog tracking."""
    if model_cls in _AUDIT_REGISTRY:
        del _AUDIT_REGISTRY[model_cls]
        pre_save.disconnect(_handle_pre_save, sender=model_cls)
        post_save.disconnect(_handle_post_save, sender=model_cls)
        post_delete.disconnect(_handle_post_delete, sender=model_cls)
        post_soft_delete.disconnect(_handle_post_soft_delete, sender=model_cls)
        post_restore.disconnect(_handle_post_restore, sender=model_cls)


def _config_from_dict(opts: dict) -> AuditLogConfig:
    events = frozenset(opts['events']) if 'events' in opts and opts['events'] is not None else ALL_AUDIT_EVENTS
    include_fields = (
        frozenset(opts['include_fields'])
        if 'include_fields' in opts and opts['include_fields'] is not None
        else None
    )
    exclude_fields = (
        frozenset(opts['exclude_fields'])
        if 'exclude_fields' in opts and opts['exclude_fields'] is not None
        else frozenset()
    )
    return AuditLogConfig(
        events=events,
        include_fields=include_fields,
        exclude_fields=exclude_fields,
        snapshot_on_create=opts.get('snapshot_on_create'),
        snapshot_on_delete=opts.get('snapshot_on_delete'),
        log_soft_delete_as_delete=opts.get('log_soft_delete_as_delete'),
    )


def audit_log(
    *,
    events=None,
    include_fields=None,
    exclude_fields=None,
    snapshot_on_create=None,
    snapshot_on_delete=None,
    log_soft_delete_as_delete=None,
):
    """Class decorator to enable and configure AuditLog tracking on any Django model."""
    config = _config_from_dict({
        'events': events,
        'include_fields': include_fields,
        'exclude_fields': exclude_fields,
        'snapshot_on_create': snapshot_on_create,
        'snapshot_on_delete': snapshot_on_delete,
        'log_soft_delete_as_delete': log_soft_delete_as_delete,
    })

    def decorator(model_cls):
        register_audit_model(model_cls, config)
        return model_cls

    return decorator


class AuditLogMixin(models.Model):
    """
    Abstract mixin to opt a model into AuditLog tracking.
    Completely independent of Auditable and SoftDeletable.

    Optional inner class `AuditMeta` supports:
        events = ('CREATED', 'UPDATED', 'DELETED')
        include_fields = (...)
        exclude_fields = (...)
        snapshot_on_create = True/False
        snapshot_on_delete = True/False
        log_soft_delete_as_delete = True/False
    """

    class Meta:
        abstract = True


def _register_audit_mixin_subclass(sender, **kwargs):
    if issubclass(sender, AuditLogMixin) and not sender._meta.abstract:
        audit_meta = getattr(sender, 'AuditMeta', None)
        opts = {}
        if audit_meta is not None:
            for attr in (
                'events',
                'include_fields',
                'exclude_fields',
                'snapshot_on_create',
                'snapshot_on_delete',
                'log_soft_delete_as_delete',
            ):
                if hasattr(audit_meta, attr):
                    opts[attr] = getattr(audit_meta, attr)

        register_audit_model(sender, _config_from_dict(opts))


class_prepared.connect(_register_audit_mixin_subclass, weak=False)


def register_configured_models():
    """Register AuditLogMixin subclasses and models declared in settings.AUDIT_LOG['MODELS']."""
    for model_cls in apps.get_models():
        if issubclass(model_cls, AuditLogMixin) and not model_cls._meta.abstract:
            _register_audit_mixin_subclass(model_cls)

    models_cfg = _get_audit_settings().get('MODELS', {})
    for model_label, opts in models_cfg.items():
        model_cls = apps.get_model(model_label)
        config = _config_from_dict(opts if isinstance(opts, dict) else {})
        register_audit_model(model_cls, config)
