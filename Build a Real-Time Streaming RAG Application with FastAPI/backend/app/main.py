"""Main FastAPI application for RAG system"""
import logging
import asyncio
import json
import uuid
from datetime import datetime
from typing import AsyncGenerator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as redis
import aiofiles

from .config import settings
from .models import QueryRequest, HealthCheckResponse, DocumentIngestionRequest
from .rag_engine import rag_engine
from .vector_store import vector_store_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global Redis client
redis_client: redis.Redis = None


async def init_redis():
    """Initialize Redis connection"""
    global redis_client
    try:
        redis_client = await redis.from_url(
            f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
            encoding="utf8",
            decode_responses=True
        )
        # Test connection
        await redis_client.ping()
        logger.info("Redis connection established")
        return True
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {str(e)}")
        return False


async def close_redis():
    """Close Redis connection"""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("Redis connection closed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan"""
    # Startup
    logger.info("Starting RAG application...")
    settings.validate()
    redis_connected = await init_redis()
    logger.info(f"Application startup complete. Redis: {redis_connected}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG application...")
    await close_redis()
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Real-Time Streaming RAG Application",
    description="A production-grade real-time RAG system with document ingestion",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "localhost", "127.0.0.1"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== HEALTH CHECK ENDPOINT ====================

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns:
        HealthCheckResponse: Health status of all components
    """
    try:
        # Check Redis
        redis_connected = False
        if redis_client:
            try:
                await redis_client.ping()
                redis_connected = True
            except Exception as e:
                logger.error(f"Redis health check failed: {str(e)}")
        
        # Check Vector DB
        vector_db_connected = True
        stats = await vector_store_manager.vector_store.get_collection_stats()
        
        # Check LLM availability by checking API key
        llm_available = bool(settings.OPENAI_API_KEY)
        
        return HealthCheckResponse(
            status="healthy" if all([redis_connected, vector_db_connected, llm_available]) else "degraded",
            version="1.0.0",
            redis_connected=redis_connected,
            vector_db_connected=vector_db_connected,
            llm_available=llm_available,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return HealthCheckResponse(
            status="unhealthy",
            version="1.0.0",
            redis_connected=False,
            vector_db_connected=False,
            llm_available=False,
            timestamp=datetime.now()
        )


# ==================== WEBSOCKET ENDPOINT ====================

@app.websocket("/ws/query")
async def websocket_query_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time streaming RAG queries
    
    Protocol:
    - Client sends: {"query": "your question", "context_window": 5}
    - Server responds with multiple messages:
      - {"type": "token", "payload": "text"} - Single token
      - {"type": "citation", "payload": {...}} - Citation info
      - {"type": "status", "payload": "message"} - Status update
      - {"type": "error", "payload": "error message"} - Error
    """
    session_id = str(uuid.uuid4())
    logger.info(f"WebSocket connection attempt: {session_id}")
    
    try:
        await websocket.accept()
        logger.info(f"WebSocket accepted: {session_id}")
        
        while True:
            # Receive query from client
            try:
                data = await websocket.receive_text()
                request_data = json.loads(data)
                
                # Validate request
                query_request = QueryRequest(
                    query=request_data.get("query", ""),
                    context_window=request_data.get("context_window", 5)
                )
                
                logger.info(f"Query received [{session_id}]: {query_request.query[:100]}")
                
                # Send processing status
                await websocket.send_json({
                    "type": "status",
                    "payload": "Processing query..."
                })
                
                # Stream response from RAG engine
                async for message in rag_engine.query(
                    query=query_request.query,
                    context_window=query_request.context_window
                ):
                    await websocket.send_json(message)
                    # Small delay to ensure message ordering
                    await asyncio.sleep(0.001)
                
                logger.info(f"Query completed [{session_id}]")
            
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "payload": "Invalid JSON format"
                })
            except Exception as e:
                logger.error(f"Error processing query [{session_id}]: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "payload": f"Error: {str(e)}"
                })
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error [{session_id}]: {str(e)}")
        try:
            await websocket.send_json({
                "type": "error",
                "payload": f"Server error: {str(e)}"
            })
        except:
            pass


# ==================== DOCUMENT INGESTION ENDPOINT ====================

@app.post("/ingest")
async def ingest_document(file: UploadFile = File(...)):
    """
    Endpoint for submitting new documents for ingestion
    
    The document is queued for asynchronous processing without blocking the request.
    
    Args:
        file: The document file (text, PDF, etc.)
        
    Returns:
        Success message with task ID
    """
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="File required")
        
        # Read file content
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="File is empty")
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Create ingestion task
        task = {
            "task_id": task_id,
            "filename": file.filename,
            "content": content.decode('utf-8', errors='replace'),
            "document_type": file.content_type or "text/plain",
            "created_at": datetime.now().isoformat(),
            "status": "queued"
        }
        
        # Publish to ingestion queue
        if redis_client:
            await redis_client.rpush(
                settings.INGESTION_QUEUE,
                json.dumps(task)
            )
            logger.info(f"Document queued for ingestion: {file.filename} (Task ID: {task_id})")
        else:
            logger.error("Redis not available for ingestion queue")
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        return {
            "status": "success",
            "message": "Document ingestion initiated",
            "task_id": task_id,
            "filename": file.filename,
            "timestamp": datetime.now().isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


# ==================== INGESTION STATUS ENDPOINT ====================

@app.get("/ingest/status/{task_id}")
async def get_ingestion_status(task_id: str):
    """
    Get the status of an ingestion task
    
    Args:
        task_id: The ingestion task ID
        
    Returns:
        Task status information
    """
    try:
        if not redis_client:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        # Try to get status from Redis
        status = await redis_client.get(f"task_status:{task_id}")
        
        if not status:
            return {
                "task_id": task_id,
                "status": "unknown",
                "message": "Task not found or still processing"
            }
        
        return {
            "task_id": task_id,
            "status": status,
            "message": "Task status retrieved"
        }
    
    except Exception as e:
        logger.error(f"Error getting task status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


# ==================== STATISTICS ENDPOINT ====================

@app.get("/stats")
async def get_statistics():
    """
    Get statistics about the vector database and system
    
    Returns:
        System statistics
    """
    try:
        stats = await vector_store_manager.vector_store.get_collection_stats()
        return {
            "status": "success",
            "vector_db_stats": stats,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


# ==================== ROOT ENDPOINT ====================

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "application": "Real-Time Streaming RAG Application",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "websocket_query": "/ws/query",
            "ingest": "/ingest",
            "stats": "/stats"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
