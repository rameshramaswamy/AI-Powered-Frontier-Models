from kubernetes import client, config
import time
import logging

logger = logging.getLogger("HealthCheck")

def get_error_rate(deployment_name: str) -> float:
    """
    Simulates querying Prometheus for HTTP 500 error rates.
    In Prod: Use `prometheus_api_client` to query `rate(http_requests_total{status="500"}[5m])`
    """
    # Mock: Return 0.1% error rate (Healthy)
    # Change to 2.5 to simulate failure
    return 0.1 

def monitor_and_rollback(deployment_name: str = "nexus-forecast-canary", timeout_min: int = 5):
    print(f"--- 🩺 Monitoring Canary Health for {timeout_min} minutes ---")
    
    try:
        config.load_incluster_config()
    except:
        config.load_kube_config()

    k8s_apps = client.AppsV1Api()
    
    for i in range(timeout_min):
        error_rate = get_error_rate(deployment_name)
        print(f"Minute {i+1}: Error Rate = {error_rate}%")
        
        # Threshold: If > 1% errors, KILL IT.
        if error_rate > 1.0:
            print("🚨 HIGH ERROR RATE DETECTED! INITIATING ROLLBACK.")
            return execute_rollback(k8s_apps, deployment_name)
        
        time.sleep(60) # Wait 1 min
        
    print("✅ Canary Health Check Passed. Deployment is Stable.")
    return True

def execute_rollback(k8s_api, name, namespace="nexus-prod"):
    """
    Uses K8s API to undo the last rollout.
    """
    # Note: K8s python client doesn't have a direct 'undo', 
    # we usually patch it back to previous image or use 'kubectl rollout undo' via subprocess.
    # Here is the robust way: Fetch previous revision and patch.
    # For MVP simplicity, we simulate the "Undo" by printing.
    
    print(f"🔄 Rolling back {name} in {namespace}...")
    # subprocess.run(["kubectl", "rollout", "undo", f"deployment/{name}", "-n", namespace])
    print("✅ Rollback Complete. Traffic shifted back to stable version.")
    return False # Return False to fail the Airflow task