import requests
import polars as pl
from .token_manager import TokenManager
import sys
import io
import os
from azure.storage.blob import BlobServiceClient
from datetime import datetime, timezone
import traceback

def main():
    
    

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    url = "https://opensky-network.org/api/states/all"

    tokens = TokenManager()

    params = {
    # "lamin": 51.29945978427567,
    # "lamax": 51.681382672812106,
    # "lomin": -0.5029202491615262,
    # "lomax": 0.22824316197025127
    }
    print("Fetching OpenSky data...")
    response = requests.get(url, headers=tokens.headers(),params=params) 
    data = response.json()

    columns = [
        "icao24",           # 0
        "callsign",         # 1
        "origin_country",   # 2
        "time_position",    # 3
        "last_contact",     # 4
        "longitude",        # 5
        "latitude",         # 6
        "baro_altitude",    # 7
        "on_ground",        # 8
        "velocity",         # 9
        "true_track",       # 10
        "vertical_rate",    # 11
        "sensors",          # 12
        "geo_altitude",     # 13
        "squawk",           # 14
        "spi",              # 15
        "position_source"   # 16
    ]

    df = pl.DataFrame(data["states"],schema=columns, orient="row")
    df=df.with_columns(
        pl.from_epoch(pl.col("time_position"), time_unit="s").alias("time_position"),
        pl.from_epoch(pl.col("last_contact"), time_unit="s").alias("last_contact"),
        pl.from_epoch(pl.lit(data["time"]), time_unit="s").alias("fetched_at") 
    )

    df.write_parquet("temp.parquet")


    connection_string = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    container_name = os.environ["AZURE_STORAGE_CONTAINER"]

    blob_service = BlobServiceClient.from_connection_string(connection_string)

    container = blob_service.get_container_client(container_name)

    now = datetime.now(timezone.utc)

    blob_name = (
        f"raw/"
        f"year={now.year}/"
        f"month={now.month:02d}/"
        f"day={now.day:02d}/"
        f"hour={now.hour:02d}/"
        f"opensky_{now.strftime('%Y%m%d_%H%M%S')}.parquet"
    )
   
    try:
        with open("temp.parquet", "rb") as f:
            container.upload_blob(
                name=blob_name,
                data=f,
                overwrite=False
            )
    finally:
        if os.path.exists("temp.parquet"):
            os.remove("temp.parquet")

    # df.write_database(
    #     table_name="aircraft_positions",
    #     connection=engine,
    #     if_table_exists="append"
    # )

    
    # df.write_parquet()

    print("Write Successful",datetime.now())
    print(f"Uploaded {blob_name}")

if __name__=="__main__":
    try:
        main()

    except Exception as e:
        print("ERROR:", e)
        traceback.print_exc()
        raise