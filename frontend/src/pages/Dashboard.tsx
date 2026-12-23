import { useEffect, useState } from "react";
import { Panel, Stat } from "../components/Bits";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";
const STAGES = ["Specification", "AI architecture", "RTL", "Testbench", "Simulation", "Verification", "AI debug", "RTL repair"];
export default function Dashboard() {
  const { project, sim } = useProject();
  const [h, setH] = useState<{ iverilog: boolean; verilator: boolean } | null>(null);
  useEffect(() => { api.health().then(setH).catch(() => setH(null)); }, []);
  const done = sim ? 5 : project ? 4 : 0;
  return (<>
    <h1>VELTRIX <small>{project || "no project selected"}</small></h1>
    <div className="stats">
      <Stat label="Backend" value={h ? "online" : "offline"} tone={h ? "ok" : "err"} />
      <Stat label="Icarus Verilog" value={h?.iverilog ? "found" : "not found"} tone={h?.iverilog ? "ok" : "warn"} />
      <Stat label="Verilator" value={h?.verilator ? "found" : "not found"} tone={h?.verilator ? "ok" : "warn"} />
      <Stat label="Last simulation" value={sim ? `${sim.passed}/${sim.tests} pass` : "not run"} tone={sim ? (sim.failed ? "err" : "ok") : undefined} />
    </div>
    <Panel title="Engineering pipeline">
      <ol className="pipe">{STAGES.map((s, i) => <li key={s} className={i < done ? "done" : i === done ? "cur" : ""}>{s}</li>)}</ol>
      <p className="muted">Stages advance as you create a project and run a real simulation. Later stages arrive with Phases 7–9.</p>
    </Panel>
  </>);
}
