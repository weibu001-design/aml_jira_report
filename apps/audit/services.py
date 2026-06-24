from .models import OperationLog


def write_operation_log(*, actor, action, target_type, target_id, details=None):
    return OperationLog.objects.create(
        actor=actor, action=action, target_type=target_type,
        target_id=target_id, details=details or {},
    )


def write_audit_log(actor, action, target, details=None):
    return write_operation_log(
        actor=actor, action=action, target_type=target._meta.label,
        target_id=str(target.pk), details=details,
    )
