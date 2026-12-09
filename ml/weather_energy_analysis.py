
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

ELECTRICITY_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
WEATHER_FILE = BASE_DIR / "data" / "raw" / "weather.csv"
METADATA_FILE = BASE_DIR / "data" / "raw" / "metadata.csv"

REPORT_DIR = BASE_DIR / "reports"
GRAPH_DIR = REPORT_DIR / "graphs"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
GRAPH_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Weather-Based Energy Analysis...")

# Load datasets
electricity = pd.read_csv(ELECTRICITY_FILE)
weather = pd.read_csv(WEATHER_FILE)
metadata = pd.read_csv(METADATA_FILE)

print("Electricity dataset:", electricity.shape)
print("Weather dataset:", weather.shape)
print("Metadata dataset:", metadata.shape)

# Prepare timestamps
electricity["timestamp"] = pd.to_datetime(
    electricity["timestamp"], errors="coerce"
)

weather["timestamp"] = pd.to_datetime(
    weather["timestamp"], errors="coerce"
)

# Keep only buildings that have metadata
building_info = metadata[["building_id", "site_id"]].drop_duplicates()

electricity = electricity.merge(
    building_info,
    on="building_id",
    how="left"
)

# Select useful weather columns
weather_columns = [
    "timestamp",
    "site_id",
    "airTemperature",
    "cloudCoverage",
    "dewTemperature",
    "precipDepth1HR",
    "seaLvlPressure",
    "windSpeed"
]

available_columns = [
    col for col in weather_columns if col in weather.columns
]

weather = weather[available_columns].copy()

# Remove rows without timestamps or site IDs
electricity = electricity.dropna(
    subset=["timestamp", "site_id"]
)

weather = weather.dropna(
    subset=["timestamp", "site_id"]
)

# Average duplicate weather readings
weather_features = [
    col for col in available_columns
    if col not in ["timestamp", "site_id"]
]

weather = weather.groupby(
    ["timestamp", "site_id"],
    as_index=False
)[weather_features].mean()

# Merge electricity and weather
merged = electricity.merge(
    weather,
    on=["timestamp", "site_id"],
    how="inner"
)

print("\nMerged dataset shape:", merged.shape)

if merged.empty:
    raise ValueError(
        "No matching weather records found. Check timestamps and site IDs."
    )

# Calculate weather correlations
weather_correlations = []

for column in weather_features:
    if column in merged.columns:
        correlation = merged["electricity"].corr(merged[column])

        weather_correlations.append({
            "weather_feature": column,
            "correlation_with_electricity": correlation
        })

correlation_report = pd.DataFrame(weather_correlations)

correlation_report = correlation_report.sort_values(
    by="correlation_with_electricity",
    key=lambda values: values.abs(),
    ascending=False
)

# Building-wise weather analysis
building_report = merged.groupby("building_id").agg(
    average_electricity=("electricity", "mean"),
    average_temperature=("airTemperature", "mean"),
    average_wind_speed=("windSpeed", "mean")
).reset_index()

# Save reports
merged.to_csv(
    REPORT_DIR / "weather_energy_merged.csv",
    index=False
)

correlation_report.to_csv(
    REPORT_DIR / "weather_energy_correlation.csv",
    index=False
)

building_report.to_csv(
    REPORT_DIR / "building_weather_analysis.csv",
    index=False
)

# Plot temperature vs electricity
if "airTemperature" in merged.columns:
    plt.figure(figsize=(10, 6))

    sns.scatterplot(
        data=merged,
        x="airTemperature",
        y="electricity",
        alpha=0.3
    )

    plt.title("Temperature vs Electricity Consumption")
    plt.xlabel("Air Temperature")
    plt.ylabel("Electricity Consumption")
    plt.tight_layout()

    plt.savefig(
        GRAPH_DIR / "temperature_vs_electricity.png"
    )

    plt.close()

print("\n========== WEATHER CORRELATION RESULTS ==========")
print(correlation_report.to_string(index=False))

print("\n========== BUILDING-WISE WEATHER ANALYSIS ==========")
print(building_report.to_string(index=False))

print("\nWeather-Based Energy Analysis Completed!")
print("Reports saved in:", REPORT_DIR)
print("Graphs saved in:", GRAPH_DIR)
