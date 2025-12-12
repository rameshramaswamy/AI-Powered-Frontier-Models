import sys
import os
import time
import threading
import uuid
import logging
from datetime import datetime

# Path setup
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.schemas.order import PosOrder, OrderItem
from src.infrastructure.messaging.producer import OrderProducer
from src.infrastructure.messaging.consumer import DataIngestionWorker
from src.infrastructure.storage.postgres_models import OrderModel
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from src.core.config import settings

def run_consumer_thread(worker):
    worker.start()

def verify_data_flow():
    print("--- 🔄 Starting Full Integration Test ---")
    
    # 1. Start Consumer in Background Thread
    worker = DataIngestionWorker()
    t = threading.Thread(target=run_consumer_thread, args=(worker,), daemon=True)
    t.start()
    print("✅ Consumer Thread Started (Listening to Kafka...)")
    time.sleep(2) # Give it a sec to connect

    # 2. Generate Unique Order
    unique_id = str(uuid.uuid4())
    print(f"\n--- 🛒 Sending Order ID: {unique_id} ---")
    
    order = PosOrder(
        order_id=unique_id,
        location_id="TEST-LOC-01",
        timestamp=datetime.utcnow(),
        total_amount=99.99,
        items=[
            OrderItem(item_id="B001", name="Truffle Burger", quantity=1, unit_price=20.00),
            OrderItem(item_id="D002", name="Craft IPA", quantity=2, unit_price=8.00)
        ]
    )

    producer = OrderProducer()
    producer.send_order(order.to_json())
    print("✅ Message Sent to Kafka.")

    # 3. Wait for processing
    print("⏳ Waiting 5 seconds for Ingestion...")
    time.sleep(5)

    # 4. Verify PostgreSQL
    print("\n--- 🔍 Verifying PostgreSQL ---")
    engine = create_engine(settings.pg_dsn)
    with Session(engine) as session:
        result = session.scalar(select(OrderModel).where(OrderModel.order_id == unique_id))
        if result:
            print(f"✅ FOUND in Postgres: Order {result.order_id} | Total: ${result.total_amount}")
        else:
            print(f"❌ NOT FOUND in Postgres.")

    # 5. Verify ClickHouse
    print("\n--- 🔍 Verifying ClickHouse ---")
    try:
        import clickhouse_connect
        client = clickhouse_connect.get_client(host=settings.CH_HOST, port=settings.CH_PORT)
        result = client.query(f"SELECT order_id, total_amount FROM pos_orders_stream WHERE order_id = '{unique_id}'")
        if result.row_count > 0:
            print(f"✅ FOUND in ClickHouse: {result.result_rows[0]}")
        else:
            print(f"❌ NOT FOUND in ClickHouse.")
    except Exception as e:
        print(f"❌ ClickHouse Verification Error: {e}")

    # Cleanup
    worker.is_running = False
    print("\n✅ Test Complete.")

if __name__ == "__main__":
    verify_data_flow()