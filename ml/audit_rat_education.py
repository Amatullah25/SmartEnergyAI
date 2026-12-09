
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"

print("\n========== RAT EDUCATION DATA QUALITY AUDIT ==========\n")

# Load metadata and select Rat Education buildings
metadata = pd.read_csv(DATA_DIR / "metadata.csv")

selected = metadata[
    (metadata["site_id"] == "Rat")
    & (metadata["primaryspaceusage"] == "Education")
].copy()

# Read only the selected electricity columns
available_columns = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    nrows=0
).columns.tolist()

building_ids = [
    building_id
    for building_id in selected["building_id"]
    if building_id in available_columns
]

print("Selected Education buildings:", len(building_ids))

electricity = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    usecols=["timestamp"] + building_ids
)

electricity["timestamp"] = pd.to_datetime(
    electricity["timestamp"],
    errors="coerce"
)

print("\n========== DATASET OVERVIEW ==========")
print("Rows:", len(electricity))
print("Buildings:", len(building_ids))
print("First timestamp:", electricity["timestamp"].min())
print("Last timestamp:", electricity["timestamp"].max())

# Calculate quality metrics for each building
records = []

for building_id in building_ids:
    values = electricity[building_id]

    records.append({
        "building_id": building_id,
        "sqm": selected.loc[
            selected["building_id"] == building_id, "sqm"
        ].iloc[0],
        "missing_pct": values.isna().mean() * 100,
        "zero_pct": (values == 0).mean() * 100,
        "unique_readings": values.nunique(),
        "average_electricity": values.mean(),
        "maximum_electricity": values.max()
    })

report = pd.DataFrame(records)

print("\n========== DATA QUALITY SUMMARY ==========")
print(
    report[
        ["missing_pct", "zero_pct", "average_electricity"]
    ].describe().round(2).to_string()
)

print("\n========== BUILDING QUALITY FLAGS ==========")
print("Buildings with missing readings:",
      (report["missing_pct"] > 0).sum())

print("Buildings with more than 20% zero readings:",
      (report["zero_pct"] > 20).sum())

print("Buildings with constant readings:",
      (report["unique_readings"] <= 1).sum())

print("\n========== BUILDING DETAILS ==========")
print(
    report.sort_values("missing_pct", ascending=False)
    .round(2)
    .to_string(index=False)
)

# Save the audit report
output_dir = BASE_DIR / "reports"
output_dir.mkdir(exist_ok=True)

report.to_csv(
    output_dir / "rat_education_quality_audit.csv",
    index=False
)

print("\nReport saved to reports/rat_education_quality_audit.csv")
print("\n========== AUDIT COMPLETED ==========")
