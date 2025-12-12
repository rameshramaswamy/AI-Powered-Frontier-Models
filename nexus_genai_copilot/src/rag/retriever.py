from qdrant_client import QdrantClient, models
from flashrank import Ranker, RerankRequest
from nexus_genai_copilot.src.core.config import settings
from nexus_genai_copilot.src.ingestion.embedder import TextEmbedder
import logging

logger = logging.getLogger(__name__)

class EnterpriseRetriever:
    def __init__(self):
        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.embedder = TextEmbedder()
        self.collection = settings.COLLECTION_NAME
        
        # OPTIMIZATION: Initialize Re-Ranker (Nano model, runs fast on CPU)
        # Filters out irrelevant vector matches.
        self.ranker = Ranker(model_name="ms-marco-TinyBERT-L-2-v2", cache_dir="/tmp")

    def search(self, query: str, top_k: int = 3, role_filter: str = None) -> list[str]:
        """
        1. Retrieval: Fetch Top-10 via Vector Search.
        2. Filter: Apply Metadata filters (Role based).
        3. Re-Ranking: Sort by true relevance using Cross-Encoder.
        """
        # 1. Embed Query
        query_vector = self.embedder.embed_documents([query])[0]

        # 2. Build Filter (OPTIMIZATION: Metadata Scoping)
        query_filter = None
        if role_filter:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="role", # Assumes we ingest with this metadata
                        match=models.MatchValue(value=role_filter)
                    )
                ]
            )

        # 3. Fetch Candidates (Fetch more than we need: Top 15)
        try:
            results = self.client.search(
                collection_name=self.collection,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=15 
            )
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

        if not results:
            return []

        # 4. Prepare for Re-Ranking
        passages = []
        for res in results:
            if res.payload and "text" in res.payload:
                passages.append({
                    "id": res.id,
                    "text": res.payload["text"],
                    "meta": res.payload
                })

        # 5. OPTIMIZATION: Re-Rank Candidates
        # FlashRank re-scores (Query <-> Text) pairs directly
        rerank_request = RerankRequest(query=query, passages=passages)
        ranked_results = self.ranker.rank(rerank_request)

        # 6. Return Top K
        final_chunks = [res["text"] for res in ranked_results[:top_k]]
        return final_chunks