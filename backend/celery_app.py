"""
Celery Worker 入口
启动: cd backend && celery -A celery_app worker --loglevel=info --pool=solo
"""
from celery import Celery
from config import get_settings

settings = get_settings()

app = Celery(
    "sentiment",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_url,
    include=["celery_app.tasks"],
)

app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,
)
