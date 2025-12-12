import pandas as pd
import json
import os
import logging
from evidently.report import Report
from evidently.metric_preset import DataDriftPreset
from evidently.pipeline.column_mapping import ColumnMapping

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DriftDetector")

class ModelMonitor:
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def run_drift_check(self, reference_path: str, current_path: str) -> dict:
        """
        Compares reference data (training baseline) vs current data (new batch).
        Returns a dict summary of drift.
        """
        logger.info("🔍 Loading datasets for drift detection...")
        
        # 1. Load Data
        try:
            ref_df = pd.read_parquet(reference_path)
            curr_df = pd.read_parquet(current_path)
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            raise e

        # 2. Define Schema Mapping
        # Evidently needs to know which cols are numbers vs categories
        col_mapping = ColumnMapping()
        # Automate numeric column detection or define explicitly
        # For our Phase 2 data:
        col_mapping.numerical_features = ['lag_7', 'month', 'day_of_week'] 
        col_mapping.categorical_features = ['item_id', 'is_weekend']
        col_mapping.target = 'daily_quantity' 

        # 3. Run Analysis
        logger.info("📊 Running Statistical Tests (KS-Test / Chi-Square)...")
        report = Report(metrics=[
            DataDriftPreset(), 
        ])
        
        report.run(reference_data=ref_df, current_data=curr_df, column_mapping=col_mapping)

        # 4. Save Artifacts
        # HTML Report (For Humans)
        html_path = os.path.join(self.output_dir, "drift_report.html")
        report.save_html(html_path)
        
        # JSON Summary (For Machines/Airflow)
        json_str = report.json()
        result = json.loads(json_str)
        
        logger.info(f"✅ Report saved to {html_path}")
        
        # 5. Extract Key Metrics
        # "dataset_drift" is a boolean: True if >50% of columns drifted
        drift_share = result['metrics'][0]['result']['drift_share']
        dataset_drift = result['metrics'][0]['result']['dataset_drift']
        
        summary = {
            "drift_detected": dataset_drift,
            "drifted_features_share": drift_share,
            "report_path": html_path
        }
        
        logger.info(f"📈 Drift Summary: {summary}")
        return summary