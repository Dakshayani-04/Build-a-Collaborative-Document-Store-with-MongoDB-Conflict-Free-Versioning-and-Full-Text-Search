"""RAG engine for processing queries and generating responses"""
import logging
import time
from typing import AsyncGenerator, List, Optional
from datetime import datetime
import json
import asyncio
from openai import AsyncOpenAI, OpenAI

from .config import settings
from .models import DocumentChunk, Citation, TokenMessage, CitationMessage, ErrorMessage
from .vector_store import vector_store_manager

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating embeddings"""
    
    def __init__(self):
        """Initialize the embedding service"""
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.EMBEDDING_MODEL
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text"""
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            return None
    
    async def generate_embedding_async(self, text: str) -> Optional[List[float]]:
        """Generate embedding asynchronously"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.generate_embedding, text)


class RAGEngine:
    """Main RAG engine for query processing and response generation"""
    
    def __init__(self):
        """Initialize RAG engine"""
        self.embedding_service = EmbeddingService()
        self.vector_store = vector_store_manager.vector_store
        self.llm_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.llm_model = settings.OPENAI_MODEL
    
    async def retrieve_context(
        self,
        query: str,
        top_k: int = 5
    ) -> tuple[List[DocumentChunk], List[Citation]]:
        """
        Retrieve relevant document chunks and citations for a query
        
        Args:
            query: User query
            top_k: Number of documents to retrieve
            
        Returns:
            Tuple of (chunks, citations)
        """
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding_async(query)
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return [], []
            
            # Search vector store
            chunks = await self.vector_store.search(query_embedding, top_k=top_k)
            
            # Extract citations
            citations = [
                Citation(
                    source=chunk.source,
                    page=chunk.page,
                    relevance_score=chunk.score
                )
                for chunk in chunks
            ]
            
            return chunks, citations
        except Exception as e:
            logger.error(f"Error retrieving context: {str(e)}")
            return [], []
    
    def _build_context_prompt(self, chunks: List[DocumentChunk]) -> str:
        """Build context prompt from retrieved chunks"""
        if not chunks:
            return ""
        
        context_parts = ["Based on the following documents:\n"]
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(
                f"\n[Document {i} - {chunk.source}{'(Page ' + str(chunk.page) + ')' if chunk.page else ''}]:\n{chunk.content}"
            )
        
        return "\n".join(context_parts)
    
    async def generate_streaming_response(
        self,
        query: str,
        context_chunks: List[DocumentChunk],
        citations: List[Citation]
    ) -> AsyncGenerator[dict, None]:
        """
        Generate streaming response with citations
        
        Args:
            query: User query
            context_chunks: Retrieved document chunks
            citations: Citation information
            
        Returns:
            Async generator yielding response messages
        """
        start_time = time.time()
        first_token_sent = False
        tokens_generated = 0
        sent_citations = set()
        
        try:
            # Build context
            context = self._build_context_prompt(context_chunks)
            
            # Build system prompt
            system_prompt = """You are a helpful AI assistant that answers questions based on provided documents. 
Always cite your sources when providing information. 
Format citations inline using this format: [Citation: source_name, page X] or [Citation: source_name] if page is not available.
Be concise and accurate in your responses."""
            
            # Build user message
            user_message = f"""Context:\n{context}\n\nQuestion: {query}

Please answer the question based on the provided context. If the context doesn't contain relevant information, say so explicitly."""
            
            # Create streaming completion
            stream = await self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                stream=True,
                temperature=0.7,
                max_tokens=1000
            )
            
            # Process stream
            response_text = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    token = chunk.choices[0].delta.content
                    response_text += token
                    tokens_generated += 1
                    
                    # Send token message
                    yield {
                        "type": "token",
                        "payload": token
                    }
                    
                    # Check for citations in the response
                    if "[Citation:" in response_text and not first_token_sent:
                        first_token_sent = True
                        ttft = time.time() - start_time
                        logger.info(f"Time to first token: {ttft:.3f}s")
                        
                        # Extract and send any new citations detected
                        for citation in citations:
                            citation_key = f"{citation.source}_{citation.page}"
                            if citation_key not in sent_citations:
                                sent_citations.add(citation_key)
                                yield {
                                    "type": "citation",
                                    "payload": citation.model_dump()
                                }
                    elif not first_token_sent:
                        first_token_sent = True
                        ttft = time.time() - start_time
                        logger.info(f"Time to first token: {ttft:.3f}s")
            
            # Send any remaining citations
            for citation in citations:
                citation_key = f"{citation.source}_{citation.page}"
                if citation_key not in sent_citations:
                    sent_citations.add(citation_key)
                    yield {
                        "type": "citation",
                        "payload": citation.model_dump()
                    }
            
            # Send completion status
            duration = time.time() - start_time
            yield {
                "type": "status",
                "payload": f"Response generated in {duration:.2f}s ({tokens_generated} tokens)"
            }
            
        except Exception as e:
            logger.error(f"Error generating streaming response: {str(e)}")
            yield {
                "type": "error",
                "payload": f"Error generating response: {str(e)}"
            }
    
    async def query(
        self,
        query: str,
        context_window: int = 5
    ) -> AsyncGenerator[dict, None]:
        """
        Process a query end-to-end and yield streaming response
        
        Args:
            query: User query
            context_window: Number of contexts to retrieve
            
        Returns:
            Async generator yielding response messages
        """
        try:
            # Retrieve context
            chunks, citations = await self.retrieve_context(query, top_k=context_window)
            
            if not chunks:
                logger.warning(f"No relevant documents found for query: {query}")
                yield {
                    "type": "status",
                    "payload": "No relevant documents found. Generating response based on general knowledge."
                }
            
            # Generate streaming response
            async for message in self.generate_streaming_response(query, chunks, citations):
                yield message
        
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            yield {
                "type": "error",
                "payload": f"Error processing query: {str(e)}"
            }


# Global RAG engine instance
rag_engine = RAGEngine()
