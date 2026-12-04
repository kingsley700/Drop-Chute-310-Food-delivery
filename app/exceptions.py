class ConflictError(Exception):
    """Raised when a request conflicts with existing data (maps to HTTP 409)."""


class AuthenticationError(Exception):
    """Raised when credentials or a token are missing, invalid or expired (maps to HTTP 401)."""


class NotFoundError(Exception):
    """Raised when something that was asked for does not exist (maps to HTTP 404)."""


class ForbiddenError(Exception):
    """Raised when a user does not have permission to perform an action (maps to HTTP 403)."""

class BadRequestError(Exception):
    """Raised when a request cannot be processed (maps to HTTP 400)."""

class InvalidRequestError(Exception):
    """Raised when request data is invalid (maps to HTTP 422)."""