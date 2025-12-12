from qdrant_client import QdrantClient
from qdrant_client.http import models
from nexus_genai_copilot.src.core.config import settings
from nexus_genai_copilot.src.ingestion.loader import DocumentLoader
from nexus_genai_copilot.src.ingestion.embedder import TextEmbedder
import logging
import uuid

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

class KnowledgeIndexer:
    def __init__(self):
        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.loader = DocumentLoader()
        self.embedder = TextEmbedder()
        self.collection = settings.COLLECTION_NAME

    def _init_collection(self):
        """Creates the collection if it doesn't exist."""
        try:
            self.client.get_collection(self.collection)
            logger.info(f"✅ Collection '{self.collection}' exists.")
        except Exception:
            logger.info(f"⚙️ Creating collection '{self.collection}'...")
            self.client.recreate_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(
                    size=settings.EMBEDDING_DIM, # 384 for MiniLM
                    distance=models.Distance.COSINE
                )
            )

    def ingest_file(self, file_path: str):
        self._init_collection()
        
        # 1. Load & Chunk
        logger.info(f"📄 Processing {file_path}...")
        chunks = self.loader.load_pdf(file_path)
        if not chunks:
            logger.warning("No text extracted.")
            return

        texts = [c["text"] for c in chunks]
        
        # 2. Embed
        logger.info(f"🧠 Generating embeddings for {len(texts)} chunks...")
        vectors = self.embedder.embed_documents(texts)
        
        # 3. Upload to Qdrant
        points = []
        for i, vector in enumerate(vectors):
            points.append(models.PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=chunks[i] # Store the text alongside the vector
            ))

        # Batch Upload
        self.client.upsert(
            collection_name=self.collection,
            points=points
        )
        logger.info(f"✅ Successfully indexed {len(points)} chunks into Qdrant.")