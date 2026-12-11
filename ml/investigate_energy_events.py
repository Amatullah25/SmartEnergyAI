
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

HOURLY_FILE = REPORT_DIR / "energy_anomaly_hourly.csv"
EVENT_FILE = REPORT_DIR / "energy_anomaly_events.csv"
COMMON_MODE_FILE = REPORT_DIR / "portfolio_common_mode_days.csv"

OUTPUT_FILE = REPORT_DIR / "energy_event_investigations.csv"

WEATHER_COLUMNS = [
    "airTemperature",
    "dewTemperature",
    "cloudCoverage",
    "windSpeed",
    "seaLvlPressure",
    "precipDepth1HR"
]


def main():

    print("\n========== ENERGY EVENT INVESTIGATION ==========\n")

    for file in [HOURLY_FILE, EVENT_FILE, COMMON_MODE_FILE]:
        if not file.exists():
            raise FileNotFoundError(f"Required report not found: {file}")

    hourly = pd.read_csv(HOURLY_FILE, parse_dates=["timestamp", "date"])
    events = pd.read_csv(
        EVENT_FILE,
        parse_dates=["event_start", "event_end"]
    )
    common = pd.read_csv(
        COMMON_MODE_FILE,
        parse_dates=["date"]
    )

    if events.empty:
        print("No anomaly events available for investigation.")
        return

    required_hourly = {
        "building_id",
        "timestamp",
        "date",
        "actual_consumption",
        "expected_consumption",
        "excess_consumption"
    }

    missing = required_hourly - set(hourly.columns)

    if missing:
        raise ValueError(
            f"Hourly report is missing required columns: {sorted(missing)}"
        )

    hourly["hour"] = hourly["timestamp"].dt.hour

    common_dates = set(
        common.loc[
            common["possible_common_mode"].astype(str).str.lower() == "true",
            "date"
        ]
    )

    available_weather = [
        column for column in WEATHER_COLUMNS
        if column in hourly.columns
    ]

    for column in available_weather:
        hourly[column] = pd.to_numeric(
            hourly[column],
            errors="coerce"
        )

    investigation_rows = []

    print(f"Investigating {len(events)} events...")

    for _, event in events.iterrows():

        building_id = event["building_id"]
        start = event["event_start"]
        end = event["event_end"]

        building_data = hourly[
            hourly["building_id"] == building_id
        ].copy()

        event_data = building_data[
            (building_data["date"] >= start) &
            (building_data["date"] <= end)
        ].copy()

        if event_data.empty:
            continue

        # Compare with this building's readings outside the event.
        reference_data = building_data[
            (building_data["date"] < start) |
            (building_data["date"] > end)
        ]

        # --------------------------------------------------
        # EVENT METRICS
        # --------------------------------------------------

        actual_total = event_data["actual_consumption"].sum()
        expected_total = event_data["expected_consumption"].sum()

        excess_total = event_data["excess_consumption"].sum()

        excess_percent = (
            excess_total / expected_total * 100
            if expected_total > 0 else np.nan
        )

        event_hours = len(event_data)

        # --------------------------------------------------
        # TIME-OF-DAY PATTERN
        # --------------------------------------------------

        hourly_pattern = (
            event_data.groupby("hour")["actual_consumption"]
            .mean()
        )

        peak_hour = (
            int(hourly_pattern.idxmax())
            if not hourly_pattern.empty else np.nan
        )

        peak_hour_average = (
            hourly_pattern.max()
            if not hourly_pattern.empty else np.nan
        )

        # --------------------------------------------------
        # SHARED PORTFOLIO PATTERN
        # --------------------------------------------------

        event_dates = set(event_data["date"].dropna().unique())

        shared_event_dates = event_dates.intersection(common_dates)

        shared_date_count = len(shared_event_dates)

        shared_date_percent = (
            shared_date_count / len(event_dates) * 100
            if event_dates else 0
        )

        # --------------------------------------------------
        # WEATHER COMPARISON
        # --------------------------------------------------

        weather_evidence = []

        for column in available_weather:

            event_mean = event_data[column].mean()
            reference_mean = reference_data[column].mean()

            if pd.isna(event_mean) or pd.isna(reference_mean):
                continue

            difference = event_mean - reference_mean

            weather_evidence.append(
                f"{column}: event mean {event_mean:.2f}, "
                f"reference mean {reference_mean:.2f}, "
                f"difference {difference:+.2f}"
            )

        # --------------------------------------------------
        # INSPECTION FOCUS
        # --------------------------------------------------

        focus = []

        if shared_date_percent >= 50:
            focus.append(
                "Check shared seasonal, weather or portfolio-wide "
                "operational conditions."
            )
        else:
            focus.append(
                "Compare this building's operating schedule and "
                "meter history with similar buildings."
            )

        if not pd.isna(peak_hour):
            focus.append(
                f"Review equipment and operating activity around "
                f"{peak_hour:02d}:00."
            )

        if excess_percent >= 50:
            focus.append(
                "Validate meter readings and expected-load assumptions "
                "before estimating savings."
            )

        if event["duration_days"] >= 7:
            focus.append(
                "Review whether the elevated consumption persisted "
                "throughout the event."
            )

        # --------------------------------------------------
        # EVIDENCE SUMMARY
        # --------------------------------------------------

        evidence = (
            f"Event lasted {int(event['duration_days'])} days. "
            f"Actual consumption was {actual_total:.2f} compared "
            f"with expected consumption of {expected_total:.2f}. "
            f"Estimated excess was {excess_total:.2f} "
            f"({excess_percent:.1f}% of expected consumption). "
            f"{shared_date_count} of {len(event_dates)} event dates "
            f"were identified as possible portfolio-wide anomaly dates."
        )

        investigation_rows.append({

            "event_id": event["event_id"],
            "building_id": building_id,
            "event_start": start,
            "event_end": end,
            "duration_days": int(event["duration_days"]),

            "severity": event["severity"],

            "actual_consumption": actual_total,
            "expected_consumption": expected_total,
            "estimated_excess_consumption": excess_total,
            "excess_percent": excess_percent,

            "hourly_records": event_hours,
            "peak_consumption_hour": peak_hour,
            "peak_hour_average_consumption": peak_hour_average,

            "possible_common_mode_dates": shared_date_count,
            "event_dates": len(event_dates),
            "common_mode_date_percent": round(
                shared_date_percent, 2
            ),

            "weather_comparison": " | ".join(weather_evidence),

            "observed_evidence": evidence,
            "suggested_inspection_focus": " ".join(focus),

            "cause_status": "Unconfirmed - investigation required"
        })

    # --------------------------------------------------
    # SAVE INVESTIGATION REPORT
    # --------------------------------------------------

    report = pd.DataFrame(investigation_rows)

    if not report.empty:
        report = report.sort_values(
            ["estimated_excess_consumption", "duration_days"],
            ascending=False
        ).reset_index(drop=True)

    report.to_csv(OUTPUT_FILE, index=False)

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\n========== INVESTIGATION SUMMARY ==========")

    print(f"Events investigated: {len(report)}")

    print(
        "Buildings covered:",
        report["building_id"].nunique() if not report.empty else 0
    )

    print(
        "Events with possible shared-date patterns:",
        int((report["common_mode_date_percent"] >= 50).sum())
        if not report.empty else 0
    )

    if not report.empty:

        print("\nTop 10 events by estimated excess:")

        print(
            report[
                [
                    "event_id",
                    "building_id",
                    "duration_days",
                    "estimated_excess_consumption",
                    "excess_percent",
                    "common_mode_date_percent",
                    "cause_status"
                ]
            ].head(10).to_string(index=False)
        )

    print(f"\nSaved investigation report:\n{OUTPUT_FILE}")

    print("\nEvent investigation completed.")


if __name__ == "__main__":
    main()
