from celery import Celery
import os
from dotenv import load_dotenv

load_dotenv()

# For local development without Redis (use memory broker)
# But for production, use Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "document_processor",
    broker=REDIS_URL if REDIS_URL else "memory://",
    backend=REDIS_URL if REDIS_URL else "memory://",
    include=["app.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)