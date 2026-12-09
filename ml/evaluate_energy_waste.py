
import pandas as pd
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = BASE_DIR / "reports" / "energy_waste_detection.csv"

OUTPUT_DIR = BASE_DIR / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Energy Waste Evaluation...")

# --------------------------------
# 2. Load detection results
# --------------------------------

df = pd.read_csv(DATA_FILE)

print("\nDataset loaded:", df.shape)

# --------------------------------
# 3. Separate unusual readings
# --------------------------------

anomalies = df[df["anomaly"] == -1].copy()

print("\n========== OVERALL RESULTS ==========")

print("Total readings:", len(df))
print("Unusual readings:", len(anomalies))

# --------------------------------
# 4. Building-wise evaluation
# --------------------------------

print("\n========== BUILDING-WISE ANALYSIS ==========")

building_report = df.groupby("building_id").apply(
    lambda group: pd.Series({
        "total_readings": len(group),
        "unusual_readings": (group["anomaly"] == -1).sum(),
        "unusual_percentage": round(
            (group["anomaly"] == -1).mean() * 100, 2
        ),
        "average_consumption": round(
            group["electricity"].mean(), 2
        ),
        "average_unusual_consumption": round(
            group.loc[group["anomaly"] == -1, "electricity"].mean(), 2
        )
    }),
    include_groups=False
)

building_report = building_report.sort_values(
    by="unusual_percentage",
    ascending=False
)

print(building_report)

# --------------------------------
# 5. Night-time unusual readings
# --------------------------------

print("\n========== NIGHT-TIME ANALYSIS ==========")

# Night-time: 10 PM to 6 AM
night_anomalies = anomalies[
    (anomalies["hour"] >= 22) |
    (anomalies["hour"] < 6)
]

print("Night-time unusual readings:", len(night_anomalies))

print(
    "Night-time percentage of unusual readings:",
    round(len(night_anomalies) / max(len(anomalies), 1) * 100, 2),
    "%"
)

# --------------------------------
# 6. Most unusual buildings
# --------------------------------

print("\n========== TOP 5 BUILDINGS ==========")

print(building_report.head(5))

# --------------------------------
# 7. Save reports
# --------------------------------

building_report.to_csv(
    OUTPUT_DIR / "building_energy_waste_report.csv"
)

night_anomalies.to_csv(
    OUTPUT_DIR / "night_time_energy_anomalies.csv",
    index=False
)

print("\nEvaluation completed!")

print("Building report saved.")
print("Night-time report saved.")
