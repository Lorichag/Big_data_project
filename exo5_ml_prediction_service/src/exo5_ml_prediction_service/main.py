from pipeline import create_preprocessor
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from load_data import load_parquet_file_rustfs


df_raw = load_parquet_file_rustfs("nyc-raw", "yellow_tripdata_2026-08.parquet")


pre = create_preprocessor()
df = pre.fit_transform(df_raw)