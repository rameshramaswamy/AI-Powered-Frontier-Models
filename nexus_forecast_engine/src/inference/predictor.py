import onnxruntime as ort
import numpy as np
import pandas as pd
import logging
import os

logger = logging.getLogger(__name__)

class OptimizedPredictor:
    def __init__(self, model_path: str):
        self.model_path = model_path
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found at {model_path}")
            
        self.session = self._load_optimized_session()

    def _load_optimized_session(self):
        try:
            # ENTERPRISE OPTIMIZATION: Session Options
            sess_options = ort.SessionOptions()
            
            # 1. Graph Optimization Level: ENABLE_ALL (Basic + Extended + Layout)
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            
            # 2. Execution Mode: Sequential (Faster for small batch sizes typical in daily prep)
            sess_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            
            # 3. Log Severity (Suppress verbose warnings)
            sess_options.log_severity_level = 3

            logger.info(f"⚡ Loading ONNX model with ORT_ENABLE_ALL optimizations...")
            session = ort.InferenceSession(self.model_path, sess_options)
            return session
            
        except Exception as e:
            logger.error(f"❌ Failed to init ONNX session: {e}")
            raise e
        
    def predict(self, context_df: pd.DataFrame, target_date: pd.Timestamp) -> pd.DataFrame:
        if context_df.empty: return pd.DataFrame()

        df = context_df.copy()
        df['day_of_week'] = target_date.dayofweek
        df['month'] = target_date.month
        df['is_weekend'] = 1 if target_date.dayofweek >= 5 else 0
        df['item_id_code'] = df['item_id'].astype('category').cat.codes
        df['lag_7'] = df['lag_7'].fillna(0)
        # NEW: Add Holiday Feature dynamically
        import holidays
        us_holidays = holidays.US()
        df['is_holiday'] = 1 if target_date in us_holidays else 0   
         
        feature_cols = ['day_of_week', 'month', 'is_weekend', 'item_id_code', 'lag_7']
        input_data = df[feature_cols].values.astype(np.float32)
        
        # Run Inference
        input_name = self.session.get_inputs()[0].name
        predictions = self.session.run(None, {input_name: input_data})[0]
        
        df['predicted_qty'] = np.ceil(predictions).astype(int)
        # Safety: No negative predictions
        df['predicted_qty'] = df['predicted_qty'].clip(lower=0)
        
        return df[['item_id', 'item_name', 'predicted_qty']]