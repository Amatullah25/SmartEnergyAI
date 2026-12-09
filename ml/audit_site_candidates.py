
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"

metadata = pd.read_csv(DATA_DIR / "metadata.csv")

# Sites with the most buildings that have electricity data
electricity_columns = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    nrows=0
).columns.tolist()

electricity_buildings = set(electricity_columns) - {"timestamp"}

metadata["has_electricity"] = (
    metadata["building_id"].isin(electricity_buildings)
)

# Summarize sites
site_summary = (
    metadata[metadata["has_electricity"]]
    .groupby("site_id")
    .agg(
        buildings=("building_id", "count"),
        average_area_sqm=("sqm", "mean"),
        median_area_sqm=("sqm", "median"),
        building_types=("primaryspaceusage", "nunique")
    )
    .sort_values("buildings", ascending=False)
)

print("\n========== TOP SITE CANDIDATES ==========")
print(site_summary.head(10).round(2).to_string())

# Examine building types at the five largest sites
top_sites = site_summary.head(5).index

for site in top_sites:
    site_data = metadata[
        (metadata["site_id"] == site)
        & (metadata["has_electricity"])
    ]

    print(f"\n========== {site.upper()} BUILDING TYPES ==========")
    print(
        site_data["primaryspaceusage"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nArea statistics (sqm):")
    print(site_data["sqm"].describe().round(2).to_string())

print("\n========== SITE CANDIDATE AUDIT COMPLETED ==========")
