import sys
import os
import pandas as pd

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_forecast_engine.src.data.loader import DataLoader
from nexus_forecast_engine.src.features.transformer import FeatureEngineer

def run_check():
    print("--- 🧠 Starting Forecast Data Check ---")
    
    # 1. Load Data
    print("1. Fetching data from ClickHouse...")
    loader = DataLoader()
    try:
        df = loader.fetch_training_data()
        if df.empty:
            print("⚠️ DataFrame is empty! (Did you run Phase 1 Ingestion?)")
            # Create dummy data for testing if DB is empty
            print("   -> Creating Mock Data for validation...")
            df = pd.DataFrame({
                'date': pd.date_range(start='2023-01-01', periods=14),
                'item_id': ['B001'] * 14,
                'item_name': ['Burger'] * 14,
                'daily_quantity': [10, 12, 11, 15, 40, 45, 10, 11, 13, 10, 16, 42, 48, 12]
            })
        else:
            print(f"✅ Loaded {len(df)} rows.")
            print(df.head(2))
            
    except Exception as e:
        print(f"❌ DB Connection Error: {e}")
        return

    # 2. Transform Data
    print("\n2. Applying Feature Engineering...")
    transformer = FeatureEngineer()
    df_transformed = transformer.fit_transform(df)
    
    print(f"✅ Transformed Data Shape: {df_transformed.shape}")
    print("   -> Columns:", df_transformed.columns.tolist())
    print("   -> Sample Row:")
    print(df_transformed.iloc[-1][['date', 'item_name', 'daily_quantity', 'lag_7', 'is_weekend']])

    print("\n✅ Phase 2 Iteration 1 Complete: Data Pipeline is working.")

if __name__ == "__main__":
    run_check()