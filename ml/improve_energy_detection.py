
import pandas as pd
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

# Project folder
BASE_DIR = Path(__file__).resolve().parents[1]

# File paths
DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
OUTPUT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

print("Starting Improved Energy Waste Detection...")

# Load dataset
df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Prepare time features
df["hour_sin"] = __import__("numpy").sin(2 * __import__("numpy").pi * df["hour"] / 24)
df["hour_cos"] = __import__("numpy").cos(2 * __import__("numpy").pi * df["hour"] / 24)

df["day_sin"] = __import__("numpy").sin(
    2 * __import__("numpy").pi * df["day_of_week"] / 7
)
df["day_cos"] = __import__("numpy").cos(
    2 * __import__("numpy").pi * df["day_of_week"] / 7
)

# Create output column
df["anomaly"] = 1
df["energy_status"] = "Normal Consumption"

# Train a separate model for each building
for building in df["building_id"].unique():

    print(f"Processing: {building}")

    building_data = df[df["building_id"] == building].copy()

    features = [
        "electricity",
        "hour_sin",
        "hour_cos",
        "day_sin",
        "day_cos"
    ]

    scaler = StandardScaler()
    X = scaler.fit_transform(building_data[features])

    model = IsolationForest(
        n_estimators=100,
        contamination=0.02,
        random_state=42,
        n_jobs=-1
    )

    predictions = model.fit_predict(X)

    df.loc[building_data.index, "anomaly"] = predictions

    df.loc[
        building_data.index[predictions == -1],
        "energy_status"
    ] = "Unusual Consumption"

    # Save each building's model and scaler
    safe_name = building.replace(" ", "_")

    import joblib

    joblib.dump(
        model,
        MODEL_DIR / f"{safe_name}_anomaly_model.joblib"
    )

    joblib.dump(
        scaler,
        MODEL_DIR / f"{safe_name}_scaler.joblib"
    )

# Results
anomalies = df[df["anomaly"] == -1]

print("\n========== IMPROVED DETECTION RESULTS ==========")
print("Total readings:", len(df))
print("Unusual readings:", len(anomalies))
print(
    "Unusual percentage:",
    round(len(anomalies) / len(df) * 100, 2),
    "%"
)

# Building-wise report
report = df.groupby("building_id").agg(
    total_readings=("electricity", "count"),
    unusual_readings=("anomaly", lambda x: (x == -1).sum()),
    average_consumption=("electricity", "mean")
)

report["unusual_percentage"] = (
    report["unusual_readings"] / report["total_readings"] * 100
).round(2)

report["average_consumption"] = report[
    "average_consumption"
].round(2)

# Save reports
df.to_csv(
    OUTPUT_DIR / "improved_energy_detection.csv",
    index=False
)

report.to_csv(
    OUTPUT_DIR / "improved_building_report.csv"
)

print("\n========== BUILDING-WISE RESULTS ==========")
print(report)

print("\nImproved Energy Detection Completed!")
print("Results saved in:", OUTPUT_DIR)
print("Models saved in:", MODEL_DIR)
