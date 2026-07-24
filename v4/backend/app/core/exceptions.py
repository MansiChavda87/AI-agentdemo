class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self, message: str = "The requested resource could not be found.") -> None:
        super().__init__("TASK_NOT_FOUND", message, 404)


class ConflictError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message, 409)


class ValidationAppError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message, 422)
