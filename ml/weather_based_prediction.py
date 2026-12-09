
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

ELECTRICITY_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
WEATHER_FILE = BASE_DIR / "data" / "raw" / "weather.csv"
METADATA_FILE = BASE_DIR / "data" / "raw" / "metadata.csv"

REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Weather-Based Energy Prediction...")

# Load datasets
electricity = pd.read_csv(ELECTRICITY_FILE)
weather = pd.read_csv(WEATHER_FILE)
metadata = pd.read_csv(METADATA_FILE)

electricity["timestamp"] = pd.to_datetime(electricity["timestamp"])
weather["timestamp"] = pd.to_datetime(weather["timestamp"])

# Add building site information
building_info = metadata[["building_id", "site_id"]].drop_duplicates()

df = electricity.merge(
    building_info,
    on="building_id",
    how="left"
)

# Sort electricity readings
df = df.sort_values(
    ["building_id", "timestamp"]
).copy()

# Create historical features
df["previous_hour"] = df.groupby("building_id")["electricity"].shift(1)
df["previous_24_hours"] = df.groupby("building_id")["electricity"].shift(24)

df["hour"] = df["timestamp"].dt.hour
df["day_of_week"] = df["timestamp"].dt.day_of_week
df["month"] = df["timestamp"].dt.month

# Predict next hour's electricity consumption
df["target"] = df.groupby("building_id")["electricity"].shift(-1)

# Keep useful weather columns
weather_columns = [
    "timestamp",
    "site_id",
    "airTemperature",
    "dewTemperature",
    "cloudCoverage",
    "windSpeed",
    "seaLvlPressure",
    "precipDepth1HR"
]

available_weather = [
    col for col in weather_columns if col in weather.columns
]

if len(available_weather) < 3:
    raise ValueError("Expected weather columns were not found.")

weather = weather[available_weather].copy()

# Average duplicate weather readings
weather_features = [
    col for col in available_weather
    if col not in ["timestamp", "site_id"]
]

weather = weather.groupby(
    ["timestamp", "site_id"],
    as_index=False
)[weather_features].mean()

# Merge weather with electricity
df = df.merge(
    weather,
    on=["timestamp", "site_id"],
    how="left"
)

# Remove rows without historical or target values
df = df.dropna(
    subset=["previous_hour", "previous_24_hours", "target"]
).copy()

# Historical features
base_features = [
    "electricity",
    "previous_hour",
    "previous_24_hours",
    "hour",
    "day_of_week",
    "month"
]

# Weather features
weather_features = [
    col for col in weather_features
    if col in df.columns
]

# Chronological split separately for each building
df["row_number"] = df.groupby("building_id").cumcount()
df["building_size"] = df.groupby("building_id")["target"].transform("size")

train_mask = df["row_number"] < (df["building_size"] * 0.80)

train_data = df[train_mask].copy()
test_data = df[~train_mask].copy()

print("\nTraining readings:", len(train_data))
print("Testing readings:", len(test_data))
print("Weather features:", weather_features)

# Prepare historical model data
X_train_base = train_data[base_features]
X_test_base = test_data[base_features]

y_train = train_data["target"]
y_test = test_data["target"]

# Train Model 1: Historical electricity only
print("\nTraining Model 1: Historical Data...")

model_base = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    random_state=42,
    n_jobs=-1
)

model_base.fit(X_train_base, y_train)
pred_base = model_base.predict(X_test_base)

# Prepare weather model data
X_train_weather = train_data[base_features + weather_features].copy()
X_test_weather = test_data[base_features + weather_features].copy()

# Fill missing weather values using training medians
weather_medians = X_train_weather[weather_features].median()

X_train_weather[weather_features] = (
    X_train_weather[weather_features].fillna(weather_medians)
)

X_test_weather[weather_features] = (
    X_test_weather[weather_features].fillna(weather_medians)
)

# Train Model 2: Historical data + Weather
print("\nTraining Model 2: Historical Data + Weather...")

model_weather = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    random_state=42,
    n_jobs=-1
)

model_weather.fit(X_train_weather, y_train)
pred_weather = model_weather.predict(X_test_weather)

# Evaluation function
def evaluate_model(actual, predicted):
    return {
        "MAE": round(mean_absolute_error(actual, predicted), 3),
        "RMSE": round(np.sqrt(mean_squared_error(actual, predicted)), 3),
        "R2": round(r2_score(actual, predicted), 4)
    }

base_results = evaluate_model(y_test, pred_base)
weather_results = evaluate_model(y_test, pred_weather)

# Compare results
comparison = pd.DataFrame([
    {"Model": "Historical Data Only", **base_results},
    {"Model": "Historical Data + Weather", **weather_results}
])

print("\n========== MODEL COMPARISON ==========")
print(comparison.to_string(index=False))

# Save comparison
comparison.to_csv(
    REPORT_DIR / "weather_model_comparison.csv",
    index=False
)

# Save models
joblib.dump(
    model_base,
    MODEL_DIR / "historical_energy_model.joblib"
)

joblib.dump(
    model_weather,
    MODEL_DIR / "weather_energy_model.joblib"
)

joblib.dump(
    base_features,
    MODEL_DIR / "historical_energy_features.joblib"
)

joblib.dump(
    base_features + weather_features,
    MODEL_DIR / "weather_energy_features.joblib"
)

joblib.dump(
    weather_medians,
    MODEL_DIR / "weather_feature_medians.joblib"
)

# Save predictions
predictions = test_data[
    ["timestamp", "building_id", "target"]
].copy()

predictions["historical_prediction"] = pred_base
predictions["weather_prediction"] = pred_weather

predictions.rename(
    columns={"target": "actual_consumption"},
    inplace=True
)

predictions.to_csv(
    REPORT_DIR / "weather_energy_predictions.csv",
    index=False
)

print("\nWeather-Based Energy Prediction Completed!")
print("Comparison saved in reports/")
print("Models saved in ml/models/")
