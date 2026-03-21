import requests
import json
import polars as pl
from token_manager import TokenManager
import sys
import io
import os
from dotenv import load_dotenv
from datetime import datetime
load_dotenv()
DB_URL=os.environ.get("DB_URL")

from sqlalchemy import create_engine
engine = create_engine(
    f"postgresql+psycopg2://{DB_URL}"
)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

url = "https://opensky-network.org/api/states/all"

tokens = TokenManager()

params = {
    "lamin": 51.29945978427567,
    "lamax": 51.681382672812106,
    "lomin": -0.5029202491615262,
    "lomax": 0.22824316197025127
}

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
df.write_database(
    table_name="aircraft_positions",
    connection=engine,
    if_table_exists="append"
)
print("Write Successful",datetime.now())
