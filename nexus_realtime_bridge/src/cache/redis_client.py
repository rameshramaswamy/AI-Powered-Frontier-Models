import redis.asyncio as redis
import msgpack
from cachetools import TTLCache
from nexus_realtime_bridge.src.core.config import settings
import logging

logger = logging.getLogger(__name__)

class HybridCacheManager:
    def __init__(self):
        self.redis = None
        self.is_connected = False
        
        # OPTIMIZATION: L1 In-Memory Cache
        # Stores up to 1000 items for 10 seconds.
        # This absorbs 90% of traffic for popular items (e.g., "Burger")
        self.local_cache = TTLCache(maxsize=1000, ttl=10)

    async def connect(self):
        try:
            self.redis = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                socket_timeout=0.1,
                socket_connect_timeout=0.5,
                retry_on_timeout=False
            )
            await self.redis.ping()
            self.is_connected = True
            logger.info("✅ Hybrid Cache Connected (L1: Memory, L2: Redis)")
        except Exception as e:
            logger.error(f"❌ Redis Connection Failed: {e}")
            self.is_connected = False

    async def close(self):
        if self.redis:
            await self.redis.close()

    async def get_rule(self, item_name: str):
        """
        Strategy: L1 (Memory) -> L2 (Redis) -> None
        """
        # 1. Check L1 Cache (Microseconds)
        if item_name in self.local_cache:
            return self.local_cache[item_name]

        # 2. Check L2 Redis (Milliseconds)
        if not self.is_connected:
            return None 

        try:
            key = f"rules:{item_name}"
            val = await self.redis.get(key)
            
            if val:
                decoded = msgpack.unpackb(val)
                # Populate L1 Cache for next time
                self.local_cache[item_name] = decoded
                return decoded
            return None
            
        except Exception:
            return None

cache = HybridCacheManager()