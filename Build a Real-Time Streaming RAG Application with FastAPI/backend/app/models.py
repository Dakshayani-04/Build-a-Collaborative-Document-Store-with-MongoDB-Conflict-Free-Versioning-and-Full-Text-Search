"""Data models for the RAG application"""
from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime


class QueryRequest(BaseModel):
    """Model for query requests from WebSocket"""
    query: str = Field(..., min_length=1, max_length=5000)
    context_window: Optional[int] = Field(default=5, ge=1, le=20)


class DocumentChunk(BaseModel):
    """Model for document chunks"""
    id: str
    content: str
    source: str
    page: Optional[int] = None
    score: float = 0.0


class Citation(BaseModel):
    """Model for citation information"""
    source: str
    page: Optional[int] = None
    relevance_score: float


class WebSocketMessage(BaseModel):
    """Base model for WebSocket messages"""
    type: str  # 'token', 'citation', 'error', 'status'
    payload: Any


class TokenMessage(WebSocketMessage):
    """Message containing a single token"""
    type: str = "token"
    payload: str = Field(..., min_length=1)


class CitationMessage(WebSocketMessage):
    """Message containing citation information"""
    type: str = "citation"
    payload: Citation


class ErrorMessage(WebSocketMessage):
    """Message containing error information"""
    type: str = "error"
    payload: str


class StatusMessage(WebSocketMessage):
    """Message containing status information"""
    type: str = "status"
    payload: str


class DocumentIngestionRequest(BaseModel):
    """Model for document ingestion requests"""
    filename: str
    content: bytes
    document_type: Optional[str] = None
    metadata: Optional[dict] = None


class IngestionTask(BaseModel):
    """Model for ingestion tasks in queue"""
    task_id: str
    filename: str
    content: bytes
    document_type: str = "text"
    metadata: dict = {}
    created_at: datetime
    status: str = "pending"  # pending, processing, completed, failed


class HealthCheckResponse(BaseModel):
    """Model for health check response"""
    status: str
    version: str
    redis_connected: bool
    vector_db_connected: bool
    llm_available: bool
    timestamp: datetime


class RAGResponse(BaseModel):
    """Model for complete RAG response"""
    query: str
    response: str
    citations: List[Citation]
    processing_time: float
    tokens_generated: int
