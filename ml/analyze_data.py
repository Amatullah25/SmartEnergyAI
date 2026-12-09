
import pandas as pd
from pathlib import Path

# Project path
BASE_DIR = Path(__file__).resolve().parents[1]

# Processed dataset
DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"

print("Loading processed electricity data...")

df = pd.read_csv(DATA_FILE)

# 1. Basic information
print("\n========== DATASET INFORMATION ==========")
print("Dataset shape:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())

# 2. Missing values
print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

# 3. Zero consumption
print("\n========== ZERO CONSUMPTION ==========")
zero_count = (df["electricity"] == 0).sum()
print("Zero readings:", zero_count)
print("Zero percentage:", round(zero_count / len(df) * 100, 2), "%")

# 4. Electricity statistics
print("\n========== ELECTRICITY STATISTICS ==========")
print(df["electricity"].describe())

# 5. Consumption by building
print("\n========== BUILDING-WISE CONSUMPTION ==========")

building_stats = df.groupby("building_id")["electricity"].agg(
    ["mean", "min", "max", "sum"]
).round(2)

print(building_stats)

# 6. Highest average consumption
print("\n========== TOP 5 BUILDINGS ==========")

top_buildings = building_stats.sort_values(
    by="mean", ascending=False
).head(5)

print(top_buildings)

# 7. Save analysis report
report_file = BASE_DIR / "reports" / "data_analysis.csv"
report_file.parent.mkdir(parents=True, exist_ok=True)

building_stats.to_csv(report_file)

print("\nAnalysis completed!")
print("Report saved at:", report_file)


# 8. Zero readings by building

print("\n========== ZERO READINGS BY BUILDING ==========")

zero_analysis = df.groupby("building_id").apply(
    lambda group: pd.Series({
        "total_readings": len(group),
        "zero_readings": (group["electricity"] == 0).sum(),
        "zero_percentage": round(
            (group["electricity"] == 0).mean() * 100, 2
        )
    }),
    include_groups=False
)

print(zero_analysis)
