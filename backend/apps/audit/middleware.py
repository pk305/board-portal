from .services import set_request_context


class RequestContextMiddleware:
    """Captures client IP / user agent for audit records."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
        set_request_context(ip or None, request.META.get("HTTP_USER_AGENT", ""))
        return self.get_response(request)
