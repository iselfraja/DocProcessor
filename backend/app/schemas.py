from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any
from .models import JobStatus

class DocumentCreate(BaseModel):
    filename: str
    file_size: int
    file_type: str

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