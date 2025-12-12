from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App Config
    APP_NAME: str = "Nexus Data Fabric"
    ENV: str = "development"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_ORDERS: str = "pos.orders.v1"

    # Postgres
    PG_USER: str = "admin"
    PG_PASSWORD: str = "adminpassword"
    PG_HOST: str = "localhost"
    PG_PORT: str = "5432"
    PG_DB: str = "pos_core_db"

    # ClickHouse
    CH_HOST: str = "localhost"
    CH_PORT: int = 8123

    @property
    def pg_dsn(self):
        return f"postgresql://{self.PG_USER}:{self.PG_PASSWORD}@{self.PG_HOST}:{self.PG_PORT}/{self.PG_DB}"

    class Config:
        env_file = ".env"

settings = Settings()