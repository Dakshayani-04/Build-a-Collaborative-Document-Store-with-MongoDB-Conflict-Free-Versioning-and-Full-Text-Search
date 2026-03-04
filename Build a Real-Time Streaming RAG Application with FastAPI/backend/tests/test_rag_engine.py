"""Tests for RAG engine"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.rag_engine import RAGEngine, EmbeddingService
from app.models import DocumentChunk, Citation


@pytest.mark.asyncio
async def test_embedding_service_initialization():
    """Test embedding service initialization"""
    service = EmbeddingService()
    assert service is not None
    assert service.model is not None


@pytest.mark.asyncio
async def test_rag_engine_initialization():
    """Test RAG engine initialization"""
    engine = RAGEngine()
    assert engine is not None
    assert engine.embedding_service is not None
    assert engine.vector_store is not None


@pytest.mark.asyncio
async def test_retrieve_context_empty():
    """Test context retrieval with no documents"""
    engine = RAGEngine()
    
    with patch.object(engine.embedding_service, 'generate_embedding_async', return_value=[0.1] * 1536):
        with patch.object(engine.vector_store, 'search', return_value=[]):
            chunks, citations = await engine.retrieve_context("test query")
            
            assert chunks == []
            assert citations == []


@pytest.mark.asyncio
async def test_build_context_prompt():
    """Test context prompt building"""
    engine = RAGEngine()
    
    chunks = [
        DocumentChunk(id="1", content="Content A", source="doc1.txt", score=0.9),
        DocumentChunk(id="2", content="Content B", source="doc2.txt", page=5, score=0.8)
    ]
    
    prompt = engine._build_context_prompt(chunks)
    
    assert "Content A" in prompt
    assert "Content B" in prompt
    assert "doc1.txt" in prompt
    assert "doc2.txt" in prompt


@pytest.mark.asyncio
async def test_rag_query_streaming():
    """Test RAG query streaming response"""
    engine = RAGEngine()
    
    chunks = [
        DocumentChunk(id="1", content="Test content", source="test.txt", score=0.9)
    ]
    citations = [
        Citation(source="test.txt", page=None, relevance_score=0.9)
    ]
    
    # Mock the LLM streaming
    mock_stream = AsyncMock()
    mock_stream.__aiter__ = MagicMock(return_value=[
        MagicMock(choices=[MagicMock(delta=MagicMock(content="Hello"))]),
        MagicMock(choices=[MagicMock(delta=MagicMock(content=" "))]),
        MagicMock(choices=[MagicMock(delta=MagicMock(content="World"))]),
    ])
    
    messages_collected = []
    async for message in engine.generate_streaming_response("test query", chunks, citations):
        messages_collected.append(message)
    
    # Should have token messages and citations
    assert len(messages_collected) > 0
    token_messages = [m for m in messages_collected if m["type"] == "token"]
    assert len(token_messages) > 0


def test_context_chunking():
    """Test document chunking logic"""
    engine = RAGEngine()
    
    long_text = "Test content. " * 200
    prompt = engine._build_context_prompt([
        DocumentChunk(id="1", content=long_text, source="test.txt", score=0.9)
    ])
    
    assert "Test content" in prompt
    assert len(prompt) > 0
