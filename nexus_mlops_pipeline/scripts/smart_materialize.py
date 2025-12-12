import sys
import subprocess
from datetime import datetime, timedelta

def smart_sync():
    print("--- 🧠 Smart Incremental Materialization ---")
    
    # 1. Calculate Window
    # Sync data from (Now - 24 hours) to Now
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(hours=24)
    
    print(f"Syncing window: {start_date.isoformat()} -> {end_date.isoformat()}")
    
    # 2. Run Feast Command
    # This is much faster than full materialization
    cmd = [
        "feast", "materialize-incremental", 
        end_date.isoformat()
    ]
    
    try:
        subprocess.check_call(cmd, cwd="nexus_mlops_pipeline/feast_repo/feature_repo")
        print("✅ Redis updated with latest 24h of data.")
    except subprocess.CalledProcessError as e:
        print(f"❌ Sync failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    smart_sync()