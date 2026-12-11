
import numpy as np
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

COHORT_FILE = BASE_DIR / "reports" / "final_training_cohort.csv"
ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
METADATA_FILE = BASE_DIR / "data" / "raw" / "metadata.csv"

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_FILE = REPORT_DIR / "meter_reliability_summary.csv"
EVENT_FILE = REPORT_DIR / "meter_shift_events.csv"

# --------------------------------------------------
# DETECTOR SETTINGS
# --------------------------------------------------

MIN_HOURS_PER_DAY = 18
MIN_DAYS_PER_WEEK = 5

LOOKBACK_WEEKS = 4
SHIFT_RATIO = 2.5
MIN_PERSISTENT_WEEKS = 2

MAX_MISSING_PERCENT = 5.0
MAX_ZERO_PERCENT = 1.0
FLATLINE_WARNING_HOURS = 24
MAX_PEER_DEVIATION_PERCENT = 100.0

# --------------------------------------------------
# LOAD BUILDING COHORT AND METADATA
# --------------------------------------------------

cohort = pd.read_csv(COHORT_FILE)
metadata = pd.read_csv(METADATA_FILE)

building_ids = cohort["building_id"].astype(str).tolist()

metadata["building_id"] = metadata["building_id"].astype(str)
metadata["sqm"] = pd.to_numeric(metadata["sqm"], errors="coerce")

area_lookup = (
    metadata.drop_duplicates("building_id")
    .set_index("building_id")["sqm"]
)

# --------------------------------------------------
# LOAD HOURLY ELECTRICITY DATA
# --------------------------------------------------

print("Loading electricity readings...")

df = pd.read_csv(
    ELECTRICITY_FILE,
    usecols=["timestamp"] + building_ids,
    parse_dates=["timestamp"]
)

df = df.sort_values("timestamp").set_index("timestamp")

for building in building_ids:
    df[building] = pd.to_numeric(df[building], errors="coerce")

# Daily statistics
daily_mean = df.resample("D").mean()
daily_count = df.resample("D").count()

# Only retain days with sufficient hourly coverage
daily_mean = daily_mean.where(daily_count >= MIN_HOURS_PER_DAY)

# --------------------------------------------------
# AREA-NORMALIZED PEER COMPARISON
# --------------------------------------------------

print("Calculating area-normalized peer comparisons...")

intensity = pd.DataFrame(index=daily_mean.index)

for building in building_ids:
    area = area_lookup.get(building, np.nan)

    if pd.notna(area) and area > 0:
        intensity[building] = daily_mean[building] / area
    else:
        intensity[building] = np.nan

peer_median = intensity.median(axis=1)

# --------------------------------------------------
# HELPER: FIND PERSISTENT WEEKLY LEVEL SHIFTS
# --------------------------------------------------

def find_persistent_shifts(series, building):

    weekly = series.resample("W-MON").agg(
        ["median", "count"]
    )

    weekly = weekly[weekly["count"] >= MIN_DAYS_PER_WEEK]
    weekly_values = weekly["median"].dropna()

    if len(weekly_values) < LOOKBACK_WEEKS + MIN_PERSISTENT_WEEKS:
        return []

    previous_baseline = (
        weekly_values.shift(1)
        .rolling(LOOKBACK_WEEKS, min_periods=LOOKBACK_WEEKS)
        .median()
    )

    ratio = weekly_values / previous_baseline.replace(0, np.nan)

    directions = pd.Series(index=weekly_values.index, dtype="object")

    directions.loc[ratio >= SHIFT_RATIO] = "upward"
    directions.loc[ratio <= (1 / SHIFT_RATIO)] = "downward"

    candidates = [
        (date, direction)
        for date, direction in directions.items()
        if pd.notna(direction)
    ]

    if not candidates:
        return []

    # Group consecutive candidate weeks with the same direction
    groups = []
    current_group = []

    for candidate in candidates:

        date, direction = candidate

        if not current_group:
            current_group = [candidate]
            continue

        previous_date, previous_direction = current_group[-1]

        consecutive = (date - previous_date).days == 7

        if consecutive and direction == previous_direction:
            current_group.append(candidate)
        else:
            groups.append(current_group)
            current_group = [candidate]

    if current_group:
        groups.append(current_group)

    events = []

    for group in groups:

        if len(group) < MIN_PERSISTENT_WEEKS:
            continue

        start_date = group[0][0]
        end_date = group[-1][0]
        direction = group[0][1]

        before_start = start_date - pd.Timedelta(days=28)
        before_end = start_date - pd.Timedelta(days=7)

        before = weekly_values.loc[before_start:before_end]
        during = weekly_values.loc[start_date:end_date]

        if len(before) < 2 or during.empty:
            continue

        before_median = before.median()
        during_median = during.median()

        if before_median <= 0:
            continue

        change_percent = (
            (during_median - before_median)
            / before_median
        ) * 100

        events.append({
            "building_id": building,
            "event_start": start_date,
            "event_end": end_date,
            "direction": direction,
            "before_median": round(before_median, 4),
            "during_median": round(during_median, 4),
            "change_percent": round(change_percent, 2),
            "weeks_detected": len(group)
        })

    return events


