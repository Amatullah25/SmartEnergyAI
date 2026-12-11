
import pandas as pd
import numpy as np
from pathlib import Path

# =====================================================
# PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[1]

PREDICTION_FILE = (
    BASE_DIR / "reports" / "expected_energy_predictions.csv"
)

OUTPUT_DIR = BASE_DIR / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ANOMALY_THRESHOLD = 3.5
MIN_VALID_READINGS = 100

print("\n========== SMART ENERGY ANOMALY DETECTION ==========\n")

# =====================================================
# 1. LOAD PREDICTIONS
# =====================================================

df = pd.read_csv(PREDICTION_FILE)

required_columns = [
    "timestamp",
    "building_id",
    "actual_consumption"
]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(
            f"Required column missing: {column}"
        )

# Select expected consumption column
if "expected_consumption" in df.columns:
    EXPECTED_COLUMN = "expected_consumption"

elif "weather_ai_prediction" in df.columns:
    EXPECTED_COLUMN = "weather_ai_prediction"

elif "historical_ai_prediction" in df.columns:
    EXPECTED_COLUMN = "historical_ai_prediction"

else:
    raise ValueError(
        "No supported expected consumption column found."
    )

print("Expected consumption column:", EXPECTED_COLUMN)

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce"
)

df["actual_consumption"] = pd.to_numeric(
    df["actual_consumption"],
    errors="coerce"
)

df["expected_consumption"] = pd.to_numeric(
    df[EXPECTED_COLUMN],
    errors="coerce"
)

df = df.dropna(
    subset=[
        "timestamp",
        "building_id",
        "actual_consumption",
        "expected_consumption"
    ]
)

df = df[
    (df["actual_consumption"] >= 0) &
    (df["expected_consumption"] >= 0)
].copy()

df = df.sort_values(
    ["building_id", "timestamp"]
).reset_index(drop=True)

print("Valid prediction records:", len(df))
print("Buildings monitored:", df["building_id"].nunique())

# =====================================================
# 2. CALCULATE PREDICTION RESIDUALS
# =====================================================

# Positive residual = actual consumption above expected
# Negative residual = actual consumption below expected

df["residual"] = (
    df["actual_consumption"] -
    df["expected_consumption"]
)

df["absolute_residual"] = df["residual"].abs()

# =====================================================
# 3. ROBUST ANOMALY SCORING
# =====================================================

def calculate_robust_scores(group):

    residual = group["residual"]

    median_residual = residual.median()

    mad = np.median(
        np.abs(residual - median_residual)
    )

    # Robust estimate of standard deviation
    robust_scale = 1.4826 * mad

    # Fallback when MAD is zero or extremely small
    if not np.isfinite(robust_scale) or robust_scale < 1e-9:

        q75 = residual.quantile(0.75)
        q25 = residual.quantile(0.25)

        robust_scale = (q75 - q25) / 1.349

    if not np.isfinite(robust_scale) or robust_scale < 1e-9:

        robust_scale = residual.std()

    if not np.isfinite(robust_scale) or robust_scale < 1e-9:
        robust_scale = np.nan

    if pd.isna(robust_scale):

        scores = pd.Series(
            0.0,
            index=group.index
        )

    else:

        scores = (
            residual - median_residual
        ) / robust_scale

    return pd.DataFrame({
        "residual_median": median_residual,
        "residual_scale": robust_scale,
        "robust_score": scores
    }, index=group.index)


score_results = (
    df.groupby("building_id", group_keys=False)
    .apply(calculate_robust_scores, include_groups=False)
)

df = df.join(score_results)

# =====================================================
# 4. IDENTIFY ANOMALIES
# =====================================================

df["anomaly_direction"] = np.select(
    [
        df["robust_score"] >= ANOMALY_THRESHOLD,
        df["robust_score"] <= -ANOMALY_THRESHOLD
    ],
    [
        "HIGH_CONSUMPTION",
        "LOW_CONSUMPTION"
    ],
    default="NORMAL"
)

df["is_anomaly"] = (
    df["anomaly_direction"] != "NORMAL"
)

df["severity"] = np.select(
    [
        df["robust_score"].abs() >= 6,
        df["robust_score"].abs() >= 4.5,
        df["is_anomaly"]
    ],
    [
        "CRITICAL",
        "HIGH",
        "MODERATE"
    ],
    default="NORMAL"
)

# Positive excess is useful for estimating potential waste.
# Negative excess is not counted as energy waste.

df["excess_consumption"] = (
    df["actual_consumption"] -
    df["expected_consumption"]
).clip(lower=0)

# =====================================================
# 5. SAVE READING-LEVEL ANOMALIES
# =====================================================

