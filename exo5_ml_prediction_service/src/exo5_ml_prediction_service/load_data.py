import pandas as pd
import os




def load_parquet_file_rustfs(bucket_name: str, file_name: str):
    endpoint_url = os.getenv("RUSTFS_ENDPOINT_URL", "http://localhost:9000")
    access_key = os.getenv("RUSTFS_ACCESS_KEY", "rustfsadmin")
    secret_key = os.getenv("RUSTFS_SECRET_KEY", "rustfsadmin")

    storage_options = {
        "key": access_key,
        "secret": secret_key,
        "client_kwargs": {
            "endpoint_url": endpoint_url,
            "region_name": "us-east-1",  # Valeur factice requise par boto3/botocore
        },
    }

    s3_uri = f"s3://{bucket_name}/{file_name}"
    df = pd.read_parquet(s3_uri, storage_options=storage_options)
    return df


if __name__ == "__main__":
    # Exemple d'utilisation avec le fichier NYC Taxi
    BUCKET = "nyc-raw"
    FILE_KEY = "yellow_tripdata_2026-10.parquet"

    df_trips = load_parquet_file_rustfs(BUCKET, FILE_KEY)
    print(f"Données chargées : {df_trips.shape[0]} lignes, {df_trips.shape[1]} colonnes")
    print(df_trips.head(3))
