from pyspark.sql import SparkSession
from pyspark.sql.functions import col, date_format, desc, sum
from pyspark.sql.window import Window
from pyspark.sql.types import IntegerType

spark = (
    SparkSession.builder.appName("AutoSizing Example")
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

spark.conf.set("temporaryGcsBucket", "gs://cf-spark-temp")


df = (
    spark.read.format("bigquery")
    .option("table", "bigquery-public-data.wikipedia.pageviews_2024")
    .option("filter", "datehour BETWEEN '2024-06-27' AND '2024-07-03'")
    .load()
    .limit(5000)
)


df_monthly_agg = (
    df.withColumn("month", date_format(col("datehour"), "yyyy-MM"))
    .groupBy("wiki", "title", "month")
    .agg(sum("views").alias("total_monthly_views"))
)


df_monthly_agg_sorted = df_monthly_agg.orderBy(desc("total_monthly_views"))
df_monthly_agg_sorted.show()

(
    df_monthly_agg_sorted.write.format("bigquery")
    .option("table", "cf-data-analytics.dataproc.wiki_monthly_views")
    .mode("overwrite")
    .save()
)
