from datetime import datetime
import clickhouse_connect
import pandas as pd
from nexus_forecast_engine.src.core.config import settings
import logging

logger = logging.getLogger(__name__)
class DataLoader:
    def __init__(self):
        self.client = clickhouse_connect.get_client(
            host=settings.CH_HOST, 
            port=settings.CH_PORT
        )
        self._init_storage()

    def _init_storage(self):
        """Creates the Forecast History table if not exists."""
        query = """
        CREATE TABLE IF NOT EXISTS forecast_history (
            target_date Date,
            prediction_run_at DateTime DEFAULT now(),
            item_id String,
            predicted_quantity UInt32,
            model_version String
        ) ENGINE = MergeTree()
        ORDER BY (target_date, item_id)
        """
        try:
            self.client.command(query)
        except Exception as e:
            logger.warning(f"Could not init forecast table: {e}")

    def fetch_training_data(self, days_back: int = 365) -> pd.DataFrame:
        """
        Optimization: Calculate LAG features inside the Database (SQL Pushdown).
        This reduces data transfer and Python memory usage.
        """
        query = f"""
        SELECT 
            date,
            item_id,
            item_name,
            daily_quantity,
            -- SQL Window Function for Lag
            -- (Note: In ClickHouse, we might need a self-join or 'any' if not using latest version, 
            --  but standard SQL window functions are supported in recent versions)
            any(daily_quantity) OVER (PARTITION BY item_id ORDER BY date ROWS BETWEEN 7 PRECEDING AND 7 PRECEDING) as lag_7
        FROM (
            SELECT 
                toDate(timestamp) as date,
                item_id,
                item_name,
                sum(quantity) as daily_quantity
            FROM pos_orders_stream
            ARRAY JOIN item_ids as item_id, item_names as item_name, item_quantities as quantity
            WHERE timestamp >= now() - INTERVAL {days_back + 7} DAY -- Fetch extra days for lag calc
            GROUP BY date, item_id, item_name
        )
        ORDER BY date, item_id
        """
        try:
            df = self.client.query_df(query)
            # Drop rows where lag_7 is NaN (first 7 days)
            df = df.dropna(subset=['lag_7'])
            return df
        except Exception:
            # Fallback if CH version is old or empty
            return pd.DataFrame()

    def fetch_inference_context(self, target_date: pd.Timestamp) -> pd.DataFrame:
        # (This method remains the same as it was already optimized for specific lookup)
        # Re-paste the method from Iteration 3 here if replacing whole file
        from datetime import timedelta
        lag_date = target_date - timedelta(days=7)
        date_str = lag_date.strftime('%Y-%m-%d')
        
        query = f"""
        SELECT 
            item_id,
            item_name,
            sum(quantity) as lag_7
        FROM pos_orders_stream
        ARRAY JOIN item_ids as item_id, item_names as item_name, item_quantities as quantity
        WHERE toDate(timestamp) = '{date_str}'
        GROUP BY item_id, item_name
        """
        df = self.client.query_df(query)
        if df.empty:
            return pd.DataFrame(columns=['item_id', 'item_name', 'lag_7'])
        return df
    
    def save_forecasts(self, predictions: pd.DataFrame, target_date: pd.Timestamp, version: str = "v1"):
        """
        OPTIMIZATION: Saves predictions to DB for accuracy tracking.
        """
        if predictions.empty: return

        # Prepare DataFrame for ClickHouse
        # Schema: target_date, prediction_run_at, item_id, predicted_quantity, model_version
        
        # Create upload batch
        batch_df = pd.DataFrame({
            'target_date': [target_date.date()] * len(predictions),
            'prediction_run_at': [datetime.now()] * len(predictions),
            'item_id': predictions['item_id'],
            'predicted_quantity': predictions['predicted_qty'],
            'model_version': [version] * len(predictions)
        })

        try:
            self.client.insert_df('forecast_history', batch_df)
            logger.info(f"💾 Saved {len(batch_df)} predictions to ClickHouse history.")
        except Exception as e:
            logger.error(f"❌ Failed to save forecast history: {e}")