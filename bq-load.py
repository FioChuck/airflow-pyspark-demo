from pyspark.sql import SparkSession
from pyfiglet import Figlet
from pyspark.sql.functions import (
    col,
    to_date,
    date_format,
    sum,
    countDistinct,
    avg,
    udf,
    desc,
)
from pyspark.sql.window import Window
from pyspark.sql.types import IntegerType

spark = (
    SparkSession.builder.appName("Metrics Demo")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "com.google.cloud.spark:spark-3.5-bigquery:0.42.2",
    )
    .config("spark.jars", "jars/gcs-connector-hadoop3-2.2.28-shaded.jar")
    .config("spark.hadoop.google.cloud.auth.type", "SERVICE_ACCOUNT_JSON_KEYFILE")
    .config(
        "spark.hadoop.google.cloud.auth.service.account.json.keyfile",
        "service-account-keys/cf-data-analytics-4f457ddf908d.json",
    )
    .config(
        "spark.hadoop.fs.AbstractFileSystem.gs.impl",
        "com.google.cloud.hadoop.fs.gcs.GoogleHadoopFS",
    )
    .config(
        "spark.hadoop.fs.gs.impl",
        "com.google.cloud.hadoop.fs.gcs.GoogleHadoopFileSystem",
    )
    .config("spark.eventLog.enabled", "true")
    .config("spark.eventLog.dir", "gs://cf-phs/spark-job-history")
    # .config("spark.sql.warehouse.dir", "gs://cf-wiki-data/warehouse")
    .config(" spark.default.parallelism", "1000")
    # .enableHiveSupport()
    .getOrCreate()
)


def generate_figlet_text():
    f = Figlet(font="slant")
    print("\n" + f.renderText("HELLO FRIENDS"))


generate_figlet_text()

spark.conf.set("temporaryGcsBucket", "gs://cf-spark-temp")

# spark.sql(f"USE wikipedia")

# sql_query = "SELECT * FROM pageviews_2024 WHERE date = '2024-06-25' LIMIT 5000;"
# # sql_query = "SELECT * FROM pageviews_2024 LIMIT 1000;"
# # sql_query = "SELECT * FROM pageviews_2024 LIMIT 10000000;"


# df = spark.sql(sql_query)

# df.printSchema()
# df.show(5)

df = (
    spark.read.format("bigquery")
    .option("table", "bigquery-public-data.wikipedia.pageviews_2024")
    .option("filter", "datehour BETWEEN '2024-06-27' AND '2024-07-03'")
    .load()
    .limit(5000)
)


df_monthly_agg = (
    df.withColumn("month", date_format(col("date"), "yyyy-MM"))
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
