# SmartEnergyAI
### AI-Powered Building Energy Intelligence & Optimization

SmartEnergyAI is an intelligent building energy analysis and decision-support platform designed to help identify unusual electricity consumption patterns, understand energy trends, investigate anomalies, and explore potential energy-saving opportunities.

The project uses historical building energy data, machine learning predictions, anomaly detection, and weather analysis to turn raw consumption records into actionable insights.

## Key Features

### 1. Energy Overview
- Portfolio-level energy consumption monitoring.
- Historical consumption trends.
- Expected versus actual energy consumption.
- Building-level performance summaries.

### 2. Building Analysis
- Individual building energy analysis.
- Actual and expected consumption comparison.
- Historical consumption patterns.
- Identification of unusual consumption periods.

### 3. Anomaly Investigation
- Automated detection of unusual energy consumption.
- Anomaly event summaries.
- Building-level investigation.
- Historical event analysis.

### 4. Building Comparison
- Compare energy consumption across buildings.
- Identify differences in consumption patterns.
- Explore building-level performance.

### 5. Weather Analysis
- Analyze relationships between energy consumption and weather variables.
- Explore temperature, dew point, cloud coverage, precipitation, wind speed, and atmospheric pressure.
- Visualize monthly trends and correlations.

### 6. Optimization Simulator
- Explore hypothetical energy reduction scenarios.
- Compare conservative, moderate, and aggressive reduction assumptions.
- Estimate potential reductions in excess consumption.

### 7. Savings Verification
- Compare historical consumption before and after a selected intervention date.
- Examine changes in consumption patterns.
- Evaluate whether observed consumption improved.

### 8. Methods & Assumptions
- Model methodology and evaluation.
- Dataset documentation.
- Data quality considerations.
- Modeling assumptions and limitations.

## Technology Stack

**Frontend**
- React
- Vite
- JavaScript
- CSS
- Recharts / custom SVG visualizations

**Backend**
- Python
- FastAPI
- REST API

**Machine Learning & Data Analysis**
- Pandas
- NumPy
- Scikit-learn
- Machine learning-based energy prediction
- Statistical analysis
- Anomaly detection

## Dataset

This project uses the **Building Data Genome 2** dataset.

The analysis focuses on education buildings in the Rat building group and historical electricity consumption records from 2016–2017.

The dataset is used to investigate building-level energy patterns and develop predictive and analytical workflows.

## System Architecture

```text
                 SMARTENERGYAI
                       |
          +------------+------------+
          |                         |
      React Frontend           FastAPI Backend
          |                         |
          |                    REST Endpoints
          |                         |
          |               +---------+---------+
          |               |         |         |
          |           Prediction  Anomaly  Weather
          |               |      Detection Analysis
          |               |
          +---------------+
                  |
           Interactive Dashboard
                  |
       Analysis & Optimization Tools
```

## Project Structure

```text
SmartEnergyAI/
│
├── backend/
│   ├── main.py
│   └── weather.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   ├── package.json
│   └── index.html
│
├── ml/
│   └── Machine learning scripts and models
│
├── reports/
│   ├── expected_energy_predictions.csv
│   ├── detected_anomaly_events.csv
│   ├── building_anomaly_summary.csv
│   └── weather_energy_merged.csv
│
└── README.md
```

## Running the Project

### 1. Start the Backend

From the project root:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 2. Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend:

`http://localhost:5173`

## Model Evaluation

The expected energy prediction model was trained using historical 2016 data and evaluated on 2017 data.

| Metric | Result |
|---|---:|
| MAE | 36.09 |
| RMSE | 90.21 |
| R² | 0.612 |

These metrics represent the model's evaluation results on the historical test dataset.

## Important Limitations

- The project analyzes historical building-level data, not live sensor readings.
- Anomaly detection identifies unusual patterns; it does not independently confirm equipment faults.
- Weather correlations do not establish causation.
- Savings simulator outputs are hypothetical scenarios, not measured energy savings.
- Before-and-after verification does not independently establish that an intervention caused a consumption change.

## Project Objective

The goal of SmartEnergyAI is to demonstrate how machine learning, data analysis, and interactive visualization can support smarter building energy monitoring and optimization.

---

**SmartEnergyAI — Turning building energy data into meaningful intelligence.**