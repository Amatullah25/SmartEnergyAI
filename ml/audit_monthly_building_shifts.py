
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

COHORT_FILE = BASE_DIR / "reports" / "final_training_cohort.csv"
ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
OUTPUT_DIR = BASE_DIR / "reports"

print("Investigating monthly building consumption shifts...")

# Load selected buildings
cohort = pd.read_csv(COHORT_FILE)
building_ids = cohort["building_id"].astype(str).tolist()

# Load electricity data
df = pd.read_csv(
    ELECTRICITY_FILE,
    usecols=["timestamp"] + building_ids
)

df["timestamp"] = pd.to_datetime(df["timestamp"])

# Convert wide data into long format
df = df.melt(
    id_vars="timestamp",
    var_name="building_id",
    value_name="consumption"
)

df["consumption"] = pd.to_numeric(
    df["consumption"],
    errors="coerce"
)

df = df.dropna(subset=["consumption"])
df = df[df["consumption"] >= 0]

df["year"] = df["timestamp"].dt.year
df["month"] = df["timestamp"].dt.month

# Focus on buildings requiring investigation
target_buildings = [
    "Rat_education_Elsie",
    "Rat_education_Tania",
    "Rat_education_Brett",
    "Rat_education_Salvatore",
    "Rat_education_Theo"
]

df = df[df["building_id"].isin(target_buildings)]

# Monthly consumption averages
monthly = (
    df.groupby(
        ["building_id", "year", "month"]
    )["consumption"]
    .agg(["mean", "count"])
    .reset_index()
)

monthly.rename(
    columns={
        "mean": "average_consumption",
        "count": "valid_readings"
    },
    inplace=True
)

monthly.to_csv(
    OUTPUT_DIR / "monthly_building_shift_audit.csv",
    index=False
)

# Display results
for building in target_buildings:

    print(f"\n========== {building} ==========")

    building_data = monthly[
        monthly["building_id"] == building
    ]

    print(
        building_data[
            ["year", "month", "average_consumption", "valid_readings"]
        ].to_string(index=False)
    )

print("\nReport saved:")
print(OUTPUT_DIR / "monthly_building_shift_audit.csv")
print("\nMonthly investigation completed.")
