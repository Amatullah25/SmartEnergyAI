# SmartEnergyAI ⚡

### Intelligent Building Energy Monitoring, Anomaly Detection & Optimization

SmartEnergyAI is a data-driven energy intelligence platform designed to analyze building electricity consumption, identify unusual energy usage patterns, estimate expected energy demand, and explore potential energy-saving opportunities.

The platform combines machine learning, data analysis, and an interactive dashboard to help investigate energy consumption across buildings.

## 📸 Project Screenshots

### Energy Overview
![Dashboard](screenshots/dashboard.png)

### Building Analysis
![Building Analysis](screenshots/building-analysis.png)

### Weather Analysis
![Weather Analysis](screenshots/weather-analysis.png)

### Optimization Simulator
![Optimization Simulator](screenshots/optimization-simulator.png)

### Savings Verification
![Savings Verification](screenshots/savings-verification.png)

## ✨ Key Features

- **Energy Monitoring:** Explore electricity consumption and historical trends.
- **Expected Load Prediction:** Estimate expected building energy consumption using trained machine learning models.
- **Anomaly Detection:** Identify unusual consumption patterns and investigate detected events.
- **Building Analysis:** Examine individual building consumption and performance.
- **Weather Analysis:** Explore relationships between weather conditions and electricity usage.
- **Building Comparison:** Compare consumption patterns across buildings.
- **Optimization Simulator:** Explore hypothetical energy-saving scenarios.
- **Savings Verification:** Compare actual consumption against expected baselines after a selected intervention date.
- **Methods & Data:** Review the analytical methodology, dataset, and model assumptions.

## 🛠️ Technology Stack

**Frontend**
- React
- Vite
- JavaScript
- CSS
- Recharts / SVG visualizations

**Backend**
- Python
- FastAPI
- Pandas
- NumPy

**Machine Learning & Analysis**
- Scikit-learn
- Joblib
- Statistical analysis
- Time-series analysis
- Anomaly detection
- Predictive modeling

## 🏗️ Project Architecture

```text
SmartEnergyAI/
│
├── backend/
│   ├── main.py
│   └── weather.py
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── pages/
│       └── services/
│
├── ml/
│   ├── models/
│   ├── train_expected_load_model.py
│   ├── detect_consumption_anomalies.py
│   ├── detect_energy_anomalies.py
│   └── other analysis scripts
│
├── reports/
│
├── screenshots/
│
├── README.md
└── .gitignore
```

## 📊 Dataset

This project uses the **Building Data Genome 2** dataset.

- Building-level electricity consumption data.
- Historical observations from 2016–2017.
- Focus on educational buildings in the Rat dataset cohort.
- Weather and building metadata used for analytical exploration.

The project works with historical data rather than live building sensor feeds.

## 🚀 Running the Project Locally

### 1. Clone the repository

```bash
git clone https://github.com/Amatullah25/SmartEnergyAI.git
cd SmartEnergyAI
```

### 2. Set up the Python environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

### 3. Start the backend

From the project root:

```bash
uvicorn backend.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL displayed in your terminal, usually:

`http://localhost:5173`

## 📈 Analytical Approach

The platform combines historical consumption analysis, expected-load modeling, anomaly identification, and scenario-based savings exploration.

Savings scenarios are simulations and should not be interpreted as independently verified real-world energy savings.

## ⚠️ Limitations

- Analysis is based on historical building data.
- Weather analysis uses historical weather information, not live forecasts.
- Predictions depend on the available dataset and trained models.
- Simulated savings represent hypothetical scenarios.
- Results should be interpreted in the context of the dataset and model assumptions.

## 👩‍💻 Author

**Amatullah**

GitHub: [@Amatullah25](https://github.com/Amatullah25)

---

*SmartEnergyAI — Turning building energy data into actionable insights.*