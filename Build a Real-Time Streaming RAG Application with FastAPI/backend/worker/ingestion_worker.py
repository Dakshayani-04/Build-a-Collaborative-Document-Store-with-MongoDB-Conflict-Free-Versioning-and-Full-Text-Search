"""Background worker for document ingestion and processing"""
import asyncio
import json
import logging
from typing import List
import redis.asyncio as redis
from datetime import datetime
import uuid

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Process and index documents for RAG system"""
    
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    
    @staticmethod
    def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[dict]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to chunk
            chunk_size: Size of each chunk
            overlap: Overlap between chunks
            
        Returns:
            List of chunks with metadata
        """
        chunks = []
        if not text:
            return chunks
        
        # Clean text
        text = text.replace('\x00', '')
        
        step = chunk_size - overlap
        for i in range(0, len(text), step):
            chunk = text[i:i + chunk_size]
            if chunk.strip():
                chunks.append({
                    "content": chunk,
                    "start": i,
                    "end": min(i + chunk_size, len(text))
                })
        
        return chunks
    
    @staticmethod
    def extract_filename(full_path: str) -> str:
        """Extract filename from full path"""
        return full_path.split('/')[-1].split('\\')[-1]


class IngestionWorker:
    """Worker that processes ingestion tasks from Redis queue"""
    
    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379, redis_db: int = 0):
        """Initialize worker"""
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_db = redis_db
        self.redis_client = None
        self.queue_name = "ingestion_queue"
        self.processor = DocumentProcessor()
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}",
                encoding="utf8",
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Connected to Redis")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            return False
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Disconnected from Redis")
    
    async def process_task(self, task_data: dict) -> bool:
        """
        Process a single ingestion task
        
        Args:
            task_data: Task data from queue
            
        Returns:
            bool: Success status
        """
        task_id = task_data.get("task_id", str(uuid.uuid4()))
        filename = task_data.get("filename", "unknown")
        
        try:
            logger.info(f"Processing task {task_id}: {filename}")
            
            # Update status
            await self.redis_client.set(
                f"task_status:{task_id}",
                "processing",
                ex=3600  # 1 hour expiry
            )
            
            # Extract content
            content = task_data.get("content", "")
            if not content:
                logger.warning(f"Empty content for task {task_id}")
                await self.redis_client.set(f"task_status:{task_id}", "failed")
                return False
            
            # Chunk the document
            logger.info(f"Chunking document {filename}")
            chunks = self.processor.chunk_text(content)
            
            if not chunks:
                logger.warning(f"No chunks generated for {filename}")
                await self.redis_client.set(f"task_status:{task_id}", "completed")
                return True
            
            # Prepare chunks for embedding and storage
            chunk_list = []
            for i, chunk in enumerate(chunks):
                chunk_dict = {
                    "id": f"{task_id}_{i}",
                    "content": chunk["content"],
                    "source": filename,
                    "page": None,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                }
                chunk_list.append(chunk_dict)
            
            # Store chunks in Redis for processing by main worker
            # This allows the main application to pick up chunks for embedding
            await self.redis_client.hset(
                f"document_chunks:{task_id}",
                mapping={"chunks": json.dumps(chunk_list)}
            )
            
            # Publish event for embedding service
            await self.redis_client.publish(
                "document_chunked",
                json.dumps({
                    "task_id": task_id,
                    "filename": filename,
                    "chunk_count": len(chunks),
                    "timestamp": datetime.now().isoformat()
                })
            )
            
            logger.info(f"Successfully processed {filename}: {len(chunks)} chunks")
            
            # Update status to completed
            await self.redis_client.set(f"task_status:{task_id}", "completed")
            
            return True
        
        except Exception as e:
            logger.error(f"Error processing task {task_id}: {str(e)}")
            await self.redis_client.set(f"task_status:{task_id}", "failed")
            return False
    
    async def run(self):
        """Run the worker loop"""
        logger.info("Starting ingestion worker...")
        
        # Connect to Redis
        if not await self.connect():
            logger.error("Cannot start worker without Redis connection")
            return
        
        try:
            while True:
                try:
                    # Wait for tasks (blocking pop with timeout)
                    task_json = await asyncio.wait_for(
                        asyncio.to_thread(
                            lambda: self.redis_client.blpop(self.queue_name, timeout=5)
                        ),
                        timeout=6
                    )
                    
                    if task_json:
                        # Parse task
                        task_data = json.loads(task_json[1])
                        
                        # Process task
                        await self.process_task(task_data)
                
                except asyncio.TimeoutError:
                    # No task available, continue waiting
                    continue
                except Exception as e:
                    logger.error(f"Error in worker loop: {str(e)}")
                    await asyncio.sleep(5)  # Wait before retry
        
        except KeyboardInterrupt:
            logger.info("Worker interrupted")
        finally:
            await self.disconnect()


