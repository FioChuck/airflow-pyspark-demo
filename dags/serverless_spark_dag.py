import uuid
from airflow.models.dag import DAG
from airflow.providers.google.cloud.operators.dataproc import (
    DataprocCreateBatchOperator,
    DataprocListBatchesOperator,
)


PROJECT_ID = "cf-data-analytics"
REGION = "us-central1"
PYSPARK_FILE_GCS_PATH = "gs://cf-spark-jobs/pyspark/bq-load.py"

default_args = {
    "project_id": PROJECT_ID,
    "region": REGION,
}
with DAG(
    dag_id="serverless_spark_job_dag",
    schedule=None,
    tags=["pyspark elt", "severless", "qxo demo"],
) as dag:
    unique_batch_id = "demo-serverless-batch-" + str(uuid.uuid4())
    create_batch = DataprocCreateBatchOperator(
        task_id="batch_create",
        project_id=PROJECT_ID,
        region=REGION,
        batch={
            "pyspark_batch": {
                "main_python_file_uri": PYSPARK_FILE_GCS_PATH,
                "args": [],
            },
            "environment_config": {
                "peripherals_config": {
                    "spark_history_server_config": {
                        "dataproc_cluster": "projects/cf-data-analytics/regions/us-central1/clusters/history-server"
                    },
                },
                "execution_config": {
                    "network_uri": "cf-data-analytics",
                    "subnetwork_uri": "cf-data-analytics",
                },
            },
            "runtime_config": {
                "version": "2.3",
                "container_image": "us-central1-docker.pkg.dev/cf-data-analytics/spark-images/figlet-image:latest",
                "properties": {
                    "spark.dynamicAllocation.initialExecutors": "20",
                    "spark.dynamicAllocation.maxExecutors": "150",
                    "spark.dynamicAllocation.executorAllocationRatio": "1",
                    "spark.dataproc.driver.compute.tier": "standard",
                    "spark.dataproc.executor.compute.tier": "standard",
                    "spark.executor.cores": "8",
                    "spark.dataproc.executor.disk.size": "250g",
                },
            },
        },
        batch_id=unique_batch_id,
        deferrable=True,
    )

    create_batch

if __name__ == "__main__":
    dag.cli()
    # dag.test()
