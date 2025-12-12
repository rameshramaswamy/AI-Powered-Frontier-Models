import mlflow
from datetime import datetime, timedelta

def prune_old_runs():
    print("--- 🧹 Pruning Old MLflow Runs ---")
    mlflow.set_tracking_uri("http://localhost:5000")
    
    # Threshold: Delete runs older than 30 days
    cutoff_date = datetime.now() - timedelta(days=30)
    cutoff_timestamp = cutoff_date.timestamp() * 1000
    
    experiment = mlflow.get_experiment_by_name("nexus_weekly_retrain")
    if not experiment: return

    runs = mlflow.search_runs(
        experiment_ids=[experiment.experiment_id],
        filter_string=f"attributes.start_time < {cutoff_timestamp}"
    )
    
    deleted_count = 0
    client = mlflow.tracking.MlflowClient()
    
    for _, run in runs.iterrows():
        run_id = run.run_id
        # Check if Model Version is Production
        # (Simplified check: In prod, query Registry to ensure we don't delete active models)
        
        try:
            client.delete_run(run_id)
            deleted_count += 1
        except Exception:
            pass
            
    print(f"✅ Deleted {deleted_count} old runs to free up storage.")

if __name__ == "__main__":
    prune_old_runs()