from http import HTTPStatus


class AppException(Exception):
    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class NotFoundException(AppException):
    status_code: int = HTTPStatus.NOT_FOUND
    detail: str = "Not found"


class ConflictException(AppException):
    status_code: int = HTTPStatus.CONFLICT
    detail: str = "Conflict"


class GoneException(AppException):
    status_code: int = HTTPStatus.GONE
    detail: str = "Gone"


class ValidationException(AppException):
    status_code: int = HTTPStatus.UNPROCESSABLE_ENTITY
    detail: str = "Validation error"
