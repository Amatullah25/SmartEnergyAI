import pandas as pd
import numpy as np
import joblib
import pandas as pd
import numpy as np
import joblib
import warnings

from pathlib import Path
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

warnings.filterwarnings("ignore", category=FutureWarning)


from pathlib import Path
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from lightgbm import LGBMRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

warnings.filterwarnings("ignore", category=FutureWarning)

# ==========================================================
# 1. PROJECT PATHS AND CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
WEATHER_FILE = BASE_DIR / "data" / "raw" / "weather.csv"
METADATA_FILE = BASE_DIR / "data" / "raw" / "metadata.csv"
COHORT_FILE = BASE_DIR / "reports" / "final_training_cohort.csv"

REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

# ==========================================================
# 2. LOAD TRAINING COHORT
# ==========================================================

print("\n========== SMART ENERGY EXPECTED LOAD MODEL ==========")
print("\nLoading training cohort...")

cohort = pd.read_csv(COHORT_FILE)
cohort["building_id"] = cohort["building_id"].astype(str)
cohort["sqm"] = pd.to_numeric(cohort["sqm"], errors="coerce")

building_ids = cohort["building_id"].drop_duplicates().tolist()

if len(building_ids) != 54:
    raise ValueError(
        f"Expected 54 training buildings, found {len(building_ids)}."
    )

if cohort["building_id"].duplicated().any():
    raise ValueError("Duplicate building IDs found in training cohort.")

print("Buildings:", len(building_ids))

# ==========================================================
# 3. LOAD HOURLY ELECTRICITY DATA
# ==========================================================

print("\nLoading electricity data...")

electricity = pd.read_csv(
    ELECTRICITY_FILE,
    usecols=["timestamp"] + building_ids
)

electricity["timestamp"] = pd.to_datetime(
    electricity["timestamp"],
    errors="coerce"
)

df = electricity.melt(
    id_vars="timestamp",
    var_name="building_id",
    value_name="electricity"
)

df["building_id"] = df["building_id"].astype(str)

df["electricity"] = pd.to_numeric(
    df["electricity"],
    errors="coerce"
)

df = df.dropna(
    subset=["timestamp", "electricity"]
).copy()

df = df[df["electricity"] >= 0].copy()

print("Valid readings:", len(df))

# ==========================================================
# 4. ADD BUILDING INFORMATION
# ==========================================================

print("\nAdding building information...")

df = df.merge(
    cohort[["building_id", "sqm"]],
    on="building_id",
    how="left",
    validate="many_to_one"
)

metadata = pd.read_csv(METADATA_FILE)

building_info = (
    metadata[["building_id", "site_id"]]
    .drop_duplicates("building_id")
    .copy()
)

building_info["building_id"] = (
    building_info["building_id"].astype(str)
)

df = df.merge(
    building_info,
    on="building_id",
    how="left",
    validate="many_to_one"
)

if df["site_id"].isna().any():
    raise ValueError("Some buildings have no matching site_id.")

df["site_id"] = df["site_id"].astype(str)

# ==========================================================
# 5. CREATE OPERATING AND CALENDAR FEATURES
# ==========================================================

print("\nCreating calendar and operating features...")

df["hour"] = df["timestamp"].dt.hour
df["day_of_week"] = df["timestamp"].dt.day_of_week
df["month"] = df["timestamp"].dt.month
df["day_of_year"] = df["timestamp"].dt.day_of_year

df["is_weekend"] = (
    df["day_of_week"] >= 5
).astype(int)

# Cyclical hour features
df["hour_sin"] = np.sin(
    2 * np.pi * df["hour"] / 24
)

df["hour_cos"] = np.cos(
    2 * np.pi * df["hour"] / 24
)

# Cyclical annual seasonality
df["year_sin"] = np.sin(
    2 * np.pi * df["day_of_year"] / 365.25
)

df["year_cos"] = np.cos(
    2 * np.pi * df["day_of_year"] / 365.25
)

# Day-of-week and month are treated as categorical features.
df["building_id"] = df["building_id"].astype(str)

# ==========================================================
# 6. LOAD AND MERGE WEATHER
# ==========================================================

print("\nLoading weather data...")

weather = pd.read_csv(WEATHER_FILE)

weather["timestamp"] = pd.to_datetime(
    weather["timestamp"],
    errors="coerce"
)

weather["site_id"] = weather["site_id"].astype(str)

weather_columns = [
    "airTemperature",
    "dewTemperature",
    "cloudCoverage",
    "windSpeed",
    "seaLvlPressure",
    "precipDepth1HR"
]

weather_features = [
    col for col in weather_columns
    if col in weather.columns
]

if not weather_features:
    raise ValueError("No supported weather columns found.")

