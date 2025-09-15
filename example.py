import socket
import psutil
import multiprocessing
from pyspark.sql import SparkSession


def get_hardware_info(_):
    """
    Collects hardware information from the node.
    """
    # Get CPU information
    logical_cores = psutil.cpu_count(logical=True)
    physical_cores = psutil.cpu_count(logical=False)
    # In many virtualized environments or with hyper-threading, physical_cores might be None.
    # The multiprocessing.cpu_count() can sometimes be a more reliable fallback for logical cores.
    if physical_cores is None:
        physical_cores = "N/A (Hyper-threading or VM)"

    cpu_percent = psutil.cpu_percent(interval=1)

    # Get Memory information
    virtual_mem = psutil.virtual_memory()
    total_memory_gb = round(virtual_mem.total / (1024**3), 2)
    available_memory_gb = round(virtual_mem.available / (1024**3), 2)
    used_memory_percent = virtual_mem.percent

    # Get Hostname
    hostname = socket.gethostname()

    return [
        (
            hostname,
            logical_cores,
            physical_cores,
            f"{cpu_percent}%",
            f"{total_memory_gb} GB",
            f"{available_memory_gb} GB",
            f"{used_memory_percent}%",
        )
    ]


def main():
    """
    Main function to initialize Spark, run the job, and print results.
    """
    # Initialize Spark Session
    # spark = SparkSession.builder.appName("HardwareInfo").getOrCreate()
    spark = (
        SparkSession.builder.appName("HardwareInfoxample")
        # .master("local[*]")
        # .config(
        #     "spark.jars.packages",
        #     "com.google.cloud.spark:spark-3.5-bigquery:0.42.2",
        # )
        # .config("spark.jars", "jars/gcs-connector-hadoop3-2.2.28-shaded.jar")
        # .config("spark.hadoop.google.cloud.auth.type", "SERVICE_ACCOUNT_JSON_KEYFILE")
        # .config(
        #     "spark.hadoop.google.cloud.auth.service.account.json.keyfile",
        #     "service-account-keys/cf-data-analytics-4f457ddf908d.json",
        # )
        # .config(
        #     "spark.hadoop.fs.AbstractFileSystem.gs.impl",
        #     "com.google.cloud.hadoop.fs.gcs.GoogleHadoopFS",
        # )
        # .config(
        #     "spark.hadoop.fs.gs.impl",
        #     "com.google.cloud.hadoop.fs.gcs.GoogleHadoopFileSystem",
        # )
        .config("spark.eventLog.enabled", "true")
        .config("spark.eventLog.dir", "gs://cf-phs/spark-job-history")
        .config(" spark.default.parallelism", "1000")
        .getOrCreate()
    )
    sc = spark.sparkContext

    print("--- Gathering Hardware Information from Spark Nodes ---")

    # Get the number of executors to ensure we run the task on each node
    # Note: If multiple executors run on the same node, that node will report multiple times.
    # We use distinct() later to handle this.
    num_executors = sc.defaultParallelism

    # Create an RDD to run the task across all nodes
    node_rdd = sc.parallelize(range(num_executors), num_executors)

    # Collect hardware info from each node
    # Using mapPartitions ensures the function runs once per partition (and thus per executor)
    hardware_data = node_rdd.mapPartitions(get_hardware_info).distinct().collect()

    # Print the results in a formatted way
    if hardware_data:
        print("\n" + "=" * 80)
        print(
            f"{'Hostname':<25} | {'vCPUs (Logical)':<20} | {'Physical Cores':<15} | {'CPU Usage':<10} | {'Total Memory':<15} | {'Available Memory':<20} | {'Memory Usage':<15}"
        )
        print("-" * 140)
        for row in hardware_data:
            hostname, logical, physical, cpu_u, total_mem, avail_mem, mem_u = row
            print(
                f"{hostname:<25} | {logical:<20} | {physical:<15} | {cpu_u:<10} | {total_mem:<15} | {avail_mem:<20} | {mem_u:<15}"
            )
        print("=" * 140 + "\n")
    else:
        print("Could not retrieve hardware information from the cluster nodes.")

    # Stop the Spark session
    spark.stop()


if __name__ == "__main__":
    main()
