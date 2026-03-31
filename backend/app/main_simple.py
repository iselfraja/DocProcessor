from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, JSON, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any
import enum
import time
import csv
import io
import json

# Database setup (SQLite)
DATABASE_URL = "sqlite:///./documents.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_size = Column(Integer)
    file_type = Column(String)
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED)
    progress = Column(Integer, default=0)
    title = Column(String, nullable=True)
    category = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True)
    extracted_data = Column(JSON, nullable=True)
    is_finalized = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message = Column(Text, nullable=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic schemas
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_size: int
    file_type: str
    status: JobStatus
    progress: int
    title: Optional[str] = None
    category: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[List[str]] = None
    extracted_data: Optional[Dict[str, Any]] = None
    is_finalized: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True

class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[List[str]] = None
    extracted_data: Optional[Dict[str, Any]] = None

# FastAPI app
app = FastAPI(title="Document Processing System")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Background processing function
def process_document_background(doc_id: int, filename: str):
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = JobStatus.PROCESSING
            doc.progress = 10
            db.commit()
        
        # Simulate processing steps
        time.sleep(2)
        if doc:
            doc.progress = 30
            db.commit()
        
        time.sleep(2)
        if doc:
            doc.progress = 60
            db.commit()
        
        time.sleep(2)
        if doc:
            doc.progress = 80
            db.commit()
        
        # Extract data
        extracted_data = {
            "title": f"Processed: {filename}",
            "category": "General",
            "summary": f"This is the extracted summary for {filename}. Document processed successfully.",
            "keywords": ["document", "processed", "async", "fastapi"],
            "extracted_data": {
                "pages": 5,
                "language": "en",
                "char_count": len(filename) * 50
            }
        }
        
        if doc:
            doc.title = extracted_data["title"]
            doc.category = extracted_data["category"]
            doc.summary = extracted_data["summary"]
            doc.keywords = extracted_data["keywords"]
            doc.extracted_data = extracted_data["extracted_data"]
            doc.status = JobStatus.COMPLETED
            doc.progress = 100
            db.commit()
        
    except Exception as e:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = JobStatus.FAILED
            doc.error_message = str(e)
            db.commit()
    finally:
        db.close()

# API Endpoints
@app.post("/api/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    # Read file content
    file_content = await file.read()
    file_size = len(file_content)
    
    # Create document record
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
    
    # Start background processing
    background_tasks.add_task(process_document_background, document.id, file.filename)
    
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
def retry_document(doc_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.status != JobStatus.FAILED:
        raise HTTPException(status_code=400, detail="Only failed documents can be retried")
    
    document.status = JobStatus.QUEUED
    document.progress = 0
    document.error_message = None
    db.commit()
    
    background_tasks.add_task(process_document_background, document.id, document.filename)
    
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
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Prepare export data
    export_data = {
        "id": document.id,
        "filename": document.filename,
        "title": document.title,
        "category": document.category,
        "summary": document.summary,
        "keywords": document.keywords,
        "extracted_data": document.extracted_data,
        "is_finalized": document.is_finalized,
        "created_at": str(document.created_at),
        "file_size": document.file_size,
        "file_type": document.file_type
    }
    
    if format == "json":
        # Return JSON file
        json_str = json.dumps(export_data, indent=2, default=str)
        return Response(
            content=json_str,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.json"}
        )
    
    elif format == "csv":
        # Return CSV file
        output = io.StringIO()
        # Flatten the data for CSV
        flat_data = {
            "id": export_data["id"],
            "filename": export_data["filename"],
            "title": export_data["title"] or "",
            "category": export_data["category"] or "",
            "summary": export_data["summary"] or "",
            "keywords": ", ".join(export_data["keywords"]) if export_data["keywords"] else "",
            "pages": export_data["extracted_data"].get("pages", "") if export_data["extracted_data"] else "",
            "language": export_data["extracted_data"].get("language", "") if export_data["extracted_data"] else "",
            "char_count": export_data["extracted_data"].get("char_count", "") if export_data["extracted_data"] else "",
            "is_finalized": export_data["is_finalized"],
            "created_at": export_data["created_at"],
            "file_size": export_data["file_size"],
            "file_type": export_data["file_type"]
        }
        
        writer = csv.DictWriter(output, fieldnames=flat_data.keys())
        writer.writeheader()
        writer.writerow(flat_data)
        
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.csv"}
        )
    
    else:
        raise HTTPException(status_code=400, detail="Invalid export format. Use 'json' or 'csv'")

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)