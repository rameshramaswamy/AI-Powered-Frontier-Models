import os
import sys
import subprocess
from datetime import datetime
import pandas as pd
from feast import FeatureStore

# Path setup
REPO_PATH = "nexus_mlops_pipeline/feast_repo/feature_repo"

def run_feast_apply():
    print("\n--- 1. Registering Features (Feast Apply) ---")
    # This compiles definitions.py into registry.db
    cmd = f"cd {REPO_PATH} && feast apply"
    subprocess.check_call(cmd, shell=True)
    print("✅ Features Registered.")

def run_feast_materialize():
    print("\n--- 2. Hydrating Online Store (Materialize) ---")
    # Moves data from Offline (Parquet) to Online (Redis)
    # We materialize from 10 days ago to now
    cmd = f"cd {REPO_PATH} && feast materialize-incremental {datetime.utcnow().isoformat()}"
    subprocess.check_call(cmd, shell=True)
    print("✅ Redis Hydrated with Features.")

def test_retrieval():
    print("\n--- 3. Testing Feature Retrieval ---")
    
    store = FeatureStore(repo_path=REPO_PATH)
    
    # Simulate Phase 4 Model asking: "Give me stats for a Burger to predict upselling"
    feature_vector = store.get_online_features(
        features=[
            "item_weekly_stats:avg_daily_sales",
            "item_weekly_stats:total_sales_7d",
            "item_weekly_stats:category"
        ],
        entity_rows=[
            {"item_id": "Burger"}
        ]
    ).to_dict()
    
    print("📲 Retrieved Vector from Redis:")
    print(feature_vector)
    
    if feature_vector["item_weekly_stats:total_sales_7d"][0] == 350:
        print("🎉 SUCCESS: Feature Store is serving correct data!")
    else:
        print("❌ FAILURE: Data mismatch.")

if __name__ == "__main__":
    # Ensure data exists
    import generate_feature_data
    generate_feature_data.generate_data()
    
    run_feast_apply()
    run_feast_materialize()
    test_retrieval()