
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import joblib

from pathlib import Path
from sklearn.metrics import mean_absolute_error

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

PREDICTION_FILE = REPORT_DIR / "energy_demand_predictions.csv"
MODEL_FILE = MODEL_DIR / "energy_demand_model.joblib"

print("Starting Energy Prediction Visualization...")

# Load data and model
df = pd.read_csv(PREDICTION_FILE)
model = joblib.load(MODEL_FILE)

# Create visualization folder
GRAPH_DIR = REPORT_DIR / "graphs"
GRAPH_DIR.mkdir(parents=True, exist_ok=True)

# 1. Actual vs Predicted Consumption
sample = df.head(200).reset_index(drop=True)

plt.figure(figsize=(12, 6))

plt.plot(
    sample.index,
    sample["actual_consumption"],
    label="Actual Consumption"
)

plt.plot(
    sample.index,
    sample["predicted_consumption"],
    label="Predicted Consumption"
)

plt.title("Actual vs Predicted Energy Consumption")
plt.xlabel("Test Reading")
plt.ylabel("Electricity Consumption")
plt.legend()
plt.tight_layout()

plt.savefig(GRAPH_DIR / "actual_vs_predicted.png")
plt.close()

# 2. Prediction Error Distribution
df["prediction_error"] = (
    df["actual_consumption"] - df["predicted_consumption"]
)

plt.figure(figsize=(10, 6))

sns.histplot(
    df["prediction_error"],
    bins=40,
    kde=True
)

plt.title("Energy Prediction Error Distribution")
plt.xlabel("Prediction Error")
plt.ylabel("Frequency")
plt.tight_layout()

plt.savefig(GRAPH_DIR / "prediction_error.png")
plt.close()

# 3. Feature Importance
feature_names = joblib.load(
    MODEL_DIR / "energy_demand_features.joblib"
)

importance = pd.DataFrame({
    "Feature": feature_names,
    "Importance": model.feature_importances_
})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

plt.figure(figsize=(10, 6))

sns.barplot(
    data=importance,
    x="Importance",
    y="Feature"
)

plt.title("Energy Demand Prediction - Feature Importance")
plt.tight_layout()

plt.savefig(GRAPH_DIR / "feature_importance.png")
plt.close()

# Save feature importance report
importance.to_csv(
    REPORT_DIR / "feature_importance.csv",
    index=False
)

print("\nVisualization Completed!")
print("Graphs saved in:", GRAPH_DIR)
print("Feature importance report saved in reports/")
