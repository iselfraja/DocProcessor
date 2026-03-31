import redis
import os
import json
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

try:
    redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    redis_client.ping()  # Test connection
    REDIS_AVAILABLE = True
except:
    REDIS_AVAILABLE = False
    print("Redis not available, progress updates will be local only")

def publish_progress(document_id: int, status: str, progress: int, message: str):
    """Publish progress event to Redis channel"""
    if not REDIS_AVAILABLE:
        return
    
    event = {
        "document_id": document_id,
        "status": status,
        "progress": progress,
        "message": message
    }
    try:
        redis_client.publish(f"doc:{document_id}:progress", json.dumps(event))
    except:
        pass