weather = weather[
    ["timestamp", "site_id"] + weather_features
].copy()

for col in weather_features:
    weather[col] = pd.to_numeric(
        weather[col],
        errors="coerce"
    )

weather = weather.dropna(
    subset=["timestamp", "site_id"]
)

weather = weather.groupby(
    ["timestamp", "site_id"],
    as_index=False
)[weather_features].mean()

df = df.merge(
    weather,
    on=["timestamp", "site_id"],
    how="left",
    validate="many_to_one"
)

print("Weather features:", weather_features)

# ==========================================================
# 7. TEMPORAL TRAIN-TEST SPLIT
# ==========================================================

print("\nCreating temporal training and testing sets...")

train_data = df[
    df["timestamp"].dt.year == 2016
].copy()

test_data = df[
    df["timestamp"].dt.year == 2017
].copy()

if train_data.empty or test_data.empty:
    raise ValueError("2016 training or 2017 testing data is empty.")

print("Training year: 2016")
print("Testing year: 2017")
print("Training readings:", len(train_data))
print("Testing readings:", len(test_data))

# ==========================================================
# 8. HANDLE MISSING WEATHER VALUES
# ==========================================================

weather_medians = train_data[weather_features].median()
weather_medians = weather_medians.fillna(0)

train_data[weather_features] = (
    train_data[weather_features].fillna(weather_medians)
)

test_data[weather_features] = (
    test_data[weather_features].fillna(weather_medians)
)

# ==========================================================
# 9. DEFINE MODEL FEATURES
# ==========================================================

base_features = [
    "building_id",
    "sqm",
    "hour",
    "hour_sin",
    "hour_cos",
    "day_of_week",
    "day_of_year",
    "month",
    "year_sin",
    "year_cos",
    "is_weekend"
]

weather_model_features = base_features + weather_features

categorical_features = [
    "building_id",
    "day_of_week",
    "month"
]

building_categories = sorted(building_ids)

for data in [train_data, test_data]:

    data["building_id"] = pd.Categorical(
        data["building_id"],
        categories=building_categories
    )

    data["day_of_week"] = pd.Categorical(
        data["day_of_week"],
        categories=list(range(7))
    )

    data["month"] = pd.Categorical(
        data["month"],
        categories=list(range(1, 13))
    )

y_train = train_data["electricity"]
y_test = test_data["electricity"]

# ==========================================================
# 10. HISTORICAL PROFILE BASELINES
# ==========================================================

print("\nCalculating historical baselines...")

profile_keys = [
    "building_id",
    "hour",
    "day_of_week"
]

monthly_profile_keys = [
    "building_id",
    "month",
    "hour",
    "day_of_week"
]

# Baseline 1: building + hour + weekday
profile = (
    train_data.groupby(
        profile_keys,
        observed=True
    )["electricity"]
    .mean()
    .rename("profile_prediction")
    .reset_index()
)

# Baseline 2: building + month + hour + weekday
monthly_profile = (
    train_data.groupby(
        monthly_profile_keys,
        observed=True
    )["electricity"]
    .mean()
    .rename("monthly_prediction")
    .reset_index()
)

# Fallback 1: building + hour + weekday
building_hour_weekday = (
    train_data.groupby(
        profile_keys,
        observed=True
    )["electricity"]
    .mean()
    .rename("fallback_weekday")
    .reset_index()
)

# Fallback 2: building + hour
building_hour = (
    train_data.groupby(
        ["building_id", "hour"],
        observed=True
    )["electricity"]
    .mean()
    .rename("fallback_hour")
    .reset_index()
)

# Fallback 3: building average
building_average = (
    train_data.groupby(
        "building_id",
        observed=True
    )["electricity"]
    .mean()
    .rename("fallback_building")
    .reset_index()
)

test_data = test_data.merge(
    monthly_profile,
    on=monthly_profile_keys,
    how="left",
    validate="many_to_one"
)

test_data = test_data.merge(
    profile,
    on=profile_keys,
    how="left",
    validate="many_to_one"
)

test_data = test_data.merge(
    building_hour,
    on=["building_id", "hour"],
    how="left",
    validate="many_to_one"
)

test_data = test_data.merge(
    building_average,
    on="building_id",
    how="left",
    validate="many_to_one"
)

# Prefer the month-aware baseline, then fall back.
test_data["monthly_baseline_prediction"] = (
    test_data["monthly_prediction"]
    .fillna(test_data["profile_prediction"])
    .fillna(test_data["fallback_hour"])
    .fillna(test_data["fallback_building"])
)

test_data["historical_baseline_prediction"] = (
    test_data["profile_prediction"]
    .fillna(test_data["fallback_hour"])
    .fillna(test_data["fallback_building"])
)

