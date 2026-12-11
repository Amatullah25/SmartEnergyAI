
import { useEffect, useState } from "react";

import {
  getOverview,
  getAnomalies,
  getPortfolioTrend,
} from "../services/api";

import PageHeader from "../components/PageHeader";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";


function Metric({ label, value, note }) {
  return (
    <div className="metric-panel">
      <div className="section-label">{label}</div>
      <div className="metric-value font-mono">{value}</div>
      <div className="metric-note">{note}</div>
    </div>
  );
}


function formatNumber(value) {
  return Number(value ?? 0).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}


function formatDate(value) {
  if (!value) return "";

  const date = new Date(`${value}T00:00:00`);

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
  });
}


function TrendTooltip({ active, payload, label }) {
  if (!active || !payload?.length) {
    return null;
  }

  return (
    <div
      style={{
        background: "#ffffff",
        border: "1px solid #e5e7eb",
        borderRadius: "8px",
        padding: "12px 14px",
        boxShadow: "0 4px 14px rgba(0,0,0,0.08)",
      }}
    >
      <strong>{formatDate(label)}</strong>

      {payload.map((item) => (
        <div
          key={item.dataKey}
          style={{
            marginTop: "7px",
            color: item.color,
            fontSize: "13px",
          }}
        >
          {item.name}: {formatNumber(item.value)}
        </div>
      ))}
    </div>
  );
}


