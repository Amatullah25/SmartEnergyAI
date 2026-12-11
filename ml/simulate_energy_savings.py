
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = REPORT_DIR / "energy_event_investigations.csv"

EVENT_OUTPUT = REPORT_DIR / "energy_savings_scenarios.csv"
BUILDING_OUTPUT = REPORT_DIR / "building_savings_scenarios.csv"
SUMMARY_OUTPUT = REPORT_DIR / "portfolio_savings_summary.csv"

SCENARIOS = {
    "Conservative": 0.10,
    "Moderate": 0.20,
    "Optimistic": 0.30
}


def main():

    print("\n========== ENERGY SAVINGS SCENARIO SIMULATOR ==========\n")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Investigation report not found: {INPUT_FILE}"
        )

    data = pd.read_csv(INPUT_FILE)

    if data.empty:
        print("No investigation events available.")
        return

    required = [
        "event_id",
        "building_id",
        "estimated_excess_consumption",
        "cause_status"
    ]

    missing = set(required) - set(data.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    data["estimated_excess_consumption"] = pd.to_numeric(
        data["estimated_excess_consumption"],
        errors="coerce"
    )

    data = data.dropna(
        subset=["building_id", "estimated_excess_consumption"]
    ).copy()

    # Only positive estimated excess is eligible for a
    # hypothetical reduction scenario.
    data["scenario_eligible_excess"] = (
        data["estimated_excess_consumption"].clip(lower=0)
    )

    # --------------------------------------------------
    # EVENT-LEVEL SCENARIOS
    # --------------------------------------------------

    print("Calculating event-level savings scenarios...")

    for scenario, reduction in SCENARIOS.items():

        data[f"{scenario.lower()}_reduction_rate"] = reduction

        data[f"{scenario.lower()}_potential_reduction"] = (
            data["scenario_eligible_excess"] * reduction
        )

        data[f"{scenario.lower()}_remaining_excess"] = (
            data["scenario_eligible_excess"] *
            (1 - reduction)
        )

    data["scenario_status"] = (
        "Hypothetical estimate - not verified savings"
    )

    data.to_csv(EVENT_OUTPUT, index=False)

    # --------------------------------------------------
    # BUILDING-LEVEL SCENARIOS
    # --------------------------------------------------

    print("Aggregating scenarios by building...")

    building = (
        data.groupby("building_id", observed=True)
        .agg(
            investigated_events=("event_id", "count"),
            eligible_estimated_excess=(
                "scenario_eligible_excess", "sum"
            )
        )
        .reset_index()
    )

    for scenario, reduction in SCENARIOS.items():

        prefix = scenario.lower()

        building[f"{prefix}_potential_reduction"] = (
            building["eligible_estimated_excess"] * reduction
        )

        building[f"{prefix}_remaining_excess"] = (
            building["eligible_estimated_excess"] *
            (1 - reduction)
        )

    building = building.sort_values(
        "moderate_potential_reduction",
        ascending=False
    ).reset_index(drop=True)

    building.insert(
        0,
        "rank",
        range(1, len(building) + 1)
    )

    building.to_csv(BUILDING_OUTPUT, index=False)

    # --------------------------------------------------
    # PORTFOLIO SUMMARY
    # --------------------------------------------------

    print("Preparing portfolio-level summary...")

    total_excess = data["scenario_eligible_excess"].sum()

    summary_rows = []

    for scenario, reduction in SCENARIOS.items():

        potential = total_excess * reduction

        summary_rows.append({
            "scenario": scenario,
            "assumed_reduction_percent": reduction * 100,
            "eligible_estimated_excess": total_excess,
            "potential_reduction": potential,
            "remaining_estimated_excess": total_excess - potential,
            "interpretation": (
                "Hypothetical scenario, not measured or verified savings"
            )
        })

    summary = pd.DataFrame(summary_rows)

    summary.to_csv(SUMMARY_OUTPUT, index=False)

    # --------------------------------------------------
    # RESULTS
    # --------------------------------------------------

    print("\n========== PORTFOLIO SCENARIO RESULTS ==========")

    print(
        summary[
            [
                "scenario",
                "assumed_reduction_percent",
                "eligible_estimated_excess",
                "potential_reduction",
                "remaining_estimated_excess"
            ]
        ].to_string(index=False)
    )

    print("\nTop 10 buildings under the moderate scenario:")

    print(
        building[
            [
                "rank",
                "building_id",
                "investigated_events",
                "eligible_estimated_excess",
                "moderate_potential_reduction"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nSaved reports:")
    print(f"- {EVENT_OUTPUT}")
    print(f"- {BUILDING_OUTPUT}")
    print(f"- {SUMMARY_OUTPUT}")

    print("\nEnergy savings scenario simulation completed.")


if __name__ == "__main__":
    main()