if (
    test_data["monthly_baseline_prediction"].isna().any()
    or test_data["historical_baseline_prediction"].isna().any()
):
    raise ValueError("Missing historical baseline predictions.")

# ==========================================================
# 11. LIGHTGBM CONFIGURATION
# ==========================================================

def create_model():

    return LGBMRegressor(
        objective="regression",
        n_estimators=600,
        learning_rate=0.04,
        num_leaves=31,
        max_depth=-1,
        min_child_samples=40,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        reg_lambda=2.0,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbosity=-1
    )

# ==========================================================
# 12. TRAIN CALENDAR MODEL
# ==========================================================

print("\nTraining Model 1: Building + Calendar...")

model_base = create_model()

model_base.fit(
    train_data[base_features],
    y_train,
    categorical_feature=categorical_features
)

pred_base = np.maximum(
    model_base.predict(test_data[base_features]),
    0
)

# ==========================================================
# 13. TRAIN WEATHER MODEL
# ==========================================================

print("\nTraining Model 2: Building + Calendar + Weather...")

model_weather = create_model()

model_weather.fit(
    train_data[weather_model_features],
    y_train,
    categorical_feature=categorical_features
)

pred_weather = np.maximum(
    model_weather.predict(
        test_data[weather_model_features]
    ),
    0
)

# ==========================================================
# 14. EVALUATION METRICS
# ==========================================================

