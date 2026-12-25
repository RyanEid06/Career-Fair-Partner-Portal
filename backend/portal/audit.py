from .models import AuditEvent


def record(actor, action, resource="", outcome="ok", **details):
    return AuditEvent.objects.create(
        actor=actor if actor and actor.is_authenticated else None,
        action=action,
        resource=resource,
        outcome=outcome,
        details=details,
    )
