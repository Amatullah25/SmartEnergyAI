
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)

# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "reports" / "expected_energy_predictions.csv"
REPORT_DIR = BASE_DIR / "reports"

HOURLY_OUTPUT = REPORT_DIR / "energy_anomaly_hourly.csv"
DAILY_OUTPUT = REPORT_DIR / "energy_anomaly_daily.csv"
EVENT_OUTPUT = REPORT_DIR / "energy_anomaly_events.csv"

# Detection settings
MIN_DAILY_READINGS = 18
MIN_EXCESS_PERCENT = 15.0
MAD_MULTIPLIER = 3.0

# --------------------------------------------------
# COLUMN DETECTION
# --------------------------------------------------

def find_column(data, candidates, description):
    for column in candidates:
        if column in data.columns:
            return column

    raise ValueError(
        f"Could not identify {description} column.\n"
        f"Available columns: {list(data.columns)}"
    )


def main():

    print("\n========== SMART ENERGY ANOMALY DETECTION ==========\n")

    # --------------------------------------------------
    # LOAD DATA
    # --------------------------------------------------

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    print("Loading expected energy predictions...")

    data = pd.read_csv(INPUT_FILE)

    building_col = find_column(
        data,
        ["building_id"],
        "building ID"
    )

    timestamp_col = find_column(
        data,
        ["timestamp", "datetime", "date", "booking_datetime"],
        "timestamp"
    )

    actual_col = find_column(
        data,
        [
            "actual_consumption",
            "actual_energy",
            "actual",
            "consumption",
            "electricity",
            "meter_reading",
            "meter_consumption"
        ],
        "actual consumption"
    )

    expected_col = find_column(
        data,
        ["expected_consumption"],
        "expected consumption"
    )

    print(f"Buildings: {data[building_col].nunique()}")
    print(f"Hourly records: {len(data)}")

    # --------------------------------------------------
    # CLEAN DATA
    # --------------------------------------------------

    data[timestamp_col] = pd.to_datetime(
        data[timestamp_col],
        errors="coerce"
    )

    data[actual_col] = pd.to_numeric(
        data[actual_col],
        errors="coerce"
    )

    data[expected_col] = pd.to_numeric(
        data[expected_col],
        errors="coerce"
    )

    data = data.dropna(
        subset=[
            building_col,
            timestamp_col,
            actual_col,
            expected_col
        ]
    ).copy()

    data = data[
        (data[actual_col] >= 0) &
        (data[expected_col] >= 0)
    ].copy()

    data = data.rename(
        columns={
            building_col: "building_id",
            timestamp_col: "timestamp",
            actual_col: "actual_consumption",
            expected_col: "expected_consumption"
        }
    )

    data["excess_consumption"] = (
        data["actual_consumption"] -
        data["expected_consumption"]
    )

    data["excess_percent"] = np.where(
        data["expected_consumption"] > 0,
        (
            data["excess_consumption"] /
            data["expected_consumption"]
        ) * 100,
        np.nan
    )

    # --------------------------------------------------
    # DAILY AGGREGATION
    # --------------------------------------------------

    print("\nAggregating hourly readings into daily consumption...")

    data["date"] = data["timestamp"].dt.floor("D")

    daily = (
        data.groupby(
            ["building_id", "date"],
            observed=True
        )
        .agg(
            actual_consumption=("actual_consumption", "sum"),
            expected_consumption=("expected_consumption", "sum"),
            excess_consumption=("excess_consumption", "sum"),
            hourly_readings=("timestamp", "count")
        )
        .reset_index()
    )

    daily["excess_percent"] = np.where(
        daily["expected_consumption"] > 0,
        (
            daily["excess_consumption"] /
            daily["expected_consumption"]
        ) * 100,
        np.nan
    )

    daily["data_quality"] = np.where(
        daily["hourly_readings"] >= MIN_DAILY_READINGS,
        "Valid",
        "Insufficient readings"
    )

    # --------------------------------------------------
    # ROBUST BUILDING-SPECIFIC THRESHOLDS
    # --------------------------------------------------

    print("Calculating building-specific anomaly thresholds...")

    daily["anomaly_threshold"] = np.nan
    daily["robust_z_score"] = np.nan

    for building_id, indices in daily.groupby(
        "building_id",
        observed=True
    ).groups.items():

        valid_indices = daily.loc[
            indices,
            "hourly_readings"
        ] >= MIN_DAILY_READINGS

        valid_rows = daily.loc[indices].loc[valid_indices]

        if len(valid_rows) < 14:
            continue

        residuals = valid_rows["excess_consumption"]

        median_residual = residuals.median()

        mad = np.median(
            np.abs(residuals - median_residual)
        )

        robust_scale = 1.4826 * mad

        # Fallback when MAD is zero
        if robust_scale <= 0:
            robust_scale = residuals.std()

        if pd.isna(robust_scale) or robust_scale <= 0:
            robust_scale = max(
                abs(median_residual) * 0.05,
                1e-6
            )

        threshold = (
            median_residual +
            MAD_MULTIPLIER * robust_scale
        )

        daily.loc[indices, "anomaly_threshold"] = threshold

        daily.loc[indices, "robust_z_score"] = (
            daily.loc[indices, "excess_consumption"] -
            median_residual
        ) / robust_scale

    # --------------------------------------------------
    # ANOMALY DETECTION
    # --------------------------------------------------

    print("Detecting unusually high-consumption days...")

    daily["is_anomaly"] = (
        (daily["data_quality"] == "Valid") &
        (daily["excess_consumption"] > daily["anomaly_threshold"]) &
        (daily["excess_percent"] >= MIN_EXCESS_PERCENT)
    )

    daily["severity_score"] = 0.0

    anomaly_mask = daily["is_anomaly"]

    daily.loc[anomaly_mask, "severity_score"] = (
        50 +
        np.minimum(
            daily.loc[anomaly_mask, "robust_z_score"] * 5,
            25
        ) +
        np.minimum(
            daily.loc[anomaly_mask, "excess_percent"] / 4,
            25
        )
    ).clip(0, 100)

    daily["severity"] = "Normal"

    daily.loc[
        anomaly_mask & (daily["severity_score"] < 65),
        "severity"
    ] = "Moderate"

    daily.loc[
        anomaly_mask &
        (daily["severity_score"] >= 65) &
        (daily["severity_score"] < 85),
        "severity"
    ] = "High"

    daily.loc[
        anomaly_mask & (daily["severity_score"] >= 85),
        "severity"
    ] = "Critical"

    # --------------------------------------------------
    # EVENT CONSOLIDATION
    # --------------------------------------------------

    print("Combining consecutive anomaly days into events...")

    events = []

    for building_id, group in daily.groupby(
        "building_id",
        observed=True
    ):

        group = group.sort_values("date").reset_index(drop=True)

        anomaly_rows = group[group["is_anomaly"]].copy()

        if anomaly_rows.empty:
            continue

        anomaly_rows["date_gap"] = (
            anomaly_rows["date"].diff().dt.days
        )

        anomaly_rows["event_group"] = (
            anomaly_rows["date_gap"].ne(1)
        ).cumsum()

        for event_number, event in anomaly_rows.groupby(
            "event_group"
        ):

            event_days = len(event)

            total_excess = event["excess_consumption"].sum()

            total_expected = event["expected_consumption"].sum()

            average_excess_percent = (
                total_excess / total_expected * 100
                if total_expected > 0
                else 0
            )

            events.append({
                "building_id": building_id,
                "event_start": event["date"].min(),
                "event_end": event["date"].max(),
                "duration_days": event_days,
                "total_actual_consumption": event[
                    "actual_consumption"
                ].sum(),
                "total_expected_consumption": total_expected,
                "estimated_excess_consumption": total_excess,
                "average_excess_percent": average_excess_percent,
                "maximum_severity_score": event[
                    "severity_score"
                ].max(),
                "maximum_robust_z_score": event[
                    "robust_z_score"
                ].max(),
                "severity": event["severity"].map({
                    "Normal": 0,
                    "Moderate": 1,
                    "High": 2,
                    "Critical": 3
                }).max()
            })

    event_columns = [
        "building_id",
        "event_start",
        "event_end",
        "duration_days",
        "total_actual_consumption",
        "total_expected_consumption",
        "estimated_excess_consumption",
        "average_excess_percent",
        "maximum_severity_score",
        "maximum_robust_z_score",
        "severity"
    ]

    events_df = pd.DataFrame(
        events,
        columns=event_columns
    )

    if not events_df.empty:
        severity_labels = {
            0: "Normal",
            1: "Moderate",
            2: "High",
            3: "Critical"
        }

        events_df["severity"] = events_df["severity"].map(
            severity_labels
        )

        events_df = events_df.sort_values(
            ["maximum_severity_score",
             "estimated_excess_consumption"],
            ascending=False
        ).reset_index(drop=True)

        events_df.insert(
            0,
            "event_id",
            [
                f"EVT{i:04d}"
                for i in range(1, len(events_df) + 1)
            ]
        )

    # --------------------------------------------------
    # HOURLY ANOMALY FLAGS
    # --------------------------------------------------

    hourly_flags = data.merge(
        daily[
            [
                "building_id",
                "date",
                "is_anomaly",
                "severity",
                "severity_score",
                "robust_z_score"
            ]
        ],
        on=["building_id", "date"],
        how="left"
    )

    # --------------------------------------------------
    # SAVE REPORTS
    # --------------------------------------------------

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    hourly_flags.to_csv(HOURLY_OUTPUT, index=False)
    daily.to_csv(DAILY_OUTPUT, index=False)
    events_df.to_csv(EVENT_OUTPUT, index=False)

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    anomaly_days = int(daily["is_anomaly"].sum())

    affected_buildings = daily.loc[
        daily["is_anomaly"],
        "building_id"
    ].nunique()

    print("\n========== ANOMALY DETECTION SUMMARY ==========")

    print(f"Buildings analysed: {daily['building_id'].nunique()}")
    print(f"Daily records: {len(daily)}")
    print(f"Anomalous days: {anomaly_days}")
    print(f"Affected buildings: {affected_buildings}")
    print(f"Consolidated events: {len(events_df)}")

    if not events_df.empty:

        print("\nTop 10 anomaly events:")

        print(
            events_df[
                [
                    "event_id",
                    "building_id",
                    "event_start",
                    "event_end",
                    "duration_days",
                    "estimated_excess_consumption",
                    "severity"
                ]
            ].head(10).to_string(index=False)
        )

    print("\nSaved reports:")
    print(f"- {HOURLY_OUTPUT}")
    print(f"- {DAILY_OUTPUT}")
    print(f"- {EVENT_OUTPUT}")

    print("\nAnomaly detection completed.")


if __name__ == "__main__":
    main()
