
import streamlit as st
import pandas as pd
from pathlib import Path

# =====================================================
# 1. PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "processed" / "electricity_sample.csv"
REPORT_DIR = BASE_DIR / "reports"

ANOMALY_FILE = REPORT_DIR / "improved_energy_detection.csv"
PREDICTION_FILE = REPORT_DIR / "weather_energy_predictions.csv"
WEATHER_FILE = REPORT_DIR / "weather_energy_correlation.csv"
OPTIMIZATION_FILE = REPORT_DIR / "energy_optimization_report.csv"


# =====================================================
# 2. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Smart Energy AI",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ Smart Energy AI Dashboard")

st.markdown(
    "### Intelligent Building Energy Monitoring and Optimization"
)

st.divider()


# =====================================================
# 3. HELPER FUNCTIONS
# =====================================================

def load_csv(file_path):

    if not file_path.exists():
        return None

    try:
        return pd.read_csv(file_path)

    except Exception as error:
        st.error(f"Error loading {file_path.name}: {error}")
        return None


def filter_building(data, building):

    if data is None:
        return None

    if building != "All Buildings" and "building_id" in data.columns:

        data = data[
            data["building_id"] == building
        ].copy()

    return data


def display_missing_file(file_name):

    st.warning(
        f"{file_name} was not found. "
        "Please check the reports folder."
    )


# =====================================================
# 4. LOAD MAIN ELECTRICITY DATA
# =====================================================

df = load_csv(DATA_FILE)

if df is None:
    st.error(
        "Electricity dataset not found. "
        "Check data/processed/electricity_sample.csv"
    )
    st.stop()

required_columns = [
    "timestamp",
    "building_id",
    "electricity"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(f"Missing dataset columns: {missing_columns}")
    st.stop()

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce"
)

df["electricity"] = pd.to_numeric(
    df["electricity"],
    errors="coerce"
)

df = df.dropna(
    subset=["timestamp", "building_id", "electricity"]
)


# =====================================================
# 5. SIDEBAR FILTER
# =====================================================

st.sidebar.title("⚙️ Dashboard Filters")

buildings = sorted(
    df["building_id"].unique().tolist()
)

building_options = ["All Buildings"] + buildings

selected_building = st.sidebar.selectbox(
    "Select Building",
    building_options
)

filtered_df = filter_building(
    df,
    selected_building
)

st.sidebar.divider()

st.sidebar.caption(
    "Smart Energy AI\n"
    "Building Energy Monitoring System"
)


# =====================================================
# 6. ENERGY OVERVIEW
# =====================================================

st.subheader("📊 Energy Overview")

total_consumption = filtered_df["electricity"].sum()

average_consumption = filtered_df["electricity"].mean()

building_count = filtered_df["building_id"].nunique()

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Electricity Consumption",
    f"{total_consumption:,.2f}"
)

col2.metric(
    "Average Consumption",
    f"{average_consumption:,.2f}"
)

col3.metric(
    "Buildings Monitored",
    building_count
)

st.divider()


# =====================================================
# 7. BUILDING-WISE ENERGY CONSUMPTION
# =====================================================

st.subheader("🏢 Building-wise Energy Consumption")

building_usage = (
    filtered_df.groupby("building_id")["electricity"]
    .mean()
    .sort_values(ascending=False)
)

if not building_usage.empty:

    st.bar_chart(
        building_usage,
        y_label="Average Electricity Consumption"
    )

    st.caption(
        "Comparison of average electricity consumption across buildings."
    )

else:
    st.info("No building consumption data available.")


# =====================================================
# 8. ELECTRICITY CONSUMPTION TREND
# =====================================================

st.subheader("📈 Electricity Consumption Trend")

trend = (
    filtered_df.groupby("timestamp")["electricity"]
    .mean()
    .sort_index()
)

if not trend.empty:

    st.line_chart(
        trend,
        y_label="Electricity Consumption"
    )

else:
    st.info("No electricity trend data available.")

st.divider()


# =====================================================
# 9. ENERGY WASTE / ANOMALY DETECTION
# =====================================================

st.subheader("🚨 Unusual Energy Readings")

anomalies = load_csv(ANOMALY_FILE)

