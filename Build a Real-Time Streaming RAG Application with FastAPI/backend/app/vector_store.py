"""Vector database management and operations"""
import logging
import json
from typing import List, Optional, Dict, Tuple
from datetime import datetime
import chromadb
from chromadb.config import Settings as ChromaSettings
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .config import settings
from .models import DocumentChunk

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages vector database operations for document storage and retrieval"""
    
    def __init__(self, db_path: str = None, collection_name: str = None):
        """Initialize vector store with ChromaDB"""
        self.db_path = db_path or settings.VECTOR_DB_PATH
        self.collection_name = collection_name or settings.VECTOR_DB_NAME
        self.executor = ThreadPoolExecutor(max_workers=3)
        
        # Initialize ChromaDB
        chroma_settings = ChromaSettings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=self.db_path,
            anonymized_telemetry=False,
        )
        
        self.client = chromadb.Client(settings=chroma_settings)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        logger.info(f"Vector store initialized at {self.db_path}")
    
    async def add_documents(
        self, 
        chunks: List[Dict[str, any]], 
        embeddings: List[List[float]]
    ) -> bool:
        """
        Add document chunks to the vector store
        
        Args:
            chunks: List of document chunks with metadata
            embeddings: Corresponding embeddings for each chunk
            
        Returns:
            bool: Success status
        """
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor,
                self._add_documents_sync,
                chunks,
                embeddings
            )
            return result
        except Exception as e:
            logger.error(f"Error adding documents to vector store: {str(e)}")
            return False
    
    def _add_documents_sync(self, chunks: List[Dict], embeddings: List[List[float]]) -> bool:
        """Synchronous wrapper for adding documents"""
        try:
            ids = []
            documents = []
            metadatas = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{chunk['source']}_{i}"
                ids.append(chunk_id)
                documents.append(chunk['content'])
                metadatas.append({
                    'source': chunk['source'],
                    'page': str(chunk.get('page', 'unknown')),
                    'added_at': datetime.now().isoformat()
                })
            
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Added {len(chunks)} chunks to vector store")
            return True
        except Exception as e:
            logger.error(f"Error in _add_documents_sync: {str(e)}")
            return False
    
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[DocumentChunk]:
        """
        Search for relevant document chunks using embedding similarity
        
        Args:
            query_embedding: Embedding vector of the query
            top_k: Number of top results to return
            
        Returns:
            List[DocumentChunk]: List of relevant chunks
        """
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                self.executor,
                self._search_sync,
                query_embedding,
                top_k
            )
            return results
        except Exception as e:
            logger.error(f"Error searching vector store: {str(e)}")
            return []
    
    def _search_sync(self, query_embedding: List[float], top_k: int) -> List[DocumentChunk]:
        """Synchronous wrapper for search"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            chunks = []
            if results['ids'] and len(results['ids']) > 0:
                for i, chunk_id in enumerate(results['ids'][0]):
                    metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                    distance = results['distances'][0][i] if results['distances'] else 0
                    
                    # Convert distance to similarity score (cosine similarity)
                    similarity_score = 1 - distance
                    
                    chunk = DocumentChunk(
                        id=chunk_id,
                        content=results['documents'][0][i] if results['documents'] else "",
                        source=metadata.get('source', 'unknown'),
                        page=int(metadata.get('page', 0)) if metadata.get('page', '0').isdigit() else None,
                        score=similarity_score
                    )
                    chunks.append(chunk)
            
            return chunks
        except Exception as e:
            logger.error(f"Error in _search_sync: {str(e)}")
            return []
    
    async def delete_by_source(self, source: str) -> bool:
        """Delete all chunks from a specific source"""
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor,
                self._delete_by_source_sync,
                source
            )
            return result
        except Exception as e:
            logger.error(f"Error deleting documents: {str(e)}")
            return False
    
    def _delete_by_source_sync(self, source: str) -> bool:
        """Synchronous wrapper for delete"""
        try:
            results = self.collection.get(where={"source": source})
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks from source {source}")
            return True
        except Exception as e:
            logger.error(f"Error in _delete_by_source_sync: {str(e)}")
            return False
    
    async def get_collection_stats(self) -> Dict:
        """Get statistics about the collection"""
        try:
            loop = asyncio.get_event_loop()
            stats = await loop.run_in_executor(
                self.executor,
                self._get_stats_sync
            )
            return stats
        except Exception as e:
            logger.error(f"Error getting collection stats: {str(e)}")
            return {}
    
    def _get_stats_sync(self) -> Dict:
        """Synchronous wrapper for getting stats"""
        try:
            count = self.collection.count()
            return {
                'total_chunks': count,
                'collection_name': self.collection_name,
                'db_path': self.db_path
            }
        except Exception as e:
            logger.error(f"Error in _get_stats_sync: {str(e)}")
            return {}


class VectorStoreManager:
    """Manager for vector store operations"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.store = VectorStore()
        return cls._instance
    
    @property
    def vector_store(self) -> VectorStore:
        """Get the vector store instance"""
        return self.store


# Global instance
vector_store_manager = VectorStoreManager()
