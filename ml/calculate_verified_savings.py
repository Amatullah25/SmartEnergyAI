
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

DAILY_FILE = REPORT_DIR / "energy_anomaly_daily.csv"

# Hypothetical reduction scenarios
SCENARIOS = {
    "conservative_10_percent": 0.10,
    "moderate_20_percent": 0.20,
    "optimistic_30_percent": 0.30,
}


def main():
    print("Loading daily energy anomaly data...")

    df = pd.read_csv(DAILY_FILE, parse_dates=["date"])

    required = [
        "building_id",
        "date",
        "actual_consumption",
        "expected_consumption",
        "excess_consumption",
        "is_anomaly",
    ]

    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Keep one record per building per date.
    duplicate_count = df.duplicated(
        subset=["building_id", "date"]
    ).sum()

    if duplicate_count:
        print(
            f"Removing {duplicate_count} duplicate "
            "building-date records."
        )
        df = df.drop_duplicates(
            subset=["building_id", "date"],
            keep="first",
        )

    # Only use dates identified as anomalous.
    df["is_anomaly"] = (
        df["is_anomaly"]
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    anomalous = df[df["is_anomaly"]].copy()

    # Negative excess is not treated as recoverable savings.
    anomalous["eligible_excess"] = (
        pd.to_numeric(
            anomalous["excess_consumption"],
            errors="coerce",
        )
        .fillna(0)
        .clip(lower=0)
    )

    anomalous["actual_consumption"] = pd.to_numeric(
        anomalous["actual_consumption"],
        errors="coerce",
    )

    anomalous["expected_consumption"] = pd.to_numeric(
        anomalous["expected_consumption"],
        errors="coerce",
    )

    # Calculate scenario estimates once per building-date.
    for scenario, reduction in SCENARIOS.items():
        anomalous[scenario] = (
            anomalous["eligible_excess"] * reduction
        )

    # Save unique anomaly-day records.
    daily_output = REPORT_DIR / "unique_anomalous_days.csv"
    anomalous.to_csv(daily_output, index=False)

    # Building-level savings estimates.
    building_summary = (
        anomalous.groupby("building_id")
        .agg(
            anomalous_days=("date", "nunique"),
            eligible_excess=("eligible_excess", "sum"),
            conservative_10_percent=(
                "conservative_10_percent", "sum"
            ),
            moderate_20_percent=(
                "moderate_20_percent", "sum"
            ),
            optimistic_30_percent=(
                "optimistic_30_percent", "sum"
            ),
        )
        .reset_index()
        .sort_values(
            "moderate_20_percent",
            ascending=False,
        )
    )

    building_summary.to_csv(
        REPORT_DIR / "corrected_building_savings.csv",
        index=False,
    )

    # Portfolio-level totals.
    portfolio_summary = pd.DataFrame([
        {
            "scenario": scenario,
            "reduction_rate": reduction,
            "eligible_excess": anomalous[
                "eligible_excess"
            ].sum(),
            "estimated_savings": anomalous[
                "eligible_excess"
            ].sum() * reduction,
            "anomalous_building_days": len(anomalous),
            "affected_buildings": anomalous[
                "building_id"
            ].nunique(),
        }
        for scenario, reduction in SCENARIOS.items()
    ])

    portfolio_summary.to_csv(
        REPORT_DIR / "corrected_portfolio_savings.csv",
        index=False,
    )

    # Prepare a register for future real-world verification.
    verification = building_summary[
        ["building_id", "anomalous_days", "eligible_excess"]
    ].copy()

    verification["intervention_date"] = ""
    verification["intervention_description"] = ""
    verification["pre_intervention_start"] = ""
    verification["pre_intervention_end"] = ""
    verification["post_intervention_start"] = ""
    verification["post_intervention_end"] = ""
    verification["verified_savings"] = np.nan
    verification["verification_status"] = "Not yet verified"
    verification["verification_notes"] = ""

    verification.to_csv(
        REPORT_DIR / "savings_verification_register.csv",
        index=False,
    )

    print("\n========== CORRECTED SAVINGS RESULTS ==========")

    print(
        f"Unique anomalous building-days: {len(anomalous):,}"
    )
    print(
        f"Affected buildings: "
        f"{anomalous['building_id'].nunique()}"
    )
    print(
        f"Unique eligible excess: "
        f"{anomalous['eligible_excess'].sum():,.2f}"
    )

    print("\nPortfolio scenarios:")
    print(
        portfolio_summary[
            ["scenario", "estimated_savings"]
        ].to_string(index=False)
    )

    print("\nTop 10 buildings by moderate savings potential:")
    print(
        building_summary.head(10).to_string(index=False)
    )

    print("\nGenerated reports:")
    print("- unique_anomalous_days.csv")
    print("- corrected_building_savings.csv")
    print("- corrected_portfolio_savings.csv")
    print("- savings_verification_register.csv")

    print(
        "\nNote: These are hypothetical savings estimates, "
        "not measured or verified savings."
    )


if __name__ == "__main__":
    main()
