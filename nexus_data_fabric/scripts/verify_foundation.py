import sys
import os
import time

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.schemas.order import PosOrder, OrderItem
from src.infrastructure.messaging.producer import OrderProducer
from src.infrastructure.storage.postgres_db import PostgresManager

def run_testbed():
    print("--- 🏗️ Starting Phase 1 Verification ---")

    # 1. Test Postgres Connection
    pg = PostgresManager()
    pg.verify_connection()

    # 2. Create Dummy Data
    print("\n--- 🛒 Generating Dummy Order ---")
    dummy_order = PosOrder(
        location_id="NYC-001",
        total_amount=45.50,
        items=[
            OrderItem(item_id="101", name="Cheeseburger", quantity=2, unit_price=15.00),
            OrderItem(item_id="202", name="Coke", quantity=2, unit_price=3.50),
            OrderItem(item_id="303", name="Fries", quantity=1, unit_price=8.50)
        ]
    )
    print(f"Order ID: {dummy_order.order_id}")

    # 3. Send to Kafka
    print("\n--- 📨 Sending to Kafka Event Bus ---")
    kafka_producer = OrderProducer()
    kafka_producer.send_order(dummy_order.to_json())

    print("\n--- ✅ Phase 1 Verification Complete ---")
    print("Infrastructure is live. Data is flowing from Application -> Kafka.")

if __name__ == "__main__":
    run_testbed()