from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "youtube_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=['app.workers.upload_worker']
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    # Production hardening
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)
