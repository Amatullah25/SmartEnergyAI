
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS = BASE_DIR / "reports"

EVENT_FILE = REPORTS / "detected_anomaly_events.csv"
SUMMARY_FILE = REPORTS / "building_anomaly_summary.csv"
READINGS_FILE = REPORTS / "detected_anomaly_readings.csv"

print("\n========== ANOMALY DETECTOR VALIDATION ==========\n")

events = pd.read_csv(EVENT_FILE)
summary = pd.read_csv(SUMMARY_FILE)
readings = pd.read_csv(READINGS_FILE)

if not events.empty:
    events["start_time"] = pd.to_datetime(events["start_time"])
    events["end_time"] = pd.to_datetime(events["end_time"])

# 1. Direction distribution
print("\n========== EVENT DIRECTIONS ==========")

if not events.empty:
    print(events["direction"].value_counts().to_string())

# 2. Severity distribution
print("\n========== EVENT SEVERITY ==========")

if not events.empty:
    print(events["severity"].value_counts().to_string())

# 3. Event duration distribution
print("\n========== EVENT DURATIONS ==========")

if not events.empty:

    events["duration_category"] = pd.cut(
        events["duration_hours"],
        bins=[0, 1, 6, 24, 72, float("inf")],
        labels=[
            "1 hour",
            "2-6 hours",
            "7-24 hours",
            "25-72 hours",
            "More than 72 hours"
        ]
    )

    print(
        events["duration_category"]
        .value_counts()
        .sort_index()
        .to_string()
    )

# 4. Longest events
print("\n========== 15 LONGEST EVENTS ==========")

if not events.empty:

    longest = events.sort_values(
        "duration_hours",
        ascending=False
    ).head(15)

    print(
        longest[
            [
                "building_id",
                "start_time",
                "end_time",
                "duration_hours",
                "direction",
                "severity",
                "average_actual",
                "average_expected"
            ]
        ].to_string(index=False)
    )

# 5. Buildings with highest anomaly rates
print("\n========== HIGHEST ANOMALY RATES ==========")

print(
    summary.sort_values(
        "anomaly_percentage",
        ascending=False
    )[
        [
            "building_id",
            "event_count",
            "anomaly_percentage",
            "average_prediction_bias"
        ]
    ].head(15).to_string(index=False)
)

# 6. Investigate selected buildings
print("\n========== SELECTED BUILDING INVESTIGATION ==========")

selected = [
    "Rat_education_Lincoln",
    "Rat_education_Tania",
    "Rat_education_Elisa",
    "Rat_education_Zina",
    "Rat_education_Tim"
]

for building in selected:

    building_events = events[
        events["building_id"] == building
    ]

    building_info = summary[
        summary["building_id"] == building
    ]

    print(f"\n--- {building} ---")

    if not building_info.empty:
        print(
            building_info[
                [
                    "average_actual",
                    "average_expected",
                    "average_prediction_bias",
                    "anomaly_percentage",
                    "event_count"
                ]
            ].to_string(index=False)
        )

    if not building_events.empty:
        print("\nLongest detected events:")

        print(
            building_events.sort_values(
                "duration_hours",
                ascending=False
            )[
                [
                    "start_time",
                    "end_time",
                    "duration_hours",
                    "direction",
                    "severity",
                    "average_actual",
                    "average_expected"
                ]
            ].head(5).to_string(index=False)
        )

# 7. Inspect Lincoln's longest event at hourly resolution
print("\n========== LINCOLN HOURLY INVESTIGATION ==========")

lincoln = readings[
    (readings["building_id"] == "Rat_education_Lincoln") &
    (pd.to_datetime(readings["timestamp"]) >= "2017-09-11") &
    (pd.to_datetime(readings["timestamp"]) < "2017-09-20")
].copy()

if not lincoln.empty:

    lincoln["timestamp"] = pd.to_datetime(
        lincoln["timestamp"]
    )

    print(
        lincoln[
            [
                "timestamp",
                "actual_consumption",
                "expected_consumption",
                "residual",
                "robust_score",
                "anomaly_direction"
            ]
        ].to_string(index=False)
    )

else:
    print("No Lincoln anomaly readings found in this period.")

print("\n========== VALIDATION REPORT COMPLETED ==========")
