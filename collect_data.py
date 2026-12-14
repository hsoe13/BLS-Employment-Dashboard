
import requests
import pandas as pd
from pathlib import Path
from datetime import datetime

# --------------------------------------------------
# 1. FILE LOCATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CSV_FILE = DATA_DIR / "BLS_Employment_Data.csv"

DATA_DIR.mkdir(exist_ok=True)

# --------------------------------------------------
# 2. BLS SERIES IDs AND INDICATOR NAMES
# --------------------------------------------------

series_dict = {
    'LNS11000000': 'Civilian Labor Force',
    'LNS12000000': 'Employed Persons',
    'LNS13000000': 'Unemployed Persons',
    'LNS14000000': 'Unemployment Rate',
    'LNS11300000': 'Labor Force Participation Rate',
    'LNS12300000': 'Employment Population Ratio',

    'CES0000000001': 'Total Nonfarm Employment',
    'CES0500000001': 'Total Private Employment',
    'CES0500000002': 'Average Weekly Hours',
    'CES0500000003': 'Average Hourly Earnings',

    'CES1000000001': 'Mining and Logging Employment',
    'CES2000000001': 'Construction Employment',
    'CES3000000001': 'Manufacturing Employment',
    'CES4000000001': 'Trade Transportation Utilities Employment',
    'CES5000000001': 'Information Employment',
    'CES5500000001': 'Financial Activities Employment',
    'CES6000000001': 'Professional Business Services Employment',
    'CES6500000001': 'Education Health Services Employment',
    'CES7000000001': 'Leisure Hospitality Employment',
    'CES8000000001': 'Other Services Employment',
    'CES9000000001': 'Government Employment'
}

# --------------------------------------------------
# 3. DETERMINE DATE RANGE
# --------------------------------------------------

current_year = datetime.now().year

if CSV_FILE.exists():
    old_data = pd.read_csv(CSV_FILE)
    start_year = int(old_data["Year"].min())
else:
    old_data = pd.DataFrame()
    start_year = current_year - 1

end_year = current_year

print(f"Collecting BLS data from {start_year} to {end_year}...")

# --------------------------------------------------
# 4. REQUEST DATA FROM BLS API
# --------------------------------------------------

url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

payload = {
    "seriesid": list(series_dict.keys()),
    "startyear": str(start_year),
    "endyear": str(end_year)
}

response = requests.post(
    url,
    json=payload,
    headers={"Content-type": "application/json"},
    timeout=60
)

response.raise_for_status()

json_data = response.json()

if json_data.get("status") != "REQUEST_SUCCEEDED":
    raise RuntimeError(
        f"BLS API request failed: {json_data.get('message')}"
    )

# --------------------------------------------------
# 5. PROCESS NEW DATA
# --------------------------------------------------

all_data = []

for series in json_data["Results"]["series"]:

    series_id = series["seriesID"]
    feature_name = series_dict[series_id]

    for item in series["data"]:

        period = item["period"]

        # Keep monthly observations only
        if period.startswith("M") and period[1:].isdigit():

            month_number = int(period[1:])

            if 1 <= month_number <= 12:

                all_data.append({
                    "Year": int(item["year"]),
                    "Month": item["periodName"],
                    "Feature": feature_name,
                    "Value": item["value"]
                })

if not all_data:
    raise RuntimeError("BLS API returned no monthly observations.")

df = pd.DataFrame(all_data)

# Convert long format into wide format
new_data = df.pivot_table(
    index=["Year", "Month"],
    columns="Feature",
    values="Value",
    aggfunc="first"
).reset_index()

new_data.columns.name = None

# --------------------------------------------------
# 6. MERGE WITH HISTORICAL DATA
# --------------------------------------------------

if not old_data.empty:

    # Ensure Year has a consistent numeric type
    old_data["Year"] = pd.to_numeric(
        old_data["Year"], errors="raise"
    ).astype(int)

    # Convert existing indicator columns to numeric
    for column in series_dict.values():
        if column in old_data.columns:
            old_data[column] = pd.to_numeric(
                old_data[column], errors="coerce"
            )

    old_data = old_data.set_index(["Year", "Month"])
    new_data = new_data.set_index(["Year", "Month"])

    # New API values take priority.
    # Historical values are retained when no new value exists.
    combined = new_data.combine_first(old_data)

    combined = combined.reset_index()

else:
    combined = new_data

# --------------------------------------------------
# 7. CLEAN AND SORT DATA
# --------------------------------------------------

month_order = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12
}

combined["Month_Number"] = combined["Month"].map(month_order)

combined = combined.sort_values(
    ["Year", "Month_Number"]
)

combined = combined.drop(columns=["Month_Number"])

# Keep consistent column names and order
column_order = ["Year", "Month"] + list(series_dict.values())

combined = combined.reindex(columns=column_order)

# Convert indicator columns to numeric
for column in series_dict.values():
    combined[column] = pd.to_numeric(
        combined[column], errors="coerce"
    )

# --------------------------------------------------
# 8. SAVE UPDATED DATASET
# --------------------------------------------------

combined.to_csv(CSV_FILE, index=False)

print("\nBLS DATA UPDATE COMPLETED!")
print("--------------------------------")
print("Total records:", len(combined))
print("Total indicators:", len(series_dict))
print("Date range:",
      combined["Month"].iloc[0],
      combined["Year"].iloc[0],
      "to",
      combined["Month"].iloc[-1],
      combined["Year"].iloc[-1])
print("Saved to:", CSV_FILE)
