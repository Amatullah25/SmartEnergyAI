
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Energy Waste Detection...", flush=True)

# --------------------------------
# 2. Load dataset
# --------------------------------

print("\nLoading electricity dataset...", flush=True)

df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"])

print("Dataset loaded:", df.shape, flush=True)

# --------------------------------
# 3. Prepare features
# --------------------------------

print("\nPreparing features...", flush=True)

# Convert day and hour into useful cyclic features
df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)

df["day_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7)
df["day_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7)

features = [
    "electricity",
    "hour_sin",
    "hour_cos",
    "day_sin",
    "day_cos"
]

X = df[features].copy()

# --------------------------------
# 4. Scale features
# --------------------------------

print("\nScaling features...", flush=True)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# --------------------------------
# 5. Train Isolation Forest
# --------------------------------

print("\nTraining Isolation Forest...", flush=True)

model = IsolationForest(
    n_estimators=100,
    contamination=0.02,
    random_state=42,
    n_jobs=-1
)

model.fit(X_scaled)

# --------------------------------
# 6. Detect unusual readings
# --------------------------------

print("\nDetecting unusual consumption...", flush=True)

df["anomaly"] = model.predict(X_scaled)

# -1 means anomaly
#  1 means normal

df["energy_status"] = df["anomaly"].map({
    1: "Normal",
    -1: "Unusual Consumption"
})

# --------------------------------
# 7. Calculate results
# --------------------------------

anomalies = df[df["anomaly"] == -1].copy()

print("\n========== DETECTION RESULTS ==========")

print("Total readings:", len(df))
print("Unusual readings:", len(anomalies))

print(
    "Unusual reading percentage:",
    round(len(anomalies) / len(df) * 100, 2),
    "%"
)

# --------------------------------
# 8. Save results
# --------------------------------

print("\nSaving results...", flush=True)

output_file = REPORT_DIR / "energy_waste_detection.csv"

df.to_csv(output_file, index=False)

# Save trained model and scaler
joblib.dump(
    model,
    MODEL_DIR / "energy_waste_model.joblib"
)

joblib.dump(
    scaler,
    MODEL_DIR / "energy_waste_scaler.joblib"
)

# --------------------------------
# 9. Display unusual readings
# --------------------------------

print("\n========== SAMPLE UNUSUAL READINGS ==========")

print(
    anomalies[
        ["timestamp", "building_id", "electricity", "hour", "energy_status"]
    ].head(10).to_string(index=False)
)

print("\nEnergy Waste Detection completed!")

print("Results saved:", output_file)
print("Model saved:", MODEL_DIR)
