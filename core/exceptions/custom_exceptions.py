from rest_framework import status


class AppException(Exception):
    """Base Application Exception."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_message = "Something went wrong."

    def __init__(self, message=None, errors=None, status_code=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class ValidationException(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = "Validation failed."


class AuthenticationException(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = "Authentication failed."


class PermissionException(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    default_message = "Permission denied."


class NotFoundException(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Resource not found."


class ConflictException(AppException):
    status_code = status.HTTP_409_CONFLICT
    default_message = "Conflict occurred."


class ServerException(AppException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_message = "Internal server error."
