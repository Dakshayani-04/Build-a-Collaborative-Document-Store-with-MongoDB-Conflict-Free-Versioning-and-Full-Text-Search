# API Documentation

## Base URL

```
http://localhost:8000
```

## Health Check

### GET /health

Check system health status

**Response:**

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "redis_connected": true,
  "vector_db_connected": true,
  "llm_available": true,
  "timestamp": "2024-01-01T00:00:00"
}
```

**Status Codes:**

- `200`: System is operational
- `500`: System has issues

---

## WebSocket Endpoints

### WS /ws/query

Real-time streaming RAG query endpoint

**Connection:**

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/query");
```

**Send Query:**

```json
{
  "query": "Your question here",
  "context_window": 5
}
```

**Receive Messages:**

Token Message:

```json
{
  "type": "token",
  "payload": "hello"
}
```

Citation Message:

```json
{
  "type": "citation",
  "payload": {
    "source": "document.txt",
    "page": 3,
    "relevance_score": 0.95
  }
}
```

Status Message:

```json
{
  "type": "status",
  "payload": "Processing complete"
}
```

Error Message:

```json
{
  "type": "error",
  "payload": "Error description here"
}
```

**Query Parameters:**

- `query` (string, required): The question to ask. Max 5000 characters
- `context_window` (integer, optional): Number of documents to retrieve (1-20). Default: 5

**Response Streaming:**

- Tokens arrive individually
- Citations are sent as they're identified
- Final status message indicates completion
- Connection closes after query completes

**Example Usage:**

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/query");

ws.onopen = () => {
  ws.send(
    JSON.stringify({
      query: "What is machine learning?",
      context_window: 5,
    }),
  );
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);

  if (message.type === "token") {
    // Add token to response
    console.log(message.payload);
  } else if (message.type === "citation") {
    // Add citation
    console.log("Source:", message.payload.source);
  } else if (message.type === "status") {
    console.log("Status:", message.payload);
    // Close connection when status received
    ws.close();
  }
};

ws.onerror = (error) => {
  console.error("WebSocket error:", error);
};
```

---

## REST Endpoints

### POST /ingest

Submit a document for ingestion

**Content-Type:** multipart/form-data

**Parameters:**

- `file` (file, required): The document file to upload

**Response:**

```json
{
  "status": "success",
  "message": "Document ingestion initiated",
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "document.txt",
  "timestamp": "2024-01-01T00:00:00"
}
```

**Status Codes:**

- `200`: Document accepted for processing
- `400`: Invalid request (missing file)
- `413`: File too large
- `500`: Server error
- `503`: Service unavailable (Redis not connected)

**Example Usage with cURL:**

```bash
curl -X POST \
  -F "file=@document.txt" \
  http://localhost:8000/ingest
```

**Example Usage with Python:**

```python
import requests

