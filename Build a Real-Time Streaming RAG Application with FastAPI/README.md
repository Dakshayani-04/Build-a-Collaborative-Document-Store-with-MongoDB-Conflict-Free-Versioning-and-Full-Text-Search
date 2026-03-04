# Real-Time Streaming RAG Application - Setup & Configuration

## Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 18+ (for frontend development)
- OpenAI API Key

## Quick Start

### 1. Clone and Setup

```bash
# Create .env file from template
cp .env.example .env

# Add your OpenAI API key to .env
export OPENAI_API_KEY=your_api_key_here
```

### 2. Start with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or in background
docker-compose up --build -d
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Services

### Backend (FastAPI)

- WebSocket endpoint for real-time streaming: `/ws/query`
- Document ingestion endpoint: `POST /ingest`
- Health check: `GET /health`
- Statistics: `GET /stats`

### Worker (Document Processing)

- Listens to Redis queue
- Processes documents asynchronously
- Chunks and prepares documents for embedding

### Redis

- Message queue for document ingestion
- Cache for task status

### Vector Database (ChromaDB)

- Local storage at `./data/chroma_db`
- Stores document embeddings

### Frontend (React)

- Real-time query interface
- Document upload interface
- Response streaming display

## Development

### Backend Development

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\\Scripts\\activate

# Install dependencies
pip install -r requirements.txt

# Run FastAPI server
uvicorn app.main:app --reload

# Run tests
pytest -v --cov=app tests/
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev

# Build for production
npm run build
```

### Worker Development

```bash
cd backend

# Run ingestion worker
python -m worker.ingestion_worker
```

## API Usage

### WebSocket Query

Connect to `ws://localhost:8000/ws/query` and send:

```json
{
  "query": "Your question here",
  "context_window": 5
}
```

Receive messages:

```json
{"type": "token", "payload": "hello"}
{"type": "citation", "payload": {"source": "doc.pdf", "page": 1, "relevance_score": 0.95}}
{"type": "status", "payload": "Processing..."}
{"type": "error", "payload": "Error message"}
```

### Document Ingestion

POST `/ingest` with file:

```bash
curl -X POST -F "file=@document.txt" http://localhost:8000/ingest
```

Response:

```json
{
  "status": "success",
  "message": "Document ingestion initiated",
  "task_id": "uuid",
  "filename": "document.txt",
  "timestamp": "2024-01-01T00:00:00"
}
```

### Check Task Status

```bash
curl http://localhost:8000/ingest/status/{task_id}
```

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── config.py         # Configuration
│   │   ├── models.py         # Data models
│   │   ├── rag_engine.py     # RAG logic
│   │   └── vector_store.py   # Vector DB operations
│   ├── worker/
│   │   └── ingestion_worker.py  # Document processing
│   ├── tests/                # Test suite
│   ├── requirements.txt
│   ├── Dockerfile
│   └── worker.Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── components/
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── README.md
├── BENCHMARKS.md
└── submission.yml
```

## Common Issues & Solutions

### Redis Connection Error

```bash
# Ensure Redis is running
docker-compose ps redis

# Rebuild if needed
docker-compose down
docker-compose up --build
```

### OpenAI API Key Error

- Verify `OPENAI_API_KEY` is set in `.env`
- Check API key is valid on OpenAI dashboard
- Ensure account has available credits

### WebSocket Connection Failed

- Check backend is running: `curl http://localhost:8000/health`
- Check frontend URL matches in `.env`
- Clear browser cache and reload

### Worker Not Processing Documents

- Check Redis connection: `docker-compose exec redis redis-cli ping`
- View worker logs: `docker-compose logs worker -f`
- Ensure OpenAI API key is available

## Performance Optimization

### Time to First Token

- Optimized prompt building for faster LLM response
- Asynchronous embedding generation
- Efficient context retrieval

### Throughput

- Worker pool for parallel document processing
- Redis for efficient message queuing
- Connection pooling for database operations

### Scalability

- Stateless API design (can run multiple instances)
- Independent worker processes
- Horizontal scaling possible with Redis Cluster

## Testing

```bash
# Run all tests
cd backend
pytest -v

# Run with coverage
pytest --cov=app tests/

# Run specific test
pytest tests/test_rag_engine.py -v
```

## Monitoring

### Health Check

```bash
curl http://localhost:8000/health
```

### Statistics

```bash
curl http://localhost:8000/stats
```

### View Logs

```bash
docker-compose logs -f backend
docker-compose logs -f worker
docker-compose logs -f frontend
```

## Stopping Services

```bash
# Stop all services
docker-compose down

# Remove volumes
docker-compose down -v

# Rebuild and restart
docker-compose up --build
```

## Production Deployment

For production:

1. Use external Redis instance
2. Configure proper logging
3. Set up SSL/TLS certificates
4. Use environment-specific configurations
5. Implement rate limiting
6. Add authentication/authorization
7. Set up monitoring and alerting
8. Use managed vector database service

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Chrome DB Documentation](https://docs.trychroma.com/)
- [Redis Documentation](https://redis.io/documentation)
- [React Documentation](https://react.dev/)
