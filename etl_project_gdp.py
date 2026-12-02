import io
import os
import sqlite3
from datetime import datetime

import pandas as pd
import requests

URL = (
    "https://web.archive.org/web/20230902185326/"
    "https://en.wikipedia.org/wiki/List_of_countries_by_GDP_%28nominal%29"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "Countries_by_GDP.json")
DB_PATH = os.path.join(BASE_DIR, "World_Economies.db")
LOG_PATH = os.path.join(BASE_DIR, "etl_project_log.txt")
TABLE_NAME = "Countries_by_GDP"


def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{timestamp} : {message}"
    print(line)
    with open(LOG_PATH, "a", encoding="utf-8") as log_file:
        log_file.write(line + "\n")


def extract(url):
    log("ETL process started.")
    log("Extraction phase started.")
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    response.raise_for_status()
    tables = pd.read_html(io.StringIO(response.text))

    imf_table = None
    for table in tables:
        first_level = table.columns.get_level_values(0)
        if "Country/Territory" in first_level and any(
            "IMF" in str(column) for column in first_level
        ):
            imf_table = table
            break
    if imf_table is None:
        raise ValueError("Could not locate the IMF GDP table on the page.")

    country_column = ("Country/Territory", "Country/Territory")
    gdp_column = next(
        column
        for column in imf_table.columns
        if str(column[0]).startswith("IMF") and column[1] == "Estimate"
    )
    df = imf_table[[country_column, gdp_column]].copy()
    df.columns = ["Country", "GDP_USD_millions"]
    log(f"Extraction phase completed. Extracted {len(df)} rows.")
    return df


def transform(df):
    log("Transformation phase started.")
    df["Country"] = (
        df["Country"]
        .astype(str)
        .str.replace("\u00a0", " ", regex=False)
        .str.strip()
    )
    df["GDP_USD_millions"] = (
        df["GDP_USD_millions"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("\u2014", "", regex=False)
        .str.strip()
    )
    df["GDP_USD_millions"] = pd.to_numeric(
        df["GDP_USD_millions"], errors="coerce"
    )
    df = df.dropna(subset=["GDP_USD_millions"])
    df = df[df["Country"] != "World"]
    df["GDP_USD_billion"] = (df["GDP_USD_millions"] / 1000).round(2)
    df = df.drop(columns=["GDP_USD_millions"])
    df = df.sort_values("GDP_USD_billion", ascending=False).reset_index(drop=True)
    log(
        f"Transformation phase completed. {len(df)} countries retained, "
        "sorted by GDP with values rounded to 2 decimals."
    )
    return df


def load_to_json(df, file_path):
    log("Loading phase started: writing JSON file.")
    df.to_json(file_path, orient="records", indent=4)
    log(f"JSON file saved: {file_path}")


def load_to_db(df, db_path, table_name):
    log("Loading phase started: writing to SQLite database.")
    with sqlite3.connect(db_path) as connection:
        df.to_sql(table_name, connection, if_exists="replace", index=False)
    log(f"Database table '{table_name}' saved in: {db_path}")


def run_query(db_path, table_name, threshold=100):
    log(f"Query phase started: entries with GDP greater than {threshold} billion USD.")
    query = (
        f"SELECT Country, GDP_USD_billion FROM {table_name} "
        f"WHERE GDP_USD_billion > {threshold} "
        "ORDER BY GDP_USD_billion DESC;"
    )
    with sqlite3.connect(db_path) as connection:
        result = pd.read_sql_query(query, connection)
    log(f"Query returned {len(result)} entries.")
    print(result.to_string(index=False))
    return result


def main():
    try:
        df = extract(URL)
        df = transform(df)
        load_to_json(df, JSON_PATH)
        load_to_db(df, DB_PATH, TABLE_NAME)
        run_query(DB_PATH, TABLE_NAME)
        log(f"ETL process completed successfully. {len(df)} countries processed.")
    except Exception as error:
        log(f"ETL process failed: {error}")
        raise


if __name__ == "__main__":
    main()
