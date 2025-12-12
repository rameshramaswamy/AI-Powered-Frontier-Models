import sys
import os
from qdrant_client import QdrantClient
from qdrant_client.http import models

# Path fix
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_genai_copilot.src.core.config import settings

def check_qdrant():
    print(f"--- 📡 Checking Vector Database ({settings.QDRANT_HOST}) ---")
    try:
        client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        collections = client.get_collections()
        print(f"✅ Qdrant Connection Successful!")
        print(f"   Existing Collections: {[c.name for c in collections.collections]}")
        
        # Test creating a dummy collection
        test_col = "infra_test"
        client.recreate_collection(
            collection_name=test_col,
            vectors_config=models.VectorParams(size=4, distance=models.Distance.COSINE),
        )
        print(f"✅ Successfully created test collection '{test_col}'")
        
        # Clean up
        client.delete_collection(test_col)
        print("✅ Cleanup successful.")
        
    except Exception as e:
        print(f"❌ Qdrant Check Failed: {e}")
        print("Tip: Run 'docker-compose up -d' in deploy/docker/")

if __name__ == "__main__":
    check_qdrant()