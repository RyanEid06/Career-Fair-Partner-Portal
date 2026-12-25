import logging

log = logging.getLogger("portal.application")


class SafeLog(logging.Filter):
    """Never log URLs/query strings, tracebacks or raw request values."""

    def filter(self, record):
        if not record.name.startswith("portal."):
            record.msg = "Framework HTTP/security failure (request content withheld)."
            record.args = ()
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        return True


class ProtectResponse:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        result = self.get_response(request)
        result["Cache-Control"] = "no-store"
        result["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        result["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        if result.status_code >= 500:
            log.error("Portal request failed; HTTP status %s", result.status_code)
        return result


def handle_error(exc, context):
    from django.core.exceptions import ValidationError as DjangoValidationError
    from rest_framework.exceptions import ValidationError
    from rest_framework.views import exception_handler

    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(
            exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        )
    return exception_handler(exc, context)