with open('document.txt', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/ingest', files=files)
    data = response.json()
    print(f"Task ID: {data['task_id']}")
```

**Example Usage with JavaScript:**

```javascript
const formData = new FormData();
formData.append("file", fileInput.files[0]);

fetch("http://localhost:8000/ingest", {
  method: "POST",
  body: formData,
})
  .then((response) => response.json())
  .then((data) => {
    console.log("Task ID:", data.task_id);
  });
```

---

### GET /ingest/status/{task_id}

Get the status of an ingestion task

**Parameters:**

- `task_id` (string, required): The task ID from ingestion response

**Response:**

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "message": "Task status retrieved"
}
```

**Status Values:**

- `queued`: Waiting to be processed
- `processing`: Currently being processed
- `completed`: Successfully processed
- `failed`: Processing failed
- `unknown`: Task not found

**Status Codes:**

- `200`: Task status retrieved
- `404`: Task not found
- `500`: Server error

**Example Usage:**

```bash
curl http://localhost:8000/ingest/status/550e8400-e29b-41d4-a716-446655440000
```

---

### GET /stats

Get system and database statistics

**Response:**

```json
{
  "status": "success",
  "vector_db_stats": {
    "total_chunks": 1250,
    "collection_name": "rag_collection",
    "db_path": "/app/data/chroma_db"
  },
  "timestamp": "2024-01-01T00:00:00"
}
```

**Status Codes:**

- `200`: Stats retrieved successfully
- `500`: Server error

**Example Usage:**

```bash
curl http://localhost:8000/stats | python -m json.tool
```

---

### GET /

Root endpoint - API information

**Response:**

```json
{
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
```

---

## Automatic API Documentation

### Swagger UI

```
http://localhost:8000/docs
```

Interactive API documentation with try-it-out functionality

### ReDoc

```
http://localhost:8000/redoc
```

Alternative API documentation interface

---

## Error Responses

### Standard Error Format

```json
{
  "detail": "Error description"
}
```

### Common Errors

**400 Bad Request**

```json
{
  "detail": "File is empty"
}
```

**422 Unprocessable Entity**

```json
{
  "detail": [
    {
      "loc": ["body", "query"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**500 Internal Server Error**

```json
{
  "detail": "Error: Connection to database failed"
}
```

**503 Service Unavailable**

```json
{
  "detail": "Service unavailable"
}
```

---

## Rate Limiting (Future)

Currently no rate limiting. Recommended for production:

- Implement per-IP rate limiting
- Implement per-user rate limiting
- Recommended: 100 requests/minute per IP

---

## Authentication (Future)

Currently no authentication. For production, implement:

- API key authentication
- JWT tokens
- OAuth2 integration

---

## CORS Configuration

**Allowed Origins:**

- http://localhost:3000
- localhost
- 127.0.0.1

**Allowed Methods:**

- GET
- POST
- PUT
- DELETE
- OPTIONS

**Allowed Headers:**

- -

Configured in `app/config.py`

---

## Pagination (Future)

For large result sets, implement pagination:

```
GET /search?offset=0&limit=10
```

---

## WebSocket Message Protocol

### Message Types

- `token`: Text token from LLM
- `citation`: Source citation
- `status`: Status update
- `error`: Error message
- `complete`: Query complete

### Message Format

All messages are JSON objects with:

- `type`: Message type
- `payload`: Message content

### Message Ordering

- Messages are ordered FIFO
- Tokens arrive in order
- Citations may arrive later
- Status message is final

---

## Query Parameters

### /ws/query

- `query`: User query (required)
- `context_window`: Number of context documents (1-20, default 5)

### /ingest/status/{task_id}

- `task_id`: Task identifier (required)

---

## Request/Response Sizes

**Limits:**

- Query length: 5000 characters
- File size: 50 MB (configurable)
- Response tokens: 1000 (configurable)

---

## Timeouts

**WebSocket:**

- Connection timeout: 10 seconds
- Message timeout: 30 seconds
- Idle timeout: 5 minutes

**HTTP:**

- Request timeout: 30 seconds
- Response timeout: 60 seconds

---

## Performance Metrics

**Time to First Token:**

- Target: < 500ms
- Typical: 200-400ms
- Includes OpenAI API latency

**End-to-End Response:**

- Typical: 3-8 seconds (100+ tokens)
- Depends on response length and OpenAI speed

**Document Ingestion:**

- Small (<10KB): 1-2 seconds
- Medium (10-100KB): 5-15 seconds
- Large (100-500KB): 20-60 seconds

---

## Examples by Language

### Python

```python
import asyncio
import websockets
import json

async def query():
    async with websockets.connect('ws://localhost:8000/ws/query') as ws:
        await ws.send(json.dumps({
            'query': 'What is machine learning?',
            'context_window': 5
        }))

        while True:
            message = json.loads(await ws.recv())
            if message['type'] == 'token':
                print(message['payload'], end='', flush=True)
            elif message['type'] == 'status':
                print('\n[Complete]')
                break

asyncio.run(query())
```

### JavaScript/Node.js

```javascript
const WebSocket = require("ws");

const ws = new WebSocket("ws://localhost:8000/ws/query");

ws.on("open", () => {
  ws.send(
    JSON.stringify({
      query: "What is machine learning?",
      context_window: 5,
    }),
  );
});

ws.on("message", (data) => {
  const message = JSON.parse(data);
  if (message.type === "token") {
    process.stdout.write(message.payload);
  } else if (message.type === "status") {
    console.log("\n[Complete]");
  }
});
```

### cURL

```bash
# Check health
curl http://localhost:8000/health

# Get stats
curl http://localhost:8000/stats

# Upload document
curl -X POST -F "file=@document.txt" http://localhost:8000/ingest

# Check task status
curl http://localhost:8000/ingest/status/task-id-here
```

---

## Integration Examples

### React Component

See `frontend/src/components/QueryInterface.jsx`

### FastAPI Generated Docs

Visit `http://localhost:8000/docs` for interactive testing

---

## API Versioning

Current version: `1.0.0`

Located in:

- `submission.yml`: version field
- `app/__init__.py`: **version** constant
- Health check response: version field

---

## Changelog

### Version 1.0.0 (Release)

- WebSocket streaming queries
- Real-time citations
- Asynchronous document ingestion
- Vector database integration
- OpenAI API integration
- Health checks and statistics
- Comprehensive error handling
