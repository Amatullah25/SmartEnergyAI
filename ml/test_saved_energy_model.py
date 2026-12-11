
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "ml" / "models"

ELECTRICITY_FILE = DATA_DIR / "raw" / "electricity_cleaned.csv"
METADATA_FILE = DATA_DIR / "raw" / "metadata.csv"
WEATHER_FILE = DATA_DIR / "raw" / "weather.csv"

COHORT_FILE = REPORT_DIR / "final_training_cohort.csv"
ORIGINAL_FILE = REPORT_DIR / "expected_energy_predictions.csv"

OUTPUT_FILE = REPORT_DIR / "independent_model_test.csv"

WEATHER_FEATURES = [
    "airTemperature",
    "dewTemperature",
    "cloudCoverage",
    "windSpeed",
    "seaLvlPressure",
    "precipDepth1HR",
]


# ============================================================
# LOAD SAVED MODEL AND FEATURES
# ============================================================

def load_model():

    print("Loading saved model...")

    model = joblib.load(
        MODEL_DIR / "expected_load_model.joblib"
    )

    features = joblib.load(
        MODEL_DIR / "expected_load_features.joblib"
    )

    config = joblib.load(
        MODEL_DIR / "expected_load_config.joblib"
    )

    features = list(features)

    if features != list(model.booster_.feature_name()):
        raise ValueError(
            "Saved feature order does not match trained model."
        )

    print("Model loaded successfully.")
    print(f"Features: {len(features)}")
    print("Categorical features: building_id, day_of_week, month")

    return model, features, config


# ============================================================
# LOAD COHORT AND ELECTRICITY
# ============================================================

def load_electricity():

    print("\nLoading testing electricity data...")

    cohort = pd.read_csv(COHORT_FILE)

    cohort["building_id"] = (
        cohort["building_id"].astype(str)
    )

    building_ids = sorted(
        cohort["building_id"].unique().tolist()
    )

    electricity = pd.read_csv(
        ELECTRICITY_FILE,
        usecols=lambda col: (
            col == "timestamp" or col in building_ids
        ),
        parse_dates=["timestamp"],
    )

    available = [
        building
        for building in building_ids
        if building in electricity.columns
    ]

    electricity = electricity[
        ["timestamp"] + available
    ].melt(
        id_vars="timestamp",
        var_name="building_id",
        value_name="actual_consumption",
    )

    electricity["building_id"] = (
        electricity["building_id"].astype(str)
    )

    electricity = electricity[
        electricity["timestamp"].dt.year == 2017
    ].copy()

    # Keep the cohort's building area.
    if "sqm" not in cohort.columns:

        metadata_area = pd.read_csv(
            METADATA_FILE,
            usecols=["building_id", "sqm"],
        )

        metadata_area["building_id"] = (
            metadata_area["building_id"].astype(str)
        )

        cohort = cohort.merge(
            metadata_area.drop_duplicates("building_id"),
            on="building_id",
            how="left",
        )

    cohort_area = cohort[
        ["building_id", "sqm"]
    ].drop_duplicates("building_id")

    data = electricity.merge(
        cohort_area,
        on="building_id",
        how="inner",
    )

    print(f"2017 electricity records: {len(data):,}")

    return data, building_ids


# ============================================================
# LOAD SITE METADATA
# ============================================================

def load_site_metadata():

    print("\nLoading building site metadata...")

    metadata = pd.read_csv(
        METADATA_FILE,
        usecols=["building_id", "site_id"],
    )

    metadata["building_id"] = (
        metadata["building_id"].astype(str)
    )

    metadata["site_id"] = (
        metadata["site_id"].astype(str)
    )

    return metadata.drop_duplicates("building_id")


# ============================================================
# LOAD WEATHER AND TRAINING MEDIANS
# ============================================================

def load_weather():

    print("\nLoading weather data...")

    weather = pd.read_csv(
        WEATHER_FILE,
        parse_dates=["timestamp"],
    )

    available_weather = [
        col
        for col in WEATHER_FEATURES
        if col in weather.columns
    ]

    if not available_weather:
        raise ValueError("No expected weather features found.")

    weather = weather[
        ["timestamp", "site_id"] + available_weather
    ].copy()

    weather["site_id"] = (
        weather["site_id"].astype(str)
    )

    # Use 2016 only for weather imputation,
    # matching the original training procedure.
    training_weather = weather[
        weather["timestamp"].dt.year == 2016
    ]

    weather_medians = (
        training_weather[available_weather].median()
    )

    # Aggregate weather observations by site and hour.
    weather = (
        weather.groupby(
            ["timestamp", "site_id"],
            as_index=False,
        )[available_weather]
        .mean()
    )

    print(
        f"Weather features: {len(available_weather)}"
    )

    return weather, weather_medians, available_weather


# ============================================================
# REBUILD FEATURES EXACTLY AS TRAINING
# ============================================================

