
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

const formatNumber = (value) =>
  Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });

// Convert backend errors into safe, readable text.
const getErrorMessage = (err, fallback) => {
  const detail = err?.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) =>
        typeof item === "string"
          ? item
          : item?.msg || "Invalid request"
      )
      .join(". ");
  }

  if (detail && typeof detail === "object") {
    return detail.msg || fallback;
  }

  return err?.message || fallback;
};

export default function Comparison() {
  const [buildings, setBuildings] = useState([]);
  const [selected, setSelected] = useState([]);
  const [results, setResults] = useState([]);
  const [loadingBuildings, setLoadingBuildings] = useState(true);
  const [loadingComparison, setLoadingComparison] = useState(false);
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
        setSelected(
          list.slice(0, 3).map((item) => item.building_id)
        );
      } catch (err) {
        if (active) {
          setError(
            getErrorMessage(err, "Could not load the building list.")
          );
        }
      } finally {
        if (active) {
          setLoadingBuildings(false);
        }
      }
    }

    loadBuildings();

    return () => {
      active = false;
    };
  }, []);

  // Retrieve and calculate comparison data.
  useEffect(() => {
    let active = true;

    if (!selected.length) {
      setResults([]);
      setLoadingComparison(false);
      return () => {
        active = false;
      };
    }

    async function compareBuildings() {
      setLoadingComparison(true);
      setError("");

      try {
        const responses = await Promise.all(
          selected.map(async (buildingId) => {
            const response = await getBuildingHistory(buildingId, {
              limit: 5000,
            });

            const history = Array.isArray(response.history)
              ? response.history
              : [];

            const actualValues = history
              .map((item) => Number(item.actual_consumption))
              .filter(Number.isFinite);

            const expectedValues = history
              .map((item) => Number(item.expected_consumption))
              .filter(Number.isFinite);

            const actual =
              actualValues.length > 0
                ? actualValues.reduce((sum, value) => sum + value, 0) /
                  actualValues.length
                : null;

            const expected =
              expectedValues.length > 0
                ? expectedValues.reduce((sum, value) => sum + value, 0) /
                  expectedValues.length
                : null;

            return {
              buildingId,
              actual,
              expected,
              deviation:
                actual !== null && expected !== null
                  ? actual - expected
                  : null,
              readings: Math.min(
                actualValues.length,
                expectedValues.length
              ),
            };
          })
        );

        if (active) {
          setResults(responses);
        }
      } catch (err) {
        if (active) {
          setResults([]);
          setError(
            getErrorMessage(
              err,
              "Could not retrieve building comparison data."
            )
          );
        }
      } finally {
        if (active) {
          setLoadingComparison(false);
        }
      }
    }

    compareBuildings();

    return () => {
      active = false;
    };
  }, [selected]);

  const rankedResults = useMemo(
    () =>
      [...results].sort(
        (a, b) =>
          (b.deviation ?? -Infinity) -
          (a.deviation ?? -Infinity)
      ),
    [results]
  );

  const chartData = useMemo(
    () =>
      results.map((item) => ({
        building: item.buildingId.replace("Rat_education_", ""),
        actual: item.actual,
        expected: item.expected,
      })),
    [results]
  );

  function toggleBuilding(buildingId) {
    setSelected((current) => {
      if (current.includes(buildingId)) {
        return current.filter((id) => id !== buildingId);
      }

      if (current.length >= 5) return current;

      return [...current, buildingId];
    });
  }

  if (loadingBuildings) {
    return (
      <div className="page-container">
        <p className="text-muted">Loading buildings...</p>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="section-label">SMARTENERGYAI / INVESTIGATE</div>

      <h1 className="page-title">Building Comparison</h1>

      <p className="page-description">
        Compare historical actual consumption against model-estimated
        baselines across selected education buildings.
      </p>

      {error && <div style={styles.error}>{error}</div>}

      <section className="dashboard-section" style={styles.section}>
        <div style={styles.header}>
          <div>
            <p className="section-label">01 / BUILDING SELECTION</p>
            <h2 style={styles.heading}>Choose buildings to compare</h2>
            <p className="text-muted" style={styles.note}>
              Select up to five buildings. Three are selected by default.
            </p>
          </div>

          <span style={styles.counter}>
            {selected.length} / 5 selected
          </span>
        </div>

        <div style={styles.buildingGrid}>
          {buildings.map((building) => {
            const id = building.building_id;
            const checked = selected.includes(id);

            return (
              <label
                key={id}
                style={{
                  ...styles.buildingOption,
                  ...(checked ? styles.selectedOption : {}),
                }}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  disabled={!checked && selected.length >= 5}
                  onChange={() => toggleBuilding(id)}
                />
                <span>{id.replace("Rat_education_", "")}</span>
              </label>
            );
          })}
        </div>
      </section>

      <div style={styles.sectionHeader}>
        <div>
          <p className="section-label">02 / COMPARISON RESULTS</p>
          <h2 style={styles.heading}>Consumption performance</h2>
        </div>

        {loadingComparison && (
          <span className="text-muted">Updating comparison...</span>
        )}
      </div>

      {loadingComparison ? (
        <div className="dashboard-section" style={styles.loading}>
          Retrieving historical readings for selected buildings...
        </div>
      ) : results.length > 0 ? (
        <>
          <section className="dashboard-section" style={styles.section}>
            <p className="section-label">ACTUAL VS EXPECTED</p>
            <h2 style={styles.heading}>
              Average consumption comparison
            </h2>

            <div style={styles.chart}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  margin={{ top: 20, right: 20, left: 5, bottom: 10 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="#e9e5df"
                  />
                  <XAxis
                    dataKey="building"
                    tick={{ fontSize: 11, fill: "#77736d" }}
                  />
                  <YAxis
                    tick={{ fontSize: 11, fill: "#77736d" }}
                  />
                  <Tooltip
                    formatter={(value) => formatNumber(value)}
                  />
                  <Legend />
                  <Bar
                    dataKey="actual"
                    name="Average actual"
                    fill="#b66b48"
                    radius={[4, 4, 0, 0]}
                  />
                  <Bar
                    dataKey="expected"
                    name="Average expected"
                    fill="#547d9a"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <p className="text-muted" style={styles.note}>
              Values are averages calculated from the available historical
              hourly readings.
            </p>
          </section>

          <section className="dashboard-section" style={styles.section}>
            <p className="section-label">03 / DEVIATION RANKING</p>
            <h2 style={styles.heading}>
              Buildings ranked by average deviation
            </h2>

            <div style={styles.tableWrapper}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Building</th>
                    <th>Actual average</th>
                    <th>Expected average</th>
                    <th>Deviation</th>
                    <th>Readings</th>
                    <th>Assessment</th>
                  </tr>
                </thead>

                <tbody>
                  {rankedResults.map((item, index) => (
                    <tr key={item.buildingId}>
                      <td>{index + 1}</td>
                      <td>{item.buildingId}</td>
                      <td>
                        {item.actual === null
                          ? "—"
                          : formatNumber(item.actual)}
                      </td>
                      <td>
                        {item.expected === null
                          ? "—"
                          : formatNumber(item.expected)}
                      </td>
                      <td>
                        {item.deviation === null
                          ? "—"
                          : `${item.deviation > 0 ? "+" : ""}${formatNumber(item.deviation)}`}
                      </td>
                      <td>{formatNumber(item.readings)}</td>
                      <td>
                        <span
                          style={{
                            ...styles.assessment,
                            ...(item.deviation > 0
                              ? styles.above
                              : styles.below),
                          }}
                        >
                          {item.deviation === null
                            ? "Unavailable"
                            : item.deviation > 0
                              ? "Above baseline"
                              : item.deviation < 0
                                ? "Below baseline"
                                : "At baseline"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="text-muted" style={styles.note}>
              A positive deviation means actual consumption exceeded the
              model-estimated baseline. It is an investigation indicator,
              not proof of energy waste or equipment failure.
            </p>
          </section>
        </>
      ) : (
        <div className="dashboard-section" style={styles.loading}>
          {selected.length === 0
            ? "Select at least one building to view comparison results."
            : "No comparison results are currently available."}
        </div>
      )}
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
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 15,
    flexWrap: "wrap",
    marginBottom: 20,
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
  counter: {
    fontSize: 12,
    color: "#557765",
    background: "#edf3ee",
    padding: "8px 12px",
    borderRadius: 20,
  },
  buildingGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
    gap: 10,
  },
  buildingOption: {
    display: "flex",
    alignItems: "center",
    gap: 9,
    padding: 12,
    border: "1px solid #e5e0d8",
    borderRadius: 8,
    fontSize: 12,
    cursor: "pointer",
    overflowWrap: "anywhere",
  },
  selectedOption: {
    background: "#f3f0e9",
    borderColor: "#b9ad9d",
  },
  sectionHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 15,
    margin: "30px 0 18px",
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
    minWidth: 850,
    borderCollapse: "collapse",
    textAlign: "left",
    fontSize: 12,
  },
  assessment: {
    display: "inline-block",
    padding: "5px 9px",
    borderRadius: 20,
    fontSize: 10,
    fontWeight: 600,
    whiteSpace: "nowrap",
  },
  above: {
    color: "#a34337",
    background: "#f8e9e6",
  },
  below: {
    color: "#52745b",
    background: "#eaf1eb",
  },
  loading: {
    padding: 25,
    marginBottom: 22,
  },
};
