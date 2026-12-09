
import pandas as pd
import numpy as np
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
OUTPUT_DIR = BASE_DIR / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Smart Energy Optimization...")

# Load dataset
df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Identify time periods
df["hour"] = df["timestamp"].dt.hour
df["day_type"] = np.where(
    df["timestamp"].dt.dayofweek >= 5,
    "Weekend",
    "Weekday"
)

# Categorize usage periods
def classify_period(hour):
    if 0 <= hour < 6:
        return "Night"
    elif 6 <= hour < 12:
        return "Morning"
    elif 12 <= hour < 18:
        return "Afternoon"
    else:
        return "Evening"

df["period"] = df["hour"].apply(classify_period)

# Analyze average consumption by building and period
period_report = df.groupby(
    ["building_id", "period"]
)["electricity"].mean().reset_index()

period_report.rename(
    columns={"electricity": "average_consumption"},
    inplace=True
)

# Analyze night-time consumption
night_data = df[df["hour"] < 6]

night_report = night_data.groupby("building_id").agg(
    night_average=("electricity", "mean"),
    night_maximum=("electricity", "max"),
    night_readings=("electricity", "count")
).reset_index()

# Calculate overall average consumption for each building
building_average = df.groupby("building_id")[
    "electricity"
].mean().reset_index()

building_average.rename(
    columns={"electricity": "overall_average"},
    inplace=True
)

night_report = night_report.merge(
    building_average,
    on="building_id"
)

# Estimate possible reduction using a hypothetical 10% target
night_report["potential_reduction_10_percent"] = (
    night_report["night_average"] * 0.10
).round(2)

# Generate recommendations
def generate_recommendation(row):
    if row["night_average"] > row["overall_average"] * 0.5:
        return "Review overnight equipment and operating schedules"
    else:
        return "Monitor night-time consumption and maintain current schedules"

night_report["recommendation"] = night_report.apply(
    generate_recommendation,
    axis=1
)

# Save reports
period_report.to_csv(
    OUTPUT_DIR / "energy_period_analysis.csv",
    index=False
)

night_report.to_csv(
    OUTPUT_DIR / "energy_optimization_report.csv",
    index=False
)

# Display results
print("\n========== PERIOD-WISE ENERGY ANALYSIS ==========")
print(period_report.head(20).to_string(index=False))

print("\n========== NIGHT-TIME OPTIMIZATION REPORT ==========")
print(night_report.to_string(index=False))

print("\nOptimization Analysis Completed!")
print("Reports saved in:", OUTPUT_DIR)
