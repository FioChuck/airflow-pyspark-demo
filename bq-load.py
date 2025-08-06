from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_date, date_format, sum


spark = (
    SparkSession.builder.appName("Example")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "com.google.cloud.spark:spark-3.5-bigquery:0.42.2",
    )
    .config("spark.jars", "gcs-connector-hadoop3-2.2.28-shaded.jar")
    .getOrCreate()
)

df = (
    spark.read.format("bigquery")
    .option("table", "bigquery-public-data.wikipedia.pageviews_2024")
    .load()
    .filter(to_date(col("datehour")).between("2024-01-01", "2024-01-02"))
    .filter(col("wiki") == "en")
    .withColumn("month", date_format(col("datehour"), "MMMM"))
    .groupBy(col("title"), col("month"))
    .agg(sum("views").alias("total_views"))
    .orderBy(col("total_views").desc())
)

df.show()