# --------------------------------------------------
# ANALYSE EACH BUILDING
# --------------------------------------------------

print("Analysing building reliability...")

summary_rows = []
event_rows = []

for building in building_ids:

    raw = df[building].dropna()
    daily = daily_mean[building].dropna()

    if daily.empty or raw.empty:
        continue

    # Measurement quality
    missing_percent = df[building].isna().mean() * 100

    zero_count = int((raw == 0).sum())
    zero_percent = zero_count / len(raw) * 100

    # Consecutive identical hourly readings
    equal_previous = raw.eq(raw.shift())
    run_groups = (~equal_previous).cumsum()
    repeated_runs = equal_previous.groupby(run_groups).sum()

    longest_flatline = (
        int(repeated_runs.max() + 1)
        if not repeated_runs.empty
        else 1
    )

    # Weekly persistent shift detection
    building_events = find_persistent_shifts(daily, building)
    event_rows.extend(building_events)

    # Area-normalized peer deviation
    building_intensity = intensity[building].dropna()

    aligned_peer = peer_median.reindex(building_intensity.index)
    aligned_peer = aligned_peer.replace(0, np.nan)

    relative_deviation = (
        (building_intensity - aligned_peer).abs()
        / aligned_peer
    ) * 100

    median_peer_deviation = (
        relative_deviation.median()
        if not relative_deviation.empty
        else np.nan
    )

    # Investigation flags
    flags = []

    if missing_percent > MAX_MISSING_PERCENT:
        flags.append("high_missing_readings")

    if zero_percent > MAX_ZERO_PERCENT:
        flags.append("high_zero_readings")

    if longest_flatline >= FLATLINE_WARNING_HOURS:
        flags.append("long_repeated_reading_run")

    if building_events:
        flags.append("persistent_level_shift")

    if (
        pd.notna(median_peer_deviation)
        and median_peer_deviation > MAX_PEER_DEVIATION_PERCENT
    ):
        flags.append("large_area_normalized_peer_deviation")

    area = area_lookup.get(building, np.nan)

    summary_rows.append({
        "building_id": building,
        "building_area_sqm": area,
        "valid_daily_readings": len(daily),
        "hourly_missing_percent": round(missing_percent, 4),
        "zero_readings": zero_count,
        "zero_reading_percent": round(zero_percent, 4),
        "longest_flatline_hours": longest_flatline,
        "persistent_shift_events": len(building_events),
        "median_peer_deviation_percent": (
            round(median_peer_deviation, 2)
            if pd.notna(median_peer_deviation)
            else np.nan
        ),
        "investigation_flags": (
            ";".join(flags) if flags else "none"
        )
    })

# --------------------------------------------------
# SAVE REPORTS
# --------------------------------------------------

summary = pd.DataFrame(summary_rows)

if not summary.empty:
    summary = summary.sort_values(
        by=[
            "persistent_shift_events",
            "median_peer_deviation_percent"
        ],
        ascending=[False, False],
        na_position="last"
    )

events = pd.DataFrame(event_rows)

if not events.empty:
    events = events.sort_values(
        ["building_id", "event_start"]
    )

summary.to_csv(SUMMARY_FILE, index=False)
events.to_csv(EVENT_FILE, index=False)

# --------------------------------------------------
# FINAL OUTPUT
# --------------------------------------------------

print("\n========== METER RELIABILITY ANALYSIS ==========")

print("Buildings analysed:", len(summary))

print(
    "Persistent shift events detected:",
    len(events)
)

print(
    "Buildings with investigation flags:",
    (
        summary["investigation_flags"] != "none"
    ).sum()
)

print("\nTOP BUILDINGS FOR INVESTIGATION:")

columns = [
    "building_id",
    "persistent_shift_events",
    "zero_reading_percent",
    "longest_flatline_hours",
    "median_peer_deviation_percent",
    "investigation_flags"
]

print(
    summary[columns]
    .head(15)
    .to_string(index=False)
)

print("\nReports saved:")
print(SUMMARY_FILE)
print(EVENT_FILE)

print("\nAnalysis complete.")
