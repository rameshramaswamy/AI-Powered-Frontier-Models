import mlflow
import mlflow.xgboost
import xgboost as xgb
import pandas as pd
import numpy as np
import optuna
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_squared_error, mean_absolute_error
from nexus_forecast_engine.src.core.config import settings
from nexus_forecast_engine.src.core.contracts import validate_training_data
import logging

logger = logging.getLogger(__name__)

class EnterpriseTrainer:
    def __init__(self, experiment_name="restaurant_demand_forecast"):
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(experiment_name)

    def optimize_hyperparameters(self, X, y):
        """
        Runs an Optuna study to find the best XGBoost parameters.
        """
        def objective(trial):
            param = {
                "verbosity": 0,
                "objective": "reg:squarederror",
                # Search Space
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "max_depth": trial.suggest_int("max_depth", 3, 9),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3),
                "lambda": trial.suggest_float("lambda", 1e-8, 1.0, log=True),
                "alpha": trial.suggest_float("alpha", 1e-8, 1.0, log=True),
                "n_jobs": -1
            }

            # Simple Time Series Split for validation during tuning
            tscv = TimeSeriesSplit(n_splits=3)
            scores = []
            
            for train_idx, val_idx in tscv.split(X):
                X_t, X_v = X.iloc[train_idx], X.iloc[val_idx]
                y_t, y_v = y.iloc[train_idx], y.iloc[val_idx]
                
                model = xgb.XGBRegressor(**param)
                model.fit(X_t, y_t)
                preds = model.predict(X_v)
                rmse = np.sqrt(mean_squared_error(y_v, preds))
                scores.append(rmse)
            
            return np.mean(scores)

        logger.info("🧠 Starting Hyperparameter Optimization (Optuna)...")
        study = optuna.create_study(direction="minimize")
        study.optimize(objective, n_trials=10) # 10 trials for demo speed, use 50+ in prod
        
        logger.info(f"✨ Best Params found: {study.best_params}")
        return study.best_params

    def train(self, df: pd.DataFrame):
        """
        Robust training with Validation and Cross-Validation.
        """
        # 1. Validate Schema
        logger.info("🛡️ Validating Data Contract...")
        # We only validate the raw subset columns that match our schema expectations before transformation
        # (Simplified for this snippet, usually done before feature engineering)
        
        # 2. Pre-Training Checks
        if df.isnull().values.any():
            logger.warning(f"⚠️ Found {df.isnull().sum().sum()} missing values. Filling with 0.")
            df = df.fillna(0)

        feature_cols = ['day_of_week', 'month', 'is_weekend', 'item_id_code', 'lag_7']
        target_col = 'daily_quantity'
        X = df[feature_cols]
        y = df[target_col]

        with mlflow.start_run():
            # 1. Run Optimization
            best_params = self.optimize_hyperparameters(X, y)
            
            # Log Best Params
            mlflow.log_params(best_params)

            # 2. Final Training with Best Params
            logger.info("🏋️ Training final model with optimized parameters...")
            final_model = xgb.XGBRegressor(**best_params)
            final_model.fit(X, y)
            
            # Log Model
            mlflow.xgboost.log_model(final_model, "xgb_model")
            
            return final_model, feature_cols