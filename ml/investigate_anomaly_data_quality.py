
import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================================
# PROJECT PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

PREDICTIONS_FILE = (
    BASE_DIR / "reports" / "expected_energy_predictions.csv"
)

ANOMALIES_FILE = (
    BASE_DIR / "reports" / "detected_anomaly_readings.csv"
)

OUTPUT_DIR = BASE_DIR / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Buildings selected for detailed investigation
SUSPECT_BUILDINGS = [
    "Rat_education_Lincoln",
    "Rat_education_Morton",
    "Rat_education_Tania",
    "Rat_education_Tim",
    "Rat_education_Zina",
]

# ==========================================================
# LOAD DATA
# ==========================================================

print("\nLoading prediction data...")

df = pd.read_csv(PREDICTIONS_FILE)

df["timestamp"] = pd.to_datetime(df["timestamp"])

required_columns = [
    "timestamp",
    "building_id",
    "actual_consumption",
    "expected_consumption",
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

df = df[required_columns].copy()

df = df.sort_values(["building_id", "timestamp"])

df["residual"] = (
    df["actual_consumption"] - df["expected_consumption"]
)

df["expected_abs"] = df["expected_consumption"].abs()

df["actual_abs"] = df["actual_consumption"].abs()

# ==========================================================
# 1. DATA QUALITY INVESTIGATION
# ==========================================================

print("\nInvestigating data quality...")

quality_results = []

for building in SUSPECT_BUILDINGS:

    data = df[df["building_id"] == building].copy()

    if data.empty:
        print(f"WARNING: {building} not found.")
        continue

    actual = data["actual_consumption"]

    expected = data["expected_consumption"]

    # Near-zero readings
    near_zero = actual.abs() < 1.0

    # Exact zero readings
    exact_zero = actual == 0

    # Repeated readings
    repeated = actual.diff().abs() < 1e-9

    # Longest consecutive repeated readings
    repeated_groups = (~repeated).cumsum()

    repeated_lengths = (
        repeated.groupby(repeated_groups)
        .sum()
    )

    longest_repeated = (
        int(repeated_lengths.max())
        if not repeated_lengths.empty else 0
    )

    # Actual vs expected ratio
    ratio = actual / expected.replace(0, np.nan)

    # Extremely low actual readings relative to expected
    low_ratio = ratio < 0.10

    # Extremely high actual readings relative to expected
    high_ratio = ratio > 2.0

    # Daily summaries
    data["date"] = data["timestamp"].dt.date

    daily = data.groupby("date").agg(
        daily_actual=("actual_consumption", "mean"),
        daily_expected=("expected_consumption", "mean"),
    )

    daily["actual_expected_ratio"] = (
        daily["daily_actual"] /
        daily["daily_expected"].replace(0, np.nan)
    )

    quality_results.append({
        "building_id": building,
        "total_readings": len(data),
        "average_actual": actual.mean(),
        "average_expected": expected.mean(),
        "exact_zero_readings": int(exact_zero.sum()),
        "near_zero_readings": int(near_zero.sum()),
        "near_zero_percentage": near_zero.mean() * 100,
        "repeated_readings": int(repeated.sum()),
        "longest_repeated_hours": longest_repeated,
        "low_actual_expected_ratio_hours": int(low_ratio.sum()),
        "high_actual_expected_ratio_hours": int(high_ratio.sum()),
        "average_actual_expected_ratio": ratio.mean(),
        "daily_ratio_min": daily["actual_expected_ratio"].min(),
        "daily_ratio_max": daily["actual_expected_ratio"].max(),
    })

quality_df = pd.DataFrame(quality_results)

quality_path = OUTPUT_DIR / "anomaly_data_quality_report.csv"

quality_df.to_csv(quality_path, index=False)

# ==========================================================
# 2. SUDDEN CONSUMPTION TRANSITIONS
# ==========================================================

print("\nInvestigating sudden consumption transitions...")

transition_results = []

for building in SUSPECT_BUILDINGS:

    data = df[df["building_id"] == building].copy()

    if data.empty:
        continue

    data = data.sort_values("timestamp").reset_index(drop=True)

    # Rolling 24-hour median
    data["previous_24h_median"] = (
        data["actual_consumption"]
        .shift(1)
        .rolling(window=24, min_periods=18)
        .median()
    )

    # Current 24-hour median
    data["current_24h_median"] = (
        data["actual_consumption"]
        .rolling(window=24, min_periods=18)
        .median()
    )

    previous = data["previous_24h_median"]

    current = data["current_24h_median"]

    # Percentage change, avoiding division by tiny values
    valid_previous = previous.abs() >= 1.0

    data["percentage_change"] = np.where(
        valid_previous,
        ((current - previous) / previous.abs()) * 100,
        np.nan
    )

    # Flag large changes only when previous consumption
    # was meaningful
    changes = data[
        valid_previous &
        (data["percentage_change"].abs() >= 50)
    ].copy()

    for _, row in changes.iterrows():

        transition_results.append({
            "building_id": building,
            "timestamp": row["timestamp"],
            "previous_24h_median": row["previous_24h_median"],
            "current_24h_median": row["current_24h_median"],
            "percentage_change": row["percentage_change"],
            "actual_consumption": row["actual_consumption"],
            "expected_consumption": row["expected_consumption"],
            "residual": row["residual"],
            "transition_type": (
                "SHARP_INCREASE"
                if row["percentage_change"] > 0
                else "SHARP_DECREASE"
            )
        })

transition_df = pd.DataFrame(transition_results)

transition_path = OUTPUT_DIR / "anomaly_transition_report.csv"

transition_df.to_csv(transition_path, index=False)

# ==========================================================
# 3. SIMULTANEOUS ANOMALY INVESTIGATION
# ==========================================================

print("\nInvestigating simultaneous anomalies...")

if ANOMALIES_FILE.exists():

    anomalies = pd.read_csv(ANOMALIES_FILE)

    anomalies["timestamp"] = pd.to_datetime(
        anomalies["timestamp"]
    )

    anomalies["hour"] = anomalies["timestamp"].dt.floor("h")

    # Count buildings experiencing anomalies at each hour
    simultaneous = (
        anomalies.groupby("hour")
        .agg(
            anomaly_building_count=("building_id", "nunique"),
            anomaly_reading_count=("building_id", "size"),
            affected_buildings=(
                "building_id",
                lambda x: ", ".join(sorted(set(x)))
            )
        )
        .reset_index()
    )

    simultaneous = simultaneous[
        simultaneous["anomaly_building_count"] >= 3
    ]

    simultaneous = simultaneous.sort_values(
        "anomaly_building_count",
        ascending=False
    )

else:

    print("Anomaly readings file not found.")

    simultaneous = pd.DataFrame(columns=[
        "hour",
        "anomaly_building_count",
        "anomaly_reading_count",
        "affected_buildings"
    ])

simultaneous_path = (
    OUTPUT_DIR / "simultaneous_anomaly_report.csv"
)

simultaneous.to_csv(simultaneous_path, index=False)

# ==========================================================
# 4. DISPLAY RESULTS
# ==========================================================

print("\n========== DATA QUALITY REPORT ==========\n")

if not quality_df.empty:
    print(
        quality_df.round(3).to_string(index=False)
    )

print("\n========== SUDDEN TRANSITIONS ==========\n")

if not transition_df.empty:
    print(
        transition_df.sort_values(
            "percentage_change",
            key=lambda x: x.abs(),
            ascending=False
        ).head(20).round(3).to_string(index=False)
    )
else:
    print("No qualifying sudden transitions found.")

print("\n========== SIMULTANEOUS ANOMALIES ==========\n")

if not simultaneous.empty:
    print(simultaneous.head(20).to_string(index=False))
else:
    print("No hours with 3 or more affected buildings.")

# ==========================================================
# 5. COMPLETION
# ==========================================================

print("\n========== INVESTIGATION COMPLETED ==========")

print(f"\nSaved: {quality_path}")
print(f"Saved: {transition_path}")
print(f"Saved: {simultaneous_path}")

