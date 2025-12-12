import sys
import os
import pandas as pd
from datetime import datetime, timedelta
from tenacity import retry, stop_after_attempt, wait_fixed

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from nexus_forecast_engine.src.core.observability import get_logger # Reusing Phase 1 logger
from nexus_forecast_engine.src.data.loader import DataLoader
from nexus_forecast_engine.src.inference.predictor import OptimizedPredictor
from nexus_forecast_engine.src.reporting.pdf_generator import PrepListGenerator

logger = get_logger("DailyForecastJob")

class DailyJob:
    def __init__(self):
        self.loader = DataLoader()
        self.model_path = "nexus_forecast_engine/artifacts/models/forecast_v1.onnx"
        self.report_dir = "nexus_forecast_engine/artifacts/reports"

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(10))
    def fetch_data(self, date):
        """Retries data fetching 3 times if DB is flaky."""
        logger.info(f"🔍 Attempting to fetch context for {date}")
        return self.loader.fetch_inference_context(date)

    def run(self):
        try:
            logger.info("🚀 Starting Daily Forecasting Job")
            
            # 1. Setup Dates
            target_date = pd.Timestamp.now() + timedelta(days=1)
            
            # 2. Fetch with Retry
            context_df = self.fetch_data(target_date)
            
            if context_df.empty:
                logger.warning("⚠️ No data available for inference context. Aborting safely.")
                # In enterprise, we might send a Slack alert here
                return

            # 3. Predict
            if not os.path.exists(self.model_path):
                logger.critical(f"❌ Model artifact missing at {self.model_path}. Cannot predict.")
                sys.exit(1) # Exit with error code for K8s restart

            predictor = OptimizedPredictor(self.model_path)
            predictions = predictor.predict(context_df, target_date)
            
            logger.info(f"🧠 Generated predictions for {len(predictions)} items")

            # 4. Generate Report
            filename = f"{self.report_dir}/PrepList_{target_date.strftime('%Y-%m-%d')}.pdf"
            reporter = PrepListGenerator()
            reporter.create_report(predictions, target_date.strftime('%Y-%m-%d'), filename)

            # 5. OPTIMIZATION: Save to DB (Digital Output)
            self.loader.save_forecasts(predictions, target_date, version="onnx_v1_int8")  
                      
            logger.info(f"✅ Job Complete. Report: {filename}")
            
        except Exception as e:
            logger.exception(f"🔥 Job Failed: {e}")
            sys.exit(1) # Non-zero exit code ensures K8s marks job as failed

if __name__ == "__main__":
    job = DailyJob()
    job.run()