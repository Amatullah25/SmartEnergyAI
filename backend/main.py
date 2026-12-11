
from pathlib import Path
from functools import lru_cache
import math
import traceback

import numpy as np
import pandas as pd

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.weather import router as weather_router


# ==========================================================
# PROJECT PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"

PREDICTIONS_FILE = REPORTS_DIR / "expected_energy_predictions.csv"
EVENTS_FILE = REPORTS_DIR / "detected_anomaly_events.csv"
BUILDING_SUMMARY_FILE = REPORTS_DIR / "building_anomaly_summary.csv"


# ==========================================================
# FASTAPI APPLICATION
# ==========================================================

app = FastAPI(
    title="SmartEnergyAI API",
    description=(
        "AI-powered building energy monitoring, "
        "expected consumption analysis, anomaly detection "
        "and historical weather analysis."
    ),
    version="1.2.0"
)


# ==========================================================
# CORS CONFIGURATION
# ==========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://smart-energy-ai-pi.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================
# WEATHER ROUTER
# ==========================================================

app.include_router(weather_router)


# ==========================================================
# JSON-SAFE VALUE CONVERSION
# ==========================================================

def safe_value(value):
    if value is None:
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, np.generic):
        value = value.item()

    if pd.isna(value):
        return None

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


def clean_records(df: pd.DataFrame):
    return [
        {
            key: safe_value(value)
            for key, value in record.items()
        }
        for record in df.to_dict(orient="records")
    ]


def safe_mean(series):
    values = pd.to_numeric(series, errors="coerce")
    result = values.mean()

    if pd.isna(result) or not math.isfinite(float(result)):
        return None

    return round(float(result), 3)


# ==========================================================
# DATA LOADING
# ==========================================================

def load_csv(path: Path):
    if not path.exists():
        raise FileNotFoundError(
            f"Required data file not found: {path}"
        )

    df = pd.read_csv(path)

    if df.empty:
        raise ValueError(
            f"Data file is empty: {path.name}"
        )

    return df


@lru_cache(maxsize=1)
def get_predictions():
    df = load_csv(PREDICTIONS_FILE)

    required_columns = [
        "timestamp",
        "building_id",
        "actual_consumption",
        "expected_consumption"
    ]

    missing = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing prediction columns: {missing}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )

    df["actual_consumption"] = pd.to_numeric(
        df["actual_consumption"], errors="coerce"
    )

    df["expected_consumption"] = pd.to_numeric(
        df["expected_consumption"], errors="coerce"
    )

    df["building_id"] = df["building_id"].astype(str)

    df = df.dropna(
        subset=[
            "timestamp",
            "building_id",
            "actual_consumption",
            "expected_consumption"
        ]
    )

    if df.empty:
        raise ValueError(
            "No valid prediction records remain after cleaning."
        )

    return df


@lru_cache(maxsize=1)
def get_events():
    df = load_csv(EVENTS_FILE)

    if "event_id" in df.columns:
        df = df.drop(columns=["event_id"])

    df = df.reset_index(drop=True)

    df.insert(0, "event_id", range(1, len(df) + 1))

    for column in ["start_time", "end_time"]:
        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column], errors="coerce"
            )

    for column in ["severity", "direction", "building_id"]:
        if column in df.columns:
            df[column] = df[column].astype("string")

    return df


@lru_cache(maxsize=1)
def get_building_summary():
    return load_csv(BUILDING_SUMMARY_FILE)


# ==========================================================
# BUILDING VALIDATION
# ==========================================================

def check_building(building_id: str):
    predictions = get_predictions()

    data = predictions[
        predictions["building_id"] == building_id
    ]

    if data.empty:
        raise HTTPException(
            status_code=404,
            detail="Building not found."
        )

    return data


# ==========================================================
# ROOT
# ==========================================================

