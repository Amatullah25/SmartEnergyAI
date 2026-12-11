
import { useState } from "react";

import Sidebar from "./components/Sidebar";

import Dashboard from "./pages/Dashboard";
import BuildingAnalysis from "./pages/BuildingAnalysis";
import Events from "./pages/Events";
import Comparison from "./pages/Comparison";
import Simulator from "./pages/Simulator";
import Verification from "./pages/Verification";
import Weather from "./pages/Weather";
import Methods from "./pages/Methods";
import Assumptions from "./pages/Assumptions";

export default function App() {
  const [activePage, setActivePage] = useState("overview");

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
      />

      <main className="main-area">
        {activePage === "overview" ? (
          <Dashboard />
        ) : activePage === "buildings" ? (
          <BuildingAnalysis />
        ) : activePage === "events" ? (
          <Events />
        ) : activePage === "compare" ? (
          <Comparison />
        ) : activePage === "weather" ? (
          <Weather />
        ) : activePage === "simulator" ? (
          <Simulator />
        ) : activePage === "verification" ? (
          <Verification />
        ) : activePage === "methods" ? (
          <Methods />
        ) : activePage === "assumptions" ? (
          <Assumptions />
        ) : (
          <Dashboard />
        )}
      </main>
    </div>
  );
}
