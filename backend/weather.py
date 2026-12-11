
from pathlib import Path

import numpy as np
import pandas as pd

from fastapi import APIRouter, HTTPException


router = APIRouter(prefix="/api/weather", tags=["Weather Analysis"])

BASE_DIR = Path(__file__).resolve().parents[1]
WEATHER_FILE = BASE_DIR / "reports" / "weather_energy_merged.csv"

WEATHER_COLUMNS = [
    "airTemperature",
    "dewTemperature",
    "cloudCoverage",
    "precipDepth1HR",
    "seaLvlPressure",
    "windSpeed",
]

ENERGY_CANDIDATES = [
    "meter_reading",
    "actual_consumption",
    "electricity",
    "consumption",
    "energy_consumption",
    "value",
]


def load_weather_data():
    if not WEATHER_FILE.exists():
        raise FileNotFoundError(
            f"Weather dataset not found: {WEATHER_FILE}"
        )

    df = pd.read_csv(WEATHER_FILE)

    required = ["timestamp", "building_id"]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing required weather columns: {missing}. "
            f"Available columns: {list(df.columns)}"
        )

    energy_column = next(
        (col for col in ENERGY_CANDIDATES if col in df.columns),
        None
    )

    if energy_column is None:
        raise ValueError(
            "Electricity column not identified. "
            f"Available columns: {list(df.columns)}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )
    df["building_id"] = df["building_id"].astype(str)

    for col in WEATHER_COLUMNS + [energy_column]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.replace([np.inf, -np.inf], np.nan)

    df = df.dropna(
        subset=["timestamp", "building_id", energy_column]
    )

    return df, energy_column


def rounded(value):
    if pd.isna(value) or not np.isfinite(value):
        return None
    return round(float(value), 3)


@router.get("/buildings")
def weather_buildings():
    try:
        df, _ = load_weather_data()

        return {
            "total": int(df["building_id"].nunique()),
            "buildings": sorted(
                df["building_id"].unique().tolist()
            )
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Weather building list failed: {str(error)}"
        )


@router.get("/analysis")
def weather_analysis(building_id: str | None = None):
    try:
        df, energy_column = load_weather_data()

        if building_id:
            df = df[df["building_id"] == building_id]

            if df.empty:
                raise HTTPException(
                    status_code=404,
                    detail="No weather data found for this building."
                )

        available_weather = [
            col for col in WEATHER_COLUMNS if col in df.columns
        ]

        summary = {
            "total_readings": int(len(df)),
            "buildings_monitored": int(
                df["building_id"].nunique()
            ),
            "energy_column": energy_column,
            "period_start": df["timestamp"].min().isoformat(),
            "period_end": df["timestamp"].max().isoformat(),
            "average_consumption": rounded(
                df[energy_column].mean()
            ),
        }

        metric_columns = {
            "airTemperature": "average_temperature",
            "dewTemperature": "average_dew_temperature",
            "cloudCoverage": "average_cloud_coverage",
            "precipDepth1HR": "average_precipitation",
            "seaLvlPressure": "average_pressure",
            "windSpeed": "average_wind_speed",
        }

        for column, output_key in metric_columns.items():
            summary[output_key] = (
                rounded(df[column].mean())
                if column in df.columns else None
            )

        # Monthly trend
        monthly_data = df.copy()
        monthly_data["month"] = (
            monthly_data["timestamp"].dt.to_period("M").astype(str)
        )

        aggregations = {
            "average_consumption": (energy_column, "mean"),
            "readings": (energy_column, "count"),
        }

        for column in available_weather:
            aggregations[f"average_{column}"] = (column, "mean")

        monthly = (
            monthly_data.groupby("month")
            .agg(**aggregations)
            .reset_index()
            .sort_values("month")
        )

        monthly_trend = []

        for record in monthly.to_dict(orient="records"):
            monthly_trend.append({
                key: (
                    int(value)
                    if key == "readings"
                    else rounded(value)
                    if isinstance(value, (int, float, np.number))
                    else value
                )
                for key, value in record.items()
            })

        # Weather correlations
        correlations = []

        for column in available_weather:
            valid = df[[column, energy_column]].dropna()

            correlation = (
                rounded(valid[column].corr(valid[energy_column]))
                if len(valid) >= 2 else None
            )

            correlations.append({
                "weather_variable": column,
                "correlation": correlation,
                "readings": int(len(valid)),
            })

        correlations.sort(
            key=lambda item: abs(item["correlation"] or 0),
            reverse=True
        )

        # Building comparison
        building_rows = []

        for building_id_value, group in df.groupby("building_id"):
            building_rows.append({
                "building_id": str(building_id_value),
                "readings": int(len(group)),
                "average_consumption": rounded(
                    group[energy_column].mean()
                ),
                "average_temperature": (
                    rounded(group["airTemperature"].mean())
                    if "airTemperature" in group.columns else None
                ),
            })

        building_rows.sort(
            key=lambda item: item["average_consumption"] or 0,
            reverse=True
        )

        return {
            "summary": summary,
            "monthly_trend": monthly_trend,
            "correlations": correlations,
            "buildings": building_rows,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Weather analysis failed: {str(error)}"
        )
