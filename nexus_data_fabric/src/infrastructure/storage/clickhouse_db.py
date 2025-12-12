import clickhouse_connect
import time
import threading
from src.core.config import settings
from src.core.observability import get_logger
import logging

logger = logging.getLogger(__name__)

class ClickHouseManager:
    def __init__(self, batch_size=100, flush_interval=5):
        self.client = clickhouse_connect.get_client(
            host=settings.CH_HOST, 
            port=settings.CH_PORT
        )
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.buffer = []
        self.last_flush_time = time.time()
        self.lock = threading.Lock() # Thread-safe for periodic flushing

    def init_schema(self):
        """Creates the necessary tables if they don't exist."""
        # We use ReplacingMergeTree to handle duplicates if needed, or just MergeTree for logs
        sql_create = """
        CREATE TABLE IF NOT EXISTS pos_orders_stream (
            timestamp DateTime,
            order_id String,
            location_id String,
            total_amount Float32,
            item_ids Array(String),
            item_names Array(String),
            item_quantities Array(UInt16),
            item_prices Array(Float32)
        ) ENGINE = MergeTree()
        ORDER BY (location_id, timestamp)
        """
        try:
            self.client.command(sql_create)
            logger.info("✅ ClickHouse Schema Initialized.")
        except Exception as e:
            logger.error(f"❌ ClickHouse Init Failed: {e}")

    def insert_order(self, order_data: dict):
        """Adds order to buffer and flushes if limit reached."""
        # Flatten logic
        item_ids = [i['item_id'] for i in order_data['items']]
        item_names = [i['name'] for i in order_data['items']]
        item_quantities = [i['quantity'] for i in order_data['items']]
        item_prices = [i['unit_price'] for i in order_data['items']]

        row = [
            order_data['timestamp'],
            order_data['order_id'],
            order_data['location_id'],
            order_data['total_amount'],
            item_ids,
            item_names,
            item_quantities,
            item_prices
        ]

        with self.lock:
            self.buffer.append(row)
            
            # Check conditions to flush
            current_time = time.time()
            if len(self.buffer) >= self.batch_size or (current_time - self.last_flush_time) >= self.flush_interval:
                self.flush()

    def flush(self):
        """Writes buffered data to ClickHouse in one go."""
        if not self.buffer:
            return

        try:
            logger.info(f"🌊 Flushing {len(self.buffer)} records to ClickHouse...")
            self.client.insert(
                'pos_orders_stream', 
                self.buffer, 
                column_names=['timestamp', 'order_id', 'location_id', 'total_amount', 'item_ids', 'item_names', 'item_quantities', 'item_prices']
            )
            self.buffer = [] # Clear buffer
            self.last_flush_time = time.time()
        except Exception as e:
            logger.error(f"❌ Batch Insert Failed: {e}")
            # In a real enterprise scenario, we would dump this buffer to a file/DLQ to avoid data loss