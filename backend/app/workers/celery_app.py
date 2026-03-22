import socket
from celery import Celery
from celery.signals import worker_process_init
from app.core.config import settings

@worker_process_init.connect
def init_worker(**kwargs):
    # Set timeout only for the worker process, avoiding side-effects on the web server
    socket.setdefaulttimeout(300)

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
