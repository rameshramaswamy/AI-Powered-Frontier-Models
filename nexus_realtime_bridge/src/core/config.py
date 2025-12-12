from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Nexus Real-Time Bridge"
    ENV: str = "development"
    
    # Redis Config
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # AI Config
    # In Docker, this will be "http://recsys:8080/predictions/recsys"
    MODEL_SERVER_URL: str = "http://localhost:8080/predictions/recsys"
    MODEL_TIMEOUT_SEC: float = 0.2 # 200ms Strict Timeout

    class Config:
        env_file = ".env"

settings = Settings()