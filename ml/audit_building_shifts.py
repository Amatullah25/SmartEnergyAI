
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

COHORT_FILE = BASE_DIR / "reports" / "final_training_cohort.csv"
ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

print("Auditing building consumption changes: 2016 vs 2017...")

# Load selected buildings
cohort = pd.read_csv(COHORT_FILE)
building_ids = cohort["building_id"].astype(str).tolist()

# Load only selected buildings
df = pd.read_csv(
    ELECTRICITY_FILE,
    usecols=["timestamp"] + building_ids
)

df["timestamp"] = pd.to_datetime(df["timestamp"])
df["year"] = df["timestamp"].dt.year

# Convert wide data into long format
long_df = df.melt(
    id_vars=["timestamp", "year"],
    var_name="building_id",
    value_name="electricity"
)

long_df["electricity"] = pd.to_numeric(
    long_df["electricity"],
    errors="coerce"
)

# Keep 2016 and 2017
long_df = long_df[
    long_df["year"].isin([2016, 2017])
].copy()

# Calculate yearly statistics
yearly = (
    long_df.groupby(["building_id", "year"])
    .agg(
        average_electricity=("electricity", "mean"),
        median_electricity=("electricity", "median"),
        valid_readings=("electricity", "count"),
        zero_readings=(
            "electricity",
            lambda x: (x == 0).sum()
        )
    )
    .reset_index()
)

# Separate years
avg = yearly.pivot(
    index="building_id",
    columns="year",
    values="average_electricity"
)

median = yearly.pivot(
    index="building_id",
    columns="year",
    values="median_electricity"
)

counts = yearly.pivot(
    index="building_id",
    columns="year",
    values="valid_readings"
)

zeros = yearly.pivot(
    index="building_id",
    columns="year",
    values="zero_readings"
)

report = pd.DataFrame(index=avg.index)

report["average_2016"] = avg.get(2016)
report["average_2017"] = avg.get(2017)

report["median_2016"] = median.get(2016)
report["median_2017"] = median.get(2017)

report["valid_readings_2016"] = counts.get(2016)
report["valid_readings_2017"] = counts.get(2017)

report["zero_readings_2016"] = zeros.get(2016)
report["zero_readings_2017"] = zeros.get(2017)

report["change_percent"] = (
    (
        report["average_2017"] -
        report["average_2016"]
    )
    / report["average_2016"].replace(0, float("nan"))
) * 100

report = report.reset_index()

# Flag large changes for investigation
report["investigation_flag"] = (
    report["change_percent"].abs() > 30
)

report = report.sort_values(
    "change_percent",
    key=lambda x: x.abs(),
    ascending=False
)

output_file = REPORT_DIR / "building_yearly_shift_audit.csv"

report.to_csv(output_file, index=False)

print("\n========== YEARLY BUILDING COMPARISON ==========")

print(
    report[
        [
            "building_id",
            "average_2016",
            "average_2017",
            "change_percent",
            "valid_readings_2016",
            "valid_readings_2017",
            "investigation_flag"
        ]
    ].head(20).round(2).to_string(index=False)
)

print("\nBuildings with changes above 30%:",
      int(report["investigation_flag"].sum()))

print("\nReport saved:", output_file)
print("\nAudit completed.")
