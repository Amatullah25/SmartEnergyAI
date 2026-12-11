
import { useEffect, useMemo, useState } from "react";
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

import {
  getBuildings,
  getBuildingHistory,
  getAnomalies,
} from "../services/api";

const number = (value) =>
  Number.isFinite(Number(value))
    ? Number(value).toLocaleString("en-IN", {
        maximumFractionDigits: 2,
      })
    : "—";

const dateLabel = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "2-digit",
      });
};

const dateTimeLabel = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
};

function MetricCard({ label, value, description }) {
  return (
    <div className="dashboard-section" style={styles.metricCard}>
      <p className="section-label">{label}</p>
      <div style={styles.metricValue}>{value}</div>
      <p className="text-muted" style={styles.metricDescription}>
        {description}
      </p>
    </div>
  );
}

export default function BuildingAnalysis() {
  const [buildings, setBuildings] = useState([]);
  const [selectedBuilding, setSelectedBuilding] = useState("");
  const [history, setHistory] = useState([]);
  const [anomalies, setAnomalies] = useState([]);

  const [loadingBuildings, setLoadingBuildings] = useState(true);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [error, setError] = useState("");

  // Load the building list.
  useEffect(() => {
    let active = true;

    async function loadBuildings() {
      try {
        setLoadingBuildings(true);
        setError("");

        const response = await getBuildings();
        const list = response.buildings ?? [];

        if (!active) return;

        setBuildings(list);

        if (list.length > 0) {
          setSelectedBuilding(list[0].building_id);
        } else {
          setError("No building records were returned by the API.");
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Could not load buildings. Check that the backend is running."
          );
        }
      } finally {
        if (active) setLoadingBuildings(false);
      }
    }

    loadBuildings();

    return () => {
      active = false;
    };
  }, []);

  // Load history and anomaly events whenever the selected building changes.
  useEffect(() => {
    if (!selectedBuilding) return;

    let active = true;

    async function loadBuildingDetails() {
      try {
        setLoadingDetails(true);
        setError("");
        setHistory([]);
        setAnomalies([]);

        const [historyResponse, anomalyResponse] = await Promise.all([
          getBuildingHistory(selectedBuilding, { limit: 5000 }),
          getAnomalies({
            building_id: selectedBuilding,
            limit: 2000,
          }),
        ]);

        if (!active) return;

        setHistory(historyResponse.history ?? []);
        setAnomalies(anomalyResponse.anomalies ?? []);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Could not load this building's analysis."
          );
        }
      } finally {
        if (active) setLoadingDetails(false);
      }
    }

    loadBuildingDetails();

    return () => {
      active = false;
    };
  }, [selectedBuilding]);

  const building = buildings.find(
    (item) => item.building_id === selectedBuilding
  );

  const chartData = useMemo(() => {
    return history
      .filter(
        (item) =>
          item.timestamp &&
          Number.isFinite(Number(item.actual_consumption)) &&
          Number.isFinite(Number(item.expected_consumption))
      )
      .map((item) => ({
        timestamp: item.timestamp,
        date: dateLabel(item.timestamp),
        actual: Number(item.actual_consumption),
        expected: Number(item.expected_consumption),
      }))
      .slice(-150);
  }, [history]);

  const historyMetrics = useMemo(() => {
    if (!history.length) return null;

    const actualValues = history
      .map((item) => Number(item.actual_consumption))
      .filter(Number.isFinite);

    const expectedValues = history
      .map((item) => Number(item.expected_consumption))
      .filter(Number.isFinite);

    if (!actualValues.length || !expectedValues.length) return null;

    const actual =
      actualValues.reduce((sum, value) => sum + value, 0) /
      actualValues.length;

    const expected =
      expectedValues.reduce((sum, value) => sum + value, 0) /
      expectedValues.length;

    return {
      actual,
      expected,
      difference: actual - expected,
      percentage:
        expected !== 0 ? ((actual - expected) / expected) * 100 : 0,
    };
  }, [history]);

  const actualAverage =
    historyMetrics?.actual ?? building?.average_actual;

  const expectedAverage =
    historyMetrics?.expected ?? building?.average_expected;

  const residual =
    historyMetrics?.difference ?? building?.average_residual;

  if (loadingBuildings) {
    return (
      <div className="page-container">
        <p className="text-muted">Loading building data...</p>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="section-label">SMARTENERGYAI / ANALYSIS</div>

      <h1 className="page-title">Individual Building Analysis</h1>

      <p className="page-description">
        Investigate energy consumption, compare actual usage against
        expected consumption, and review detected anomaly events.
      </p>

      {error && (
        <div className="error-panel" style={styles.error}>
          {error}
        </div>
      )}

      <section className="dashboard-section" style={styles.selectorSection}>
        <div>
          <p className="section-label">SELECT BUILDING</p>
          <select
            value={selectedBuilding}
            onChange={(event) => setSelectedBuilding(event.target.value)}
            style={styles.select}
          >
            {buildings.map((item) => (
              <option key={item.building_id} value={item.building_id}>
                {item.building_id}
              </option>
            ))}
          </select>
        </div>

        <div style={styles.buildingInfo}>
          <span className="text-muted">Buildings monitored</span>
          <strong>{buildings.length}</strong>
        </div>
      </section>

      {selectedBuilding && (
        <>
          <div style={styles.headingRow}>
            <div>
              <p className="section-label">BUILDING PROFILE</p>
              <h2 style={styles.buildingTitle}>{selectedBuilding}</h2>
            </div>

            <span style={styles.status}>
              {loadingDetails ? "Loading analysis..." : "Building selected"}
            </span>
          </div>

          {loadingDetails ? (
            <div className="dashboard-section" style={styles.loading}>
              Loading consumption history and anomaly events...
            </div>
          ) : (
            <>
              <div style={styles.metricsGrid}>
                <MetricCard
                  label="AVERAGE ACTUAL"
                  value={number(actualAverage)}
                  description="Average recorded consumption"
                />

                <MetricCard
                  label="AVERAGE EXPECTED"
                  value={number(expectedAverage)}
                  description="Model-estimated expected consumption"
                />

                <MetricCard
                  label="AVERAGE DEVIATION"
                  value={number(residual)}
                  description="Actual minus expected consumption"
                />

                <MetricCard
                  label="READINGS"
                  value={number(building?.readings ?? history.length)}
                  description="Available historical readings"
                />
              </div>

              <section className="dashboard-section" style={styles.section}>
                <div style={styles.sectionHeader}>
                  <div>
                    <p className="section-label">HISTORICAL PERFORMANCE</p>
                    <h2 style={styles.sectionTitle}>
                      Actual vs Expected Consumption
                    </h2>
                  </div>
                  <span className="text-muted">
                    Latest {chartData.length} readings
                  </span>
                </div>

                {chartData.length > 0 ? (
                  <div style={styles.chart}>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={chartData}
                        margin={{
                          top: 15,
                          right: 20,
                          left: 5,
                          bottom: 5,
                        }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke="#e9e5df"
                        />

                        <XAxis
                          dataKey="date"
                          tick={{ fontSize: 11, fill: "#77736d" }}
                          minTickGap={35}
                        />

                        <YAxis
                          tick={{ fontSize: 11, fill: "#77736d" }}
                          width={55}
                        />

                        <Tooltip
                          labelFormatter={(label) => `Date: ${label}`}
                          formatter={(value) => [number(value), ""]}
                        />

                        <Legend />

                        <Line
                          type="monotone"
                          dataKey="actual"
                          name="Actual consumption"
                          stroke="#b66b48"
                          strokeWidth={2}
                          dot={false}
                          connectNulls
                        />

                        <Line
                          type="monotone"
                          dataKey="expected"
                          name="Expected consumption"
                          stroke="#547d9a"
                          strokeWidth={2}
                          dot={false}
                          connectNulls
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p className="text-muted">
                    No valid historical readings are available for this
                    building.
                  </p>
                )}

                {historyMetrics && (
                  <p className="text-muted" style={styles.chartNote}>
                    Average deviation: {number(historyMetrics.difference)}
                    {" "}({number(historyMetrics.percentage)}% relative to
                    expected consumption). These are historical estimates,
                    not live sensor readings.
                  </p>
                )}
              </section>

              <section className="dashboard-section" style={styles.section}>
                <div style={styles.sectionHeader}>
                  <div>
                    <p className="section-label">INVESTIGATION</p>
                    <h2 style={styles.sectionTitle}>
                      Detected Anomaly Events
                    </h2>
                  </div>

                  <span style={styles.eventCount}>
                    {anomalies.length} events
                  </span>
                </div>

                {anomalies.length > 0 ? (
                  <div style={styles.tableWrapper}>
                    <table style={styles.table}>
                      <thead>
                        <tr>
                          <th>Event</th>
                          <th>Start date</th>
                          <th>Severity</th>
                          <th>Direction</th>
                          <th>Actual</th>
                          <th>Expected</th>
                          <th>Deviation</th>
                        </tr>
                      </thead>

                      <tbody>
                        {anomalies.map((event) => (
                          <tr key={event.event_id}>
                            <td>#{event.event_id}</td>
                            <td>{dateTimeLabel(event.start_time)}</td>
                            <td>
                              <span
                                style={{
                                  ...styles.severity,
                                  ...(event.severity === "HIGH"
                                    ? styles.high
                                    : event.severity === "MODERATE"
                                      ? styles.moderate
                                      : styles.low),
                                }}
                              >
                                {event.severity}
                              </span>
                            </td>
                            <td>{event.direction?.replaceAll("_", " ")}</td>
                            <td>{number(event.average_actual)}</td>
                            <td>{number(event.average_expected)}</td>
                            <td>{number(event.average_residual)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-muted">
                    No anomaly events were returned for this building.
                  </p>
                )}
              </section>
            </>
          )}
        </>
      )}
    </div>
  );
}

const styles = {
  error: {
    padding: "14px 18px",
    marginBottom: 20,
  },
  selectorSection: {
    padding: 22,
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 20,
    flexWrap: "wrap",
    marginTop: 24,
  },
  select: {
    display: "block",
    width: "min(420px, 75vw)",
    marginTop: 9,
    padding: "11px 14px",
    border: "1px solid #ded9d0",
    borderRadius: 8,
    background: "#fff",
    color: "#34332f",
    fontSize: 14,
  },
  buildingInfo: {
    display: "flex",
    flexDirection: "column",
    gap: 5,
    fontSize: 13,
  },
  headingRow: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 16,
    flexWrap: "wrap",
    margin: "30px 0 18px",
  },
  buildingTitle: {
    margin: "6px 0 0",
    fontSize: 23,
    fontWeight: 600,
    overflowWrap: "anywhere",
  },
  status: {
    fontSize: 12,
    color: "#557765",
    background: "#edf3ee",
    padding: "7px 12px",
    borderRadius: 20,
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: 15,
    marginBottom: 22,
  },
  metricCard: {
    padding: 20,
    minWidth: 0,
  },
  metricValue: {
    fontSize: 25,
    fontWeight: 600,
    marginTop: 13,
    color: "#34332f",
    overflowWrap: "anywhere",
  },
  metricDescription: {
    fontSize: 12,
    marginTop: 8,
  },
  section: {
    padding: 22,
    marginBottom: 22,
  },
  sectionHeader: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 15,
    flexWrap: "wrap",
    marginBottom: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 600,
    margin: "7px 0 0",
  },
  chart: {
    width: "100%",
    height: 330,
  },
  chartNote: {
    fontSize: 12,
    marginTop: 14,
    lineHeight: 1.6,
  },
  eventCount: {
    fontSize: 13,
    color: "#68645e",
  },
  tableWrapper: {
    width: "100%",
    overflowX: "auto",
  },
  table: {
    width: "100%",
    minWidth: 850,
    borderCollapse: "collapse",
    textAlign: "left",
    fontSize: 12,
  },
  severity: {
    display: "inline-block",
    padding: "5px 9px",
    borderRadius: 20,
    fontSize: 10,
    fontWeight: 600,
  },
  high: {
    color: "#a34337",
    background: "#f8e9e6",
  },
  moderate: {
    color: "#986b2c",
    background: "#f8f0df",
  },
  low: {
    color: "#52745b",
    background: "#eaf1eb",
  },
  loading: {
    padding: 25,
    marginTop: 20,
  },
};
