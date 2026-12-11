
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

DAILY_FILE = REPORT_DIR / "energy_anomaly_daily.csv"
EVENT_FILE = REPORT_DIR / "energy_anomaly_events.csv"

PRIORITY_FILE = REPORT_DIR / "inspection_priority.csv"
COMMON_MODE_FILE = REPORT_DIR / "portfolio_common_mode_days.csv"

# A date is considered a possible portfolio-wide event when
# at least 20% of buildings with valid readings are anomalous.
COMMON_MODE_THRESHOLD = 0.20


def percentile_score(series):
    """Convert a metric into a comparable 0–100 percentile score."""
    return series.rank(pct=True).fillna(0) * 100


def main():

    print("\n========== INSPECTION PRIORITIZATION ==========\n")

    if not DAILY_FILE.exists() or not EVENT_FILE.exists():
        raise FileNotFoundError(
            "Run ml/detect_energy_anomalies.py first."
        )

    daily = pd.read_csv(DAILY_FILE, parse_dates=["date"])
    events = pd.read_csv(
        EVENT_FILE,
        parse_dates=["event_start", "event_end"]
    )

    daily["is_anomaly"] = (
        daily["is_anomaly"].astype(str).str.lower() == "true"
    )

    daily["data_quality"] = daily["data_quality"].fillna("Unknown")

    # --------------------------------------------------
    # PORTFOLIO-WIDE ANOMALY CONTEXT
    # --------------------------------------------------

    print("Identifying portfolio-wide anomaly dates...")

    portfolio = (
        daily.groupby("date")
        .agg(
            buildings_with_valid_data=(
                "data_quality",
                lambda x: (x == "Valid").sum()
            ),
            anomalous_buildings=("is_anomaly", "sum")
        )
        .reset_index()
    )

    portfolio["anomaly_share"] = np.where(
        portfolio["buildings_with_valid_data"] > 0,
        portfolio["anomalous_buildings"] /
        portfolio["buildings_with_valid_data"],
        0
    )

    portfolio["possible_common_mode"] = (
        (portfolio["buildings_with_valid_data"] >= 10) &
        (portfolio["anomaly_share"] >= COMMON_MODE_THRESHOLD)
    )

    common_dates = set(
        portfolio.loc[
            portfolio["possible_common_mode"],
            "date"
        ]
    )

    portfolio.to_csv(COMMON_MODE_FILE, index=False)

    # --------------------------------------------------
    # CLASSIFY BUILDING-SPECIFIC AND SHARED ANOMALIES
    # --------------------------------------------------

    daily["possible_common_mode"] = (
        daily["date"].isin(common_dates) &
        daily["is_anomaly"]
    )

    daily["building_specific_anomaly"] = (
        daily["is_anomaly"] &
        ~daily["possible_common_mode"]
    )

    # --------------------------------------------------
    # BUILDING-LEVEL SUMMARY
    # --------------------------------------------------

    print("Calculating building-level inspection indicators...")

    building_rows = []

    for building_id, group in daily.groupby(
        "building_id",
        observed=True
    ):

        valid = group[group["data_quality"] == "Valid"]
        anomalies = group[group["is_anomaly"]]
        specific = group[group["building_specific_anomaly"]]
        shared = group[group["possible_common_mode"]]

        building_events = events[
            events["building_id"] == building_id
        ]

        severity_scores = pd.to_numeric(
            anomalies["severity_score"],
            errors="coerce"
        )

        event_durations = (
            pd.to_numeric(
                building_events["duration_days"],
                errors="coerce"
            )
            if not building_events.empty
            else pd.Series(dtype=float)
        )

        severity_labels = (
            building_events["severity"]
            if not building_events.empty
            else pd.Series(dtype=str)
        )

        building_rows.append({
            "building_id": building_id,
            "valid_days": len(valid),
            "anomalous_days": len(anomalies),
            "building_specific_days": len(specific),
            "possible_common_mode_days": len(shared),
            "event_count": len(building_events),
            "critical_events": int(
                (severity_labels == "Critical").sum()
            ),
            "high_events": int(
                (severity_labels == "High").sum()
            ),
            "longest_event_days": (
                event_durations.max()
                if not event_durations.empty else 0
            ),
            "estimated_excess_on_anomaly_days": (
                anomalies["excess_consumption"]
                .clip(lower=0)
                .sum()
            ),
            "maximum_severity_score": (
                severity_scores.max()
                if not severity_scores.empty else 0
            ),
            "average_anomaly_excess_percent": (
                anomalies["excess_percent"].mean()
                if not anomalies.empty else 0
            )
        })

    summary = pd.DataFrame(building_rows)

    # --------------------------------------------------
    # PRIORITY SCORING
    # --------------------------------------------------

    print("Calculating inspection priority scores...")

    summary["excess_score"] = percentile_score(
        summary["estimated_excess_on_anomaly_days"]
    )

    summary["specific_days_score"] = percentile_score(
        summary["building_specific_days"]
    )

    summary["event_count_score"] = percentile_score(
        summary["event_count"]
    )

    summary["duration_score"] = percentile_score(
        summary["longest_event_days"]
    )

    summary["severity_score"] = percentile_score(
        summary["maximum_severity_score"]
    )

    summary["inspection_priority_score"] = (
        0.30 * summary["excess_score"] +
        0.25 * summary["specific_days_score"] +
        0.15 * summary["event_count_score"] +
        0.10 * summary["duration_score"] +
        0.20 * summary["severity_score"]
    ).round(2)

    summary["anomaly_context"] = np.select(
        [
            summary["building_specific_days"] == 0,
            summary["building_specific_days"] <
            summary["possible_common_mode_days"],
            summary["building_specific_days"] >=
            summary["possible_common_mode_days"]
        ],
        [
            "Mostly shared portfolio pattern",
            "Mixed: shared and building-specific",
            "Building-specific pattern prominent"
        ],
        default="Insufficient evidence"
    )

    summary["inspection_priority"] = np.select(
        [
            summary["inspection_priority_score"] >= 75,
            summary["inspection_priority_score"] >= 45
        ],
        [
            "High",
            "Medium"
        ],
        default="Monitor"
    )

    # Buildings with no detected anomalies should not receive
    # an artificially high inspection priority.
    no_anomalies = summary["anomalous_days"] == 0

    summary.loc[
        no_anomalies,
        "inspection_priority"
    ] = "Monitor"

    summary = summary.sort_values(
        ["inspection_priority_score",
         "estimated_excess_on_anomaly_days"],
        ascending=False
    ).reset_index(drop=True)

    summary.insert(
        0,
        "priority_rank",
        range(1, len(summary) + 1)
    )

    # --------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------

    summary.to_csv(PRIORITY_FILE, index=False)

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\n========== INSPECTION PRIORITY RESULTS ==========")

    print(f"Buildings ranked: {len(summary)}")

    print(
        "Possible common-mode dates:",
        int(portfolio["possible_common_mode"].sum())
    )

    print(
        "High priority:",
        int((summary["inspection_priority"] == "High").sum())
    )

    print(
        "Medium priority:",
        int((summary["inspection_priority"] == "Medium").sum())
    )

    print(
        "Monitor:",
        int((summary["inspection_priority"] == "Monitor").sum())
    )

    print("\nTop 10 buildings for inspection:")

    print(
        summary[
            [
                "priority_rank",
                "building_id",
                "inspection_priority_score",
                "inspection_priority",
                "anomalous_days",
                "building_specific_days",
                "event_count",
                "estimated_excess_on_anomaly_days",
                "anomaly_context"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nSaved reports:")
    print(f"- {PRIORITY_FILE}")
    print(f"- {COMMON_MODE_FILE}")

    print("\nInspection prioritization completed.")


if __name__ == "__main__":
    main()
