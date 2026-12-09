
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Energy Demand Prediction...")

# Load dataset
df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Sort readings by building and time
df = df.sort_values(["building_id", "timestamp"]).copy()

# Create prediction features
df["previous_hour"] = df.groupby("building_id")["electricity"].shift(1)
df["previous_24_hours"] = df.groupby("building_id")["electricity"].shift(24)

df["hour"] = df["timestamp"].dt.hour
df["day_of_week"] = df["timestamp"].dt.dayofweek
df["month"] = df["timestamp"].dt.month

# Target: electricity consumption in the next hour
df["target"] = df.groupby("building_id")["electricity"].shift(-1)

# Remove rows without historical or future readings
df = df.dropna().copy()

# Select features
features = [
    "electricity",
    "previous_hour",
    "previous_24_hours",
    "hour",
    "day_of_week",
    "month"
]

X = df[features]
y = df["target"]

# Chronological train-test split
split_index = int(len(df) * 0.80)

X_train = X.iloc[:split_index]
X_test = X.iloc[split_index:]

y_train = y.iloc[:split_index]
y_test = y.iloc[split_index:]

print("\nTraining readings:", len(X_train))
print("Testing readings:", len(X_test))

# Train Random Forest model
print("\nTraining Random Forest Regressor...")

model = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# Predictions
predictions = model.predict(X_test)

# Evaluate model
mae = mean_absolute_error(y_test, predictions)
rmse = np.sqrt(mean_squared_error(y_test, predictions))
r2 = r2_score(y_test, predictions)

print("\n========== MODEL EVALUATION ==========")
print("MAE:", round(mae, 2))
print("RMSE:", round(rmse, 2))
print("R2 Score:", round(r2, 4))

# Save predictions
results = X_test.copy()
results["building_id"] = df.loc[X_test.index, "building_id"]
results["actual_consumption"] = y_test
results["predicted_consumption"] = predictions

results.to_csv(
    REPORT_DIR / "energy_demand_predictions.csv",
    index=False
)

# Save model
joblib.dump(
    model,
    MODEL_DIR / "energy_demand_model.joblib"
)

# Save feature names
joblib.dump(
    features,
    MODEL_DIR / "energy_demand_features.joblib"
)

print("\nEnergy Demand Prediction Completed!")
print("Predictions saved in reports/")
print("Model saved in ml/models/")
