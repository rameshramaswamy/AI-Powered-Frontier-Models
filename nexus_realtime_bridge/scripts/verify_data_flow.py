import sys
import os
import requests
import time
import clickhouse_connect
import pandas as pd
from datetime import datetime

# Config
API_URL = "http://localhost:8080/recommend"
CH_HOST = "localhost"
CH_PORT = 8123

def seed_clickhouse_history():
    """Injects a pattern into ClickHouse: Pizza is ALWAYS bought with Soda."""
    print("--- 1. Seeding ClickHouse with 'Pizza + Soda' Pattern ---")
    client = clickhouse_connect.get_client(host=CH_HOST, port=CH_PORT)
    
    # Create Table if Phase 1 didn't run
    client.command("""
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
    """)

    # Insert 50 orders of Pizza + Soda
    data = []
    for i in range(50):
        data.append([
            datetime.now(), f"ord_{i}", "LOC_1", 25.0,
            ["100", "200"], ["Pizza", "Soda"], [1, 1], [15.0, 5.0]
        ])
    
    client.insert('pos_orders_stream', data, column_names=[
        'timestamp', 'order_id', 'location_id', 'total_amount', 
        'item_ids', 'item_names', 'item_quantities', 'item_prices'
    ])
    print("✅ ClickHouse Seeded.")

def run_warmer():
    print("\n--- 2. Running Cache Warmer ---")
    # Execute the warmer script as a subprocess or import logic
    from nexus_realtime_bridge.src.services.cache_warmer import CacheWarmer
    warmer = CacheWarmer()
    df = warmer.fetch_top_associations()
    print(f"   -> Found Rules:\n{df}")
    warmer.push_to_redis(df)

def check_api():
    print("\n--- 3. Verifying Real-Time API ---")
    # Ask: "I have Pizza, what do you suggest?"
    payload = {"cart_items": ["Pizza"], "location_id": "LOC_1"}
    
    try:
        response = requests.post(API_URL, json=payload)
        data = response.json()
        print(f"Response: {data}")
        
        if data['upsell_item'] == 'Soda':
            print("🎉 SUCCESS: API suggested 'Soda' based on ClickHouse history!")
        else:
            print(f"❌ FAILURE: Expected 'Soda', got '{data.get('upsell_item')}'")
            
    except Exception as e:
        print(f"❌ API Request Failed: {e}")

if __name__ == "__main__":
    # Ensure sys path can find the module
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
    
    try:
        seed_clickhouse_history()
        run_warmer()
        # Give Redis a split second to sync if needed
        time.sleep(0.5)
        check_api()
    except Exception as e:
        print(f"Test Failed: {e}")
        print("Tip: Ensure Phase 1 Infrastructure (ClickHouse) and Phase 3 Infrastructure (Redis/API) are both running.")x``