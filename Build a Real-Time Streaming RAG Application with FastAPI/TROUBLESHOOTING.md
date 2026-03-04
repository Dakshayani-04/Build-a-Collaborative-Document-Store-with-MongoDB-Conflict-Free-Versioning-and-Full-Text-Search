# Troubleshooting Guide

## Common Issues and Solutions

### 1. Docker Connection Issues

#### Problem: "Cannot connect to Docker daemon"

**Symptoms**:

- Docker commands fail to run
- `docker-compose up` doesn't work

**Solutions**:

```bash
# Check if Docker is running
docker ps

# Start Docker service (Linux)
sudo systemctl start docker

# Start Docker Desktop (macOS/Windows)
# - Open Docker Desktop application from Applications folder

# Add current user to docker group (Linux)
sudo usermod -aG docker $USER
newgrp docker
```

#### Problem: Port already in use

**Symptoms**:

- `Error response from daemon: Ports are not available`
- "Address already in use"

**Solutions**:

```bash
# Find what's using port 8000
lsof -i :8000
netstat -tulpn | grep 8000

# Kill the process
kill -9 <PID>

# Or use different ports in docker-compose.yml
# Change "8000:8000" to "8001:8000" for example
```

---

### 2. OpenAI API Issues

#### Problem: "Invalid OpenAI API Key"

**Symptoms**:

- Backend fails to start with API key error
- "OPENAI_API_KEY environment variable is required"
- "Incorrect API key provided"

**Solutions**:

```bash
# 1. Verify .env file exists
ls -la .env

# 2. Check API key is set correctly
cat .env | grep OPENAI_API_KEY

# 3. Verify API key format (should start with sk-)
# Get new key from: https://platform.openai.com/api-keys

# 4. Check account has available credits
# Visit: https://platform.openai.com/account/billing/overview

# 5. Update .env with correct key
export OPENAI_API_KEY=sk-your_actual_key_here

# 6. Rebuild containers
docker-compose down
docker-compose up --build
```

#### Problem: "Rate limit exceeded"

**Symptoms**:

- Error messages mentioning rate limits
- Responses slow dramatically
- "429 Too Many Requests"

**Solutions**:

```bash
# Reduce concurrent requests
# Edit docker-compose.yml and reduce MAX_WORKERS

# Add request throttling
# The application has built-in async handling

# Wait a moment before retrying
sleep 60

# Check account usage at:
# https://platform.openai.com/account/billing/usage
```

---

### 3. Redis Connection Issues

#### Problem: "Cannot connect to Redis"

**Symptoms**:

- "Error: Connection refused"
- "Health check: redis_connected: false"
- Document ingestion fails

**Solutions**:

```bash
# Check if Redis container is running
docker-compose ps redis

# Check Redis logs
docker-compose logs redis

# Verify Redis is healthy
docker-compose exec redis redis-cli ping

# If Redis crashed, restart it
docker-compose restart redis

# Check Redis port (default 6379)
netstat -tulpn | grep 6379

# Force rebuild Redis container
docker-compose down -v
docker-compose up --build
```

#### Problem: "Redis connection timeout"

**Symptoms**:

- Long delays before timeout
- Connection eventually fails

**Solutions**:

```bash
# Check network connectivity between containers
docker network ls
docker network inspect rag-network

# View Redis configuration
docker-compose exec redis redis-cli CONFIG GET "*"

# Increase timeout in config if needed
# Edit the Redis configuration in docker-compose.yml

# Check system resources
docker stats

# Ensure sufficient disk space
df -h
```

---

### 4. Vector Database Issues

#### Problem: "Vector database connection failed"

**Symptoms**:

- "Cannot connect to ChromaDB"
- "Vector DB not available"
- Chunks not being stored

**Solutions**:

```bash
# Check if chroma_db directory exists
ls -la data/chroma_db

# Verify write permissions
touch data/chroma_db/test.txt
rm data/chroma_db/test.txt

# Clear corrupted database
rm -rf data/chroma_db
# Containers will recreate it on startup

# Check amount of free disk space (needs at least 1GB)
df -h data/

# Verify ChromaDB is working
docker-compose exec backend python -c "
from app.vector_store import vector_store_manager
stats = vector_store_manager.vector_store._get_stats_sync()
print(stats)
"
```

#### Problem: "Database file locked"

**Symptoms**:

