# gcloud dataproc batches submit pyspark s8s-auto-size.py \
#     --project cf-data-analytics \
#     --region us-central1 \
#     --version 2.3 \
#     --subnet cf-data-analytics \
#     --service-account 1089470781238-compute@developer.gserviceaccount.com \
#     --deps-bucket gs://cf-pyspark-dep \
#     --properties spark.executor.cores=8

gcloud dataproc batches submit pyspark example.py \
    --project cf-data-analytics \
    --region us-central1 \
    --version 2.3 \
    --subnet cf-data-analytics \
    --service-account 1089470781238-compute@developer.gserviceaccount.com \
    --deps-bucket gs://cf-pyspark-dep \
    --properties spark.executor.cores=8
