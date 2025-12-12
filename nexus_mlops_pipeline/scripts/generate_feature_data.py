import pandas as pd
import os
from datetime import datetime, timedelta

def generate_data():
    print("--- 🏭 Generating MLOps Feature Data ---")
    
    # Create dummy historical data for the Feature Store
    # Imagine this data coming from ClickHouse (Phase 1)
    
    timestamps = [datetime.utcnow() - timedelta(days=i) for i in range(10)]
    
    data = []
    for ts in timestamps:
        data.append({
            "item_id": "Burger",
            "event_timestamp": ts,
            "created": ts,
            "avg_daily_sales": 50.5,
            "total_sales_7d": 350,
            "category": "Main"
        })
        data.append({
            "item_id": "Fries",
            "event_timestamp": ts,
            "created": ts,
            "avg_daily_sales": 120.0,
            "total_sales_7d": 840,
            "category": "Side"
        })

    df = pd.DataFrame(data)
    
    # Save to the location defined in definitions.py
    output_path = "nexus_mlops_pipeline/feast_repo/feature_repo/data/item_stats.parquet"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_parquet(output_path)
    
    print(f"✅ Generated {len(df)} rows of feature data at {output_path}")

if __name__ == "__main__":
    generate_data()