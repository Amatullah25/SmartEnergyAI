
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "reports" / "expected_energy_predictions.csv"

BUILDING_OUTPUT = BASE_DIR / "reports" / "model_evaluation_by_building.csv"
PORTFOLIO_OUTPUT = BASE_DIR / "reports" / "model_evaluation_portfolio.csv"

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

print("\nLoading prediction data...")

df = pd.read_csv(INPUT_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"])

print("Rows loaded:", len(df))
print("Buildings:", df["building_id"].nunique())

actual_col = "actual_consumption"

models = {
    "Historical Profile Baseline": "baseline_prediction",
    "AI Building + Calendar": "historical_ai_prediction",
    "AI Building + Calendar + Weather": "weather_ai_prediction",
}

# Remove rows without valid actual or prediction values.
required_columns = [actual_col] + list(models.values())

df = df.dropna(subset=required_columns).copy()

# --------------------------------------------------
# METRIC CALCULATION
# --------------------------------------------------

def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = predicted - actual

    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))

    actual_mean = np.mean(actual)

    cvrmse = (
        (rmse / actual_mean) * 100
        if actual_mean != 0 else np.nan
    )

    # Positive NMBE = overprediction.
    # Negative NMBE = underprediction.
    nmbe = (
        (np.sum(errors) / (len(actual) * actual_mean)) * 100
        if actual_mean != 0 else np.nan
    )

    r2 = (
        r2_score(actual, predicted)
        if len(actual) > 1 else np.nan
    )

    return {
        "readings": len(actual),
        "MAE": mae,
        "RMSE": rmse,
        "CVRMSE_percent": cvrmse,
        "NMBE_percent": nmbe,
        "R2": r2,
    }


# --------------------------------------------------
# BUILDING-WISE EVALUATION
# --------------------------------------------------

print("\nEvaluating models building by building...")

building_results = []

for building_id, group in df.groupby("building_id"):

    actual = group[actual_col].values

    baseline_metrics = calculate_metrics(
        actual,
        group["baseline_prediction"].values
    )

    baseline_rmse = baseline_metrics["RMSE"]

    for model_name, prediction_column in models.items():

        predicted = group[prediction_column].values

        metrics = calculate_metrics(actual, predicted)

        # Positive skill means lower RMSE than baseline.
        # Negative skill means worse RMSE than baseline.
        if baseline_rmse != 0:
            skill_score = 1 - (
                metrics["RMSE"] / baseline_rmse
            )
        else:
            skill_score = np.nan

        building_results.append({
            "building_id": building_id,
            "model": model_name,
            **metrics,
            "RMSE_skill_vs_baseline": skill_score,
        })

building_results = pd.DataFrame(building_results)

building_results.to_csv(BUILDING_OUTPUT, index=False)

# --------------------------------------------------
# PORTFOLIO-WIDE EVALUATION
# --------------------------------------------------

print("Evaluating portfolio-wide performance...")

portfolio_results = []

actual = df[actual_col].values

baseline_rmse = np.sqrt(
    mean_squared_error(
        actual,
        df["baseline_prediction"].values
    )
)

for model_name, prediction_column in models.items():

    predicted = df[prediction_column].values

    metrics = calculate_metrics(actual, predicted)

    skill_score = (
        1 - metrics["RMSE"] / baseline_rmse
        if baseline_rmse != 0 else np.nan
    )

    portfolio_results.append({
        "model": model_name,
        "buildings": df["building_id"].nunique(),
        **metrics,
        "RMSE_skill_vs_baseline": skill_score,
    })

portfolio_results = pd.DataFrame(portfolio_results)

portfolio_results.to_csv(PORTFOLIO_OUTPUT, index=False)

# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

print("\n========== PORTFOLIO MODEL COMPARISON ==========")

print(
    portfolio_results.round(4).to_string(index=False)
)

print("\n========== BUILDING-WISE RESULTS ==========")

print(
    building_results.round(4)
    .sort_values(["building_id", "RMSE"])
    .to_string(index=False)
)

print("\n========== MODEL SKILL SUMMARY ==========")

for model_name in models:

    subset = building_results[
        building_results["model"] == model_name
    ]

    better = (
        subset["RMSE_skill_vs_baseline"] > 0
    ).sum()

    worse = (
        subset["RMSE_skill_vs_baseline"] < 0
    ).sum()

    print(f"\n{model_name}")
    print("Buildings better than baseline:", better)
    print("Buildings worse than baseline:", worse)

print("\nEvaluation completed.")
print("Building results:", BUILDING_OUTPUT)
print("Portfolio results:", PORTFOLIO_OUTPUT)
