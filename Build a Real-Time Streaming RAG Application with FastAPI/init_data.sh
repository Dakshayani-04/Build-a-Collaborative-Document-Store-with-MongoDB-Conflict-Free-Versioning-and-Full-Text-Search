#!/bin/bash
# Script to initialize sample data and test the RAG application

set -e

echo "=========================================="
echo "RAG Application - Sample Data & Test"
echo "=========================================="
echo ""

# Check if backend is running
echo "Checking if backend is available..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null; then
        echo "✓ Backend is ready"
        break
    fi
    echo "Waiting for backend... ($i/30)"
    sleep 1
    if [ $i -eq 30 ]; then
        echo "✗ Backend failed to start"
        exit 1
    fi
done

echo ""
echo "Uploading sample documents..."

# Upload documents
for doc in data/sample_document*.txt; do
    if [ -f "$doc" ]; then
        echo "Uploading: $doc"
        response=$(curl -s -X POST -F "file=@$doc" http://localhost:8000/ingest)
        echo "Response: $response"
        echo ""
        
        # Give time for processing
        sleep 2
    fi
done

echo "=========================================="
echo "Sample data uploaded!"
echo "=========================================="
echo ""
echo "✓ You can now:"
echo "  1. Open http://localhost:3000 in your browser"
echo "  2. Upload more documents"
echo "  3. Query the knowledge base"
echo ""
echo "Example queries:"
echo "  - What is machine learning?"
echo "  - Tell me about cloud computing"
echo "  - Explain Docker and containerization"
echo "  - What are the benefits of cloud services?"
echo ""
