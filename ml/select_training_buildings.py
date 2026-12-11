
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

print("\n========== TRAINING COHORT SELECTION ==========\n")

# 1. Load building metadata
metadata = pd.read_csv(DATA_DIR / "metadata.csv")

# 2. Select Rat site Education buildings
selected = metadata[
    (metadata["site_id"] == "Rat")
    & (metadata["primaryspaceusage"] == "Education")
].copy()

# 3. Find buildings available in electricity data
columns = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    nrows=0
).columns.tolist()

building_ids = [
    bid for bid in selected["building_id"]
    if bid in columns
]

# 4. Load electricity readings
df = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    usecols=["timestamp"] + building_ids
)

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce"
)

df = df.sort_values("timestamp").reset_index(drop=True)


# Helper: calculate longest consecutive True sequence
def longest_true_run(mask):
    groups = (~mask).cumsum()
    runs = mask.groupby(groups).sum()

    return int(runs.max()) if not runs.empty else 0


# 5. Audit every building
records = []

for bid in building_ids:

    values = df[bid]

    missing_mask = values.isna()
    zero_mask = values.eq(0).fillna(False)

    # Consecutive missing hours
    longest_missing = longest_true_run(missing_mask)

    # Consecutive identical readings
    same_as_previous = (
        values.notna()
        & values.eq(values.shift())
    )

    repeated_groups = (~same_as_previous).cumsum()

    repeated_runs = same_as_previous.groupby(
        repeated_groups
    ).sum()

    # Add one because the first reading in a repeated sequence
    # is not counted by same_as_previous
    longest_repeated = (
        int(repeated_runs.max()) + 1
        if repeated_runs.max() > 0 else 0
    )

    # Consecutive zero readings
    longest_zero = longest_true_run(zero_mask)

    area = selected.loc[
        selected["building_id"] == bid,
        "sqm"
    ].iloc[0]

    records.append({
        "building_id": bid,
        "sqm": area,
        "missing_pct": missing_mask.mean() * 100,
        "zero_pct": zero_mask.mean() * 100,
        "longest_missing_hours": longest_missing,
        "longest_repeated_hours": longest_repeated,
        "longest_zero_hours": longest_zero,
        "average_electricity": values.mean()
    })


# 6. Create quality report
report = pd.DataFrame(records)

# Initial screening criteria
report["missing_ok"] = report["missing_pct"] <= 5

report["missing_gap_ok"] = (
    report["longest_missing_hours"] <= 24
)

report["quality_candidate"] = (
    report["missing_ok"]
    & report["missing_gap_ok"]
)

# Warnings for manual review
report["zero_warning"] = report["zero_pct"] > 20
report["repeated_warning"] = (
    report["longest_repeated_hours"] > 24
)


# 7. Select initial training candidates
candidates = report[
    report["quality_candidate"]
].copy()


# 8. Display results
print("Total buildings:", len(report))

print(
    "Buildings with <= 5% missing:",
    report["missing_ok"].sum()
)

print(
    "Buildings passing initial quality screening:",
    len(candidates)
)

print(
    "Buildings with >20% zero readings:",
    report["zero_warning"].sum()
)

print(
    "Buildings with repeated readings lasting >24 hours:",
    report["repeated_warning"].sum()
)

print("\n========== TRAINING CANDIDATES ==========")

print(
    candidates.sort_values("missing_pct")
    .round(2)
    .to_string(index=False)
)

print("\n========== BUILDINGS REQUIRING REVIEW ==========")

print(
    report[
        (~report["quality_candidate"])
        | report["zero_warning"]
        | report["repeated_warning"]
    ][
        [
            "building_id",
            "missing_pct",
            "zero_pct",
            "longest_missing_hours",
            "longest_repeated_hours"
        ]
    ]
    .round(2)
    .to_string(index=False)
)


# 9. Save reports
report.to_csv(
    REPORT_DIR / "rat_education_full_quality_report.csv",
    index=False
)

candidates.to_csv(
    REPORT_DIR / "rat_education_training_candidates.csv",
    index=False
)

print("\nReports saved in:", REPORT_DIR)

print("\n========== COHORT AUDIT COMPLETED ==========\n")
