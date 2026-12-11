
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

import {
  getBuildings,
  getBuildingHistory,
} from "../services/api";

const number = (value) =>
  Number.isFinite(Number(value))
    ? Number(value).toLocaleString("en-IN", {
        maximumFractionDigits: 2,
      })
    : "—";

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

function calculatePeriod(records) {
  if (!records.length) return null;

  const actual = records.reduce(
    (sum, item) => sum + item.actual,
    0
  ) / records.length;

  const expected = records.reduce(
    (sum, item) => sum + item.expected,
    0
  ) / records.length;

  return {
    actual,
    expected,
    deviation: actual - expected,
    readings: records.length,
  };
}

export default function Verification() {
  const [buildings, setBuildings] = useState([]);
  const [selectedBuilding, setSelectedBuilding] = useState("");
  const [interventionDate, setInterventionDate] = useState("");
  const [history, setHistory] = useState([]);

  const [loadingBuildings, setLoadingBuildings] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");

  // Load buildings.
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

  // Load historical consumption.
  useEffect(() => {
    if (!selectedBuilding) {
      setHistory([]);
      return;
    }

    let active = true;

    async function loadHistory() {
      setLoadingHistory(true);
      setError("");
      setHistory([]);

      try {
        const response = await getBuildingHistory(
          selectedBuilding,
          { limit: 5000 }
        );

        if (!active) return;

        setHistory(
          Array.isArray(response.history)
            ? response.history
            : []
        );
      } catch (err) {
        if (active) {
          setError(
            getErrorMessage(
              err,
              "Could not load historical building data."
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

  // Prepare valid chronological records.
  const validRecords = useMemo(() => {
    return history
      .map((item) => ({
        timestamp: item.timestamp,
        date: new Date(item.timestamp),
        actual: Number(item.actual_consumption),
        expected: Number(item.expected_consumption),
      }))
      .filter(
        (item) =>
          item.timestamp &&
          !Number.isNaN(item.date.getTime()) &&
          Number.isFinite(item.actual) &&
          Number.isFinite(item.expected)
      )
      .sort((a, b) => a.date - b.date);
  }, [history]);

  // Split records into pre-intervention and post-intervention periods.
  const verification = useMemo(() => {
    if (!interventionDate) return null;

    const cutoff = new Date(
      `${interventionDate}T00:00:00`
    );

    if (Number.isNaN(cutoff.getTime())) return null;

    const before = validRecords.filter(
      (item) => item.date < cutoff
    );

    const after = validRecords.filter(
      (item) => item.date >= cutoff
    );

    const beforeMetrics = calculatePeriod(before);
    const afterMetrics = calculatePeriod(after);

    if (!beforeMetrics || !afterMetrics) {
      return {
        before: beforeMetrics,
        after: afterMetrics,
        sufficient: false,
      };
    }

    const observedImprovement =
      beforeMetrics.deviation - afterMetrics.deviation;

    const percentage =
      beforeMetrics.deviation > 0
        ? (observedImprovement / beforeMetrics.deviation) * 100
        : null;

    return {
      before: beforeMetrics,
      after: afterMetrics,
      observedImprovement,
      percentage,
      sufficient: true,
    };
  }, [validRecords, interventionDate]);

  const chartData = useMemo(() => {
    if (!verification?.sufficient) return [];

    return [
      {
        period: "Before intervention",
        actual: verification.before.actual,
        expected: verification.before.expected,
      },
      {
        period: "After intervention",
        actual: verification.after.actual,
        expected: verification.after.expected,
      },
    ];
  }, [verification]);

  if (loadingBuildings) {
    return (
      <div className="page-container">
        <p className="text-muted">
          Loading buildings...
        </p>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="section-label">
        SMARTENERGYAI / ACT
      </div>

      <h1 className="page-title">
        Savings Verification
      </h1>

      <p className="page-description">
        Evaluate whether actual consumption patterns improved
        after a selected intervention date by comparing
        historical readings against expected baselines.
      </p>

      {error && (
        <div style={styles.error}>
          {error}
        </div>
      )}

      <section className="dashboard-section" style={styles.section}>
        <p className="section-label">
          01 / VERIFICATION INPUTS
        </p>

        <h2 style={styles.heading}>
          Configure verification period
        </h2>

        <div style={styles.inputGrid}>
          <div>
            <label style={styles.label}>
              Select building
            </label>

            <select
              value={selectedBuilding}
              onChange={(event) =>
                setSelectedBuilding(event.target.value)
              }
              style={styles.input}
              disabled={loadingHistory}
            >
              {buildings.map((building) => (
                <option
                  key={building.building_id}
                  value={building.building_id}
                >
                  {building.building_id}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label style={styles.label}>
              Intervention date
            </label>

            <input
              type="date"
              value={interventionDate}
              onChange={(event) =>
                setInterventionDate(event.target.value)
              }
              style={styles.input}
            />
          </div>
        </div>

        <p className="text-muted" style={styles.note}>
          Select the date on which an energy-saving measure
          was implemented. Readings before this date form
          the baseline period; readings from this date onward
          form the comparison period.
        </p>
      </section>

      {loadingHistory ? (
        <div className="dashboard-section" style={styles.loading}>
          Loading historical consumption records...
        </div>
      ) : (
        <>
          <div style={styles.infoRow}>
            <span>
              Valid historical readings:{" "}
              <strong>{number(validRecords.length)}</strong>
            </span>

            <span>
              Selected building:{" "}
              <strong>{selectedBuilding || "—"}</strong>
            </span>
          </div>

          {!interventionDate ? (
            <div className="dashboard-section" style={styles.empty}>
              Select an intervention date to begin verification.
            </div>
          ) : !verification?.sufficient ? (
            <div className="dashboard-section" style={styles.empty}>
              <h2 style={styles.heading}>
                Insufficient comparison data
              </h2>

              <p className="text-muted" style={styles.note}>
                Both periods need valid historical actual and expected
                consumption readings. Choose a different intervention
                date or another building.
              </p>

              <p style={styles.periodInfo}>
                Before intervention:{" "}
                {verification?.before?.readings ?? 0} readings
              </p>

              <p style={styles.periodInfo}>
                After intervention:{" "}
                {verification?.after?.readings ?? 0} readings
              </p>
            </div>
          ) : (
            <>
              <p className="section-label">
                02 / PERIOD COMPARISON
              </p>

              <div style={styles.metricsGrid}>
                <MetricCard
                  label="BEFORE DEVIATION"
                  value={number(verification.before.deviation)}
                  description="Average actual minus expected"
                />

                <MetricCard
                  label="AFTER DEVIATION"
                  value={number(verification.after.deviation)}
                  description="Average actual minus expected"
                />

                <MetricCard
                  label="OBSERVED IMPROVEMENT"
                  value={number(verification.observedImprovement)}
                  description="Before deviation minus after deviation"
                />

                <MetricCard
                  label="RELATIVE CHANGE"
                  value={
                    verification.percentage === null
                      ? "N/A"
                      : `${number(verification.percentage)}%`
                  }
                  description="Relative to positive pre-intervention deviation"
                />
              </div>

              <section className="dashboard-section" style={styles.section}>
                <p className="section-label">
                  03 / ACTUAL VS EXPECTED
                </p>

                <h2 style={styles.heading}>
                  Before and after consumption
                </h2>

                <div style={styles.chart}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={chartData}
                      margin={{
                        top: 20,
                        right: 20,
                        left: 5,
                        bottom: 10,
                      }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#e9e5df"
                      />

                      <XAxis
                        dataKey="period"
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
                        formatter={(value) => number(value)}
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
              </section>

              <section className="dashboard-section" style={styles.section}>
                <p className="section-label">
                  04 / VERIFICATION SUMMARY
                </p>

                <h2 style={styles.heading}>
                  Comparison assessment
                </h2>

                <div style={styles.summaryGrid}>
                  <div>
                    <p className="text-muted" style={styles.label}>
                      Before intervention
                    </p>

                    <strong>
                      {number(verification.before.readings)} readings
                    </strong>
                  </div>

                  <div>
                    <p className="text-muted" style={styles.label}>
                      After intervention
                    </p>

                    <strong>
                      {number(verification.after.readings)} readings
                    </strong>
                  </div>

                  <div>
                    <p className="text-muted" style={styles.label}>
                      Intervention date
                    </p>

                    <strong>{interventionDate}</strong>
                  </div>
                </div>

                <div style={styles.assessment}>
                  <strong>
                    {verification.observedImprovement > 0
                      ? "Positive change observed"
                      : verification.observedImprovement < 0
                        ? "Negative change observed"
                        : "No change in average deviation"}
                  </strong>

                  <p>
                    {verification.observedImprovement > 0
                      ? "The average deviation from the expected baseline decreased after the selected date."
                      : verification.observedImprovement < 0
                        ? "The average deviation from the expected baseline increased after the selected date."
                        : "The average deviation from the expected baseline remained unchanged across the two periods."}
                  </p>
                </div>
              </section>
            </>
          )}

          <div style={styles.disclaimer}>
            <strong>Verification limitations</strong>

            <p>
              This analysis compares historical periods and does not
              establish that an intervention caused the observed
              change. Weather, occupancy, schedules, seasonality and
              other operational factors can influence consumption.
              A positive change is an observed improvement in the
              deviation from the model-estimated baseline, not
              independently verified energy savings.
            </p>
          </div>
        </>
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
  heading: {
    fontSize: 19,
    fontWeight: 600,
    margin: "7px 0",
  },
  note: {
    fontSize: 12,
    lineHeight: 1.7,
    marginTop: 12,
  },
  inputGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
    gap: 20,
    marginTop: 20,
  },
  label: {
    display: "block",
    fontSize: 12,
    marginBottom: 8,
    color: "#77736d",
  },
  input: {
    width: "100%",
    padding: "12px 14px",
    border: "1px solid #ded9d0",
    borderRadius: 8,
    background: "#fff",
    color: "#34332f",
    fontSize: 13,
  },
  infoRow: {
    display: "flex",
    flexWrap: "wrap",
    gap: 25,
    margin: "22px 0",
    fontSize: 12,
    color: "#77736d",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: 15,
    marginBottom: 22,
  },
  metricCard: {
    padding: 20,
    marginBottom: 0,
  },
  metricValue: {
    fontSize: 24,
    fontWeight: 600,
    marginTop: 12,
    color: "#34332f",
    overflowWrap: "anywhere",
  },
  metricDescription: {
    fontSize: 12,
    marginTop: 8,
    lineHeight: 1.5,
  },
  chart: {
    width: "100%",
    height: 330,
    marginTop: 20,
  },
  summaryGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
    gap: 18,
    marginTop: 20,
  },
  periodInfo: {
    fontSize: 12,
    color: "#77736d",
    marginTop: 12,
  },
  assessment: {
    padding: 18,
    marginTop: 25,
    borderRadius: 8,
    background: "#edf3ee",
    color: "#52745b",
    fontSize: 13,
    lineHeight: 1.7,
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
  empty: {
    padding: 25,
    marginBottom: 22,
  },
  loading: {
    padding: 25,
    marginBottom: 22,
  },
};
