import pandas as pd
import numpy as np
import holidays

class FeatureEngineer:
    def __init__(self, country_code='US'):
        # Initialize Holiday Cache
        self.country_holidays = holidays.Country(country_code)

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Creates time-series features:
        - Day of Week (0=Mon, 6=Sun)
        - Is Weekend
        - Lag Features (What was sold 7 days ago?)
        """
        df = df.copy()
        
        # 1. Time Features
        df['date'] = pd.to_datetime(df['date'])
        df['day_of_week'] = df['date'].dt.dayofweek
        df['month'] = df['date'].dt.month
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        
        df['is_holiday'] = df['date'].apply(lambda x: 1 if x in self.country_holidays else 0).astype(int)

        # 2. Encoding Item IDs (Simple Label Encoding for MVP)
        # In Prod, use an Embedding layer or Target Encoding
        df['item_id_code'] = df['item_id'].astype('category').cat.codes
        
        # 3. Lag Features (Crucial for forecasting)
        # We need to ensure we shift by group (item_id)
        # Shift 7 days (Weekly seasonality)
        # 4. Handle Lags (if they exist in columns)
        if 'daily_quantity' in df.columns:
            # Only creating lags during Training, not Inference (Inference gets lag from DB)
            df['lag_7'] = df.groupby('item_id')['daily_quantity'].shift(7)
            df = df.dropna()
        
        return df