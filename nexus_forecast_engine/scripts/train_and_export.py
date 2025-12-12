import sys
import os
import pandas as pd
import logging

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_forecast_engine.src.data.loader import DataLoader
from nexus_forecast_engine.src.features.transformer import FeatureEngineer
from nexus_forecast_engine.src.training.trainer import ForecastTrainer
from nexus_forecast_engine.src.inference.exporter import ModelExporter

logging.basicConfig(level=logging.INFO)

def run_pipeline():
    print("--- 🧠 Starting Phase 2: Training Pipeline ---")
    
    # 1. ETL (Extract, Transform)
    print("1. Loading Data...")
    loader = DataLoader()
    try:
        df = loader.fetch_training_data()
        if df.empty:
            print("⚠️ Using Mock Data for Training (DB Empty)")
            # Create richer mock data for training test
            dates = pd.date_range(start='2023-01-01', periods=100)
            df = pd.DataFrame({
                'date': dates,
                'item_id': ['B001'] * 100,
                'item_name': ['Burger'] * 100,
                # Simulate a pattern: 10 base + 5 on weekends + random noise
                'daily_quantity': [10 + (5 if d.dayofweek >= 5 else 0) + (d.day % 3) for d in dates]
            })
    except Exception:
        # Fallback for offline dev
        df = pd.DataFrame() 

    transformer = FeatureEngineer()
    df_transformed = transformer.fit_transform(df)
    
    # 2. Train
    print("\n2. Training Model (XGBoost)...")
    trainer = ForecastTrainer()
    model, feature_cols = trainer.train(df_transformed)
    
    # 3. Export
    print(f"\n3. Exporting to ONNX (Features: {len(feature_cols)})...")
    exporter = ModelExporter()
    output_path = "nexus_forecast_engine/artifacts/models/forecast_v1.onnx"
    exporter.export_to_onnx(model, feature_count=len(feature_cols), output_path=output_path)
    
    print("\n✅ Training & Export Complete.")
    print(f"   Artifact Location: {os.path.abspath(output_path)}")

if __name__ == "__main__":
    run_pipeline()