if anomalies is not None:

    if "energy_status" not in anomalies.columns:
        st.error("energy_status column missing in anomaly report.")

    else:

        anomalies = filter_building(
            anomalies,
            selected_building
        )

        unusual = anomalies[
            anomalies["energy_status"] == "Unusual Consumption"
        ].copy()

        normal_count = (
            anomalies["energy_status"] == "Normal Consumption"
        ).sum()

        col1, col2 = st.columns(2)

        col1.metric(
            "Unusual Readings Detected",
            f"{len(unusual):,}"
        )

        col2.metric(
            "Normal Readings",
            f"{normal_count:,}"
        )

        st.write("**Sample unusual energy readings**")

        if not unusual.empty:

            st.dataframe(
                unusual.head(20),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info(
                "No unusual readings detected for this building."
            )

        st.caption(
            "The model identifies unusual consumption patterns. "
            "These readings are not automatically confirmed energy waste. "
            "The configured anomaly proportion is approximately 2%."
        )

else:
    display_missing_file("improved_energy_detection.csv")

st.divider()


# =====================================================
# 10. ENERGY DEMAND PREDICTION
# =====================================================

st.subheader("🔮 Energy Demand Prediction")

predictions = load_csv(PREDICTION_FILE)

if predictions is not None:

    predictions = filter_building(
        predictions,
        selected_building
    )

    if not predictions.empty:

        st.write("**Predicted Electricity Demand**")

        # Actual prediction columns from the trained models
        prediction_columns = [
            column for column in [
                "historical_prediction",
                "weather_prediction"
            ]
            if column in predictions.columns
        ]

        if prediction_columns:

            display_columns = [
                column for column in [
                    "timestamp",
                    "building_id",
                    "electricity",
                    "historical_prediction",
                    "weather_prediction"
                ]
                if column in predictions.columns
            ]

            st.dataframe(
                predictions[display_columns].head(10),
                use_container_width=True,
                hide_index=True
            )

            # Prediction comparison chart
            st.subheader("Historical Model vs Weather Model")

            chart_data = predictions[
                prediction_columns
            ].apply(
                pd.to_numeric,
                errors="coerce"
            )

            chart_data = chart_data.dropna(how="all").head(100)

            if not chart_data.empty:

                st.line_chart(
                    chart_data,
                    y_label="Predicted Electricity"
                )

            # Model comparison metrics
            st.caption(
                "Historical-only model performed slightly better "
                "than the weather-based model in the current experiment."
            )

        else:

            st.warning(
                "Expected prediction columns were not found. "
                "Available columns: "
                + ", ".join(predictions.columns)
            )

    else:

        st.info(
            "No prediction records available for the selected building."
        )

else:
    display_missing_file("weather_energy_predictions.csv")

st.divider()


# =====================================================
# 11. WEATHER AND ENERGY ANALYSIS
# =====================================================

st.subheader("🌦️ Weather and Energy Analysis")

weather = load_csv(WEATHER_FILE)

if weather is not None:

    st.write(
        "**Correlation between weather conditions "
        "and electricity consumption**"
    )

    st.dataframe(
        weather,
        use_container_width=True,
        hide_index=True
    )

    numeric_columns = weather.select_dtypes(
        include="number"
    ).columns.tolist()

    # Find the column containing weather feature names
    text_columns = weather.select_dtypes(
        exclude="number"
    ).columns.tolist()

    if numeric_columns and text_columns:

        feature_column = text_columns[0]

        chart_data = weather.set_index(
            feature_column
        )[numeric_columns]

        st.subheader("Weather Correlation Chart")

        st.bar_chart(
            chart_data,
            y_label="Correlation"
        )

    else:

        st.info(
            "Weather correlation chart could not be generated "
            "from the available columns."
        )

    st.caption(
        "Correlation measures association, not causation. "
        "Temperature showed the strongest positive association "
        "in the current analysis."
    )

else:
    display_missing_file("weather_energy_correlation.csv")

st.divider()


# =====================================================
# 12. ENERGY OPTIMIZATION RECOMMENDATIONS
# =====================================================

st.subheader("💡 Energy Optimization Recommendations")

recommendations = load_csv(OPTIMIZATION_FILE)

if recommendations is not None:

    required_optimization_columns = [
        "building_id",
        "night_average",
        "night_maximum",
        "overall_average",
        "potential_reduction_10_percent",
        "recommendation"
    ]

    missing = [
        column for column in required_optimization_columns
        if column not in recommendations.columns
    ]

    if missing:

        st.error(
            f"Missing optimization report columns: {missing}"
        )

    else:

        recommendations = filter_building(
            recommendations,
            selected_building
        )

        if not recommendations.empty:

            # Summary metrics
            col1, col2 = st.columns(2)

            col1.metric(
                "Buildings Analyzed",
                len(recommendations)
            )

            col2.metric(
                "Average Night Consumption",
                f"{recommendations['night_average'].mean():.2f}"
            )

            # Display full optimization report
            st.write("**Building-wise Optimization Report**")

            display_recommendations = recommendations[
                [
                    "building_id",
                    "night_average",
                    "night_maximum",
                    "overall_average",
                    "potential_reduction_10_percent",
                    "recommendation"
                ]
            ].copy()

            display_recommendations = (
                display_recommendations.round(2)
            )

            # Static table ensures all report rows are visible
            st.table(display_recommendations)

            # Individual recommendations
            st.subheader("Recommended Actions")

            for _, row in recommendations.iterrows():

                with st.expander(str(row["building_id"])):

                    st.write(
                        f"Night Average: "
                        f"{row['night_average']:.2f}"
                    )

                    st.write(
                        f"Night Maximum: "
                        f"{row['night_maximum']:.2f}"
                    )

                    st.write(
                        f"Overall Average: "
                        f"{row['overall_average']:.2f}"
                    )

                    st.write(
                        "Hypothetical 10% reduction in "
                        "average night consumption: "
                        f"{row['potential_reduction_10_percent']:.2f}"
                    )

                    st.success(
                        row["recommendation"]
                    )

            st.caption(
                "The 10% reduction is a hypothetical estimate, "
                "not measured or guaranteed energy savings."
            )

        else:

            st.info(
                "No optimization recommendations available "
                "for the selected building."
            )

else:

    display_missing_file("energy_optimization_report.csv")


# =====================================================
# 13. FOOTER
# =====================================================

st.divider()

st.markdown(
    "**⚡ Smart Energy AI** | "
    "AI-Based Energy Monitoring, Prediction and Optimization"
)

st.caption(
    "Developed using Python, Machine Learning, "
    "Pandas and Streamlit."
)