@app.get("/")
def home():
    return {
        "application": "SmartEnergyAI",
        "status": "running",
        "version": "1.2.0",
        "documentation": "/docs"
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/api/health")
def health():
    files = {
        "predictions": PREDICTIONS_FILE,
        "anomaly_events": EVENTS_FILE,
        "building_summary": BUILDING_SUMMARY_FILE,
    }

    return {
        "status": "healthy",
        "data_files": {
            name: path.exists()
            for name, path in files.items()
        }
    }


# ==========================================================
# ENERGY OVERVIEW
# ==========================================================

@app.get("/api/overview")
def overview():
    try:
        predictions = get_predictions()
        events = get_events()

        actual = predictions["actual_consumption"]
        expected = predictions["expected_consumption"]
        residual = actual - expected

        severity_counts = {}

        if "severity" in events.columns:
            severity_counts = {
                str(key): int(value)
                for key, value in
                events["severity"].dropna().value_counts().items()
            }

        direction_counts = {}

        if "direction" in events.columns:
            direction_counts = {
                str(key): int(value)
                for key, value in
                events["direction"].dropna().value_counts().items()
            }

        return {
            "buildings_monitored": int(
                predictions["building_id"].nunique()
            ),
            "total_readings": int(len(predictions)),
            "total_anomaly_events": int(len(events)),
            "average_actual_consumption": safe_mean(actual),
            "average_expected_consumption": safe_mean(expected),
            "average_residual": safe_mean(residual),
            "severity_distribution": severity_counts,
            "direction_distribution": direction_counts,
            "data_period": {
                "start": predictions["timestamp"].min().isoformat(),
                "end": predictions["timestamp"].max().isoformat()
            }
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Overview calculation failed: {str(error)}"
        )


# ==========================================================
# PORTFOLIO DAILY ENERGY TREND
# ==========================================================

@app.get("/api/portfolio/trend")
def portfolio_trend():
    try:
        predictions = get_predictions()
        data = predictions.copy()

        data["date"] = data["timestamp"].dt.strftime("%Y-%m-%d")

        daily = (
            data.groupby("date", sort=True)
            .agg(
                average_actual_consumption=(
                    "actual_consumption", "mean"
                ),
                average_expected_consumption=(
                    "expected_consumption", "mean"
                ),
                readings=("building_id", "size"),
                buildings=("building_id", "nunique")
            )
            .reset_index()
        )

        daily["average_residual"] = (
            daily["average_actual_consumption"]
            - daily["average_expected_consumption"]
        )

        numeric_columns = [
            "average_actual_consumption",
            "average_expected_consumption",
            "average_residual"
        ]

        daily[numeric_columns] = daily[numeric_columns].round(3)

        return {
            "period": {
                "start": str(daily["date"].min()),
                "end": str(daily["date"].max())
            },
            "total_days": int(len(daily)),
            "buildings_monitored": int(
                predictions["building_id"].nunique()
            ),
            "total_readings": int(len(predictions)),
            "trend": clean_records(daily)
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Portfolio trend calculation failed: {str(error)}"
        )


# ==========================================================
# BUILDING LIST
# ==========================================================

@app.get("/api/buildings")
def buildings():
    try:
        predictions = get_predictions()
        summary = get_building_summary()

        building_ids = sorted(
            predictions["building_id"].unique()
        )

        result = []

        for building_id in building_ids:
            data = predictions[
                predictions["building_id"] == building_id
            ]

            actual = data["actual_consumption"]
            expected = data["expected_consumption"]

            record = {
                "building_id": str(building_id),
                "average_actual": safe_mean(actual),
                "average_expected": safe_mean(expected),
                "average_residual": safe_mean(actual - expected),
                "readings": int(len(data))
            }

            if "building_id" in summary.columns:
                building_info = summary[
                    summary["building_id"].astype(str)
                    == str(building_id)
                ]

                if not building_info.empty:
                    for column in building_info.columns:
                        if column != "building_id":
                            record[column] = safe_value(
                                building_info.iloc[0][column]
                            )

            result.append(record)

        return {
            "total": len(result),
            "buildings": result
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Building data loading failed: {str(error)}"
        )


# ==========================================================
# BUILDING HISTORY
# ==========================================================

@app.get("/api/buildings/{building_id}/history")
def building_history(
    building_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = Query(default=500, ge=1, le=50000)
):
    data = check_building(building_id).copy()

    try:
        if start_date:
            data = data[
                data["timestamp"] >= pd.to_datetime(start_date)
            ]

        if end_date:
            data = data[
                data["timestamp"] <= (
                    pd.to_datetime(end_date)
                    + pd.Timedelta(days=1)
                    - pd.Timedelta(seconds=1)
                )
            ]

        data = data.sort_values("timestamp")

        total = len(data)
        records = clean_records(data.head(limit))

        return {
            "building_id": building_id,
            "total": int(total),
            "returned": len(records),
            "date_range": {
                "start": (
                    data["timestamp"].min().isoformat()
                    if not data.empty else None
                ),
                "end": (
                    data["timestamp"].max().isoformat()
                    if not data.empty else None
                )
            },
            "history": records
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Building history failed: {str(error)}"
        )


# ==========================================================
# ANOMALY EVENTS
# ==========================================================

@app.get("/api/anomalies")
def anomalies(
    building_id: str | None = None,
    severity: str | None = None,
    direction: str | None = None,
    limit: int = Query(default=100, ge=1, le=2000)
):
    try:
        events = get_events().copy()

        if building_id:
            if "building_id" not in events.columns:
                raise ValueError(
                    "Anomaly events file has no building_id column."
                )

            events = events[
                events["building_id"] == building_id
            ]

        if severity and "severity" in events.columns:
            events = events[
                events["severity"].str.upper() == severity.upper()
            ]

        if direction and "direction" in events.columns:
            events = events[
                events["direction"].str.upper() == direction.upper()
            ]

        if "start_time" in events.columns:
            events = events.sort_values(
                "start_time",
                ascending=False,
                na_position="last"
            )

        records = clean_records(events.head(limit))

        return {
            "total": int(len(events)),
            "returned": len(records),
            "anomalies": records
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Anomaly loading failed: {str(error)}"
        )


# ==========================================================
# ANOMALY DETAILS
# ==========================================================

@app.get("/api/anomalies/{event_id}")
def anomaly_details(event_id: int):
    events = get_events()

    event = events[
        events["event_id"] == event_id
    ]

    if event.empty:
        raise HTTPException(
            status_code=404,
            detail="Anomaly event not found."
        )

    return clean_records(event)[0]
