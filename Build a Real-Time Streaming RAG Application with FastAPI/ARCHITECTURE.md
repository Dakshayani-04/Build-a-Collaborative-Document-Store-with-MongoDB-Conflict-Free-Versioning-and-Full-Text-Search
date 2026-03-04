# System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Client Browser                                 │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  React Frontend (Port 3000)                                      │  │
│  │  ├─ Query Interface (WebSocket Connection)                       │  │
│  │  ├─ Document Upload (HTTP File Upload)                           │  │
│  │  └─ Real-time Response Display                                   │  │
│  └────────────┬─────────────────────────────────────────────────────┘  │
└───────────────┼──────────────────────────────────────────────────────────┘
                │
         HTTP/WebSocket
                │
    ┌───────────┴───────────┐
    │                       │
    ▼                       ▼
┌──────────────┐      ┌──────────────────────┐
│ FastAPI      │      │ WebSocket Upload    │
│ Server       │      │ (Document Ingestion)│
│ (Port 8000)  │      └──────────────────────┘
│              │              │
│ ┌──────────┐ │              │
│ │/query    │ │    ┌─────────▼─────────┐
│ │/ingest   │ │    │ REDIS Queue      │
│ │/stats    │ │    │ (Message Broker) │
│ │/health   │ │    │ (Port 6379)      │
│ └──────────┘ │    └──────────┬────────┘
└──────────────┘               │
       │                       │
       │          ┌────────────┘
       │          │
       ▼          ▼
┌─────────────────────────────────┐
│  ChromaDB Vector Database       │
│  (Local Storage: ./data/)       │
│  ├─ Document Chunks             │
│  ├─ Embeddings                  │
│  └─ Metadata                    │
└─────────────────────────────────┘

┌──────────────────────────────────┐
│ Background Worker Process        │
│ ├─ Listen to Redis Queue         │
│ ├─ Process Documents             │
│ ├─ Generate Embeddings (OpenAI)  │
│ └─ Index to Vector DB            │
└──────────────────────────────────┘

┌──────────────────────────────────┐
│ OpenAI API                       │
│ ├─ GPT-3.5-turbo (LLM)          │
│ ├─ Embeddings API                │
│ └─ Streaming Responses           │
└──────────────────────────────────┘
```

## Detailed Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                               │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ React Application                                          │ │
│  │ ┌────────────────────┐      ┌─────────────────────────┐   │ │
│  │ │ QueryInterface     │      │ DocumentUpload         │   │ │
│  │ ├─ Text Input        │      ├─ File Input            │   │ │
│  │ ├─ WebSocket Connect │      ├─ Progress Indicator    │   │ │
│  │ ├─ Token Display     │      └─ Status Display        │   │ │
│  │ └─ Citation Render   │                                │   │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
                    HTTP/WebSocket
                           │
         ┌─────────────────┴────────────────┐
         │                                  │
┌────────▼──────────────────┐   ┌──────────▼────────────────┐
│   API LAYER               │   │  INGESTION LAYER         │
│ ┌──────────────────────┐  │   │ ┌──────────────────────┐  │
│ │ /ws/query endpoint   │  │   │ │ /ingest endpoint    │  │
│ │ ─────────────────────│  │   │ │ ─────────────────── │  │
│ │ ├─ Accept WebSocket  │  │   │ │ ├─ Receive File    │  │
│ │ ├─ Receive Query     │  │   │ │ ├─ Validate        │  │
│ │ ├─ Call RAG Engine   │  │   │ │ ├─ Publish Task    │  │
│ │ ├─ Stream Response   │  │   │ │ └─ Return Task ID  │  │
│ │ └─ Send Citations    │  │   │ └──────────────────────┘  │
│ └──────────────────────┘  │   │                           │
│                           │   └───────────────────────────┘
│ ┌──────────────────────┐  │
│ │ /health endpoint     │  │
│ │ /stats endpoint      │  │
│ └──────────────────────┘  │
└────────┬──────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│    RAG ENGINE LAYER             │
│ ┌─────────────────────────────┐ │
│ │ RAG Engine                  │ │
│ │ ├─ retrieve_context()       │ │
│ │ │  ├─ generate_embedding()  │ │
│ │ │  └─ search_vector_db()    │ │
│ │ └─ generate_response()      │ │
│ │    ├─ build_prompt()        │ │
│ │    └─ stream_llm()          │ │
│ └─────────────────────────────┘ │
└──────────────┬──────────────────┘
               │
     ┌─────────┴──────────┐
     │                    │
     ▼                    ▼
┌──────────────┐  ┌──────────────────┐
│ REDIS QUEUE  │  │ VECTOR DATABASE  │
│ (Message     │  │ (ChromaDB)       │
│  Broker)     │  │                  │
│              │  │ ┌──────────────┐ │
│ Task Queue   │  │ │ Collections  │ │
│ Pub/Sub      │  │ ├─ Fragments  │ │
│ Cache        │  │ ├─ Embeddings │ │
└──────────────┘  │ └──────────────┘ │
     │            └──────────────────┘
     │
     ▼
┌─────────────────────────────────┐
│  BACKGROUND WORKER LAYER        │
│ ┌─────────────────────────────┐ │
│ │ IngestionWorker             │ │
│ │ ├─ Listen to Queue          │ │
│ │ ├─ chunk_text()             │ │
│ │ ├─ Publish to Embedding     │ │
│ │ └─ Update Status            │ │
│ └─────────────────────────────┘ │
│                                 │
│ ┌─────────────────────────────┐ │
│ │ EmbeddingProcessor          │ │
│ │ ├─ Listen to Events         │ │
│ │ ├─ generate_embeddings()    │ │
│ │ ├─ Store in Vector DB       │ │
│ │ └─ Update Task Status       │ │
│ └─────────────────────────────┘ │
└─────────────────────────────────┘
     │
     └──────────────────────┐
                           │
                    ┌──────▼──────┐
                    │ OpenAI API   │
                    │ ├─ GPT Model │
                    │ ├─ Embedding │
                    │ └─ Streaming │
                    └──────────────┘
```

