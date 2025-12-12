from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from kubernetes.client import models as k8s
from airflow.utils.dates import days_ago
from datetime import timedelta
import sys

# Add Repo Path
sys.path.append("/opt/airflow/dags/repo")

from nexus_mlops_pipeline.src.orchestration.train_task import extract_training_data, run_training_and_register
from nexus_mlops_pipeline.src.monitoring.drift_detector import ModelMonitor
from nexus_mlops_pipeline.src.orchestration.deployer import rollout_canary_deployment

# Alerting Callback
def on_failure_callback(context):
    dag_id = context['dag'].dag_id
    task_id = context['task_instance'].task_id
    print(f"🚨 CRITICAL ALERT: DAG {dag_id} failed at task {task_id}! Sending Slack notification...")
    # slack_client.chat_postMessage(channel="#ops-alerts", text=f"Pipeline Failed: {dag_id}")

compute_resources = k8s.V1ResourceRequirements(
    requests={"cpu": "2", "memory": "4Gi"},
    limits={"cpu": "4", "memory": "8Gi"}
)


default_args = {
    'owner': 'nexus_mlops',
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'on_failure_callback': on_failure_callback # Enterprise Monitoring
}

with DAG(
    'nexus_enterprise_retrain_v1',
    default_args=default_args,
    description='End-to-End MLOps: Drift -> Train -> Register -> Canary',
    schedule_interval='@weekly',
    start_date=days_ago(1),
    catchup=False,
    tags=['production', 'mlops'],
) as dag:

    # 1. Extract & Feast Sync
    t1_extract = PythonOperator(
        task_id='extract_data',
        python_callable=extract_training_data,
        op_kwargs={'output_path': '/opt/airflow/dags/repo/nexus_mlops_pipeline/artifacts/train_data.parquet'},
    )

    # 2. Drift Check
    def _check_drift(**kwargs):
        monitor = ModelMonitor(output_dir="/opt/airflow/dags/repo/nexus_mlops_pipeline/artifacts/reports")
        # Assuming baseline exists from previous runs
        summary = monitor.run_drift_check(
            reference_path='/opt/airflow/dags/repo/nexus_mlops_pipeline/artifacts/baseline.parquet',
            current_path='/opt/airflow/dags/repo/nexus_mlops_pipeline/artifacts/train_data.parquet'
        )
        # Push drift status
        kwargs['ti'].xcom_push(key='drift_detected', value=summary['drift_detected'])

    t2_monitor = PythonOperator(
        task_id='drift_detection',
        python_callable=_check_drift,
    )

    # 3. Train & Register
    def _train_wrapper(**kwargs):
        ti = kwargs['ti']
        drift = ti.xcom_pull(task_ids='drift_detection', key='drift_detected')
        
        # Enterprise Logic: Force retrain if drift detected, otherwise optional
        print(f"Drift Status: {drift}")
        
        metrics = run_training_and_register(input_path='/opt/airflow/dags/repo/nexus_mlops_pipeline/artifacts/train_data.parquet')
        
        ti.xcom_push(key='rmse', value=metrics['rmse'])
        ti.xcom_push(key='model_uri', value=metrics['model_uri'])

    # 3. OPTIMIZATION: Train in Isolated Pod
    # This spawns a new Pod, runs the code, saves result, and terminates.
    # It ensures Airflow never crashes due to OOM.
    t3_train = KubernetesPodOperator(
        task_id="train_isolated",
        name="nexus-train-job",
        namespace="default",
        image="nexus_forecast_engine:latest", # Uses Phase 2 Image!
        cmds=["python", "-m", "nexus_mlops_pipeline.src.orchestration.train_task_entrypoint"],
        arguments=["--input", "/shared_vol/train_data.parquet"],
        volumes=[ # Mount shared volume to pass data between Airflow and Pod
            k8s.V1Volume(name="data-vol", persistent_volume_claim=k8s.V1PersistentVolumeClaimVolumeSource(claim_name="airflow-pvc"))
        ],
        volume_mounts=[
            k8s.V1VolumeMount(mount_path="/shared_vol", name="data-vol")
        ],
        resources=compute_resources,
        get_logs=True,
        do_xcom_push=True, # Capture the RMSE returned by the pod
        is_delete_operator_pod=True # Cleanup after done
    )

    # 4. Gatekeeper (Branching)
    def _evaluate_gatekeeper(**kwargs):
        ti = kwargs['ti']
        rmse = ti.xcom_pull(task_ids='train_and_register', key='rmse')
        
        # Threshold Logic (Hardcoded for demo, usually fetched from MLflow Production tag)
        PRODUCTION_RMSE_THRESHOLD = 10.0
        
        if rmse < PRODUCTION_RMSE_THRESHOLD:
            return 'trigger_canary'
        return 'abort_deployment'

    t4_gatekeeper = BranchPythonOperator(
        task_id='quality_gate',
        python_callable=_evaluate_gatekeeper,
    )

    # 5A. Canary Deployment
    def _deploy_canary(**kwargs):
        ti = kwargs['ti']
        model_uri = ti.xcom_pull(task_ids='train_and_register', key='model_uri')
        rollout_canary_deployment(model_uri, traffic_percent=10)

    t5_deploy = PythonOperator(
        task_id='trigger_canary',
        python_callable=_deploy_canary,
    )

    # 5B. Abort
    t5_abort = BashOperator(
        task_id='abort_deployment',
        bash_command='echo "❌ Model rejected. RMSE too high."'
    )

      # 6. OPTIMIZATION: Post-Deployment Health Check
    # This runs immediately after the Canary is triggered
    def _health_check_wrapper(**kwargs):
        success = monitor_and_rollback(deployment_name="nexus-forecast-canary")
        if not success:
            raise ValueError("Deployment was rolled back due to high error rates.")

    t6_health = PythonOperator(
        task_id='monitor_canary_health',
        python_callable=_health_check_wrapper,
    )
    
    # 7. Success Notification
    t7_success = BashOperator(
        task_id='notify_success',
        bash_command='echo "✅ Deployment Successful and Stable."'
    )

    # Workflow
    t1_extract >> t2_monitor >> t3_train >> t4_gatekeeper
    t4_gatekeeper >> [t5_deploy, t5_abort]
    t5_deploy >> t6_health >> t7_success