def build_features(
    electricity,
    metadata,
    weather,
    weather_medians,
    available_weather,
    building_ids,
):

    print("\nRebuilding original training features...")

    data = electricity.merge(
        metadata,
        on="building_id",
        how="left",
    )

    data = data.merge(
        weather,
        on=["timestamp", "site_id"],
        how="left",
        validate="many_to_one",
    )

    timestamp = data["timestamp"]

    data["hour"] = timestamp.dt.hour

    data["day_of_week"] = (
        timestamp.dt.day_of_week
    )

    data["day_of_year"] = (
        timestamp.dt.day_of_year
    )

    data["month"] = timestamp.dt.month

    data["hour_sin"] = np.sin(
        2 * np.pi * data["hour"] / 24
    )

    data["hour_cos"] = np.cos(
        2 * np.pi * data["hour"] / 24
    )

    data["year_sin"] = np.sin(
        2 * np.pi * data["day_of_year"] / 365.25
    )

    data["year_cos"] = np.cos(
        2 * np.pi * data["day_of_year"] / 365.25
    )

    data["is_weekend"] = (
        data["day_of_week"] >= 5
    ).astype(int)

    # Fill missing weather with 2016 training medians.
    for col in available_weather:

        median = weather_medians[col]

        if pd.isna(median):
            median = 0

        data[col] = data[col].fillna(median)

    # Exact categorical definitions used during training.
    data["building_id"] = pd.Categorical(
        data["building_id"].astype(str),
        categories=building_ids,
    )

    data["day_of_week"] = pd.Categorical(
        data["day_of_week"],
        categories=list(range(7)),
    )

    data["month"] = pd.Categorical(
        data["month"],
        categories=list(range(1, 13)),
    )

    return data


# ============================================================
# INDEPENDENT TEST
# ============================================================

def main():

    model, features, config = load_model()

    electricity, building_ids = load_electricity()

    metadata = load_site_metadata()

    weather, weather_medians, available_weather = (
        load_weather()
    )

    data = build_features(
        electricity,
        metadata,
        weather,
        weather_medians,
        available_weather,
        building_ids,
    )

    missing_features = [
        col for col in features
        if col not in data.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing trained features: {missing_features}"
        )

    X_test = data[features].copy()

    y_test = pd.to_numeric(
        data["actual_consumption"],
        errors="coerce",
    )

    valid = (
        y_test.notna()
        & np.isfinite(y_test)
        & X_test.notna().all(axis=1)
    )

    X_test = X_test.loc[valid].copy()
    y_test = y_test.loc[valid].copy()
    test_data = data.loc[valid].copy()

    if X_test.empty:
        raise ValueError("No valid testing records.")

    print("\n========== TEST DATA ==========")
    print("Testing period: 2017")
    print(f"Records: {len(X_test):,}")
    print(
        f"Buildings: {test_data['building_id'].nunique()}"
    )

    print("\nGenerating predictions using saved model...")

    predictions = model.predict(X_test)

    predictions = np.asarray(predictions)

    if not np.isfinite(predictions).all():
        raise ValueError(
            "Model generated invalid predictions."
        )

    # --------------------------------------------------------
    # METRICS
    # --------------------------------------------------------

    mae = mean_absolute_error(
        y_test,
        predictions,
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions,
        )
    )

    r2 = r2_score(
        y_test,
        predictions,
    )

    print("\n========== INDEPENDENT MODEL TEST ==========")
    print(f"MAE: {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2: {r2:.4f}")

    # --------------------------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------------------------

    output = test_data[
        [
            "timestamp",
            "building_id",
            "actual_consumption",
        ]
    ].copy()

    output["independent_prediction"] = predictions

    output["prediction_error"] = (
        output["actual_consumption"]
        - output["independent_prediction"]
    )

    output.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # --------------------------------------------------------
    # REPRODUCIBILITY CHECK
    # --------------------------------------------------------

    if ORIGINAL_FILE.exists():

        print("\nChecking original predictions...")

        original = pd.read_csv(
            ORIGINAL_FILE,
            parse_dates=["timestamp"],
        )

        original_column = "weather_ai_prediction"

        if original_column in original.columns:

            comparison = output.merge(
                original[
                    [
                        "timestamp",
                        "building_id",
                        original_column,
                    ]
                ],
                on=["timestamp", "building_id"],
                how="inner",
            )

            if not comparison.empty:

                difference = np.abs(
                    comparison["independent_prediction"]
                    - comparison[original_column]
                )

                print(
                    "\n========== REPRODUCIBILITY =========="
                )

                print(
                    f"Compared records: {len(comparison):,}"
                )

                print(
                    f"Mean absolute difference: "
                    f"{difference.mean():.10f}"
                )

                print(
                    f"Maximum difference: "
                    f"{difference.max():.10f}"
                )

                if difference.max() < 1e-5:
                    print("PASS: Predictions are reproducible.")
                else:
                    print(
                        "WARNING: Predictions differ from "
                        "the original training run."
                    )

            else:
                print("No matching records found.")

        else:
            print(
                f"Original column {original_column} not found."
            )

    print("\n========== COMPLETED ==========")
    print(f"Saved: {OUTPUT_FILE}")
    print("Saved model tested without retraining.")


if __name__ == "__main__":
    main()
