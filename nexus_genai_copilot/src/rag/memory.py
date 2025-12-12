import redis
import json
from nexus_genai_copilot.src.core.config import settings
import logging

logger = logging.getLogger(__name__)

class ChatMemory:
    def __init__(self):
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True
        )

    def add_turn(self, session_id: str, user_query: str, ai_response: str):
        """Saves the interaction to history."""
        key = f"chat_history:{session_id}"
        turn = {"user": user_query, "ai": ai_response}
        
        # Push to list (Right Push)
        self.redis.rpush(key, json.dumps(turn))
        
        # Trim to last 5 turns to keep context relevant and cheap
        self.redis.ltrim(key, -5, -1)
        
        # Reset TTL
        self.redis.expire(key, settings.SESSION_TTL)

    def get_history(self, session_id: str) -> list[dict]:
        """Retrieves structured history."""
        key = f"chat_history:{session_id}"
        raw_turns = self.redis.lrange(key, 0, -1)
        return [json.loads(turn) for turn in raw_turns]