## Data Flow Diagram

### Query Processing Flow

```
1. User submits query via WebSocket
   └─> /ws/query endpoint receives message

2. Query is processed by RAG Engine
   ├─> Generate query embedding (OpenAI)
   ├─> Search vector database (ChromaDB)
   └─> Retrieve top-k relevant chunks

3. Build context from retrieved chunks
   └─> Create prompt with context

4. Stream response from LLM
   ├─> Receive tokens from OpenAI Streaming API
   ├─> Send tokens to client via WebSocket
   ├─> Extract citations from response
   ├─> Send citations to client
   └─> Track time-to-first-token (TTFT)

5. Complete response
   ├─> Final status message
   └─> Connection remains open for next query
```

### Document Ingestion Flow

```
1. User uploads document via /ingest
   ├─> File is received
   ├─> Task ID is generated
   └─> Publish to Redis Queue

2. IngestionWorker picks up task from queue
   ├─> Load document content
   ├─> Chunk text into overlapping pieces
   ├─> Publish to EmbeddingProcessor event
   └─> Update task status to "processing"

3. EmbeddingProcessor listens for events
   ├─> Generate embeddings for each chunk (OpenAI)
   ├─> Store chunks + embeddings in ChromaDB
   └─> Update task status to "indexed"

4. Document becomes searchable
   └─> Available in next query's context retrieval
```

## Technology Stack

