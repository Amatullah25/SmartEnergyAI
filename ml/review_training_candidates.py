
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

print("\n========== CANDIDATE BUILDING REVIEW ==========\n")

# Load the initial candidate list
candidates = pd.read_csv(
    REPORT_DIR / "rat_education_training_candidates.csv"
)

building_ids = candidates["building_id"].tolist()

# Load electricity readings for the 56 candidates
df = pd.read_csv(
    DATA_DIR / "electricity_cleaned.csv",
    usecols=["timestamp"] + building_ids
)

records = []

for _, building in candidates.iterrows():

    bid = building["building_id"]
    values = df[bid].dropna()

    average = values.mean()
    sqm = building["sqm"]

    records.append({
        "building_id": bid,
        "sqm": sqm,
        "average_electricity": average,
        "median_electricity": values.median(),
        "p95_electricity": values.quantile(0.95),
        "std_electricity": values.std(),
        "average_per_sqm": (
            average / sqm if sqm > 0 else None
        ),
        "unique_readings": values.nunique(),
        "zero_pct": (values.eq(0).mean() * 100),
        "negative_pct": (values.lt(0).mean() * 100),
        "coefficient_variation": (
            values.std() / average if average != 0 else None
        )
    })

report = pd.DataFrame(records)

# Compare buildings with the cohort median
median_intensity = report["average_per_sqm"].median()

report["intensity_ratio"] = (
    report["average_per_sqm"] / median_intensity
)

# Flags for manual investigation
report["low_intensity_warning"] = (
    report["intensity_ratio"] < 0.1
)

report["high_intensity_warning"] = (
    report["intensity_ratio"] > 10
)

report["low_unique_readings_warning"] = (
    report["unique_readings"] < 50
)

report["review_required"] = (
    report["low_intensity_warning"]
    | report["high_intensity_warning"]
    | report["low_unique_readings_warning"]
    | (report["zero_pct"] > 20)
    | (report["negative_pct"] > 0)
)

# Display results
print("Candidates reviewed:", len(report))
print("Median average reading per sqm:", round(median_intensity, 6))

print("\n========== LOWEST ELECTRICITY INTENSITY ==========")

print(
    report.sort_values("average_per_sqm")
    .head(10)
    .round(4)
    .to_string(index=False)
)

print("\n========== HIGHEST ELECTRICITY INTENSITY ==========")

print(
    report.sort_values(
        "average_per_sqm",
        ascending=False
    )
    .head(10)
    .round(4)
    .to_string(index=False)
)

print("\n========== BUILDINGS REQUIRING REVIEW ==========")

print(
    report[report["review_required"]]
    .round(4)
    .to_string(index=False)
)

# Save report
output_file = REPORT_DIR / "training_candidate_review.csv"

report.to_csv(output_file, index=False)

print("\nReport saved at:", output_file)
print("\n========== REVIEW COMPLETED ==========\n")
