from .celery_app import celery_app
from .redis_client import publish_progress
from .database import SessionLocal
from .models import Document, JobStatus
import time

def process_document_logic(doc_id: int, filename: str):
    """Simulate document processing logic"""
    
    publish_progress(doc_id, "processing", 10, "Parsing document...")
    time.sleep(1)
    
    publish_progress(doc_id, "processing", 30, "Parsing completed")
    time.sleep(0.5)
    
    publish_progress(doc_id, "processing", 50, "Extracting fields...")
    time.sleep(1.5)
    
    extracted_data = {
        "title": f"Document: {filename}",
        "category": "General",
        "summary": f"This is a processed summary for {filename}.",
        "keywords": ["document", "processing", "async"],
        "extracted_data": {
            "pages": 5,
            "language": "en",
            "char_count": len(filename) * 50
        }
    }
    
    publish_progress(doc_id, "processing", 80, "Extraction completed")
    time.sleep(0.5)
    
    publish_progress(doc_id, "processing", 95, "Saving results...")
    time.sleep(0.5)
    
    return extracted_data

@celery_app.task(bind=True, name="process_document")
def process_document(self, document_id: int, filename: str):
    """Main task for document processing"""
    
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.status = JobStatus.PROCESSING
            doc.progress = 0
            db.commit()
        
        publish_progress(document_id, "processing", 0, "Job started")
        
        extracted_data = process_document_logic(document_id, filename)
        
        if doc:
            doc.status = JobStatus.COMPLETED
            doc.progress = 100
            doc.title = extracted_data["title"]
            doc.category = extracted_data["category"]
            doc.summary = extracted_data["summary"]
            doc.keywords = extracted_data["keywords"]
            doc.extracted_data = extracted_data["extracted_data"]
            db.commit()
        
        publish_progress(document_id, "completed", 100, "Job completed")
        
        return {"status": "completed", "document_id": document_id}
        
    except Exception as e:
        if doc:
            doc.status = JobStatus.FAILED
            doc.error_message = str(e)
            db.commit()
        
        publish_progress(document_id, "failed", 0, f"Job failed: {str(e)}")
        raise e
        
    finally:
        db.close()