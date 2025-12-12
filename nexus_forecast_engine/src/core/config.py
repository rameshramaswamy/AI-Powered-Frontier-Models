from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    CH_HOST: str = "localhost"
    CH_PORT: int = 8123
    MLFLOW_TRACKING_URI: str = "sqlite:///mlflow.db"
    
    class Config:
        env_file = ".env"

settings = Settings()