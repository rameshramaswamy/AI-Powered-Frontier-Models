import httpx
import logging
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type
from nexus_realtime_bridge.src.core.config import settings

logger = logging.getLogger("ModelClient")

class AIModelClient:
    def __init__(self):
        self.url = settings.MODEL_SERVER_URL
        self.timeout = settings.MODEL_TIMEOUT_SEC

    # ENTERPRISE RESILIENCE: Retry 3 times with 50ms delay
    # Only retry on Network Errors (not on 400 Bad Request)
    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_fixed(0.05),
        retry=retry_if_exception_type(httpx.RequestError)
    )
    async def get_prediction(self, item_name: str) -> dict:
        payload = {"item": item_name}
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.url, 
                json=payload, 
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                if "recommendations" in data:
                    return {
                        "upsell": data["recommendations"][0],
                        # Default to 0.8 if confidence not returned by handler
                        "conf": data.get("confidence", 0.8) 
                    }
            
            # Log non-200 errors but don't crash (Circuit Breaker logic handled in main.py)
            logger.warning(f"⚠️ Model AI Error: {response.status_code}")
            return None

model_client = AIModelClient()