
import { useEffect, useState } from "react";
import {
  getHealth,
  getOverview,
  getWeatherAnalysis,
} from "../services/api";
import "./Methods.css";

function Metric({ label, value, description }) {
  return (
    <div className="methods-metric">
      <span className="methods-metric-label">{label}</span>
      <strong className="methods-metric-value">{value ?? "—"}</strong>
      {description && (
        <p className="methods-metric-description">{description}</p>
      )}
    </div>
  );
}

function Section({ number, title, description, children }) {
  return (
    <section className="methods-section">
      <div className="methods-section-heading">
        <span className="methods-section-number">{number}</span>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      <div className="methods-section-content">{children}</div>
    </section>
  );
}

function Status({ ready }) {
  return (
    <span className={`methods-status ${ready ? "is-ready" : "is-missing"}`}>
      <span className="methods-status-dot" />
      {ready ? "Available" : "Unavailable"}
    </span>
  );
}

function DataTable({ children }) {
  return (
    <div className="methods-table-scroll">
      <table className="methods-table">{children}</table>
    </div>
  );
}

export default function Methods() {
  const [health, setHealth] = useState(null);
  const [overview, setOverview] = useState(null);
  const [weather, setWeather] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadData() {
      setLoading(true);
      setError("");

      const results = await Promise.allSettled([
        getHealth(),
        getOverview(),
        getWeatherAnalysis(),
      ]);

      if (!active) return;

      const [healthResult, overviewResult, weatherResult] = results;

      if (healthResult.status === "fulfilled") {
        setHealth(healthResult.value);
      }

      if (overviewResult.status === "fulfilled") {
        setOverview(overviewResult.value);
      }

      if (weatherResult.status === "fulfilled") {
        setWeather(weatherResult.value);
      }

      if (
        healthResult.status === "rejected" &&
        overviewResult.status === "rejected"
      ) {
        setError(
          "Unable to retrieve system information. Please check that the backend is running."
        );
      }

      setLoading(false);
    }

    loadData();

    return () => {
      active = false;
    };
  }, []);

  const files = health?.data_files || {};

  return (
    <div className="page-container methods-page">
      <header className="methods-header">
        <div className="methods-eyebrow">SMARTENERGYAI / SYSTEM</div>

        <h1 className="methods-title">Methods & data quality</h1>

        <p className="methods-intro">
          Understand the data sources, analytical methodology, model
          evaluation and limitations behind the SmartEnergyAI platform.
        </p>
      </header>

      {loading && (
        <div className="methods-message">
          Loading system and dataset information...
        </div>
      )}

      {error && (
        <div className="methods-error">
          <strong>System information unavailable</strong>
          <p>{error}</p>
        </div>
      )}

      <Section
        number="01 / DATASET OVERVIEW"
        title="Historical energy data"
        description="An overview of the historical electricity and weather records currently available to the platform."
      >
        <div className="methods-metric-grid four-columns">
          <Metric
            label="Buildings monitored"
            value={overview?.buildings_monitored?.toLocaleString()}
            description="Unique buildings in the prediction dataset."
          />

          <Metric
            label="Energy readings"
            value={overview?.total_readings?.toLocaleString()}
            description="Historical prediction records."
          />

          <Metric
            label="Anomaly events"
            value={overview?.total_anomaly_events?.toLocaleString()}
            description="Events in the current anomaly report."
          />

          <Metric
            label="Weather readings"
            value={weather?.summary?.total_readings?.toLocaleString()}
            description="Matched weather and electricity records."
          />
        </div>

        {overview?.data_period && (
          <div className="methods-info-panel">
            <span className="methods-info-label">PREDICTION DATA COVERAGE</span>
            <strong>
              {new Date(overview.data_period.start).toLocaleDateString()}
              {" — "}
              {new Date(overview.data_period.end).toLocaleDateString()}
            </strong>
          </div>
        )}
      </Section>

      <Section
        number="02 / DATA SOURCES"
        title="Files and availability"
        description="Availability of the reports used by the backend."
      >
        <DataTable>
          <thead>
            <tr>
              <th>Data source</th>
              <th>Purpose</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>expected_energy_predictions.csv</td>
              <td>Actual and expected energy consumption</td>
              <td><Status ready={!!files.predictions} /></td>
            </tr>
            <tr>
              <td>detected_anomaly_events.csv</td>
              <td>Detected unusual consumption events</td>
              <td><Status ready={!!files.anomaly_events} /></td>
            </tr>
            <tr>
              <td>building_anomaly_summary.csv</td>
              <td>Building-level anomaly summaries</td>
              <td><Status ready={!!files.building_summary} /></td>
            </tr>
            <tr>
              <td>weather_energy_merged.csv</td>
              <td>Matched weather and energy observations</td>
              <td><Status ready={!!weather} /></td>
            </tr>
          </tbody>
        </DataTable>
      </Section>

      <Section
        number="03 / ANALYTICAL PIPELINE"
        title="How the system works"
        description="The platform converts historical building data into consumption estimates, anomaly investigations and optimization scenarios."
      >
        <div className="methods-pipeline">
          {[
            {
              number: "01",
              title: "Data preparation",
              description:
                "Historical electricity and weather records are loaded, timestamped, matched and checked for missing or invalid values.",
            },
            {
              number: "02",
              title: "Expected consumption modelling",
              description:
                "Building, calendar and weather features are used to estimate expected electricity consumption under historical conditions.",
            },
            {
              number: "03",
              title: "Deviation analysis",
              description:
                "Actual consumption is compared with expected consumption. The residual is calculated as actual minus expected consumption.",
            },
            {
              number: "04",
              title: "Anomaly investigation",
              description:
                "Unusual consumption patterns are grouped into investigation events and prioritized for further examination.",
            },
            {
              number: "05",
              title: "Optimization scenarios",
              description:
                "Hypothetical reduction scenarios estimate possible improvements in eligible excess consumption.",
            },
            {
              number: "06",
              title: "Savings verification",
              description:
                "Historical readings before and after a selected intervention date are compared against expected consumption baselines.",
            },
          ].map((step) => (
            <div className="methods-pipeline-step" key={step.number}>
              <div className="methods-step-number">{step.number}</div>
              <div className="methods-step-content">
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </div>
            </div>
          ))}
        </div>
      </Section>

      <Section
        number="04 / MODEL EVALUATION"
        title="Expected consumption model"
        description="The saved model was evaluated on held-out 2017 readings after training on historical 2016 data."
      >
        <div className="methods-metric-grid three-columns">
          <Metric
            label="Mean absolute error"
            value="36.09"
            description="Average absolute prediction error."
          />
          <Metric
            label="Root mean squared error"
            value="90.21"
            description="Penalizes larger prediction errors."
          />
          <Metric
            label="R² score"
            value="0.612"
            description="Explained variance relative to the evaluation target."
          />
        </div>

        <div className="methods-highlight-panel">
          <span className="methods-info-label">BASELINE COMPARISON</span>
          <p>
            The historical profile baseline achieved an R² of approximately
            0.728 in the recorded evaluation, compared with approximately
            0.611 for the AI building, calendar and weather model. The AI
            model should therefore not be described as outperforming the
            historical baseline overall.
          </p>
        </div>

        <p className="methods-footnote">
          These metrics are from the existing saved evaluation results and
          are not recalculated by this page. Error values are expressed in
          the dataset's consumption units, which should be confirmed before
          interpreting them as physical energy units.
        </p>
      </Section>

      <Section
        number="05 / WEATHER ANALYSIS"
        title="Weather and energy relationship"
        description="Weather observations are matched with electricity readings to explore historical associations."
      >
        <div className="methods-metric-grid four-columns">
          <Metric
            label="Average temperature"
            value={weather?.summary?.average_temperature}
          />
          <Metric
            label="Average dew temperature"
            value={weather?.summary?.average_dew_temperature}
          />
          <Metric
            label="Average wind speed"
            value={weather?.summary?.average_wind_speed}
          />
          <Metric
            label="Average precipitation"
            value={weather?.summary?.average_precipitation}
          />
        </div>

        <p className="methods-footnote">
          Correlation values describe association, not causation. Weather is
          only one of several factors influencing building energy consumption.
        </p>
      </Section>

      <Section
        number="06 / DATA QUALITY"
        title="Data quality considerations"
        description="Important checks and limitations to consider when interpreting the results."
      >
        <DataTable>
          <thead>
            <tr>
              <th>Consideration</th>
              <th>Method</th>
              <th>Limitation</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Missing values</td>
              <td>Required fields are checked and invalid records are excluded.</td>
              <td>Exclusion can reduce the available sample.</td>
            </tr>
            <tr>
              <td>Timestamp consistency</td>
              <td>Dates are parsed and used to align historical observations.</td>
              <td>Incorrect source timestamps can affect alignment.</td>
            </tr>
            <tr>
              <td>Building coverage</td>
              <td>Records are grouped by building identifier.</td>
              <td>Coverage may vary between buildings.</td>
            </tr>
            <tr>
              <td>Model accuracy</td>
              <td>Predictions are compared with held-out actual readings.</td>
              <td>Model errors remain and vary across conditions.</td>
            </tr>
            <tr>
              <td>Anomaly interpretation</td>
              <td>Deviations from expected consumption are flagged.</td>
              <td>An anomaly does not establish its physical cause.</td>
            </tr>
          </tbody>
        </DataTable>
      </Section>

      <Section
        number="07 / ASSUMPTIONS"
        title="What the system can and cannot establish"
        description="The platform supports historical energy analysis, but its outputs should be interpreted within the limits of the available data."
      >
        <div className="methods-capability-grid">
          <div className="methods-capability-card">
            <span className="methods-info-label">SUPPORTED CAPABILITIES</span>
            <h3>What it can do</h3>
            <ul>
              <li>Monitor historical building-level electricity patterns.</li>
              <li>Estimate expected consumption.</li>
              <li>Identify unusual consumption deviations.</li>
              <li>Compare historical periods.</li>
              <li>Explore hypothetical reduction scenarios.</li>
            </ul>
          </div>

          <div className="methods-capability-card">
            <span className="methods-info-label">CURRENT LIMITATIONS</span>
            <h3>What it cannot establish on its own</h3>
            <ul>
              <li>Real-time room-level electricity consumption.</li>
              <li>The physical cause of every anomaly.</li>
              <li>Actual savings caused by an intervention.</li>
              <li>Equipment faults without further investigation.</li>
              <li>Live occupancy or equipment operating status.</li>
            </ul>
          </div>
        </div>
      </Section>

      <Section
        number="08 / SYSTEM STATUS"
        title="Backend availability"
        description="Current response from the backend health endpoint."
      >
        <div className="methods-system-card">
          <div>
            <span className="methods-info-label">API STATUS</span>
            <strong>{health?.status || "Not available"}</strong>
          </div>
          <div>
            <span className="methods-info-label">DATA SERVICES</span>
            <strong>
              {health
                ? "Health endpoint responded successfully"
                : "Backend health information unavailable"}
            </strong>
          </div>
        </div>
      </Section>

      <footer className="methods-footer">
        SMARTENERGYAI · METHODS, DATA & MODEL TRANSPARENCY
      </footer>
    </div>
  );
}
