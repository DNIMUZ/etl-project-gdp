# ETL Project — GDP by Country

A small ETL pipeline that pulls nominal GDP data (IMF estimates) and produces
queryable outputs.

## What it does

1. **Extract** — reads the IMF GDP table from the archived Wikipedia page
   [List of countries by GDP (nominal)](https://web.archive.org/web/20230902185326/https://en.wikipedia.org/wiki/List_of_countries_by_GDP_%28nominal%29).
2. **Transform** — keeps `Country` and IMF GDP, converts **USD millions → USD billions**,
   rounds to 2 decimals, drops missing values and the non-country "World" aggregate,
   and sorts by GDP.
3. **Load** — writes a JSON file and a SQLite table.
4. **Query** — prints all entries with GDP greater than **100 billion USD**.
5. **Log** — every step is timestamped in `etl_project_log.txt`.

## Requirements

- Python 3.8+
- `pandas`
- `requests`
- `lxml`

```bash
pip install pandas requests lxml
```

## Usage

```bash
python etl_project_gdp.py
```

## Outputs

| File | Description |
|------|-------------|
| `Countries_by_GDP.json` | List of `{ "Country", "GDP_USD_billion" }` records |
| `World_Economies.db` | SQLite DB with table `Countries_by_GDP` (`Country` TEXT, `GDP_USD_billion` REAL) |
| `etl_project_log.txt` | Timestamped execution log |

## Data source

IMF World Economic Outlook estimates as published on Wikipedia (archived 2023-09-02).
GDP values are in USD millions in the source and converted to billions here.
