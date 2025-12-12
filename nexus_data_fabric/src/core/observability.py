import logging
import sys
from pythonjsonlogger import jsonlogger
from prometheus_client import Counter, Histogram, start_http_server

# 1. Metrics Definition
METRICS_PORT = 8000

# Counters
ORDER_PROCESSED_COUNT = Counter('pos_orders_processed_total', 'Total POS orders processed')
ORDER_FAILED_COUNT = Counter('pos_orders_failed_total', 'Total POS orders failed processing')
DLQ_MESSAGES_COUNT = Counter('pos_dlq_messages_total', 'Messages sent to Dead Letter Queue')

# Histograms (Latency)
DB_INSERT_LATENCY = Histogram('db_insert_latency_seconds', 'Time spent inserting into DB buckets')

# 2. Structured Logger Setup
def get_logger(name: str):
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        # JSON Formatter ensures logs are parsable by Datadog/ELK
        formatter = jsonlogger.JsonFormatter(
            '%(asctime)s %(name)s %(levelname)s %(message)s %(trace_id)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    
    return logger

def start_metrics_server():
    """Exposes Prometheus metrics on a separate thread/port."""
    try:
        start_http_server(METRICS_PORT)
        print(f"📡 Metrics Server running on port {METRICS_PORT}")
    except Exception as e:
        print(f"⚠️ Failed to start metrics server: {e}")