import clickhouse_connect
import redis
import pandas as pd
import logging
import sys
import msgpack
from tenacity import retry, stop_after_attempt, wait_exponential
from nexus_realtime_bridge.src.core.config import settings

# Enterprise Logging
logger = logging.getLogger("CacheWarmer")
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')

class EnterpriseCacheWarmer:
    def __init__(self):
        # Redis Connection (Sync for the Warmer Job)
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST, 
            port=settings.REDIS_PORT, 
            db=settings.REDIS_DB
        )
        # ClickHouse Connection (Assumes running in docker network)
        self.ch_host = "clickhouse" if settings.ENV == "production" else "localhost"
        self.ch_port = 8123

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def fetch_rules(self):
        """Retries DB connection automatically on failure."""
        logger.info(f"🔌 Connecting to Data Warehouse at {self.ch_host}...")
        client = clickhouse_connect.get_client(host=self.ch_host, port=self.ch_port)
        
        query = """
        SELECT 
            base_item,
            associated_item,
            frequency
        FROM (
            SELECT 
                t1.item_name as base_item,
                t2.item_name as associated_item,
                count(*) as frequency
            FROM pos_orders_stream t1
            ARRAY JOIN item_names as base_item
            ARRAY JOIN item_names as associated_item
            WHERE base_item != associated_item
            GROUP BY base_item, associated_item
            HAVING frequency >= 3
            ORDER BY base_item, frequency DESC
        )
        LIMIT 1 BY base_item
        """
        return client.query_df(query)

    def run(self):
        try:
            logger.info("🚀 Starting Cache Warming Job")
            
            # 1. Acquire Lock (Prevent concurrent warmers)
            lock = self.redis_client.lock("warmer_lock", timeout=300)
            if not lock.acquire(blocking=False):
                logger.warning("⚠️ Another warmer is running. Exiting.")
                return

            try:
                # 2. Fetch Data
                df = self.fetch_rules()
                if df.empty:
                    logger.warning("⚠️ No association rules found.")
                    return

                # 3. Pipeline Write (Atomic & Fast)
                logger.info(f"🔥 Caching {len(df)} rules (using MsgPack)...")
                pipe = self.redis_client.pipeline()
                
                for _, row in df.iterrows():
                    key = f"rules:{row['base_item']}"
                    # Optimization: Use MsgPack for binary serialization (smaller/faster than JSON)
                    data = {
                        "upsell": row['associated_item'],
                        "conf": float(row['frequency']) # Mock confidence score
                    }
                    val = msgpack.packb(data)
                    pipe.set(key, val, ex=86400) # 24hr TTL
                
                pipe.execute()
                logger.info("✅ Cache Warming Successful.")
                
            finally:
                lock.release()

        except Exception as e:
            logger.critical(f"🔥 Warmer Failed: {e}")
            sys.exit(1) # Exit with error code for K8s to track failure

if __name__ == "__main__":
    job = EnterpriseCacheWarmer()
    job.run()