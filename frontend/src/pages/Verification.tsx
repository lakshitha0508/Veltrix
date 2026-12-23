import { useState } from "react";
import { Panel, Stat } from "../components/Bits";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";
export default function Verification() {
  const { project, sim, setSim } = useProject();
  const [err, setErr] = useState("");
  const run = async () => { setErr(""); try { setSim(await api.simulate(project)); } catch (e) { setErr((e as Error).message); } };
  return (<>
    <h1>Verification Center</h1>
    <div className="row"><button disabled title="Phase 6">Generate testbench</button><button className="primary" onClick={run} disabled={!project}>Run verification</button><button disabled title="Phase 8">Analyze failures</button></div>
    {err && <p className="err">{err}</p>}
    {sim?.status === "TOOL_UNAVAILABLE" && <p className="err">{sim.message} Install Icarus Verilog (see README).</p>}
    {sim && sim.status !== "TOOL_UNAVAILABLE" && <>
      <div className="stats"><Stat label="Status" value={sim.status} tone={sim.status === "PASS" ? "ok" : "err"} /><Stat label="Tests" value={String(sim.tests)} /><Stat label="Passed" value={String(sim.passed)} tone="ok" /><Stat label="Failed" value={String(sim.failed)} tone={sim.failed ? "err" : undefined} /></div>
      <Panel title="Test cases">{sim.results?.map(t => <div key={t.name} className={t.passed ? "ok" : "err"}>{t.passed ? "✓" : "×"} {t.name}</div>)}
        {sim.status === "COMPILE_ERROR" && <pre>{sim.stderr}</pre>}</Panel></>}
    {!sim && <p className="muted">No results yet. Results shown here come from an actual simulator run.</p>}
  </>);
}
