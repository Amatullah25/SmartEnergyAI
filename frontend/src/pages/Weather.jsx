
import { useEffect, useMemo, useState } from "react";
import {
  getWeatherAnalysis,
  getWeatherBuildings,
} from "../services/api";

import "./Weather.css";

const labels = {
  airTemperature: "Air temperature",
  dewTemperature: "Dew temperature",
  cloudCoverage: "Cloud coverage",
  precipDepth1HR: "Precipitation",
  seaLvlPressure: "Sea-level pressure",
  windSpeed: "Wind speed",
};

const COLORS = {
  green: "#668d82",
  orange: "#c18a55",
  grid: "#e5e8e2",
  text: "#77837b",
};

function numberValue(value) {
  if (value === null || value === undefined || value === "") {
    return null;
  }

  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function formatNumber(value, digits = 2) {
  const number = numberValue(value);
  return number === null ? "—" : number.toFixed(digits);
}

function Metric({ label, value }) {
  const displayValue =
    typeof value === "number"
      ? value.toLocaleString(undefined, {
          maximumFractionDigits: 2,
        })
      : value ?? "—";

  return (
    <div className="weather-metric-card">
      <div className="weather-metric-label">{label}</div>
      <div className="weather-metric-value">{displayValue}</div>
    </div>
  );
}

function Section({ number, title, description, children }) {
  return (
    <section className="weather-section">
      <div className="weather-section-heading">
        <span className="weather-section-number">{number}</span>
        <div>
          <h2 className="weather-section-title">{title}</h2>
          {description && (
            <p className="weather-section-description">{description}</p>
          )}
        </div>
      </div>

      <div className="weather-section-content">{children}</div>
    </section>
  );
}

function EmptyState({ children }) {
  return <div className="weather-empty-state">{children}</div>;
}

/* Native SVG line chart */
function LinePlot({ data, dataKey, color, digits = 2, label }) {
  const width = 1000;
  const height = 360;

  const left = 85;
  const right = 35;
  const top = 25;
  const bottom = 75;

  const plotWidth = width - left - right;
  const plotHeight = height - top - bottom;

  const points = data
    .map((item) => ({
      month: item.month,
      value: numberValue(item[dataKey]),
    }))
    .filter((item) => item.value !== null);

  if (!points.length) {
    return <EmptyState>No chart data available.</EmptyState>;
  }

  const values = points.map((point) => point.value);
  let min = Math.min(...values);
  let max = Math.max(...values);

  if (min === max) {
    min -= Math.abs(min) * 0.1 || 1;
    max += Math.abs(max) * 0.1 || 1;
  }

  const padding = (max - min) * 0.12;
  min -= padding;
  max += padding;

  const x = (index) =>
    left +
    (points.length === 1
      ? plotWidth / 2
      : (index / (points.length - 1)) * plotWidth);

  const y = (value) =>
    top + ((max - value) / (max - min)) * plotHeight;

  const coordinates = points.map((point, index) => ({
    ...point,
    x: x(index),
    y: y(point.value),
  }));

  const path = coordinates
    .map(
      (point, index) =>
        `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`
    )
    .join(" ");

  const ticks = Array.from({ length: 5 }, (_, index) => {
    const value = max - ((max - min) * index) / 4;
    return {
      value,
      y: top + (plotHeight * index) / 4,
    };
  });

  return (
    <div className="weather-svg-chart">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${label} monthly line chart`}
        preserveAspectRatio="none"
        style={{
          display: "block",
          width: "100%",
          height: "340px",
          overflow: "visible",
        }}
      >
        {ticks.map((tick, index) => (
          <g key={index}>
            <line
              x1={left}
              y1={tick.y}
              x2={width - right}
              y2={tick.y}
              stroke={COLORS.grid}
              strokeDasharray="4 5"
            />
            <text
              x={left - 12}
              y={tick.y + 4}
              textAnchor="end"
              fill={COLORS.text}
              fontSize="12"
            >
              {tick.value.toFixed(digits)}
            </text>
          </g>
        ))}

        <line
          x1={left}
          y1={top}
          x2={left}
          y2={height - bottom}
          stroke="#bfc8c0"
        />

        <line
          x1={left}
          y1={height - bottom}
          x2={width - right}
          y2={height - bottom}
          stroke="#bfc8c0"
        />

        <path
          d={path}
          fill="none"
          stroke={color}
          strokeWidth="4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {coordinates.map((point, index) => (
          <g key={`${point.month}-${index}`}>
            <circle
              cx={point.x}
              cy={point.y}
              r="5"
              fill={color}
              stroke="#ffffff"
              strokeWidth="2"
            >
              <title>
                {point.month}: {point.value.toFixed(digits)}
              </title>
            </circle>

            {index % 2 === 0 && (
              <text
                x={point.x}
                y={height - bottom + 24}
                textAnchor="middle"
                fill={COLORS.text}
                fontSize="11"
              >
                {point.month}
              </text>
            )}
          </g>
        ))}

        {points.length > 1 && (
          <text
            x={width - right}
            y={height - 12}
            textAnchor="end"
            fill={COLORS.text}
            fontSize="11"
          >
            Month
          </text>
        )}
      </svg>
    </div>
  );
}

/* Native SVG correlation bar chart */
function CorrelationPlot({ data }) {
  const width = 1000;
  const height = 360;

  const left = 65;
  const right = 35;
  const top = 25;
  const bottom = 115;

  const plotWidth = width - left - right;
  const plotHeight = height - top - bottom;

  const validData = data
    .map((item) => ({
      ...item,
      value: numberValue(item.correlation),
    }))
    .filter((item) => item.value !== null);

  if (!validData.length) {
    return <EmptyState>No correlation data available.</EmptyState>;
  }

  const zeroY = top + plotHeight / 2;
  const barWidth = Math.min(
    85,
    (plotWidth / validData.length) * 0.52
  );

  const y = (value) => top + ((1 - value) / 2) * plotHeight;

  return (
    <div className="weather-svg-chart">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Weather correlation bar chart"
        preserveAspectRatio="none"
        style={{
          display: "block",
          width: "100%",
          height: "340px",
          overflow: "visible",
        }}
      >
        {[-1, -0.5, 0, 0.5, 1].map((value) => (
          <g key={value}>
            <line
              x1={left}
              y1={y(value)}
              x2={width - right}
              y2={y(value)}
              stroke={value === 0 ? "#89948c" : COLORS.grid}
              strokeDasharray={value === 0 ? "0" : "4 5"}
            />
            <text
              x={left - 12}
              y={y(value) + 4}
              textAnchor="end"
              fill={COLORS.text}
              fontSize="12"
            >
              {value.toFixed(1)}
            </text>
          </g>
        ))}

        {validData.map((item, index) => {
          const centerX =
            left + ((index + 0.5) / validData.length) * plotWidth;

          const valueY = y(item.value);
          const barY = Math.min(zeroY, valueY);
          const actualHeight = Math.max(
            Math.abs(zeroY - valueY),
            3
          );

          const barColor =
            item.value < 0 ? "#c18a55" : COLORS.green;

          const variableLabel =
            labels[item.weather_variable] || item.weather_variable;

          return (
            <g key={item.weather_variable}>
              <rect
                x={centerX - barWidth / 2}
                y={barY}
                width={barWidth}
                height={actualHeight}
                rx="4"
                fill={barColor}
              >
                <title>
                  {variableLabel}: {item.value.toFixed(3)}
                </title>
              </rect>

              <text
                x={centerX}
                y={height - bottom + 28}
                textAnchor="end"
                transform={`rotate(-25 ${centerX} ${height - bottom + 28})`}
                fill={COLORS.text}
                fontSize="12"
              >
                {variableLabel}
              </text>

              <text
                x={centerX}
                y={item.value >= 0 ? barY - 8 : barY + actualHeight + 17}
                textAnchor="middle"
                fill="#59645d"
                fontSize="12"
                fontWeight="600"
              >
                {item.value.toFixed(3)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function Weather() {
  const [buildings, setBuildings] = useState([]);
  const [selectedBuilding, setSelectedBuilding] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadBuildings() {
      try {
        const result = await getWeatherBuildings();

        if (active) {
          setBuildings(result.buildings || []);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load weather buildings."
          );
        }
      }
    }

    loadBuildings();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;

    async function loadAnalysis() {
      setLoading(true);
      setError("");

      try {
        const result = await getWeatherAnalysis(selectedBuilding);

        if (active) {
          setData(result);
        }
      } catch (err) {
        if (active) {
          setData(null);
          setError(
            err.response?.data?.detail ||
              "Unable to load weather analysis."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadAnalysis();

    return () => {
      active = false;
    };
  }, [selectedBuilding]);

  const summary = data?.summary;

  const monthlyTrend = useMemo(
    () =>
      (data?.monthly_trend || [])
        .map((item) => ({
          ...item,
          average_consumption: numberValue(
            item.average_consumption
          ),
          average_airTemperature: numberValue(
            item.average_airTemperature
          ),
        }))
        .filter(
          (item) =>
            item.month &&
            item.average_consumption !== null
        ),
    [data]
  );

  const temperatureTrend = useMemo(
    () =>
      (data?.monthly_trend || [])
        .map((item) => ({
          ...item,
          average_airTemperature: numberValue(
            item.average_airTemperature
          ),
        }))
        .filter(
          (item) =>
            item.month &&
            item.average_airTemperature !== null
        ),
    [data]
  );

  const correlations = useMemo(
    () =>
      (data?.correlations || []).map((item) => ({
        ...item,
        correlation: numberValue(item.correlation),
      })),
    [data]
  );

  const strongest = useMemo(() => {
    const valid = correlations.filter(
      (item) => item.correlation !== null
    );

    if (!valid.length) return null;

    return [...valid].sort(
      (a, b) =>
        Math.abs(b.correlation) - Math.abs(a.correlation)
    )[0];
  }, [correlations]);

  return (
    <main className="weather-page">
      <header className="weather-page-header">
        <div className="weather-eyebrow">
          SMARTENERGYAI <span>/</span> INVESTIGATE
        </div>

        <h1 className="weather-page-title">Weather analysis</h1>

        <p className="weather-page-description">
          Understand how historical weather conditions relate to
          electricity consumption across monitored buildings.
        </p>
      </header>

      <Section
        number="01 / ANALYSIS INPUTS"
        title="Configure analysis"
        description="Choose a building or examine the complete monitored portfolio."
      >
        <div className="weather-filter-panel">
          <div className="weather-filter-field">
            <label htmlFor="weather-building">
              Select building
            </label>

            <select
              id="weather-building"
              value={selectedBuilding}
              onChange={(event) =>
                setSelectedBuilding(event.target.value)
              }
            >
              <option value="">All buildings</option>

              {buildings.map((building) => (
                <option key={building} value={building}>
                  {building}
                </option>
              ))}
            </select>
          </div>

          <div className="weather-filter-note">
            <span className="weather-status-dot" />
            {selectedBuilding
              ? "Single building analysis"
              : "Portfolio-wide analysis"}
          </div>
        </div>

        {summary && (
          <div className="weather-period">
            <span>Historical data period</span>
            <strong>
              {new Date(summary.period_start).toLocaleDateString()}
              {" — "}
              {new Date(summary.period_end).toLocaleDateString()}
            </strong>
          </div>
        )}
      </Section>

      {loading && (
        <div className="weather-state-card">
          <div className="weather-loading-indicator" />
          <p>Loading historical weather analysis...</p>
        </div>
      )}

      {!loading && error && (
        <div className="weather-error-card">
          <strong>Weather analysis unavailable</strong>
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && !summary && (
        <EmptyState>No weather analysis data is available.</EmptyState>
      )}

      {!loading && !error && summary && (
        <>
          <Section
            number="02 / WEATHER PROFILE"
            title="Historical conditions"
            description="Overview of matched weather and electricity records."
          >
            <div className="weather-metrics-grid">
              <Metric label="Matched readings" value={summary.total_readings} />
              <Metric label="Buildings monitored" value={summary.buildings_monitored} />
              <Metric label="Average consumption" value={summary.average_consumption} />
              <Metric label="Air temperature" value={summary.average_temperature} />
              <Metric label="Dew temperature" value={summary.average_dew_temperature} />
              <Metric label="Cloud coverage" value={summary.average_cloud_coverage} />
              <Metric label="Precipitation" value={summary.average_precipitation} />
              <Metric label="Wind speed" value={summary.average_wind_speed} />
              <Metric label="Sea-level pressure" value={summary.average_pressure} />
            </div>
          </Section>

          <Section
            number="03 / MONTHLY PATTERNS"
            title="Electricity consumption over time"
            description="Monthly average electricity consumption across the selected buildings."
          >
            <div className="weather-chart-card">
              {monthlyTrend.length > 0 ? (
                <LinePlot
                  data={monthlyTrend}
                  dataKey="average_consumption"
                  color={COLORS.green}
                  digits={4}
                  label="Average electricity consumption"
                />
              ) : (
                <EmptyState>No monthly consumption data available.</EmptyState>
              )}
            </div>
          </Section>

          <Section
            number="04 / TEMPERATURE PATTERN"
            title="Monthly air temperature"
            description="Average monthly air temperature in the historical weather records."
          >
            <div className="weather-chart-card">
              {temperatureTrend.length > 0 ? (
                <LinePlot
                  data={temperatureTrend}
                  dataKey="average_airTemperature"
                  color={COLORS.orange}
                  digits={2}
                  label="Average air temperature"
                />
              ) : (
                <EmptyState>No monthly temperature data available.</EmptyState>
              )}
            </div>
          </Section>

          <Section
            number="05 / WEATHER CORRELATIONS"
            title="Relationship with electricity consumption"
            description="Explore the strength and direction of the observed statistical relationships."
          >
            <div className="weather-chart-card">
              {correlations.some(
                (item) => item.correlation !== null
              ) ? (
                <CorrelationPlot data={correlations} />
              ) : (
                <EmptyState>No correlation data available.</EmptyState>
              )}
            </div>

            <div className="weather-table-heading">
              <h3>Correlation details</h3>
              <span>{correlations.length} variables</span>
            </div>

            <div className="weather-table-wrapper">
              <table className="weather-table">
                <thead>
                  <tr>
                    <th>Weather variable</th>
                    <th>Correlation</th>
                    <th>Readings</th>
                  </tr>
                </thead>

                <tbody>
                  {correlations.map((item) => (
                    <tr key={item.weather_variable}>
                      <td>
                        {labels[item.weather_variable] ||
                          item.weather_variable}
                      </td>
                      <td>{formatNumber(item.correlation, 3)}</td>
                      <td>
                        {item.readings?.toLocaleString() ?? "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {strongest && (
              <div className="weather-insight">
                <span className="weather-insight-label">
                  STRONGEST OBSERVED RELATIONSHIP
                </span>

                <p>
                  <strong>
                    {labels[strongest.weather_variable] ||
                      strongest.weather_variable}
                  </strong>
                  {" "}has the strongest reported relationship with
                  electricity consumption, with a correlation of{" "}
                  <strong>
                    {strongest.correlation.toFixed(3)}
                  </strong>.
                </p>
              </div>
            )}
          </Section>

          {!selectedBuilding && (
            <Section
              number="06 / BUILDING COMPARISON"
              title="Consumption across buildings"
              description="Compare average consumption and weather readings across the monitored portfolio."
            >
              <div className="weather-table-wrapper">
                <table className="weather-table">
                  <thead>
                    <tr>
                      <th>Building</th>
                      <th>Average consumption</th>
                      <th>Average temperature</th>
                      <th>Readings</th>
                    </tr>
                  </thead>

                  <tbody>
                    {(data.buildings || []).map((building) => (
                      <tr key={building.building_id}>
                        <td className="weather-building-name">
                          {building.building_id}
                        </td>
                        <td>
                          {building.average_consumption ?? "—"}
                        </td>
                        <td>
                          {building.average_temperature ?? "—"}
                        </td>
                        <td>
                          {building.readings?.toLocaleString() ?? "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Section>
          )}

          <Section
            number="07 / INTERPRETATION"
            title="Analysis limitations"
            description="Important context for interpreting the results."
          >
            <div className="weather-limitations">
              <div className="weather-limitation-item">
                <span className="weather-limitation-marker">01</span>
                <div>
                  <strong>Correlation is not causation</strong>
                  <p>
                    Statistical relationships do not prove that weather
                    conditions directly caused changes in electricity
                    consumption.
                  </p>
                </div>
              </div>

              <div className="weather-limitation-item">
                <span className="weather-limitation-marker">02</span>
                <div>
                  <strong>Other factors influence consumption</strong>
                  <p>
                    Occupancy, schedules, equipment, building
                    characteristics and operational practices can also
                    influence electricity usage.
                  </p>
                </div>
              </div>

              <div className="weather-limitation-item">
                <span className="weather-limitation-marker">03</span>
                <div>
                  <strong>Historical site-level observations</strong>
                  <p>
                    Weather records represent historical site-level
                    observations, not live room-level sensor measurements.
                  </p>
                </div>
              </div>
            </div>
          </Section>
        </>
      )}
    </main>
  );
}
