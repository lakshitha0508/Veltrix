import { useEffect, useState } from "react";
import { Panel } from "../components/Bits";
import { api } from "../services/api"; // <-- check this path (see note below)
import type { AnalyzeResult, RepairResult } from "../services/api"; // <-- same path

export default function Debugger() {
  const [projects, setProjects] = useState<string[]>([]);
  const [project, setProject] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [diag, setDiag] = useState<AnalyzeResult | null>(null);
  const [rep, setRep] = useState<RepairResult | null>(null);
  const [applied, setApplied] = useState(false);
  const [simStatus, setSimStatus] = useState("");

  useEffect(() => {
    api.projects()
      .then((list) => {
        const names = list.map((p: any) => p.name ?? String(p));
        setProjects(names);
        if (names.length) setProject(names[0]);
      })
      .catch((e) => setError(e.message));
  }, []);

  function reset() {
    setDiag(null); setRep(null); setApplied(false); setSimStatus(""); setError("");
  }

  async function run(label: string, fn: () => Promise<void>) {
    setBusy(label); setError("");
    try { await fn(); } catch (e: any) { setError(e.message); }
    setBusy("");
  }

  const analyze = () => run("Analyzing... this can take a few minutes.", async () => {
    reset();
    setDiag(await api.debugAnalyze(project));
  });

  const findRepair = () => run("Searching for a verified repair... this can take a few minutes.", async () => {
    setRep(null); setApplied(false); setSimStatus("");
    setRep(await api.debugRepair(project, false));
  });

  const apply = () => run("Applying repair...", async () => {
    const fix = rep?.fix;
    if (!fix) return;
    const path = `src/${fix.file}`;
    const { content } = await api.readFile(project, path);
    const lines = content.split("\n");
    const i = fix.line - 1;
    if (!lines[i] || lines[i].trim() !== fix.buggy_line.trim())
      throw new Error("The file changed after the repair was found. Find the repair again.");
    const indent = lines[i].match(/^\s*/)![0];
    try { await api.saveFile(project, path + ".bak", content); } catch { /* backup is optional */ }
    lines[i] = indent + fix.fixed_line.trim();
    await api.saveFile(project, path, lines.join("\n"));
    setApplied(true);
    setSimStatus((await api.simulate(project)).status);
  });

  const rerun = () => run("Running simulation...", async () => {
    setSimStatus((await api.simulate(project)).status);
  });

  return (
    <>
      <h1>AI Debugger</h1>

      <Panel title="Project">
        <div className="row">
          <select value={project} onChange={(e) => { setProject(e.target.value); reset(); }}>
            {projects.map((p) => <option key={p}>{p}</option>)}
          </select>
          <button disabled={!project || !!busy} onClick={analyze}>Analyze failure</button>
          <button disabled={!project || !!busy} onClick={findRepair}>Find verified repair</button>
        </div>
        {busy && <p className="muted">{busy}</p>}
        {error && <p className="err">{error}</p>}
      </Panel>

      {diag && (
        <>
          <Panel title="Detected issue">
            <b className="err">{diag.diagnosis.problem}</b>
          </Panel>
          <Panel title="AI diagnosis">
            <p>{diag.diagnosis.reason}</p>
            {diag.warning && <p className="muted">{diag.warning}</p>}
            <p className="muted">The diagnosis is a hint from a small AI model. A verified repair is checked by the simulator.</p>
          </Panel>
        </>
      )}

      {rep && (
        <Panel title="Suggested RTL repair">
          {rep.fix ? (
            <>
              <p>
                <b>Verified.</b> The simulation passes with this change. Found by{" "}
                {rep.method === "ai" ? "the AI model" : "trying small changes"} in{" "}
                <code>{rep.fix.file}</code>, line {rep.fix.line}.
              </p>
              <div className="diff">
                <pre className="del">{rep.fix.buggy_line}</pre>
                <pre className="add">{rep.fix.fixed_line}</pre>
              </div>
              <div className="row">
                <button disabled={applied || !!busy} onClick={apply}>Apply repair</button>
                <button disabled={!!busy} onClick={() => { setRep(null); setApplied(false); setSimStatus(""); }}>Reject</button>
                <button disabled={!!busy} onClick={rerun}>Re-run verification</button>
              </div>
              {applied && <p>Repair applied to <code>src/{rep.fix.file}</code>.</p>}
              {simStatus && <p>Simulation result: <b>{simStatus}</b></p>}
            </>
          ) : (
            <p>No verified repair was found. The bug may need a change that Veltrix cannot guess yet.</p>
          )}
        </Panel>
      )}
    </>
  );
}