- "Database is locked" error
- Multiple processes accessing database simultaneously

**Solutions**:

```bash
# Only one process should access database at a time

# Stop all containers
docker-compose down

# Remove lock files if they exist
rm -f data/chroma_db/*.db-lock

# Restart services
docker-compose up
```

---

### 5. Memory and Performance Issues

#### Problem: "Out of memory" or container crashes

**Symptoms**:

- Container stops unexpectedly
- Memory usage growing continuously
- Processes killed by OOMKiller

**Solutions**:

```bash
# Check memory usage
docker stats

# Increase Docker memory limit
# Edit docker-compose.yml and add:
# deploy:
#   resources:
#     limits:
#       memory: 4G

# Check for memory leaks in application
docker-compose logs backend | grep -i "memory"

# Reduce concurrent workers if needed
# Edit WORKER_MAX in .env

# Clear old containers and images
docker system prune
docker image prune -a
```

#### Problem: Slow response times

**Symptoms**:

- TTFT > 500ms
- High latency on queries
- Gradual slowdown over time

**Solutions**:

```bash
# Check system resources
docker stats

# Monitor logs for errors
docker-compose logs -f backend

# Reduce vector database size (if too large)
curl http://localhost:8000/stats

# Optimize query context window
# Lower context_window value = faster response

# Check network latency
# ping localhost
# Should be < 1ms

# Restart services to clear any memory issues
docker-compose restart

# Consider adding more resources to containers
```

---

### 6. WebSocket Connection Issues

#### Problem: "WebSocket connection failed"

**Symptoms**:

- Frontend cannot connect to backend
- "Connection refused" or "Cannot connect"
- Chat interface not working

**Solutions**:

```bash
# Verify backend is running
curl http://localhost:8000/health

# Check WebSocket endpoint availability
# Test with wscat (npm install -g wscat)
wscat -c ws://localhost:8000/ws/query

# Verify CORS settings in backend
# Check .env FRONTEND_URL and BACKEND_URL

# Check browser console for error messages
# Open DevTools (F12) and check Console tab

# Try direct connection
# From browser console:
ws = new WebSocket('ws://localhost:8000/ws/query')
ws.onopen = () => console.log('Connected')
ws.onerror = (e) => console.log('Error:', e)
```

#### Problem: "WebSocket closes immediately"

**Symptoms**:

- Connection opens then closes
- No error message
- Frontend shows "disconnected"

**Solutions**:

```bash
# Check backend logs for errors
docker-compose logs backend

# Verify query format is correct
# Must send valid JSON with query and context_window

# Check if OpenAI API is available
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# Increase backend timeout in docker-compose.yml
# Add environment variable: REQUEST_TIMEOUT=60
```

---

### 7. Document Upload Issues

#### Problem: "File upload fails"

**Symptoms**:

- Upload button does nothing
- 400/500 error responses
- "File is empty"

**Solutions**:

```bash
# Verify file exists and is readable
ls -la data/sample_document1.txt

# Test upload manually
curl -X POST -F "file=@data/sample_document1.txt" \
  http://localhost:8000/ingest

# Check file size
ls -lh data/sample_document1.txt

# If file too large (>50MB), split it
split -l 10000 large_file.txt part_

# Verify backend accepts uploads
# Check /ingest endpoint logs
docker-compose logs backend | grep ingest
```

#### Problem: "Document ingestion stuck"

**Symptoms**:

- Upload completes but document never appears in search
- Task status remains "processing" indefinitely
- Worker not processing

**Solutions**:

```bash
# Check worker is running
docker-compose ps worker

# View worker logs
docker-compose logs worker

# Check if document chunking failed
# Verify document content
head -20 data/sample_document1.txt

# Check Redis queue for pending tasks
docker-compose exec redis redis-cli LLEN ingestion_queue

# Manually process stuck items
docker-compose restart worker

# Monitor Redis for events
docker-compose exec redis redis-cli SUBSCRIBE document_chunked
```

---

### 8. Frontend Issues

#### Problem: "Frontend shows blank page"

**Symptoms**:

- White or blank screen
- No interface elements
- Browser console errors

**Solutions**:

