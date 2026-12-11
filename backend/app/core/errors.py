from typing import Any
from flask import Flask, Response, g, jsonify, request
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException

from backend.app.extensions import db


class AppException(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message: str = message
        self.status_code: int = status_code

    def to_dict(self) -> dict[str, str]:
        result: dict[str, str] = {"message": self.message}
        return result


def run_read_request_again(app: Flask) -> Any | None:
    read_only_methods: tuple[str, ...] = ("GET", "HEAD")
    if request.method not in read_only_methods:
        return None
    if request.endpoint is None:
        return None

    endpoint_handler: Any | None = app.view_functions.get(request.endpoint)
    if endpoint_handler is None:
        return None

    view_arguments: dict[str, Any] = request.view_args or {}
    repeated_response: Any = endpoint_handler(**view_arguments)
    return repeated_response


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppException)
    def handle_app_exception(error: AppException) -> tuple[Response, int]:
        response: Response = jsonify(error.to_dict())
        status: int = error.status_code
        return response, status

    @app.errorhandler(OperationalError)
    def handle_database_connection_error(error: OperationalError) -> Any:
        retry_already_used: bool = g.get("database_retry_used", False)
        if error.connection_invalidated and not retry_already_used:
            g.database_retry_used = True
            db.session.rollback()
            repeated_response = run_read_request_again(app)
            if repeated_response is not None:
                return repeated_response

        app.logger.exception(error)
        fallback_message: str = "An unexpected error occurred."
        response: Response = jsonify({"message": fallback_message})
        status: int = 500
        return response, status

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException) -> tuple[Response, int]:
        bad_request_code: int = 400
        entity_too_large_code: int = 413
        if error.code == entity_too_large_code:
            large_file_response: Response = jsonify({"message": "File is too large."})
            return large_file_response, bad_request_code

        error_code: int = error.code if error.code is not None else 500
        error_message: str = str(error.description)
        response: Response = jsonify({"message": error_message})
        return response, error_code

    @app.errorhandler(Exception)
    def handle_generic_exception(error: Exception) -> tuple[Response, int]:
        app.logger.exception(error)
        fallback_message: str = "An unexpected error occurred."
        response: Response = jsonify({"message": fallback_message})
        status: int = 500
        return response, status
