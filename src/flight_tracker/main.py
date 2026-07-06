import requests
import polars as pl
from .token_manager import TokenManager
import os
from azure.storage.blob import BlobServiceClient
from datetime import datetime, timezone
import traceback
import logging
import tempfile


def main():
    logging.warning("BBBBB ENTERED main.py main()")


    url = "https://opensky-network.org/api/states/all"

    params = {
        # "lamin": 51.29945978427567,
        # "lamax": 51.681382672812106,
        # "lomin": -0.5029202491615262,
        # "lomax": 0.22824316197025127,
    }

    logging.warning("BBBBB OPENSKY_USE_AUTH=%s", os.environ.get("OPENSKY_USE_AUTH"))

    use_auth = os.environ.get("OPENSKY_USE_AUTH", "true").lower() == "true"

    logging.warning("BBBBB ABOUT TO FETCH OPENSKY DATA")

    if use_auth:
        logging.warning("BBBBB USING OPENSKY AUTH")
        tokens = TokenManager()

        logging.warning("BBBBB ABOUT TO CALL OPENSKY WITH AUTH")

        response = requests.get(
            url,
            headers=tokens.headers(),
            params=params,
            timeout=(30, 60),
        )
    else:
        logging.warning("BBBBB SKIPPING OPENSKY AUTH")
        logging.warning("BBBBB ABOUT TO CALL OPENSKY WITHOUT AUTH")

        response = requests.get(
            url,
            params=params,
            timeout=(30, 60),
        )

    logging.warning("BBBBB OPENSKY RESPONSE STATUS: %s", response.status_code)

    response.raise_for_status()

    logging.warning("BBBBB ABOUT TO PARSE OPENSKY JSON")
    data = response.json()
    logging.warning("BBBBB OPENSKY JSON PARSED")

    states = data.get("states") or []
    logging.warning("BBBBB STATES COUNT: %s", len(states))

    if not states:
        logging.warning("BBBBB NO STATES RETURNED, EXITING")
        return

    columns = [
        "icao24",
        "callsign",
        "origin_country",
        "time_position",
        "last_contact",
        "longitude",
        "latitude",
        "baro_altitude",
        "on_ground",
        "velocity",
        "true_track",
        "vertical_rate",
        "sensors",
        "geo_altitude",
        "squawk",
        "spi",
        "position_source",
    ]

    logging.warning("BBBBB ABOUT TO BUILD DATAFRAME")

    df = pl.DataFrame(states, schema=columns, orient="row")

    df = df.with_columns(
        pl.from_epoch(pl.col("time_position"), time_unit="s").alias("time_position"),
        pl.from_epoch(pl.col("last_contact"), time_unit="s").alias("last_contact"),
        pl.from_epoch(pl.lit(data["time"]), time_unit="s").alias("fetched_at"),
    )

    logging.warning("BBBBB DATAFRAME BUILT rows=%s cols=%s", df.height, df.width)

    temp_path = os.path.join(tempfile.gettempdir(), "temp.parquet")

    logging.warning("BBBBB ABOUT TO WRITE PARQUET: %s", temp_path)

    df.write_parquet(temp_path)

    logging.warning("BBBBB PARQUET WRITTEN size=%s bytes", os.path.getsize(temp_path))

    logging.warning("BBBBB ABOUT TO READ STORAGE SETTINGS")

    connection_string = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    container_name = os.environ["AZURE_STORAGE_CONTAINER"]

    logging.warning("BBBBB AZURE_STORAGE_CONTAINER=%s", container_name)

    if "openskkylake" in connection_string:
        logging.warning("BBBBB STORAGE CONNECTION LOOKS LIKE openskkylake")
    elif "opensky8b6f" in connection_string:
        logging.error("BBBBB WRONG STORAGE CONNECTION: looks like opensky8b6f")
    else:
        logging.warning("BBBBB COULD NOT IDENTIFY STORAGE ACCOUNT FROM CONNECTION STRING")

    logging.warning("BBBBB ABOUT TO CREATE BLOB SERVICE CLIENT")

    blob_service = BlobServiceClient.from_connection_string(
        connection_string,
        retry_total=1,
        retry_connect=1,
        retry_read=1,
        retry_status=1,
    )

    logging.warning("BBBBB BLOB SERVICE CLIENT CREATED")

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

    logging.warning("BBBBB TARGET BLOB=%s", blob_name)

    try:
        logging.warning("BBBBB ABOUT TO UPLOAD TO AZURE")

        with open(temp_path, "rb") as f:
            container.upload_blob(
                name=blob_name,
                data=f,
                overwrite=False,
                timeout=60,
                max_concurrency=1,
            )

        logging.warning("BBBBB AZURE UPLOAD COMPLETE")

        logging.warning("BBBBB ABOUT TO VERIFY BLOB")

        blob_client = container.get_blob_client(blob_name)
        props = blob_client.get_blob_properties(timeout=30)

        logging.warning("BBBBB BLOB VERIFIED size=%s", props.size)

    finally:
        logging.warning("BBBBB ABOUT TO DELETE TEMP FILE")

        if os.path.exists(temp_path):
            os.remove(temp_path)
            logging.warning("BBBBB TEMP FILE DELETED")

    logging.warning("BBBBB WRITE SUCCESSFUL")
    logging.warning("BBBBB UPLOADED %s", blob_name)


if __name__ == "__main__":
    try:
        main()

    except Exception as e:
        print("ERROR:", e)
        traceback.print_exc()
        raise