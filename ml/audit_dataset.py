
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"

print("\n========== SMART ENERGY DATASET AUDIT ==========\n")

# 1. Load building metadata
metadata = pd.read_csv(DATA_DIR / "metadata.csv")

# 2. Read electricity column names only
electricity_columns = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    nrows=0
).columns.tolist()

electricity_buildings = set(electricity_columns) - {"timestamp"}
metadata_buildings = set(metadata["building_id"].dropna())

available_buildings = metadata_buildings.intersection(
    electricity_buildings
)

print("========== DATASET SIZE ==========")
print("Metadata buildings:", len(metadata_buildings))
print("Electricity building columns:", len(electricity_buildings))
print("Buildings present in both:", len(available_buildings))
print("Metadata shape:", metadata.shape)

# 3. Site-wise building distribution
print("\n========== BUILDINGS BY SITE ==========")

site_report = metadata.groupby("site_id").agg(
    total_buildings=("building_id", "count"),
    buildings_with_electricity=(
        "building_id",
        lambda x: x.isin(electricity_buildings).sum()
    )
).sort_values("total_buildings", ascending=False)

print(site_report.to_string())

# 4. Building usage distribution
print("\n========== PRIMARY BUILDING USAGE ==========")
print(metadata["primaryspaceusage"].value_counts(dropna=False).to_string())

# 5. Meter availability
meter_columns = [
    "electricity",
    "hotwater",
    "chilledwater",
    "steam",
    "water",
    "irrigation",
    "solar",
    "gas"
]

print("\n========== METER AVAILABILITY ==========")

for column in meter_columns:
    if column in metadata.columns:
        available = metadata[column].notna().sum()
        print(
            f"{column}: {available} buildings "
            f"({available / len(metadata) * 100:.2f}%)"
        )

# 6. Missing-value percentages
print("\n========== METADATA MISSING VALUES ==========")

missing = (
    metadata.isna()
    .mean()
    .mul(100)
    .sort_values(ascending=False)
    .round(2)
)

print(missing.to_string())

# 7. Floor area availability
print("\n========== BUILDING AREA ==========")

for column in ["sqm", "sqft", "occupants", "numberoffloors"]:
    if column in metadata.columns:
        print(
            f"{column}: "
            f"{metadata[column].notna().sum()} non-missing values"
        )

# 8. Weather site distribution
print("\n========== WEATHER SITE COVERAGE ==========")

weather = pd.read_csv(
    DATA_DIR / "weather.csv",
    usecols=["site_id"]
)

print("Weather records:", len(weather))
print("Weather sites:", weather["site_id"].nunique())
print("\nRecords by site:")
print(weather["site_id"].value_counts().to_string())

print("\n========== AUDIT COMPLETED ==========")
