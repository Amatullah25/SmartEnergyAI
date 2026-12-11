
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

print("\n========== TRAINING HISTORY CHECK ==========\n")

# Load candidates and review results
candidates = pd.read_csv(
    REPORT_DIR / "rat_education_training_candidates.csv"
)

review = pd.read_csv(
    REPORT_DIR / "training_candidate_review.csv"
)

# Exclude the two flagged buildings for initial training
excluded = ["Rat_education_Barbara", "Rat_education_Cinthia"]

building_ids = [
    bid for bid in candidates["building_id"]
    if bid not in excluded
]

# Load selected electricity readings
df = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    usecols=["timestamp"] + building_ids
)

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce"
)

df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

records = []

for bid in building_ids:

    values = df[bid]

    valid = values.notna()

    records.append({
        "building_id": bid,
        "total_hours": len(values),
        "valid_hours": valid.sum(),
        "missing_hours": values.isna().sum(),
        "coverage_pct": valid.mean() * 100,
        "first_valid": (
            df.loc[valid, "timestamp"].min()
            if valid.any() else None
        ),
        "last_valid": (
            df.loc[valid, "timestamp"].max()
            if valid.any() else None
        ),
        "unique_readings": values.nunique(),
        "average_electricity": values.mean()
    })

report = pd.DataFrame(records)

# Sort by data coverage
report = report.sort_values(
    "coverage_pct",
    ascending=True
)

print("Buildings checked:", len(report))

print("\n========== LOWEST DATA COVERAGE ==========")

print(
    report.head(15)
    .round(2)
    .to_string(index=False)
)

print("\n========== COVERAGE SUMMARY ==========")

print(
    report["coverage_pct"].describe().round(2)
)

output_file = REPORT_DIR / "training_history_report.csv"

report.to_csv(output_file, index=False)

print("\nReport saved at:", output_file)

print("\n========== HISTORY CHECK COMPLETED ==========\n")
