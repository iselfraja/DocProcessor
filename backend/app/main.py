from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import os

from .database import engine, get_db
from .models import Base, Document, JobStatus
from .schemas import DocumentResponse, DocumentUpdate
from .tasks import process_document
from .redis_client import publish_progress

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Document Processing System")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Endpoints

@app.post("/api/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a document and start processing"""
    
    file_content = await file.read()
    file_size = len(file_content)
    
    document = Document(
        filename=file.filename,
        file_size=file_size,
        file_type=file.content_type or "application/octet-stream",
        status=JobStatus.QUEUED,
        progress=0
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Start Celery task
    task = process_document.delay(document.id, file.filename)
    
    publish_progress(document.id, "queued", 0, "Document queued")
    
    return document

@app.get("/api/documents", response_model=List[DocumentResponse])
def list_documents(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    search: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Document)
    
    if status:
        query = query.filter(Document.status == status)
    
    if search:
        query = query.filter(Document.filename.contains(search))
    
    documents = query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    return documents

@app.get("/api/documents/{doc_id}", response_model=DocumentResponse)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document

@app.get("/api/documents/{doc_id}/progress")
def get_progress(doc_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "document_id": doc_id,
        "status": document.status,
        "progress": document.progress,
        "error_message": document.error_message
    }

@app.post("/api/documents/{doc_id}/retry")
def retry_document(doc_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.status != JobStatus.FAILED:
        raise HTTPException(status_code=400, detail="Only failed documents can be retried")
    
    document.status = JobStatus.QUEUED
    document.progress = 0
    document.error_message = None
    db.commit()
    
    task = process_document.delay(document.id, document.filename)
    
    return {"message": "Retry started", "document_id": doc_id}

@app.put("/api/documents/{doc_id}/finalize")
def finalize_document(doc_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    document.is_finalized = 1
    db.commit()
    
    return {"message": "Document finalized", "document_id": doc_id}

@app.put("/api/documents/{doc_id}")
def update_document(doc_id: int, update_data: DocumentUpdate, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if update_data.title is not None:
        document.title = update_data.title
    if update_data.category is not None:
        document.category = update_data.category
    if update_data.summary is not None:
        document.summary = update_data.summary
    if update_data.keywords is not None:
        document.keywords = update_data.keywords
    if update_data.extracted_data is not None:
        document.extracted_data = update_data.extracted_data
    
    db.commit()
    db.refresh(document)
    
    return document

@app.get("/api/documents/{doc_id}/export/{format}")
def export_document(doc_id: int, format: str, db: Session = Depends(get_db)):
    from fastapi.responses import JSONResponse, Response
    import csv
    import io
    
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    export_data = {
        "id": document.id,
        "filename": document.filename,
        "title": document.title,
        "category": document.category,
        "summary": document.summary,
        "keywords": document.keywords,
        "extracted_data": document.extracted_data,
        "is_finalized": document.is_finalized,
        "created_at": str(document.created_at)
    }
    
    if format == "json":
        return JSONResponse(content=export_data)
    
    elif format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=export_data.keys())
        writer.writeheader()
        writer.writerow(export_data)
        
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.csv"}
        )
    
    else:
        raise HTTPException(status_code=400, detail="Invalid export format")

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)