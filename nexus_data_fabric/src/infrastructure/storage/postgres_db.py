from sqlalchemy import create_engine, text
from src.core.config import settings

class PostgresManager:
    def __init__(self):
        self.engine = create_engine(settings.pg_dsn)

    def verify_connection(self):
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                print(f"✅ PostgreSQL Connection Successful: {result.fetchone()}")
        except Exception as e:
            print(f"❌ PostgreSQL Connection Failed: {e}")