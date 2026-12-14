"""Domain errors raised by services and turned into JSON responses by main.py."""

from fastapi import status


class AppError(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class BadRequestError(AppError):
    """A business rule forbids the action (e.g. applying to your own club)."""

    status_code = status.HTTP_400_BAD_REQUEST


class NotAuthenticatedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND


class ConflictError(AppError):
    """The request conflicts with the current state (duplicate, wrong status)."""

    status_code = status.HTTP_409_CONFLICT