class EmbeddingProcessor:
    """Process chunks and generate embeddings"""
    
    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379):
        """Initialize embedding processor"""
        from openai import OpenAI
        from app.config import settings
        
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_client = None
        self.llm_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.embedding_model = settings.EMBEDDING_MODEL
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                f"redis://{self.redis_host}:{self.redis_port}/0",
                encoding="utf8",
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Embedding processor connected to Redis")
            return True
        except Exception as e:
            logger.error(f"Failed to connect: {str(e)}")
            return False
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.close()
    
    def generate_embedding(self, text: str) -> list:
        """Generate embedding for text"""
        response = self.llm_client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    async def process_chunks(self, task_id: str, chunks: list, filename: str) -> bool:
        """
        Process and embed document chunks
        
        Args:
            task_id: Task ID
            chunks: List of chunks
            filename: Source filename
            
        Returns:
            Success status
        """
        try:
            from app.vector_store import vector_store_manager
            
            logger.info(f"Generating embeddings for {len(chunks)} chunks")
            
            # Generate embeddings
            chunk_data = []
            embeddings = []
            
            for i, chunk in enumerate(chunks):
                try:
                    embedding = await asyncio.to_thread(
                        self.generate_embedding,
                        chunk["content"]
                    )
                    embeddings.append(embedding)
                    chunk_data.append({
                        "content": chunk["content"],
                        "source": filename,
                        "page": chunk.get("page")
                    })
                except Exception as e:
                    logger.error(f"Error embedding chunk {i}: {str(e)}")
            
            if not embeddings:
                logger.warning("No embeddings generated")
                return False
            
            # Store in vector database
            vector_store = vector_store_manager.vector_store
            success = await vector_store.add_documents(chunk_data, embeddings)
            
            if success:
                logger.info(f"Successfully stored {len(embeddings)} embeddings")
                # Update task status
                await self.redis_client.set(f"task_status:{task_id}", "indexed")
            
            return success
        
        except Exception as e:
            logger.error(f"Error processing chunks: {str(e)}")
            return False
    
    async def run(self):
        """Run embedding processor"""
        logger.info("Starting embedding processor...")
        
        if not await self.connect():
            return
        
        try:
            # Create pubsub connection for chunk events
            pubsub = self.redis_client.pubsub()
            await pubsub.subscribe("document_chunked")
            
            logger.info("Waiting for chunk events...")
            
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        event_data = json.loads(message["data"])
                        task_id = event_data["task_id"]
                        filename = event_data["filename"]
                        
                        logger.info(f"Processing chunks for {filename}")
                        
                        # Get chunks
                        chunks_json = await self.redis_client.hget(f"document_chunks:{task_id}", "chunks")
                        if chunks_json:
                            chunks = json.loads(chunks_json)
                            await self.process_chunks(task_id, chunks, filename)
                    
                    except Exception as e:
                        logger.error(f"Error processing event: {str(e)}")
        
        finally:
            await pubsub.unsubscribe("document_chunked")
            await self.disconnect()


async def main():
    """Main entry point"""
    # Create worker and embedding processor
    from app.config import settings
    
    worker = IngestionWorker(
        redis_host=settings.REDIS_HOST,
        redis_port=settings.REDIS_PORT,
        redis_db=settings.REDIS_DB
    )
    
    # Run worker
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
