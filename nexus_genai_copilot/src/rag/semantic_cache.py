from qdrant_client import QdrantClient, models
from nexus_genai_copilot.src.core.config import settings
from nexus_genai_copilot.src.ingestion.embedder import TextEmbedder
import logging
import uuid

logger = logging.getLogger(__name__)

class SemanticCache:
    def __init__(self):
        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.embedder = TextEmbedder()
        self.collection_name = "semantic_cache"
        self._init_collection()

    def _init_collection(self):
        try:
            self.client.get_collection(self.collection_name)
        except Exception:
            logger.info("⚙️ Initializing Semantic Cache Collection...")
            self.client.recreate_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=settings.EMBEDDING_DIM,
                    distance=models.Distance.COSINE
                )
            )

    def check_cache(self, query: str, threshold: float = 0.95) -> str:
        """
        Returns cached answer if query is semantically identical to a previous one.
        """
        vector = self.embedder.embed_documents([query])[0]
        
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=vector,
            limit=1
        )
        
        if results:
            match = results[0]
            if match.score >= threshold:
                logger.info(f"⚡ Semantic Cache HIT (Score: {match.score:.4f})")
                return match.payload["answer"]
        
        return None

    def store_response(self, query: str, answer: str):
        """
        Saves the Query-Answer pair for future lookup.
        """
        vector = self.embedder.embed_documents([query])[0]
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=[
                models.PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload={"query": query, "answer": answer}
                )
            ]
        )