"""Weekly fleet release check: Monday at 9 AM Eastern."""
from datetime import timedelta
import pendulum
from airflow.sdk import DAG, task

with DAG(
    dag_id="seattle_fleet_ingestion",
    start_date=pendulum.datetime(2026, 12, 15, tz="America/New_York"),
    schedule="0 9 * * 1",
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
    max_active_tasks=1,
    default_args={"retries": 0},
    tags=["seattle", "fleet"],
) as dag:
    @task(execution_timeout=timedelta(minutes=30))
    def ingest_release():
        from benchmarking.run import run_benchmark
        result = run_benchmark()
        print(f"Fleet outcome: {result['status']}")
        return result["status"]

    ingest_release()
