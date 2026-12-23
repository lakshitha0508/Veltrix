import React from "react";
import ReactDOM from "react-dom/client";
import { HashRouter, NavLink, Route, Routes } from "react-router-dom";
import { ProjectProvider, useProject } from "./hooks/useProject";
import Dashboard from "./pages/Dashboard"; import AIDesign from "./pages/AIDesign"; import RTLStudio from "./pages/RTLStudio";
import Verification from "./pages/Verification"; import Simulation from "./pages/Simulation"; import Debugger from "./pages/Debugger";
import Reports from "./pages/Reports"; import Projects from "./pages/Projects"; import Settings from "./pages/Settings";
import "./styles.css";
const NAV: [string, string][] = [["/", "Dashboard"], ["/design", "AI Design"], ["/rtl", "RTL Studio"], ["/verify", "Verification"], ["/sim", "Simulation"], ["/debug", "AI Debugger"], ["/reports", "Reports"], ["/projects", "Projects"], ["/settings", "Settings"]];
function Shell() {
  const { project } = useProject();
  return (<div className="app">
    <header className="top"><b className="logo">VELTRIX</b><span className="muted">AI-assisted RTL design, verification and debugging</span><span className="grow" /><span>Project: <code>{project || "none"}</code></span></header>
    <nav>{NAV.map(([to, l]) => <NavLink key={to} to={to} end={to === "/"}>{l}</NavLink>)}</nav>
    <main><Routes><Route path="/" element={<Dashboard />} /><Route path="/design" element={<AIDesign />} /><Route path="/rtl" element={<RTLStudio />} />
      <Route path="/verify" element={<Verification />} /><Route path="/sim" element={<Simulation />} /><Route path="/debug" element={<Debugger />} />
      <Route path="/reports" element={<Reports />} /><Route path="/projects" element={<Projects />} /><Route path="/settings" element={<Settings />} /></Routes></main></div>);
}
ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode><ProjectProvider><HashRouter><Shell /></HashRouter></ProjectProvider></React.StrictMode>);
