"""Traduce los errores de la aplicación a respuestas HTTP. Es el único sitio
donde un error sabe qué código HTTP le corresponde."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.errors import (
    AppError,
    DocumentNotFound,
    DuplicateDocument,
    EmptyFile,
    FileTooLarge,
    UnsupportedFile,
    LLMTimeout,
    LLMUnavailable
)

STATUS_CODES: dict[type[AppError], int] = {
    EmptyFile: status.HTTP_400_BAD_REQUEST,
    DocumentNotFound: status.HTTP_404_NOT_FOUND,
    DuplicateDocument: status.HTTP_409_CONFLICT,
    FileTooLarge: status.HTTP_413_CONTENT_TOO_LARGE,
    UnsupportedFile: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    LLMTimeout: status.HTTP_504_GATEWAY_TIMEOUT,
    LLMUnavailable: status.HTTP_503_SERVICE_UNAVAILABLE
}


async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    # Un AppError que no esté en el diccionario es un fallo nuestro: 500.
    status_code = STATUS_CODES.get(type(error), status.HTTP_500_INTERNAL_SERVER_ERROR)
    body = {"detail": str(error)}
    if isinstance(error, DuplicateDocument):
        body["document_id"] = str(error.document_id)
    return JSONResponse(status_code=status_code, content=body)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
