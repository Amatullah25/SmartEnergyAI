
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

# Load screened candidates
candidates = pd.read_csv(
    REPORT_DIR / "rat_education_training_candidates.csv"
)

# Load detailed quality review
review = pd.read_csv(
    REPORT_DIR / "training_candidate_review.csv"
)

# Exclude suspicious buildings
excluded = [
    "Rat_education_Barbara",
    "Rat_education_Cinthia"
]

final_cohort = candidates[
    ~candidates["building_id"].isin(excluded)
].copy()

# Add data coverage information
history = pd.read_csv(
    REPORT_DIR / "training_history_report.csv"
)

final_cohort = final_cohort.merge(
    history[
        ["building_id", "coverage_pct", "valid_hours"]
    ],
    on="building_id",
    how="left"
)

# Add intensity information
final_cohort = final_cohort.merge(
    review[
        ["building_id", "average_per_sqm"]
    ],
    on="building_id",
    how="left"
)

# Save final cohort
output = REPORT_DIR / "final_training_cohort.csv"

final_cohort.to_csv(output, index=False)

print("\n========== FINAL TRAINING COHORT ==========")
print("Selected buildings:", len(final_cohort))
print("Excluded buildings:", len(excluded))
print(
    "Average coverage:",
    round(final_cohort["coverage_pct"].mean(), 2),
    "%"
)
print("Saved at:", output)
print("\n========== COMPLETED ==========\n")
