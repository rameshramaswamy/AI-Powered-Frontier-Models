from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Nexus GenAI Copilot"
    
    # Vector DB
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    COLLECTION_NAME: str = "restaurant_knowledge_base"
    
    # LLM (vLLM)
    VLLM_HOST: str = "localhost"
    VLLM_PORT: int = 8000
    USE_MOCK_LLM: bool = False 

    # Embedding
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIM: int = 384
    
    # ENTERPRISE: Conversation Memory (Redis)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 1 # DB 1 for Chat (DB 0 was used in Phase 3 for Cache)
    SESSION_TTL: int = 3600 # 1 Hour memory

    class Config:
        env_file = ".env"

settings = Settings()