```bash
# Check frontend container is running
docker-compose ps frontend

# View frontend logs
docker-compose logs frontend

# Verify frontend built correctly
docker-compose logs frontend | grep -i "vite\|error"

# Clear browser cache
# Ctrl+Shift+Delete (Chrome/Edge)
# Cmd+Shift+Delete (Safari)

# Force hard refresh
# Ctrl+Shift+R (most browsers)

# Check browser console for errors
# F12 -> Console tab
```

#### Problem: "Cannot connect to backend API"

**Symptoms**:

- Frontend loads but says "backend offline"
- Network errors in console
- Health check fails

**Solutions**:

```bash
# Verify .env has correct BACKEND_URL
cat .env | grep BACKEND_URL

# Check backend is responding
curl http://localhost:8000/health

# Check CORS configuration
# Browser console should show CORS error if misconfigured

# Verify frontend can reach backend
# From browser: fetch('http://localhost:8000/health')

# Update CORS in backend if needed
# Edit app/config.py settings
```

---

### 9. Application Startup Issues

#### Problem: "Services don't start with docker-compose up"

**Symptoms**:

- docker-compose up hangs
- Services exit immediately
- No clear error message

**Solutions**:

```bash
# Check docker-compose syntax
docker-compose config

# View detailed logs
docker-compose up (don't use -d)

# Increase startup time
timeout=120s in docker-compose.yml health check

# Check individual service health
docker-compose up redis
docker-compose up backend
docker-compose up worker

# Review docker-compose.yml for errors
cat docker-compose.yml
```

---

### 10. Database Connection Issues

#### Problem: "ChromaDB collections not accessible"

**Symptoms**:

- "Collection not found"
- Empty search results even after documents uploaded
- Database seems reset

**Solutions**:

```bash
# Check collection exists
docker-compose exec backend python -c "
from app.vector_store import vector_store_manager
store = vector_store_manager.vector_store
stats = store._get_stats_sync()
print('Collections:', stats)
"

# View all items in collection
docker-compose exec backend python -c "
from app.vector_store import vector_store_manager
store = vector_store_manager.vector_store
result = store.collection.get()
print(f'Total items: {len(result[\"ids\"])}')
"

# Reset collection if needed
rm -rf data/chroma_db/*
# Documents will need to be re-uploaded
```

---

## Debugging Techniques

### 1. Enable Verbose Logging

```bash
# Set LOG_LEVEL in .env
LOG_LEVEL=DEBUG

# View all logs
docker-compose logs -f

# Filter logs by service
docker-compose logs -f backend
docker-compose logs -f worker
```

### 2. Direct Container Access

```bash
# Open shell in container
docker-compose exec backend bash
docker-compose exec worker bash

# Run Python commands directly
docker-compose exec backend python -c "import app; print(app.__version__)"
```

### 3. Monitor Resource Usage

```bash
# Real-time resource monitoring
docker stats

# Detailed container inspect
docker-compose inspect backend
```

### 4. Network Debugging

```bash
# Browse network connectivity
docker network inspect rag-network

# Test DNS resolution
docker-compose exec backend apt-get install -y curl dnsutils
docker-compose exec backend nslookup redis
```

---

## Prevention Tips

1. **Always check logs first**: `docker-compose logs [service]`
2. **Verify configuration**: Review `.env` and `docker-compose.yml`
3. **Keep system resources adequate**: Monitor disk space and RAM
4. **Update dependencies regularly**: Keep Docker, Python, Node.js current
5. **Use health checks**: Verify services are healthy before proceeding
6. **Implement monitoring**: Use application logs for debugging
7. **Document custom changes**: Note any modifications to configurations
8. **Regular backups**: Backup vector database and important data
9. **Test before deployment**: Verify locally before production deployment
10. **Keep error logs**: Archive logs for troubleshooting

---

## Getting Help

If issues persist:

1. **Check logs thoroughly**:

   ```bash
   docker-compose logs > logs.txt
   ```

2. **Gather system information**:

   ```bash
   docker version
   docker-compose version
   uname -a
   ```

3. **Create minimal reproduction**: Test with sample documents

4. **Review error messages carefully**: Often contain specific solutions

5. **Check external services**: Verify OpenAI API, network connectivity

---

## Quick Reference

```bash
# Most common commands
docker-compose up -d              # Start all services
docker-compose down               # Stop all services
docker-compose logs -f            # View all logs
docker-compose ps                 # Check service status
docker-compose restart backend    # Restart specific service
docker-compose exec backend bash  # Access container shell
docker system prune               # Clean up unused resources
```
