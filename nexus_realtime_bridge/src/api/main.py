from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator
import logging
import time

from nexus_realtime_bridge.src.cache.redis_client import cache
from nexus_realtime_bridge.src.services.model_client import model_client

# Logger
logging.basicConfig(level=logging.INFO)
base_logger  = logging.getLogger("RealTimeAPI")

class CorrelationLogger(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        return f"[{self.extra.get('request_id', 'init')}] {msg}", kwargs


# Lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    await cache.connect()
    yield
    await cache.close()

app = FastAPI(title="Nexus Real-Time Bridge", lifespan=lifespan, default_response_class=ORJSONResponse)

# -- Observability: Prometheus --
# Exposes /metrics endpoint for Grafana
Instrumentator().instrument(app).expose(app)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "unknown")
    start_time = time.perf_counter()
    
    # Process request
    response = await call_next(request)
    
    process_time = time.perf_counter() - start_time
    
    # Inject ID and Timing into Response Headers (for POS debugging)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(process_time)
    
    return response
# -- Schemas --
class RecommendationRequest(BaseModel):
    cart_items: list[str]
    location_id: str

class RecommendationResponse(BaseModel):
    upsell_item: str
    confidence: float
    source: str 

# -- Endpoints --
@app.post("/recommend", response_model=RecommendationResponse)
async def get_recommendation(payload: RecommendationRequest, request: Request):
    # Contextual Logger
    req_id = request.headers.get("X-Request-ID", "internal")
    logger = CorrelationLogger(base_logger, {'request_id': req_id})
    if not payload.cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")
        
    last_item = payload.cart_items[-1]
    
    # 1. Circuit Breaker / Cache Lookup
    cached_data = await cache.get_rule(last_item)
    
    if cached_data:
        # Cache Hit (The fast path)
        return RecommendationResponse(
            upsell_item=cached_data['upsell'],
            confidence=cached_data.get('conf', 0.9),
            source="cache_hit"
        )

    # 2. Tier 2: Real-Time AI (TorchServe) - < 200ms
    # We only go here if cache missed.
    ai_result = await model_client.get_prediction(last_item)
    if ai_result:
        # OPTIONAL: Write this back to Redis here (Read-Repair)
        # await cache.set_rule(last_item, ai_result) 
        return RecommendationResponse(
            upsell_item=ai_result['upsell'],
            confidence=ai_result['conf'],
            source="ai_inference"
        )    
    # 2. Fallback (The resilient path)
    return RecommendationResponse(
        upsell_item="Daily Special",
        confidence=0.1,
        source="fallback"
    )

@app.get("/health")
async def health():
    """K8s Liveness Probe"""
    if not cache.is_connected:
        # Return 200 but with warning status, don't crash the pod yet
        return {"status": "degraded", "redis": "disconnected"}
    return {"status": "healthy"}