anomaly_readings = df[
    df["is_anomaly"]
].copy()

anomaly_readings.to_csv(
    OUTPUT_DIR / "detected_anomaly_readings.csv",
    index=False
)

# =====================================================
# 6. GROUP CONSECUTIVE ANOMALIES INTO EVENTS
# =====================================================

events = []

for building_id, group in df.groupby("building_id"):

    group = group.sort_values("timestamp").copy()

    group["new_event"] = (
        (~group["is_anomaly"]) |
        (group["anomaly_direction"] !=
         group["anomaly_direction"].shift()) |
        (group["timestamp"].diff() != pd.Timedelta(hours=1))
    )

    # Every continuous anomaly segment receives an event ID
    group["event_group"] = (
        group["new_event"].cumsum()
    )

    anomaly_group = group[
        group["is_anomaly"]
    ]

    for event_number, event in anomaly_group.groupby(
        "event_group"
    ):

        start_time = event["timestamp"].min()
        end_time = event["timestamp"].max()

        duration_hours = len(event)

        direction = event["anomaly_direction"].iloc[0]

        max_score = event["robust_score"].abs().max()

        if max_score >= 6:
            severity = "CRITICAL"
        elif max_score >= 4.5:
            severity = "HIGH"
        else:
            severity = "MODERATE"

        events.append({
            "event_id": (
                f"{building_id}_"
                f"{start_time.strftime('%Y%m%d%H')}"
            ),
            "building_id": building_id,
            "start_time": start_time,
            "end_time": end_time,
            "duration_hours": duration_hours,
            "direction": direction,
            "severity": severity,
            "average_actual": event[
                "actual_consumption"
            ].mean(),
            "average_expected": event[
                "expected_consumption"
            ].mean(),
            "average_residual": event[
                "residual"
            ].mean(),
            "maximum_robust_score": max_score,
            "total_positive_excess": event[
                "excess_consumption"
            ].sum()
        })

events_df = pd.DataFrame(events)

if not events_df.empty:

    events_df = events_df.sort_values(
        ["maximum_robust_score"],
        ascending=False
    )

events_df.to_csv(
    OUTPUT_DIR / "detected_anomaly_events.csv",
    index=False
)

# =====================================================
# 7. BUILDING-LEVEL SUMMARY
# =====================================================

building_summary = (
    df.groupby("building_id")
    .agg(
        total_readings=("timestamp", "count"),
        average_actual=("actual_consumption", "mean"),
        average_expected=("expected_consumption", "mean"),
        average_prediction_bias=("residual", "mean"),
        median_prediction_bias=("residual", "median"),
        anomaly_readings=("is_anomaly", "sum"),
        positive_excess=("excess_consumption", "sum")
    )
    .reset_index()
)

building_summary["anomaly_percentage"] = (
    building_summary["anomaly_readings"] /
    building_summary["total_readings"] * 100
)

if not events_df.empty:

    event_counts = (
        events_df.groupby("building_id")
        .size()
        .reset_index(name="event_count")
    )

    building_summary = building_summary.merge(
        event_counts,
        on="building_id",
        how="left"
    )

else:

    building_summary["event_count"] = 0

building_summary["event_count"] = (
    building_summary["event_count"]
    .fillna(0)
    .astype(int)
)

building_summary = building_summary.sort_values(
    "event_count",
    ascending=False
)

building_summary.to_csv(
    OUTPUT_DIR / "building_anomaly_summary.csv",
    index=False
)

# =====================================================
# 8. RESULTS
# =====================================================

print("\n========== DETECTION RESULTS ==========")

print("Buildings monitored:", df["building_id"].nunique())

print("Total valid readings:", len(df))

print("Anomalous readings:", len(anomaly_readings))

print(
    "Anomaly percentage:",
    round(len(anomaly_readings) / len(df) * 100, 2),
    "%"
)

print("Total anomaly events:", len(events_df))

if not events_df.empty:

    print("\n========== TOP ANOMALY EVENTS ==========")

    print(
        events_df[
            [
                "building_id",
                "start_time",
                "end_time",
                "duration_hours",
                "direction",
                "severity",
                "maximum_robust_score"
            ]
        ].head(20).to_string(index=False)
    )

print("\n========== BUILDING SUMMARY ==========")

print(
    building_summary[
        [
            "building_id",
            "event_count",
            "anomaly_readings",
            "anomaly_percentage",
            "average_prediction_bias"
        ]
    ].head(20).to_string(index=False)
)

print("\n========== OUTPUT FILES ==========")

print("1. detected_anomaly_readings.csv")
print("2. detected_anomaly_events.csv")
print("3. building_anomaly_summary.csv")

print("\nAnomaly detection completed successfully.")
