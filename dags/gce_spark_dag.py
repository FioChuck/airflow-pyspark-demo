from airflow.models.dag import DAG
from airflow.providers.google.cloud.operators.dataproc import (
    DataprocCreateClusterOperator,
    DataprocDeleteClusterOperator,
    DataprocSubmitJobOperator,
)

PROJECT_ID = "cf-data-analytics"
REGION = "us-central1"
CLUSTER_NAME = "composer-pyspark-cluster-{{ ds_nodash }}"
PYSPARK_FILE_GCS_PATH = "gs://cf-spark-jobs/pyspark/bq-load.py"


CLUSTER_CONFIG = {
    "master_config": {
        "num_instances": 1,
        "machine_type_uri": "n2-highmem-4",
        "disk_config": {
            "boot_disk_type": "pd-ssd",
            "boot_disk_size_gb": 1000,
        },
    },
    "worker_config": {
        "num_instances": 5,
        "machine_type_uri": "n2-highmem-4",
        "disk_config": {
            "boot_disk_type": "pd-ssd",
            "boot_disk_size_gb": 1000,
        },
    },
    "secondary_worker_config": {
        "num_instances": 2,
        "machine_type_uri": "n2-highmem-4",
        "preemptibility": "NON_PREEMPTIBLE",
        "disk_config": {
            "boot_disk_type": "pd-ssd",
            "boot_disk_size_gb": 100,
        },
    },
    "gce_cluster_config": {
        "subnetwork_uri": "projects/cf-data-analytics/regions/us-central1/subnetworks/cf-data-analytics",
        "metadata": {"PIP_PACKAGES": "pyfiglet==1.0.2"},
    },
    "initialization_actions": [
        {
            "executable_file": "gs://cf-spark-jobs/scripts/pip-install.sh",
        }
    ],
    "autoscaling_config": {
        "policy_uri": "projects/cf-data-analytics/regions/us-central1/autoscalingPolicies/default-scaling"
    },
    "software_config": {"image_version": "2.3.7-debian12"},
}


PYSPARK_JOB = {
    "reference": {"project_id": PROJECT_ID},
    "placement": {"cluster_name": CLUSTER_NAME},
    "pyspark_job": {"main_python_file_uri": PYSPARK_FILE_GCS_PATH},
}

with DAG(
    dag_id="gce_spark_job_dag",
    schedule=None,
    tags=["pyspark elt", "gce", "qxo demo"],
) as dag:
    create_cluster = DataprocCreateClusterOperator(
        task_id="create_cluster",
        project_id=PROJECT_ID,
        cluster_config=CLUSTER_CONFIG,
        region=REGION,
        cluster_name=CLUSTER_NAME,
        deferrable=True,
    )

    submit_job = DataprocSubmitJobOperator(
        task_id="submit_job",
        project_id=PROJECT_ID,
        job=PYSPARK_JOB,
        region=REGION,
        deferrable=True,
    )

    delete_cluster = DataprocDeleteClusterOperator(
        task_id="delete_cluster",
        project_id=PROJECT_ID,
        cluster_name=CLUSTER_NAME,
        region=REGION,
        trigger_rule="all_done",
        deferrable=True,
    )

    create_cluster >> submit_job >> delete_cluster


if __name__ == "__main__":
    dag.cli()
    # dag.test()
