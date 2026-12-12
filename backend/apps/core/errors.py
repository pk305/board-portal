class PortalError(Exception):
    """Business/authorization error safe to show to the client."""


class NotAuthenticated(PortalError):
    def __init__(self, message: str = "Authentication required."):
        super().__init__(message)


class PermissionDenied(PortalError):
    def __init__(self, message: str = "You do not have permission to perform this action."):
        super().__init__(message)


class ValidationFailed(PortalError):
    pass
