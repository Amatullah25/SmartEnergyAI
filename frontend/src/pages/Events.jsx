
import { useEffect, useMemo, useState } from "react";
import { getAnomalies } from "../services/api";

const formatDate = (value) => {
  if (!value) return "—";
  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      });
};

const formatNumber = (value) =>
  Number.isFinite(Number(value))
    ? Number(value).toLocaleString("en-IN", {
        maximumFractionDigits: 2,
      })
    : "—";

export default function Events() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [buildingFilter, setBuildingFilter] = useState("ALL");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [directionFilter, setDirectionFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [selectedEvent, setSelectedEvent] = useState(null);

  useEffect(() => {
    let active = true;

    async function loadEvents() {
      try {
        setLoading(true);
        setError("");

        const response = await getAnomalies({ limit: 2000 });

        if (active) {
          setEvents(response.anomalies ?? []);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load investigation events. Check that the backend is running."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadEvents();

    return () => {
      active = false;
    };
  }, []);

  const buildings = useMemo(
    () =>
      [...new Set(events.map((event) => event.building_id).filter(Boolean))]
        .sort(),
    [events]
  );

  const filteredEvents = useMemo(() => {
    return events.filter((event) => {
      const matchesBuilding =
        buildingFilter === "ALL" ||
        event.building_id === buildingFilter;

      const matchesSeverity =
        severityFilter === "ALL" ||
        event.severity === severityFilter;

      const matchesDirection =
        directionFilter === "ALL" ||
        event.direction === directionFilter;

      const searchText = search.toLowerCase();

      const matchesSearch =
        !searchText ||
        String(event.event_id).includes(searchText) ||
        String(event.building_id).toLowerCase().includes(searchText);

      return (
        matchesBuilding &&
        matchesSeverity &&
        matchesDirection &&
        matchesSearch
      );
    });
  }, [
    events,
    buildingFilter,
    severityFilter,
    directionFilter,
    search,
  ]);

  const highCount = events.filter(
    (event) => event.severity === "HIGH"
  ).length;

  const moderateCount = events.filter(
    (event) => event.severity === "MODERATE"
  ).length;

  const highConsumptionCount = events.filter(
    (event) => event.direction === "HIGH_CONSUMPTION"
  ).length;

  return (
    <div className="page-container">
      <div className="section-label">SMARTENERGYAI / INVESTIGATION</div>

      <h1 className="page-title">Anomaly Events</h1>

      <p className="page-description">
        Review model-identified consumption deviations across monitored
        buildings. Investigate unusual patterns and prioritize buildings
        for further inspection.
      </p>

      {error && (
        <div style={styles.error}>
          {error}
        </div>
      )}

      {loading ? (
        <div className="dashboard-section" style={styles.loading}>
          Loading investigation events...
        </div>
      ) : (
        <>
          <div style={styles.metrics}>
            <Metric
              label="TOTAL EVENTS"
              value={events.length}
              description="Events returned by the API"
            />
            <Metric
              label="HIGH SEVERITY"
              value={highCount}
              description="Events marked high"
            />
            <Metric
              label="MODERATE SEVERITY"
              value={moderateCount}
              description="Events marked moderate"
            />
            <Metric
              label="HIGH CONSUMPTION"
              value={highConsumptionCount}
              description="Above expected baseline"
            />
          </div>

          <section className="dashboard-section" style={styles.section}>
            <div style={styles.sectionHeader}>
              <div>
                <p className="section-label">EVENT EXPLORER</p>
                <h2 style={styles.sectionTitle}>Investigation records</h2>
              </div>

              <span style={styles.count}>
                {filteredEvents.length} of {events.length} events
              </span>
            </div>

            <div style={styles.filters}>
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search event ID or building..."
                style={styles.input}
              />

              <select
                value={buildingFilter}
                onChange={(event) => setBuildingFilter(event.target.value)}
                style={styles.select}
              >
                <option value="ALL">All buildings</option>
                {buildings.map((building) => (
                  <option key={building} value={building}>
                    {building}
                  </option>
                ))}
              </select>

              <select
                value={severityFilter}
                onChange={(event) => setSeverityFilter(event.target.value)}
                style={styles.select}
              >
                <option value="ALL">All severities</option>
                <option value="HIGH">High</option>
                <option value="MODERATE">Moderate</option>
                <option value="LOW">Low</option>
              </select>

              <select
                value={directionFilter}
                onChange={(event) => setDirectionFilter(event.target.value)}
                style={styles.select}
              >
                <option value="ALL">All directions</option>
                <option value="HIGH_CONSUMPTION">
                  High consumption
                </option>
                <option value="LOW_CONSUMPTION">
                  Low consumption
                </option>
              </select>
            </div>

            <div style={styles.tableWrapper}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th>Event ID</th>
                    <th>Building</th>
                    <th>Start date</th>
                    <th>Duration</th>
                    <th>Direction</th>
                    <th>Severity</th>
                    <th>Deviation</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredEvents.map((event) => (
                    <tr key={event.event_id}>
                      <td>#{event.event_id}</td>
                      <td>{event.building_id}</td>
                      <td>{formatDate(event.start_time)}</td>
                      <td>
                        {formatNumber(event.duration_hours)} hrs
                      </td>
                      <td>
                        {event.direction?.replaceAll("_", " ")}
                      </td>
                      <td>
                        <Severity severity={event.severity} />
                      </td>
                      <td>{formatNumber(event.average_residual)}</td>
                      <td>
                        <button
                          onClick={() => setSelectedEvent(event)}
                          style={styles.viewButton}
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {filteredEvents.length === 0 && (
                <p style={styles.empty}>
                  No events match the selected filters.
                </p>
              )}
            </div>
          </section>

          {selectedEvent && (
            <section className="dashboard-section" style={styles.detail}>
              <div style={styles.sectionHeader}>
                <div>
                  <p className="section-label">EVENT INSPECTION</p>
                  <h2 style={styles.sectionTitle}>
                    Event #{selectedEvent.event_id}
                  </h2>
                </div>

                <button
                  onClick={() => setSelectedEvent(null)}
                  style={styles.closeButton}
                >
                  Close
                </button>
              </div>

              <div style={styles.detailGrid}>
                <Detail label="Building" value={selectedEvent.building_id} />
                <Detail
                  label="Start"
                  value={formatDate(selectedEvent.start_time)}
                />
                <Detail
                  label="End"
                  value={formatDate(selectedEvent.end_time)}
                />
                <Detail
                  label="Duration"
                  value={`${formatNumber(selectedEvent.duration_hours)} hours`}
                />
                <Detail
                  label="Direction"
                  value={selectedEvent.direction?.replaceAll("_", " ")}
                />
                <Detail
                  label="Severity"
                  value={selectedEvent.severity}
                />
                <Detail
                  label="Average actual"
                  value={formatNumber(selectedEvent.average_actual)}
                />
                <Detail
                  label="Average expected"
                  value={formatNumber(selectedEvent.average_expected)}
                />
                <Detail
                  label="Average deviation"
                  value={formatNumber(selectedEvent.average_residual)}
                />
                <Detail
                  label="Maximum robust score"
                  value={formatNumber(selectedEvent.maximum_robust_score)}
                />
                <Detail
                  label="Total positive excess"
                  value={formatNumber(selectedEvent.total_positive_excess)}
                />
              </div>

              <p style={styles.disclaimer}>
                This event is a model-identified deviation. It indicates a
                pattern worth investigating, not a confirmed equipment fault,
                cause of energy waste, or verified saving.
              </p>
            </section>
          )}
        </>
      )}
    </div>
  );
}

function Metric({ label, value, description }) {
  return (
    <div className="dashboard-section" style={styles.metric}>
      <p className="section-label">{label}</p>
      <div style={styles.metricValue}>{value}</div>
      <p className="text-muted" style={styles.description}>
        {description}
      </p>
    </div>
  );
}

function Severity({ severity }) {
  const color =
    severity === "HIGH"
      ? styles.high
      : severity === "MODERATE"
        ? styles.moderate
        : styles.low;

  return (
    <span style={{ ...styles.severity, ...color }}>
      {severity || "UNKNOWN"}
    </span>
  );
}

function Detail({ label, value }) {
  return (
    <div style={styles.detailItem}>
      <span className="text-muted">{label}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );
}

const styles = {
  error: {
    padding: 15,
    marginBottom: 20,
    background: "#f8e9e6",
    color: "#a34337",
    borderRadius: 8,
  },
  loading: {
    padding: 25,
  },
  metrics: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: 15,
    margin: "25px 0",
  },
  metric: {
    padding: 20,
  },
  metricValue: {
    fontSize: 27,
    fontWeight: 600,
    marginTop: 12,
  },
  description: {
    fontSize: 12,
    marginTop: 7,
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
    fontSize: 19,
    fontWeight: 600,
    margin: "7px 0 0",
  },
  count: {
    fontSize: 12,
    color: "#77736d",
  },
  filters: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
    gap: 10,
    marginBottom: 20,
  },
  input: {
    minWidth: 0,
    padding: "11px 12px",
    border: "1px solid #ded9d0",
    borderRadius: 8,
    fontSize: 13,
  },
  select: {
    minWidth: 0,
    padding: "11px 12px",
    border: "1px solid #ded9d0",
    borderRadius: 8,
    background: "#fff",
    fontSize: 13,
  },
  tableWrapper: {
    width: "100%",
    overflowX: "auto",
  },
  table: {
    width: "100%",
    minWidth: 1050,
    borderCollapse: "collapse",
    textAlign: "left",
    fontSize: 12,
  },
  viewButton: {
    padding: "7px 12px",
    border: "1px solid #ded9d0",
    borderRadius: 6,
    background: "#fff",
    cursor: "pointer",
    color: "#494640",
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
  empty: {
    padding: 25,
    textAlign: "center",
    color: "#77736d",
  },
  detail: {
    padding: 22,
    marginBottom: 25,
  },
  closeButton: {
    border: "1px solid #ded9d0",
    borderRadius: 7,
    background: "#fff",
    padding: "8px 14px",
    cursor: "pointer",
  },
  detailGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: 18,
  },
  detailItem: {
    display: "flex",
    flexDirection: "column",
    gap: 7,
    fontSize: 13,
    overflowWrap: "anywhere",
  },
  disclaimer: {
    marginTop: 24,
    padding: 14,
    background: "#f5f2ed",
    borderRadius: 8,
    color: "#6d675f",
    fontSize: 12,
    lineHeight: 1.6,
  },
};
