
import { useEffect, useMemo, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

import { getBuildings, getBuildingHistory } from "../services/api";

const SCENARIOS = [
  { label: "Conservative", reduction: 10 },
  { label: "Moderate", reduction: 20 },
  { label: "Optimistic", reduction: 30 },
];

const formatNumber = (value) =>
  Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });

const getErrorMessage = (err, fallback) => {
  const detail = err?.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) =>
        typeof item === "string" ? item : item?.msg || "Invalid request"
      )
      .join(". ");
  }

  if (detail && typeof detail === "object") {
    return detail.msg || fallback;
  }

  return err?.message || fallback;
};

export default function Simulator() {
  const [buildings, setBuildings] = useState([]);
  const [selectedBuilding, setSelectedBuilding] = useState("");
  const [selectedScenario, setSelectedScenario] = useState(20);
  const [history, setHistory] = useState([]);
  const [loadingBuildings, setLoadingBuildings] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");

  // Load available buildings.
  useEffect(() => {
    let active = true;

    async function loadBuildings() {
      try {
        const response = await getBuildings();
        const list = Array.isArray(response.buildings)
          ? response.buildings
          : [];

        if (!active) return;

        setBuildings(list);

        if (list.length > 0) {
          setSelectedBuilding(list[0].building_id);
        }
      } catch (err) {
        if (active) {
          setError(
            getErrorMessage(err, "Could not load buildings.")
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

  // Load historical data whenever the selected building changes.
  useEffect(() => {
    if (!selectedBuilding) {
      setHistory([]);
      return;
    }

    let active = true;

    async function loadHistory() {
      setLoadingHistory(true);
      setError("");

      try {
        const response = await getBuildingHistory(selectedBuilding, {
          limit: 5000,
        });

        const records = Array.isArray(response.history)
          ? response.history
          : [];

        if (active) {
          setHistory(records);
        }
      } catch (err) {
        if (active) {
          setHistory([]);
          setError(
            getErrorMessage(
              err,
              "Could not load historical consumption data."
            )
          );
        }
      } finally {
        if (active) setLoadingHistory(false);
      }
    }

    loadHistory();

    return () => {
      active = false;
    };
  }, [selectedBuilding]);

  // Calculate historical consumption and positive excess.
  const analysis = useMemo(() => {
    const validRecords = history
      .filter(
        (item) =>
          item.actual_consumption != null &&
          item.expected_consumption != null &&
          Number.isFinite(Number(item.actual_consumption)) &&
          Number.isFinite(Number(item.expected_consumption))
      )
      .map((item) => ({
        actual: Number(item.actual_consumption),
        expected: Number(item.expected_consumption),
      }));

    const totalActual = validRecords.reduce(
      (sum, item) => sum + item.actual,
      0
    );

    const totalExpected = validRecords.reduce(
      (sum, item) => sum + item.expected,
      0
    );

    const eligibleExcess = validRecords.reduce(
      (sum, item) =>
        sum + Math.max(0, item.actual - item.expected),
      0
    );

    const scenarios = SCENARIOS.map((scenario) => {
      const potentialReduction =
        eligibleExcess * (scenario.reduction / 100);

      return {
        ...scenario,
        potentialReduction,
        remainingExcess: eligibleExcess - potentialReduction,
        adjustedActual: totalActual - potentialReduction,
      };
    });

    return {
      totalActual,
      totalExpected,
      eligibleExcess,
      validReadings: validRecords.length,
      scenarios,
    };
  }, [history]);

  const activeScenario = analysis.scenarios.find(
    (item) => item.reduction === selectedScenario
  );

  const chartData = [
    {
      name: "Historical actual",
      consumption: analysis.totalActual,
    },
    {
      name: "Expected baseline",
      consumption: analysis.totalExpected,
    },
    {
      name: "Scenario adjusted",
      consumption: activeScenario?.adjustedActual ?? 0,
    },
  ];

  if (loadingBuildings) {
    return (
      <div className="page-container">
        <p className="text-muted">Loading buildings...</p>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="section-label">
        SMARTENERGYAI / ACT
      </div>

      <h1 className="page-title">
        Optimization Simulator
      </h1>

      <p className="page-description">
        Explore hypothetical energy-reduction scenarios using
        historical building consumption and model-estimated baselines.
      </p>

      {error && <div style={styles.error}>{error}</div>}

      <section className="dashboard-section" style={styles.section}>
        <p className="section-label">01 / SIMULATION INPUT</p>

        <h2 style={styles.heading}>
          Select a building
        </h2>

        <p className="text-muted" style={styles.note}>
          Choose a building to examine its historical consumption
          and simulate possible reductions.
        </p>

        <select
          value={selectedBuilding}
          onChange={(event) =>
            setSelectedBuilding(event.target.value)
          }
          style={styles.select}
          disabled={loadingHistory || buildings.length === 0}
        >
          {buildings.map((building) => (
            <option
              key={building.building_id}
              value={building.building_id}
            >
              {building.building_id.replace("Rat_education_", "")}
            </option>
          ))}
        </select>

        <div style={styles.readingInfo}>
          <span>
            Building:{" "}
            <strong>
              {selectedBuilding.replace("Rat_education_", "") || "—"}
            </strong>
          </span>
          <span>
            Valid historical readings:{" "}
            <strong>{formatNumber(analysis.validReadings)}</strong>
          </span>
        </div>
      </section>

      {loadingHistory ? (
        <div className="dashboard-section" style={styles.loading}>
          Loading historical data for the selected building...
        </div>
      ) : analysis.validReadings === 0 ? (
        <div className="dashboard-section" style={styles.loading}>
          No valid historical actual and expected consumption records
          are available for this building.
        </div>
      ) : (
        <>
          <p className="section-label">02 / HISTORICAL BASELINE</p>

          <div style={styles.metricsGrid}>
            <Metric
              label="Historical actual"
              value={analysis.totalActual}
            />
            <Metric
              label="Expected baseline"
              value={analysis.totalExpected}
            />
            <Metric
              label="Eligible estimated excess"
              value={analysis.eligibleExcess}
            />
          </div>

          <section className="dashboard-section" style={styles.section}>
            <p className="section-label">03 / REDUCTION SCENARIO</p>

            <h2 style={styles.heading}>
              Choose a hypothetical reduction
            </h2>

            <p className="text-muted" style={styles.note}>
              Each scenario applies a reduction percentage to the
              estimated positive excess, not to total consumption.
            </p>

            <div style={styles.scenarioGrid}>
              {SCENARIOS.map((scenario) => {
                const active =
                  selectedScenario === scenario.reduction;

                return (
                  <button
                    key={scenario.reduction}
                    onClick={() =>
                      setSelectedScenario(scenario.reduction)
                    }
                    style={{
                      ...styles.scenarioButton,
                      ...(active ? styles.activeScenario : {}),
                    }}
                  >
                    <span style={styles.scenarioPercent}>
                      {scenario.reduction}%
                    </span>
                    <span style={styles.scenarioName}>
                      {scenario.label}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          {activeScenario && (
            <>
              <p className="section-label">
                04 / SIMULATION RESULTS
              </p>

              <div style={styles.metricsGrid}>
                <Metric
                  label="Potential reduction"
                  value={activeScenario.potentialReduction}
                  highlight
                />
                <Metric
                  label="Remaining estimated excess"
                  value={activeScenario.remainingExcess}
                />
                <Metric
                  label="Scenario-adjusted consumption"
                  value={activeScenario.adjustedActual}
                />
              </div>

              <section
                className="dashboard-section"
                style={styles.section}
              >
                <p className="section-label">
                  SCENARIO VISUALIZATION
                </p>

                <h2 style={styles.heading}>
                  Consumption before and after simulation
                </h2>

                <div style={styles.chart}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={chartData}
                      margin={{
                        top: 20,
                        right: 20,
                        left: 10,
                        bottom: 10,
                      }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#e9e5df"
                      />

                      <XAxis
                        dataKey="name"
                        tick={{
                          fontSize: 11,
                          fill: "#77736d",
                        }}
                      />

                      <YAxis
                        tick={{
                          fontSize: 11,
                          fill: "#77736d",
                        }}
                      />

                      <Tooltip
                        formatter={(value) => formatNumber(value)}
                      />

                      <Legend />

                      <Bar
                        dataKey="consumption"
                        name="Consumption"
                        fill="#547d9a"
                        radius={[5, 5, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <p className="text-muted" style={styles.note}>
                  The adjusted value is a simulated estimate based
                  on the selected reduction scenario.
                </p>
              </section>

              <section
                className="dashboard-section"
                style={styles.section}
              >
                <p className="section-label">
                  05 / SCENARIO COMPARISON
                </p>

                <h2 style={styles.heading}>
                  Compare all reduction assumptions
                </h2>

                <div style={styles.tableWrapper}>
                  <table style={styles.table}>
                    <thead>
                      <tr>
                        <th>Scenario</th>
                        <th>Reduction</th>
                        <th>Potential reduction</th>
                        <th>Remaining excess</th>
                      </tr>
                    </thead>

                    <tbody>
                      {analysis.scenarios.map((scenario) => (
                        <tr
                          key={scenario.reduction}
                          style={{
                            background:
                              selectedScenario === scenario.reduction
                                ? "#f3f0e9"
                                : "transparent",
                          }}
                        >
                          <td>{scenario.label}</td>
                          <td>{scenario.reduction}%</td>
                          <td>
                            {formatNumber(
                              scenario.potentialReduction
                            )}
                          </td>
                          <td>
                            {formatNumber(
                              scenario.remainingExcess
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}

          <div style={styles.disclaimer}>
            <strong>Important methodology note</strong>
            <p>
              These figures are hypothetical scenario estimates,
              not measured or verified energy savings. Eligible
              excess is calculated as the sum of positive differences
              between historical actual consumption and the
              model-estimated baseline. Actual implementation results
              would require operational changes and subsequent
              consumption measurements.
            </p>
          </div>
        </>
      )}
    </div>
  );
}

function Metric({ label, value, highlight = false }) {
  return (
    <div
      className="dashboard-section"
      style={{
        ...styles.metric,
        ...(highlight ? styles.highlightMetric : {}),
      }}
    >
      <p style={styles.metricLabel}>{label}</p>
      <h2 style={styles.metricValue}>
        {formatNumber(value)}
      </h2>
    </div>
  );
}

const styles = {
  error: {
    padding: 14,
    marginBottom: 20,
    background: "#f8e9e6",
    color: "#a34337",
    borderRadius: 8,
  },
  section: {
    padding: 22,
    marginBottom: 22,
  },
  heading: {
    fontSize: 19,
    fontWeight: 600,
    margin: "7px 0",
  },
  note: {
    fontSize: 12,
    lineHeight: 1.6,
    marginTop: 10,
  },
  select: {
    width: "100%",
    maxWidth: 420,
    padding: "12px 14px",
    marginTop: 18,
    border: "1px solid #ded8cf",
    borderRadius: 8,
    background: "#fff",
    color: "#393833",
    fontSize: 13,
  },
  readingInfo: {
    display: "flex",
    flexWrap: "wrap",
    gap: 25,
    marginTop: 18,
    fontSize: 12,
    color: "#77736d",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: 15,
    marginBottom: 24,
  },
  metric: {
    padding: 20,
    marginBottom: 0,
  },
  highlightMetric: {
    border: "1px solid #b9c9bc",
  },
  metricLabel: {
    fontSize: 12,
    color: "#77736d",
    margin: 0,
  },
  metricValue: {
    fontSize: 25,
    fontWeight: 600,
    margin: "12px 0 0",
    color: "#393833",
    overflowWrap: "anywhere",
  },
  scenarioGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
    gap: 12,
    marginTop: 22,
  },
  scenarioButton: {
    display: "flex",
    flexDirection: "column",
    alignItems: "flex-start",
    gap: 7,
    padding: 18,
    background: "#faf9f6",
    border: "1px solid #e5e0d8",
    borderRadius: 9,
    cursor: "pointer",
    color: "#393833",
  },
  activeScenario: {
    background: "#edf3ee",
    border: "1px solid #8fa994",
  },
  scenarioPercent: {
    fontSize: 25,
    fontWeight: 600,
  },
  scenarioName: {
    fontSize: 12,
    color: "#77736d",
  },
  chart: {
    width: "100%",
    height: 340,
    marginTop: 20,
  },
  tableWrapper: {
    width: "100%",
    overflowX: "auto",
    marginTop: 20,
  },
  table: {
    width: "100%",
    minWidth: 650,
    borderCollapse: "collapse",
    textAlign: "left",
    fontSize: 12,
  },
  disclaimer: {
    padding: 18,
    marginTop: 22,
    background: "#f3f0e9",
    borderRadius: 8,
    color: "#625e56",
    fontSize: 12,
    lineHeight: 1.7,
  },
  loading: {
    padding: 25,
    marginBottom: 22,
  },
};
