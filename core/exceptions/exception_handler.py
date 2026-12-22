import traceback

from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.exceptions.custom_exceptions import AppException


def custom_exception_handler(exc, context):
    """Global DRF exception handler returning standard ApiResponse envelope."""

    if isinstance(exc, AppException):
        return Response(
            {
                "success": False,
                "message": exc.message,
                "data": None,
                "errors": exc.errors,
            },
            status=exc.status_code,
        )

    response = exception_handler(exc, context)

    if response is None:
        if settings.DEBUG:
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "data": None,
                    "errors": {
                        "exception": exc.__class__.__name__,
                        "traceback": traceback.format_exc().splitlines(),
                    },
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": False,
                "message": "Internal server error.",
                "data": None,
                "errors": None,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(exc, ValidationError):
        message = "Validation failed."
    elif isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
        message = "Authentication failed."
    elif isinstance(exc, PermissionDenied):
        message = "Permission denied."
    elif isinstance(exc, NotFound):
        message = "Resource not found."
    elif isinstance(exc, MethodNotAllowed):
        message = "Method not allowed."
    else:
        message = "Request failed."

    return Response(
        {
            "success": False,
            "message": message,
            "data": None,
            "errors": response.data,
        },
        status=response.status_code,
    )
