from sentence_transformers import SentenceTransformer
from nexus_genai_copilot.src.core.config import settings
import logging

logger = logging.getLogger(__name__)

class TextEmbedder:
    def __init__(self):
        logger.info(f"🧠 Loading Embedding Model: {settings.EMBEDDING_MODEL}...")
        # This downloads the model to ~/.cache/torch first time
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Converts a list of strings into a list of vector embeddings.
        """
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()