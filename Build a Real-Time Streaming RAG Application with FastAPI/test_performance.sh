#!/bin/bash
# Performance testing script

echo "=========================================="
echo "RAG Application - Performance Testing"
echo "=========================================="
echo ""

# Test 1: Health Check
echo "[Test 1] Health Check Endpoint"
time curl -s http://localhost:8000/health | python -m json.tool
echo ""

# Test 2: API Response Time
echo "[Test 2] API Response Time"
echo "Measuring response time for /stats endpoint..."
time curl -s http://localhost:8000/stats | python -m json.tool
echo ""

# Test 3: Document Upload Speed
echo "[Test 3] Document Upload Speed"
if [ -f "data/sample_document1.txt" ]; then
    echo "Uploading sample document..."
    time curl -s -X POST -F "file=@data/sample_document1.txt" \
        http://localhost:8000/ingest | python -m json.tool
fi
echo ""

# Test 4: WebSocket Connection Test
echo "[Test 4] WebSocket Connection Test"
echo "Testing WebSocket query endpoint..."
python3 << 'EOF'
import asyncio
import websockets
import json
import time

async def test_websocket():
    uri = "ws://localhost:8000/ws/query"
    try:
        start = time.time()
        async with websockets.connect(uri) as websocket:
            connect_time = time.time() - start
            print(f"Connection time: {connect_time*1000:.2f}ms")
            
            query_start = time.time()
            await websocket.send(json.dumps({
                "query": "What is machine learning?",
                "context_window": 5
            }))
            
            token_time = None
            token_count = 0
            
            while True:
                try:
                    msg = await asyncio.wait_for(websocket.recv(), timeout=30)
                    data = json.loads(msg)
                    
                    if data["type"] == "token" and token_time is None:
                        token_time = time.time() - query_start
                        print(f"Time to first token: {token_time*1000:.2f}ms")
                    
                    if data["type"] == "token":
                        token_count += 1
                    elif data["type"] == "status":
                        total_time = time.time() - query_start
                        print(f"Total response time: {total_time:.2f}s")
                        print(f"Tokens received: {token_count}")
                        break
                except asyncio.TimeoutError:
                    print("Timeout waiting for response")
                    break
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(test_websocket())
EOF

echo ""
echo "=========================================="
echo "Performance testing complete!"
echo "=========================================="
