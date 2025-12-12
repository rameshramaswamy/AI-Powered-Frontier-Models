import pandas as pd
import numpy as np
import os
import sys

# Path setup
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_mlops_pipeline.src.monitoring.drift_detector import ModelMonitor

ARTIFACTS = "nexus_mlops_pipeline/artifacts"

def generate_datasets():
    print("--- 1. Generating Synthetic Data ---")
    os.makedirs(ARTIFACTS, exist_ok=True)
    
    # Baseline (Normal Operations)
    baseline_df = pd.DataFrame({
        'item_id': ['Burger'] * 100,
        'lag_7': np.random.normal(50, 5, 100), # Normal distribution around 50
        'month': [1] * 100,
        'day_of_week': np.random.randint(0, 7, 100),
        'is_weekend': np.random.randint(0, 2, 100),
        'daily_quantity': np.random.normal(55, 5, 100)
    })
    baseline_path = f"{ARTIFACTS}/baseline.parquet"
    baseline_df.to_parquet(baseline_path)
    
    # Current (Drifted Operations - Sales doubled!)
    current_df = pd.DataFrame({
        'item_id': ['Burger'] * 100,
        'lag_7': np.random.normal(100, 10, 100), # DRIFT: Mean shifted to 100
        'month': [1] * 100,
        'day_of_week': np.random.randint(0, 7, 100),
        'is_weekend': np.random.randint(0, 2, 100),
        'daily_quantity': np.random.normal(110, 10, 100)
    })
    current_path = f"{ARTIFACTS}/train_data.parquet" # Acting as the 'newly extracted' data
    current_df.to_parquet(current_path)
    
    print(f"✅ Generated Baseline ({baseline_path}) and Drifted Current ({current_path})")
    return baseline_path, current_path

def run_test():
    print("\n--- 2. Running Drift Monitor ---")
    ref_path, curr_path = generate_datasets()
    
    monitor = ModelMonitor(output_dir=f"{ARTIFACTS}/reports")
    summary = monitor.run_drift_check(ref_path, curr_path)
    
    print("\n--- 3. Results ---")
    print(f"Drift Detected: {summary['drift_detected']}")
    print(f"Drift Share: {summary['drifted_features_share']}")
    
    if summary['drift_detected']:
        print("🎉 SUCCESS: Drift correctly identified!")
        print(f"📄 Check the report at: {summary['report_path']}")
    else:
        print("❌ FAILURE: Drift was not detected (Check sensitivity or data generation).")

if __name__ == "__main__":
    run_test()