```
┌─────────────────────────────────────────────────────────┐
│                   TECHNOLOGY STACK                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  FRONTEND                                              │
│  ├─ React 18.2.0                                       │
│  ├─ Vite (Build Tool)                                  │
│  ├─ WebSocket API (Native)                             │
│  └─ CSS3 (Styling)                                     │
│                                                         │
│  BACKEND                                               │
│  ├─ FastAPI (Web Framework)                            │
│  ├─ Uvicorn (ASGI Server)                              │
│  ├─ Pydantic (Data Validation)                         │
│  └─ AsyncIO (Async Runtime)                            │
│                                                         │
│  MESSAGE QUEUE & CACHING                               │
│  ├─ Redis 7.0 (Message Queue + Cache)                  │
│  └─ Redis Pub/Sub (Event System)                       │
│                                                         │
│  VECTOR DATABASE                                       │
│  ├─ ChromaDB 0.4.13 (Vector Storage)                   │
│  ├─ DuckDB Backend (Persistence)                       │
│  └─ Cosine Similarity (Search Metric)                  │
│                                                         │
│  LLM & EMBEDDINGS                                      │
│  ├─ OpenAI GPT-3.5-turbo (LLM)                         │
│  ├─ OpenAI Embeddings API (Embeddings)                 │
│  └─ Streaming API (Real-time Responses)                │
│                                                         │
│  INFRASTRUCTURE                                        │
│  ├─ Docker (Containerization)                          │
│  ├─ Docker Compose (Orchestration)                     │
│  └─ Python 3.11 (Runtime)                              │
│                                                         │
│  TESTING & QUALITY                                     │
│  ├─ Pytest (Unit Testing)                              │
│  ├─ Pytest-AsyncIO (Async Testing)                     │
│  └─ Coverage.py (Code Coverage)                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

## Deployment Architecture

```
┌──────────────────────────────────────────────────┐
│         Docker Compose Environment               │
├──────────────────────────────────────────────────┤
│                                                  │
│  Network: rag-network (bridge)                  │
│                                                  │
│  ┌────────────────────────────────────────────┐ │
│  │ Container: redis                           │ │
│  │ Image: redis:7-alpine                      │ │
│  │ Port: 6379:6379                            │ │
│  │ Volume: redis_data:/data                   │ │
│  └────────────────────────────────────────────┘ │
│                                                  │
│  ┌────────────────────────────────────────────┐ │
│  │ Container: backend (FastAPI)               │ │
│  │ Build: ./backend/Dockerfile                │ │
│  │ Port: 8000:8000                            │ │
│  │ Env: OPENAI_API_KEY, REDIS_HOST, etc       │ │
│  │ Volume: ./backend:/app, ./data:/app/data   │ │
│  │ Depends: redis (healthy)                   │ │
│  └────────────────────────────────────────────┘ │
│                                                  │
│  ┌────────────────────────────────────────────┐ │
│  │ Container: worker (Background)             │ │
│  │ Build: ./backend/worker.Dockerfile         │ │
│  │ No Port Exposure                            │ │
│  │ Env: Same as backend                       │ │
│  │ Volume: Same as backend                    │ │
│  │ Depends: redis, backend                    │ │
│  └────────────────────────────────────────────┘ │
│                                                  │
│  ┌────────────────────────────────────────────┐ │
│  │ Container: frontend (React)                │ │
│  │ Build: ./frontend/Dockerfile               │ │
│  │ Port: 3000:3000                            │ │
│  │ Volume: ./frontend/src:/app/src            │ │
│  │ Depends: backend                           │ │
│  └────────────────────────────────────────────┘ │
│                                                  │
└──────────────────────────────────────────────────┘
```

## Scalability Architecture (Future)

```
┌──────────────────────────────────────────────────────┐
│         Load Balancer (Nginx/HAProxy)                │
├──────────────────────────────────────────────────────┤
│                                                      │
├──────────────────┬──────────────────┬──────────────┤
│                  │                  │              │
▼                  ▼                  ▼              ▼
┌────────┐    ┌────────┐         ┌────────┐    ┌────────┐
│Backend │    │Backend │    ...  │Backend │    │Backend │
│Server 1│    │Server 2│         │Server N│    │Server N│
└────────┘    └────────┘         └────────┘    └────────┘
       │             │                  │            │
       └─────────────┼──────────────────┴────────────┘
                     │
    ┌────────────────┴─────────────────┐
    │                                  │
    ▼                                  ▼
┌─────────────────┐            ┌──────────────────┐
│ Redis Cluster   │            │ Vector DB Cluster│
│ (Sharded)       │            │ (Distributed)    │
└─────────────────┘            └──────────────────┘
    │
    ▼
┌──────────────────────┐
│ Worker Pool (Auto    │
│ Scaling with K8s)    │
└──────────────────────┘
```

## Security Architecture

```
┌────────────────────────────────────────────────────┐
│            SECURITY LAYERS                         │
├────────────────────────────────────────────────────┤
│                                                    │
│ 1. API Layer                                       │
│    ├─ CORS Configuration                           │
│    ├─ Input Validation (Pydantic)                  │
│    ├─ Rate Limiting (Future)                       │
│    └─ Authentication (Future)                      │
│                                                    │
│ 2. Data Layer                                      │
│    ├─ Environment Variables for Secrets            │
│    ├─ No Sensitive Data Logging                    │
│    ├─ TLS/SSL for External APIs                    │
│    └─ Vector DB Access Control (Future)            │
│                                                    │
│ 3. Infrastructure Layer                            │
│    ├─ Docker Network Isolation                     │
│    ├─ Container Security Scanning (Future)         │
│    └─ Secret Management (Future)                   │
│                                                    │
│ 4. Code Layer                                      │
│    ├─ Secure Coding Practices                      │
│    ├─ Dependency Scanning                          │
│    └─ Error Handling (No Stack Traces)             │
│                                                    │
└────────────────────────────────────────────────────┘
```

## References

- [FastAPI Architecture](https://fastapi.tiangolo.com/)
- [Redis Documentation](https://redis.io/)
- [ChromaDB Architecture](https://docs.trychroma.com/)
- [Docker Best Practices](https://docs.docker.com/)
- [React Architecture](https://react.dev/)