export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [events, setEvents] = useState([]);
  const [trend, setTrend] = useState([]);

  const [loading, setLoading] = useState(true);
  const [trendLoading, setTrendLoading] = useState(true);

  const [error, setError] = useState("");
  const [trendError, setTrendError] = useState("");


  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      try {
        setLoading(true);
        setError("");

        const [overviewData, anomalyData] = await Promise.all([
          getOverview(),
          getAnomalies({ limit: 8 }),
        ]);

        if (active) {
          setOverview(overviewData);
          setEvents(anomalyData.anomalies ?? []);
        }

      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
            err.message ||
            "Unable to load dashboard data."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }

      // Load portfolio trend independently.
      // A chart error should not break the rest of the dashboard.
      try {
        const trendData = await getPortfolioTrend();

        if (active) {
          setTrend(trendData.trend ?? []);
          setTrendError("");
        }

      } catch (err) {
        if (active) {
          setTrendError(
            err.response?.data?.detail ||
            err.message ||
            "Unable to load portfolio trend."
          );
        }
      } finally {
        if (active) {
          setTrendLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, []);


  if (loading) {
    return (
      <div className="page-container">
        <PageHeader
          eyebrow="MONITOR / PORTFOLIO"
          title="Energy overview"
          description="Loading energy intelligence data..."
        />

        <p className="text-muted">
          Connecting to SmartEnergyAI backend...
        </p>
      </div>
    );
  }


  if (error) {
    return (
      <div className="page-container">
        <PageHeader title="Energy overview" />

        <div className="error-panel">
          <strong>Unable to load dashboard data</strong>
          <p>{error}</p>

          <button onClick={() => window.location.reload()}>
            Retry
          </button>
        </div>
      </div>
    );
  }


  const severity = overview.severity_distribution ?? {};


  return (
    <div className="page-container">

      <PageHeader
        eyebrow="MONITOR / PORTFOLIO"
        title="Energy overview"
        description="Review unusual consumption patterns across the monitored building portfolio."
      />


      {/* PORTFOLIO INTRODUCTION */}

      <section className="overview-intro">
        <div className="section-label">
          PORTFOLIO REVIEW
        </div>

        <p>
          SmartEnergyAI is monitoring {overview.buildings_monitored}
          {" "}selected Education buildings. Review model-identified
          consumption events and examine the evidence before deciding
          on an intervention.
        </p>

        <div className="provenance">
          SOURCE: BUILDING DATA GENOME PROJECT 2
          <span> · </span>
          SITE: RAT
          <span> · </span>
          PERIOD: 2017
        </div>
      </section>


      {/* PORTFOLIO METRICS */}

      <section className="dashboard-section">

        <div className="section-heading">
          <div>
            <div className="section-label">
              01 / PORTFOLIO METRICS
            </div>

            <h2>Monitoring summary</h2>
          </div>

          <span className="section-note">
            Live API data
          </span>
        </div>

        <div className="metrics-grid">

          <Metric
            label="Buildings monitored"
            value={formatNumber(overview.buildings_monitored)}
            note="Selected Education cohort"
          />

          <Metric
            label="Valid readings"
            value={formatNumber(overview.total_readings)}
            note="Hourly prediction records"
          />

          <Metric
            label="Identified events"
            value={formatNumber(overview.total_anomaly_events)}
            note="Require evidence review"
          />

          <Metric
            label="Average residual"
            value={formatNumber(overview.average_residual)}
            note="Actual minus expected"
          />

        </div>
      </section>


      {/* ACTUAL VS EXPECTED COMPARISON */}

      <section className="dashboard-section">

        <div className="section-heading">
          <div>
            <div className="section-label">
              02 / MODEL COMPARISON
            </div>

            <h2>Actual versus expected consumption</h2>
          </div>
        </div>

        <div className="comparison-grid">

          <div className="comparison-item">
            <div className="section-label">
              ACTUAL AVERAGE
            </div>

            <div className="comparison-value font-mono">
              {formatNumber(overview.average_actual_consumption)}
            </div>
          </div>

          <div className="comparison-item">
            <div className="section-label">
              EXPECTED AVERAGE
            </div>

            <div className="comparison-value font-mono">
              {formatNumber(overview.average_expected_consumption)}
            </div>
          </div>

          <div className="comparison-item">
            <div className="section-label">
              AVERAGE RESIDUAL
            </div>

            <div className="comparison-value font-mono">
              {formatNumber(overview.average_residual)}
            </div>
          </div>

        </div>

        <p className="section-description">
          Residual = actual consumption minus expected consumption.
          These are model comparisons, not verified savings.
        </p>

      </section>


      {/* NEW PORTFOLIO TREND CHART */}

      <section className="dashboard-section">

        <div className="section-heading">
          <div>
            <div className="section-label">
              03 / PORTFOLIO TREND
            </div>

            <h2>Daily energy consumption</h2>

            <p className="section-description">
              Comparison of actual and model-expected consumption
              across the monitored building portfolio.
            </p>
          </div>

          <span className="section-note">
            2017 historical data
          </span>
        </div>


        {trendLoading ? (

          <p className="text-muted">
            Loading portfolio trend...
          </p>

        ) : trendError ? (

          <div className="error-panel">
            <strong>Unable to load trend chart</strong>
            <p>{trendError}</p>
          </div>

        ) : trend.length === 0 ? (

          <p className="text-muted">
            No portfolio trend records available.
          </p>

        ) : (

          <div
            style={{
              width: "100%",
              height: "360px",
              marginTop: "20px",
            }}
          >

            <ResponsiveContainer width="100%" height="100%">

              <LineChart
                data={trend}
                margin={{
                  top: 10,
                  right: 20,
                  left: 5,
                  bottom: 10,
                }}
              >

                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#e5e7eb"
                />

                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  minTickGap={35}
                  tick={{
                    fontSize: 11,
                    fill: "#64748b",
                  }}
                />

                <YAxis
                  tickFormatter={(value) =>
                    Number(value).toLocaleString("en-IN", {
                      notation: "compact",
                      maximumFractionDigits: 1,
                    })
                  }
                  tick={{
                    fontSize: 11,
                    fill: "#64748b",
                  }}
                  width={65}
                />

                <Tooltip
                  content={<TrendTooltip />}
                />

                <Legend
                  verticalAlign="top"
                  height={40}
                />

                <Line
                  type="monotone"
                  dataKey="average_actual_consumption"
                  name="Actual consumption"
                  stroke="#2563eb"
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4 }}
                />

                <Line
                  type="monotone"
                  dataKey="average_expected_consumption"
                  name="Expected consumption"
                  stroke="#d97706"
                  strokeWidth={2}
                  strokeDasharray="5 4"
                  dot={false}
                  activeDot={{ r: 4 }}
                />

              </LineChart>

            </ResponsiveContainer>

          </div>

        )}

        <p className="section-description">
          Each point represents the average hourly reading across
          the available buildings for that day. Values use the
          dataset's original measurement units.
        </p>

      </section>


      {/* EVENT SEVERITY */}

      <section className="dashboard-section">

        <div className="section-heading">
          <div>
            <div className="section-label">
              04 / EVENT SEVERITY
            </div>

            <h2>Investigation queue</h2>
          </div>

          <span className="section-note">
            Model-identified events
          </span>
        </div>

        <div className="severity-grid">

          {[
            ["CRITICAL", severity.CRITICAL ?? 0],
            ["HIGH", severity.HIGH ?? 0],
            ["MODERATE", severity.MODERATE ?? 0],
          ].map(([label, value]) => (

            <div className="severity-item" key={label}>
              <span className="section-label">
                {label}
              </span>

              <strong className="font-mono">
                {formatNumber(value)}
              </strong>
            </div>

          ))}

        </div>


        <div className="event-list">

          {events.map((event) => (

            <div className="event-row" key={event.event_id}>

              <div>
                <strong>{event.building_id}</strong>

                <div className="event-time font-mono">
                  {event.start_time
                    ? new Date(event.start_time).toLocaleString()
                    : "Time unavailable"}
                </div>
              </div>

              <span className="event-direction">
                {event.direction?.replaceAll("_", " ") ?? "Unclassified"}
              </span>

              <span
                className={`severity-tag ${event.severity?.toLowerCase()}`}
              >
                {event.severity ?? "Unclassified"}
              </span>

            </div>

          ))}

          {events.length === 0 && (
            <p className="text-muted">
              No events available.
            </p>
          )}

        </div>

      </section>


      {/* DATA PERIOD */}

      <section className="dashboard-section">

        <div className="section-heading">
          <div>
            <div className="section-label">
              05 / DATA PERIOD
            </div>

            <h2>Monitoring coverage</h2>
          </div>
        </div>

        <div className="coverage-panel">

          <div>
            <span className="section-label">
              START
            </span>

            <p className="font-mono">
              {overview.data_period.start}
            </p>
          </div>

          <div>
            <span className="section-label">
              END
            </span>

            <p className="font-mono">
              {overview.data_period.end}
            </p>
          </div>

        </div>

      </section>


      <footer className="dashboard-disclaimer">
        Model-identified events are indicators for investigation,
        not confirmed equipment faults or verified energy waste.
      </footer>

    </div>
  );
}
