#!/bin/bash

# --- Configuration ---
# Add all your project IDs here
PROJECT_IDS=("cf-data-analytics","none")

# Define the date range for the jobs you want to analyze
# Format: YYYY-MM-DD
START_DATE="2025-01-01"
END_DATE="2025-12-31"

# Output CSV file header
echo "project_id,region,job_id,cluster_name,master_type,master_vcpus,master_disk_gb,worker_type,worker_vcpus,worker_disk_gb,num_workers" >dataproc_capacity_data.csv

# --- Main Logic ---
for project in "${PROJECT_IDS[@]}"; do
    echo "--- Processing project: $project ---"
    gcloud config set project "$project"

    # Find all Dataproc regions with active jobs in the last year to avoid querying empty regions
    REGIONS=$(gcloud dataproc jobs list --region=global --format="value(region())" --filter="status.state='DONE' AND status.stateStartTime>='$(date -d "1 year ago" +%Y-%m-%d)'" | sort -u)

    for region in $REGIONS; do
        echo "  -> Querying region: $region"

        # List all completed jobs within the specified date range for the region
        # The filter uses server-side filtering for efficiency
        JOBS_DATA=$(gcloud dataproc jobs list \
            --region="$region" \
            --format="json" \
            --filter="status.state='DONE' AND status.stateStartTime>='$START_DATE' AND status.stateStartTime<='$END_DATE'")

        # Use jq to parse the JSON and loop through each job
        echo "$JOBS_DATA" | jq -c '.[]' | while read -r job; do
            JOB_ID=$(echo "$job" | jq -r '.reference.jobId')
            CLUSTER_NAME=$(echo "$job" | jq -r '.placement.clusterName')

            echo "    -> Found job: $JOB_ID on cluster: $CLUSTER_NAME"

            # Get the cluster configuration details
            CLUSTER_INFO=$(gcloud dataproc clusters describe "$CLUSTER_NAME" --region="$region" --format="json")

            # Extract specific configuration details using jq
            MASTER_TYPE=$(echo "$CLUSTER_INFO" | jq -r '.config.masterConfig.machineTypeUri | split("/")[-1]')
            WORKER_TYPE=$(echo "$CLUSTER_INFO" | jq -r '.config.workerConfig.machineTypeUri | split("/")[-1]')
            NUM_WORKERS=$(echo "$CLUSTER_INFO" | jq -r '.config.workerConfig.numInstances')
            MASTER_DISK_GB=$(echo "$CLUSTER_INFO" | jq -r '.config.masterConfig.diskConfig.bootDiskSizeGb')
            WORKER_DISK_GB=$(echo "$CLUSTER_INFO" | jq -r '.config.workerConfig.diskConfig.bootDiskSizeGb')

            # Simple logic to estimate vCPUs from machine type string (e.g., n2-standard-8 -> 8)
            MASTER_VCPUS=$(echo "$MASTER_TYPE" | awk -F'-' '{print $NF}')
            WORKER_VCPUS=$(echo "$WORKER_TYPE" | awk -F'-' '{print $NF}')

            # Append the extracted data to the CSV file
            echo "$project,$region,$JOB_ID,$CLUSTER_NAME,$MASTER_TYPE,$MASTER_VCPUS,$MASTER_DISK_GB,$WORKER_TYPE,$WORKER_VCPUS,$WORKER_DISK_GB,$NUM_WORKERS" >>dataproc_capacity_data.csv
        done
    done
done

echo "--- Data collection complete. Results are in dataproc_capacity_data.csv ---"
