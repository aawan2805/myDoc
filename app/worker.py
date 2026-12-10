from celery import Celery

from app.config import settings

celery_app = Celery("mydoc", broker=settings.redis_url, include=["app.celery_tasks"])

celery_app.conf.update(
    # Confirmar la tarea al TERMINAR, no al empezar: si el worker muere a mitad,
    # Redis se la vuelve a entregar a otro. Por eso las tareas deben ser idempotentes.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Cada worker coge las tareas de una en una (son largas).
    worker_prefetch_multiplier=1,
    # No guardamos resultados en Celery: la fuente de verdad es documents.status.
    task_ignore_result=True,
    beat_schedule={
        "rescatar-documentos-atascados": {
            "task": "app.celery_tasks.rescue_stuck_documents",
            "schedule": 5 * 60,  # cada 5 minutos
        },
    },
)
