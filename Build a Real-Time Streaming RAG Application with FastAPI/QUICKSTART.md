# Quick Start Guide

## 🚀 5-Minute Setup

### Prerequisites

- Docker and Docker Compose installed
- OpenAI API key (get from https://platform.openai.com/api-keys)
- 2GB free disk space
- 4GB available RAM

### Step 1: Clone and Configure (1 min)

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your OpenAI API key
# Use your favorite editor (nano, vim, VS Code, etc.)
# nano .env
# Find the line: OPENAI_API_KEY=xxx
# Replace xxx with your actual API key (should start with sk-)
```

### Step 2: Start Services (2 min)

```bash
# For Linux/macOS
./start.sh

# For Windows
start.bat

# Or manually
docker-compose up --build -d
```

### Step 3: Wait for Services

```bash
# Check if services are running
docker-compose ps

# Should show 4 running containers:
# - redis (healthy)
# - backend (running)
# - worker (running)
# - frontend (running)

# Wait until all are healthy (30-60 seconds)
curl http://localhost:8000/health
```

### Step 4: Access Application (1 min)

1. Open browser: http://localhost:3000
2. You should see the RAG application interface
3. Upload a document or ask a question!

---

## 📝 Basic Usage

### Query Interface

```
1. Enter your question in the text area
2. Adjust context window (1-20, default 5)
3. Press "Ask" or Ctrl+Enter
4. Watch response stream in real-time
5. Citations appear as response is generated
```

### Document Upload

```
1. Click "Upload Documents" tab
2. Drag files or click to select
3. Select one or multiple documents
4. Click "Upload All"
5. Documents are processed in background
6. Query them after upload completes
```

---

## 🧪 First Test

### Test with Sample Documents

```bash
# Upload sample documents (from root directory)
curl -X POST -F "file=@data/sample_document1.txt" \
  http://localhost:8000/ingest

curl -X POST -F "file=@data/sample_document2.txt" \
  http://localhost:8000/ingest

curl -X POST -F "file=@data/sample_document3.txt" \
  http://localhost:8000/ingest

# Wait 10 seconds for processing

# Now test queries in the UI
# Try: "What is machine learning?"
# Try: "Explain cloud computing"
# Try: "Tell me about Docker"
```

---

## 📊 Verify Everything Works

### Health Check

```bash
# All green means everything is working!
curl http://localhost:8000/health | python -m json.tool

# Expected output:
{
  "status": "healthy",
  "version": "1.0.0",
  "redis_connected": true,
  "vector_db_connected": true,
  "llm_available": true,
  "timestamp": "..."
}
```

### View Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🛑 When Done

### Stop Services

```bash
# Stop all containers (keep data)
docker-compose down

# Stop and remove all data
docker-compose down -v
```

### View Logs

```bash
# All services
docker-compose logs

# Specific service
docker-compose logs backend      # API server
docker-compose logs frontend     # UI
docker-compose logs worker       # Document processing
docker-compose logs redis        # Message queue

# Follow logs in real-time
docker-compose logs -f backend
```

---

## ⚡ Performance Tips

### Time to First Token < 500ms

- Controlled by OpenAI API response time
- Typical: 200-400ms
- Not much you can optimize locally

### Faster Document Processing

- Smaller documents process faster
- Multiple workers process in parallel
- Check `/stats` endpoint for status

### Multiple Concurrent Users?

- Default setup supports 10+ concurrent users
- For 20+, upgrade infrastructure
- See BENCHMARKS.md for details

---

## 🔧 Customization

### Change Port Numbers

Edit `docker-compose.yml`:

```yaml
backend:
  ports:
    - "8001:8000" # Changed from 8000
frontend:
  ports:
    - "3001:3000" # Changed from 3000
```

### Increase Model Intelligence

Edit `.env`:

```bash
OPENAI_MODEL=gpt-4              # More powerful, more expensive
OPENAI_MODEL=gpt-4-turbo        # Balanced option
```

### Adjust Context Size

Edit `.env`:

```bash
CHUNK_SIZE=2000                 # Larger chunks = better context
CHUNK_OVERLAP=500               # More overlap = slower but better connections
```

### Scale Workers

Edit `.env`:

```bash
MAX_WORKERS=10                  # More workers = parallel processing
```

---

## 🐛 Troubleshooting

### "Connection refused"?

```bash
# Check services are running
docker-compose ps

# If not running:
docker-compose up --build -d

# Wait 30 seconds for startup
sleep 30
curl http://localhost:8000/health
```

### "Invalid API key"?

```bash
# Verify key is in .env
cat .env | grep OPENAI_API_KEY

# Key should start with sk-
# Get new key: https://platform.openai.com/api-keys

# Update and restart
docker-compose restart backend
```

### "Cannot connect to backend"?

```bash
# Verify backend is running
curl http://localhost:8000/health

# Check frontend can reach backend
# Open browser DevTools (F12)
# Go to Console tab
# Type: fetch('http://localhost:8000/health')
```

### Documents not searchable?

```bash
# Check worker is processing
docker-compose logs worker

# Verify Redis is running
docker-compose exec redis redis-cli ping

# Check stats
curl http://localhost:8000/stats
```

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more help.

---

## 📚 Next Steps

1. **Read Full Documentation**: See [README.md](README.md)
2. **Architecture Details**: See [ARCHITECTURE.md](ARCHITECTURE.md)
3. **Performance Testing**: See [BENCHMARKS.md](BENCHMARKS.md)
4. **Deployment**: See [README.md](README.md#production-deployment)
5. **API Docs**: Visit http://localhost:8000/docs while running

---

## 🎯 Common Queries to Try

```
"What is machine learning?"
→ Good for testing basic retrieval

"Explain the benefits of cloud computing"
→ Tests document context and generation

"What are the main Docker concepts?"
→ Tests multi-sentence answer generation

"Compare cloud deployment models"
→ Tests comparison generation

"What is containerization and why?"
→ Tests follow-up reasoning

"How is Docker different from containers?"
→ Tests nuance understanding
```

---

## 📈 What to Expect

### System Performance

- **Time to first token**: 200-400ms
- **Full response time**: 3-8 seconds (100+ tokens)
- **Document upload**: 1-30 seconds (size dependent)
- **Concurrent users**: 10+ with good performance

### Memory Usage

- **Idle**: ~150MB
- **With documents**: 300-600MB
- **Per user**: +30-50MB

### Disk Usage

- **Base installation**: ~2GB
- **Per 1000 documents**: +100-500MB

---

## 📞 Support

If something doesn't work:

1. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
2. View logs: `docker-compose logs -f`
3. Verify OpenAI API: Check account at platform.openai.com
4. Restart services: `docker-compose restart`
5. Clean and rebuild: `docker-compose down -v && docker-compose up --build`

---

**Happy Building! 🎉**

For detailed information, see the full documentation in README.md
