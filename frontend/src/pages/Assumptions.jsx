import "./Assumptions.css";
const assumptions = [
  {
    number: "01",
    title: "Dataset scope",
    items: [
      "The system uses the Building Data Genome 2 dataset.",
      "The analysis covers 54 education buildings and historical readings from 2016–2017.",
      "The dataset represents building-level electricity consumption, not individual rooms or live sensor feeds.",
    ],
  },
  {
    number: "02",
    title: "Energy prediction",
    items: [
      "Expected consumption is estimated using historical building patterns and available calendar and weather features.",
      "Predictions are estimates, not guaranteed energy requirements.",
      "Model performance is evaluated on historical 2017 data that was not used for training.",
    ],
  },
  {
    number: "03",
    title: "Anomaly detection",
    items: [
      "An anomaly indicates an unusual difference between observed and expected consumption.",
      "An anomaly is a signal for investigation, not proof of equipment failure or energy waste.",
      "Events should be reviewed alongside building schedules, weather, and operational context.",
    ],
  },
  {
    number: "04",
    title: "Weather analysis",
    items: [
      "Weather analysis uses historical weather observations matched with building energy records.",
      "Weather variables include air temperature, dew temperature, cloud coverage, precipitation, sea-level pressure, and wind speed.",
      "Correlation does not establish that a weather variable caused a change in energy consumption.",
    ],
  },
  {
    number: "05",
    title: "Savings simulator",
    items: [
      "The simulator applies illustrative 10%, 20%, and 30% reduction assumptions to eligible estimated excess consumption.",
      "These scenarios are hypothetical planning estimates, not measured savings.",
      "Actual savings depend on the intervention, operating conditions, and implementation.",
    ],
  },
  {
    number: "06",
    title: "Savings verification",
    items: [
      "Verification compares historical consumption before and after a selected intervention date.",
      "Results depend on the selected building, date range, and available historical readings.",
      "A before-and-after difference alone does not prove that an intervention caused the change.",
    ],
  },
];

export default function Assumptions() {
  return (
    <main className="page-container">
      <div className="section-label">SYSTEM / DOCUMENTATION</div>

      <h1 className="page-title">Assumptions & limitations</h1>

      <p className="page-description">
        Understand the data, methods, and assumptions behind SmartEnergyAI
        analysis and recommendations.
      </p>

      <section className="notice-card">
        <div className="section-label">IMPORTANT CONTEXT</div>
        <p>
          SmartEnergyAI is a historical energy analysis and decision-support
          system. Its outputs should be interpreted as estimates and
          investigation signals, not as verified operational measurements.
        </p>
      </section>

      <div className="assumptions-list">
        {assumptions.map((section) => (
          <section className="analysis-section" key={section.number}>
            <div className="section-label">
              ASSUMPTION {section.number}
            </div>
            <h2 className="section-title">{section.title}</h2>
            <ul className="assumption-items">
              {section.items.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </main>
  );
}