def evaluate_model(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    actual_mean = np.mean(actual)

    cvrmse = (
        rmse / actual_mean * 100
        if actual_mean != 0
        else np.nan
    )

    nmbe = (
        np.sum(predicted - actual)
        / np.sum(actual) * 100
        if np.sum(actual) != 0
        else np.nan
    )

    return {
        "MAE": round(mae, 4),
        "RMSE": round(rmse, 4),
        "CV_RMSE_percent": round(cvrmse, 4),
        "NMBE_percent": round(nmbe, 4),
        "R2": round(r2_score(actual, predicted), 4)
    }

# ==========================================================
# 15. COMPARE ALL FOUR APPROACHES
# ==========================================================

print("\nEvaluating all prediction approaches...")

actual = y_test.to_numpy()

prediction_sets = {
    "Historical Profile Baseline":
        test_data["historical_baseline_prediction"].to_numpy(),

    "Month-Aware Historical Baseline":
        test_data["monthly_baseline_prediction"].to_numpy(),

    "AI: Building + Calendar":
        pred_base,

    "AI: Building + Calendar + Weather":
        pred_weather
}

comparison_rows = []

for name, prediction in prediction_sets.items():

    result = evaluate_model(actual, prediction)

    comparison_rows.append({
        "Model": name,
        **result
    })

comparison = pd.DataFrame(comparison_rows)

baseline_rmse = comparison.loc[
    comparison["Model"] == "Month-Aware Historical Baseline",
    "RMSE"
].iloc[0]

comparison["RMSE_skill_vs_monthly_baseline_percent"] = (
    (baseline_rmse - comparison["RMSE"])
    / baseline_rmse
) * 100

comparison["RMSE_skill_vs_monthly_baseline_percent"] = (
    comparison["RMSE_skill_vs_monthly_baseline_percent"].round(2)
)

comparison = comparison.sort_values(
    "RMSE"
).reset_index(drop=True)

print("\n========== MODEL COMPARISON ==========")
print(comparison.to_string(index=False))

# ==========================================================
# 16. SELECT BEST PREDICTION SOURCE
# ==========================================================

best_source = comparison.iloc[0]["Model"]

print("\nBest prediction source:", best_source)

# Select the best AI model independently.
ai_comparison = comparison[
    comparison["Model"].isin([
        "AI: Building + Calendar",
        "AI: Building + Calendar + Weather"
    ])
]

best_ai_name = ai_comparison.iloc[0]["Model"]

if best_ai_name == "AI: Building + Calendar + Weather":

    best_ai_model = model_weather
    best_ai_features = weather_model_features
    best_ai_prediction = pred_weather

else:

    best_ai_model = model_base
    best_ai_features = base_features
    best_ai_prediction = pred_base

# Use the best overall source for expected consumption.
selected_prediction = prediction_sets[best_source]

# ==========================================================
# 17. SAVE HOURLY PREDICTIONS
# ==========================================================

print("\nSaving hourly predictions...")

predictions = test_data[
    [
        "timestamp",
        "building_id",
        "sqm",
        "electricity"
    ]
].copy()

predictions = predictions.reset_index(drop=True)

predictions.rename(
    columns={
        "electricity": "actual_consumption"
    },
    inplace=True
)

predictions["historical_baseline_prediction"] = (
    prediction_sets["Historical Profile Baseline"]
)

predictions["monthly_baseline_prediction"] = (
    prediction_sets["Month-Aware Historical Baseline"]
)

predictions["historical_ai_prediction"] = pred_base
predictions["weather_ai_prediction"] = pred_weather

predictions["expected_consumption"] = selected_prediction

predictions["excess_consumption"] = (
    predictions["actual_consumption"]
    - predictions["expected_consumption"]
).clip(lower=0)

predictions["prediction_source"] = best_source

predictions.to_csv(
    REPORT_DIR / "expected_energy_predictions.csv",
    index=False
)

# ==========================================================
# 18. PER-BUILDING EVALUATION
# ==========================================================

print("\nCalculating per-building evaluation...")

building_results = []

for building_id, group in predictions.groupby("building_id"):

    actual_building = group["actual_consumption"]

    result = {
        "building_id": building_id,
        "readings": len(group)
    }

    for column, label in [
        ("historical_baseline_prediction", "historical_baseline"),
        ("monthly_baseline_prediction", "monthly_baseline"),
        ("historical_ai_prediction", "calendar_ai"),
        ("weather_ai_prediction", "weather_ai")
    ]:

        metrics = evaluate_model(
            actual_building,
            group[column]
        )

        for metric, value in metrics.items():
            result[f"{label}_{metric}"] = value

    result["average_actual"] = round(
        actual_building.mean(), 4
    )

    result["average_expected"] = round(
        group["expected_consumption"].mean(), 4
    )

    building_results.append(result)

building_report = pd.DataFrame(building_results)

building_report.to_csv(
    REPORT_DIR / "expected_energy_building_evaluation.csv",
    index=False
)

# ==========================================================
# 19. SAVE MODELS AND CONFIGURATION
# ==========================================================

print("\nSaving trained models...")

# Keep both AI models available.
joblib.dump(
    model_base,
    MODEL_DIR / "expected_load_model_base.joblib"
)

joblib.dump(
    model_weather,
    MODEL_DIR / "expected_load_model_weather.joblib"
)

# Preserve the established model artifact name.
# This stores the best AI model, not the historical baseline.
joblib.dump(
    best_ai_model,
    MODEL_DIR / "expected_load_model.joblib"
)

joblib.dump(
    best_ai_features,
    MODEL_DIR / "expected_load_features.joblib"
)

joblib.dump(
    weather_medians,
    MODEL_DIR / "expected_load_weather_medians.joblib"
)

config = {
    "best_overall_prediction_source": best_source,
    "best_ai_model": best_ai_name,
    "selected_model_artifact": "expected_load_model.joblib",
    "selected_ai_features": best_ai_features,
    "weather_features": weather_features,
    "categorical_features": categorical_features,
    "training_year": 2016,
    "testing_year": 2017,
    "building_count": len(building_ids),
    "target": "electricity",
    "prediction_type": "expected hourly consumption",
    "best_prediction_source_may_be_baseline": True
}

joblib.dump(
    config,
    MODEL_DIR / "expected_load_config.joblib"
)

comparison.to_csv(
    REPORT_DIR / "expected_energy_model_comparison.csv",
    index=False
)

importance = pd.DataFrame({
    "feature": best_ai_features,
    "importance": best_ai_model.feature_importances_
}).sort_values(
    "importance",
    ascending=False
)

importance.to_csv(
    REPORT_DIR / "expected_energy_feature_importance.csv",
    index=False
)

# ==========================================================
# 20. FINAL SUMMARY
# ==========================================================

print("\n========== TRAINING COMPLETED ==========")

print("\nBest overall prediction source:", best_source)
print("Best AI model:", best_ai_name)

print("\nFinal model comparison:")
print(comparison.to_string(index=False))

print("\n2017 predictions:", len(predictions))

print(
    "Average actual consumption:",
    round(predictions["actual_consumption"].mean(), 4)
)

print(
    "Average expected consumption:",
    round(predictions["expected_consumption"].mean(), 4)
)

print(
    "Average estimated excess:",
    round(predictions["excess_consumption"].mean(), 4)
)

print("\nSaved reports:")
print("- reports/expected_energy_predictions.csv")
print("- reports/expected_energy_model_comparison.csv")
print("- reports/expected_energy_building_evaluation.csv")
print("- reports/expected_energy_feature_importance.csv")

print("\nSaved models:")
print("- ml/models/expected_load_model.joblib")
print("- ml/models/expected_load_model_base.joblib")
print("- ml/models/expected_load_model_weather.joblib")
print("- ml/models/expected_load_features.joblib")
print("- ml/models/expected_load_config.joblib")

print("\nExpected consumption modelling completed.")
