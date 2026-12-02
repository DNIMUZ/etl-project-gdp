import io
import os
import sqlite3
import time
from datetime import datetime

import pandas as pd
import requests

URL = (
    "https://web.archive.org/web/20230902185326/"
    "https://en.wikipedia.org/wiki/List_of_largest_banks"
)
EXCHANGE_RATE_CSV = (
    "https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/"
    "IBMSkillsNetwork-PY0221EN-Coursera/labs/v2/exchange_rate.csv"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "Largest_banks_data.csv")
DB_PATH = os.path.join(BASE_DIR, "Banks.db")
LOG_PATH = os.path.join(BASE_DIR, "code_log.txt")
TABLE_NAME = "Largest_banks"


def log_progress(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{timestamp} : {message}"
    print(line)
    with open(LOG_PATH, "a", encoding="utf-8") as log_file:
        log_file.write(line + "\n")


def extract(url):
    log_progress("Extraction phase started.")
    response = None
    for attempt in range(1, 6):
        response = requests.get(
            url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90
        )
        if response.status_code == 200:
            break
        log_progress(
            f"Fetch attempt {attempt} returned status "
            f"{response.status_code}; retrying in 15 seconds."
        )
        time.sleep(15)
    if response is None or response.status_code != 200:
        raise RuntimeError(
            f"Failed to fetch the page (status {getattr(response, 'status_code', 'n/a')})."
        )

    tables = pd.read_html(io.StringIO(response.text), flavor="lxml")
    df = tables[0].copy()
    df = df.rename(
        columns={
            "Bank name": "Name",
            "Market cap (US$ billion)": "MC_USD_Billion",
        }
    )
    df = df[["Rank", "Name", "MC_USD_Billion"]]
    df["MC_USD_Billion"] = pd.to_numeric(
        df["MC_USD_Billion"], errors="coerce"
    )
    df = df.dropna(subset=["MC_USD_Billion"]).reset_index(drop=True)
    log_progress(f"Extraction phase completed. Extracted {len(df)} banks.")
    return df


def transform(df, exchange_csv):
    log_progress("Transformation phase started.")
    rates = pd.read_csv(exchange_csv)
    rate_map = dict(zip(rates["Currency"], rates["Rate"]))
    df = df.copy()
    df["MC_GBP_Billion"] = (df["MC_USD_Billion"] * rate_map["GBP"]).round(2)
    df["MC_EUR_Billion"] = (df["MC_USD_Billion"] * rate_map["EUR"]).round(2)
    df["MC_INR_Billion"] = (df["MC_USD_Billion"] * rate_map["INR"]).round(2)
    log_progress(
        "Transformation phase completed. Added GBP, EUR and INR market "
        "capitalization columns rounded to 2 decimals."
    )
    return df


def load_to_csv(df, file_path):
    log_progress("Loading phase started: writing CSV file.")
    df.to_csv(file_path, index=False)
    log_progress(f"CSV file saved: {file_path}")


def load_to_db(df, db_path, table_name):
    log_progress("Loading phase started: writing to SQLite database.")
    with sqlite3.connect(db_path) as connection:
        df.to_sql(table_name, connection, if_exists="replace", index=False)
    log_progress(f"Database table '{table_name}' saved in: {db_path}")


def run_queries(db_path, table_name):
    queries = {
        "London office (MC_GBP_Billion)": (
            f"SELECT Name, MC_GBP_Billion FROM {table_name};"
        ),
        "Berlin office (MC_EUR_Billion)": (
            f"SELECT Name, MC_EUR_Billion FROM {table_name};"
        ),
        "New Delhi office (MC_INR_Billion)": (
            f"SELECT Name, MC_INR_Billion FROM {table_name};"
        ),
    }
    with sqlite3.connect(db_path) as connection:
        for office, query in queries.items():
            log_progress(f"Query phase started: {office}.")
            result = pd.read_sql_query(query, connection)
            print(f"\n{office}\n{result.to_string(index=False)}")
            log_progress(f"{office} query returned {len(result)} rows.")


def main():
    with open(LOG_PATH, "w", encoding="utf-8"):
        pass
    try:
        log_progress("ETL process started.")
        df = extract(URL)
        df = transform(df, EXCHANGE_RATE_CSV)
        load_to_csv(df, CSV_PATH)
        load_to_db(df, DB_PATH, TABLE_NAME)
        run_queries(DB_PATH, TABLE_NAME)
        log_progress(f"ETL process completed successfully. {len(df)} banks processed.")
    except Exception as error:
        log_progress(f"ETL process failed: {error}")
        raise


if __name__ == "__main__":
    main()
