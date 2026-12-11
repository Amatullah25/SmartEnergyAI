
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
OUTPUT_DIR = BASE_DIR / "reports"

BUILDINGS = [
    "Rat_education_Elsie",
    "Rat_education_Tania",
    "Rat_education_Brett",
    "Rat_education_Salvatore",
    "Rat_education_Theo"
]

print("Investigating daily consumption patterns...")

# Load only the five buildings
df = pd.read_csv(
    ELECTRICITY_FILE,
    usecols=["timestamp"] + BUILDINGS
)

df["timestamp"] = pd.to_datetime(df["timestamp"])

# Convert to long format
df = df.melt(
    id_vars="timestamp",
    var_name="building_id",
    value_name="consumption"
)

df["consumption"] = pd.to_numeric(
    df["consumption"],
    errors="coerce"
)

# Keep valid non-negative readings
df = df.dropna(subset=["consumption"])
df = df[df["consumption"] >= 0]

# Daily statistics
df["date"] = df["timestamp"].dt.floor("D")

daily = (
    df.groupby(["building_id", "date"])
    .agg(
        daily_mean=("consumption", "mean"),
        daily_median=("consumption", "median"),
        daily_max=("consumption", "max"),
        zero_readings=(
            "consumption",
            lambda x: (x == 0).sum()
        ),
        valid_readings=("consumption", "count"),
        unique_readings=("consumption", "nunique")
    )
    .reset_index()
)

daily["zero_percentage"] = (
    daily["zero_readings"] /
    daily["valid_readings"] * 100
)

daily.to_csv(
    OUTPUT_DIR / "suspect_buildings_daily.csv",
    index=False
)

# Weekly summaries
weekly = (
    df.set_index("timestamp")
    .groupby("building_id")["consumption"]
    .resample("7D")
    .agg(["mean", "median", "count"])
    .reset_index()
)

weekly.rename(columns={
    "timestamp": "week_start",
    "mean": "weekly_mean",
    "median": "weekly_median",
    "count": "valid_readings"
}, inplace=True)

weekly.to_csv(
    OUTPUT_DIR / "suspect_buildings_weekly.csv",
    index=False
)

# Compare consecutive weekly medians
weekly["previous_median"] = (
    weekly.groupby("building_id")["weekly_median"]
    .shift(1)
)

weekly["change_percentage"] = np.where(
    weekly["previous_median"] > 0,
    (
        (weekly["weekly_median"] -
         weekly["previous_median"])
        / weekly["previous_median"]
    ) * 100,
    np.nan
)

# Flag large weekly changes
changes = weekly[
    (weekly["change_percentage"].abs() >= 40) &
    (weekly["valid_readings"] >= 100) &
    (weekly["previous_median"] > 0)
].copy()

changes = changes.sort_values(
    "change_percentage",
    key=lambda x: x.abs(),
    ascending=False
)

changes.to_csv(
    OUTPUT_DIR / "suspect_buildings_change_events.csv",
    index=False
)

print("\n========== MAJOR WEEKLY CHANGES ==========")

if changes.empty:
    print("No major weekly changes detected.")
else:
    print(
        changes[
            [
                "building_id",
                "week_start",
                "previous_median",
                "weekly_median",
                "change_percentage"
            ]
        ].to_string(index=False)
    )

print("\nReports saved:")
print("1. suspect_buildings_daily.csv")
print("2. suspect_buildings_weekly.csv")
print("3. suspect_buildings_change_events.csv")

print("\nInvestigation completed.")
