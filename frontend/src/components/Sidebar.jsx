
import {
  Activity,
  Building2,
  ClipboardList,
  GitCompareArrows,
  CloudSun,
  SlidersHorizontal,
  BadgeCheck,
  Database,
  Settings2,
} from "lucide-react";

const navigation = [
  {
    group: "MONITOR",
    items: [
      { label: "Overview", icon: Activity, id: "overview" },
      { label: "Buildings", icon: Building2, id: "buildings" },
    ],
  },
  {
    group: "INVESTIGATE",
    items: [
      { label: "Events", icon: ClipboardList, id: "events" },
      { label: "Compare", icon: GitCompareArrows, id: "compare" },
      { label: "Weather", icon: CloudSun, id: "weather" },
    ],
  },
  {
    group: "ACT",
    items: [
      { label: "Simulator", icon: SlidersHorizontal, id: "simulator" },
      { label: "Verification", icon: BadgeCheck, id: "verification" },
    ],
  },
  {
    group: "SYSTEM",
    items: [
      { label: "Methods & data", icon: Database, id: "methods" },
      { label: "Assumptions", icon: Settings2, id: "assumptions" },
    ],
  },
];

export default function Sidebar({ activePage, onNavigate }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          <Activity size={19} strokeWidth={1.8} />
        </div>
        <div>
          <div className="brand-name">SmartEnergyAI</div>
          <div className="brand-caption">ENERGY INTELLIGENCE</div>
        </div>
      </div>

      <div className="sidebar-divider" />

      <nav className="sidebar-navigation" aria-label="Main navigation">
        {navigation.map((section) => (
          <div className="nav-section" key={section.group}>
            <div className="nav-group-label">{section.group}</div>

            {section.items.map((item) => {
              const Icon = item.icon;
              const isActive = activePage === item.id;

              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-item ${isActive ? "active" : ""}`}
                  onClick={() => onNavigate(item.id)}
                  aria-current={isActive ? "page" : undefined}
                >
                  <Icon size={16} strokeWidth={1.7} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-divider" />
        <div className="dataset-label">DATASET</div>
        <div className="dataset-name">Building Data Genome 2</div>
        <div className="dataset-detail">Rat · Education buildings</div>
      </div>
    </aside>
  );
}
