"""Errores de la aplicación.

Hablan del problema, no de HTTP: los puede lanzar y capturar igual un
endpoint, el worker de Celery o un script de terminal. Quien los traduce
a códigos HTTP es app/api/errors.py.
"""

from uuid import UUID


class AppError(Exception):
    """Base de todos nuestros errores: `except AppError` los captura todos."""


class EmptyFile(AppError):
    def __init__(self) -> None:
        super().__init__("El archivo está vacío.")


class FileTooLarge(AppError):
    def __init__(self, max_mb: int) -> None:
        super().__init__(f"El archivo supera el límite de {max_mb} MB.")


class UnsupportedFile(AppError):
    pass  # el mensaje cambia según el caso, se pasa al lanzarla


class DuplicateDocument(AppError):
    def __init__(self, document_id: UUID) -> None:
        super().__init__("Este documento ya se había subido.")
        self.document_id = document_id  # el 409 lo devuelve al cliente


class DocumentNotFound(AppError):
    def __init__(self) -> None:
        super().__init__("Documento no encontrado.")


class LLMTimeout(AppError):
    def __init__(self) -> None:
        super().__init__("Tiempo de respuesta del LLM agotado.")


class LLMUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__("Modelo LLM no se encuentra disponible en estos momentos.")


