import { useState } from "react";
import { Panel } from "../components/Bits";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";

const EX: Record<string, string> = {
  FIFO: "Design a synchronous FIFO, 8-bit data, depth 16, with full and empty flags.",
  UART: "Design an 8-bit UART transmitter with start bit, 8 data bits and stop bit.",
  Counter: "Design a 4-bit up counter with synchronous enable and active-low reset.",
  Arbiter: "Design a 4-requester round-robin arbiter.",
  ALU: "Design a 4-bit ALU supporting add, subtract, and, or.",
  Traffic: "Design a 4-way traffic light controller (north/south and east/west) with green, yellow and all-red phases.",
};
const MAX_FIXES = 3;

export default function AIDesign() {
  const { project, setSim } = useProject();
  const [text, setText] = useState(EX.Counter);
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState<{ t: string; k: "info" | "ok" | "err" }[]>([]);
  const add = (t: string, k: "info" | "ok" | "err" = "info") => setLog(l => [...l, { t, k }]);

  const run = async () => {
    setBusy(true); setLog([]);
    try {
      add("Asking the AI to write the RTL… (can take a few minutes on a laptop)");
      const rtl = await api.aiRtl(project, text);
      add(`Saved ${rtl.path}`, "ok");
      add("Asking the AI to write the testbench…");
      const tb = await api.aiTestbench(project, text, rtl.path);
      add(`Saved ${tb.path}`, "ok");
      for (let attempt = 0; attempt <= MAX_FIXES; attempt++) {
        add("Running the simulator…");
        const sim = await api.simulate(project);
        setSim(sim);
        if (sim.status === "TOOL_UNAVAILABLE") { add(sim.message ?? "Simulator not found", "err"); break; }
        add(`Simulator result: ${sim.status} (${sim.passed}/${sim.tests} tests passed)`, sim.status === "PASS" ? "ok" : "err");
        if (sim.status === "PASS") { add("Verified. Open RTL Studio to read the code the AI wrote.", "ok"); break; }
        if (attempt === MAX_FIXES) { add(`Stopped after ${MAX_FIXES} fix attempts. Open RTL Studio to look at the code.`, "err"); break; }
        const err = sim.stderr || "", out = sim.stdout || "";
        let target: "rtl" | "tb" = "rtl";
        if (sim.status === "COMPILE_ERROR" && /tb\//.test(err)) target = "tb";
        else if (sim.tests === 0 || out.includes("watchdog timeout")) target = "tb";
        const errors = sim.status === "COMPILE_ERROR" ? err : out + "\n" + err;
        add(`Asking the AI to fix the ${target === "rtl" ? "design" : "testbench"} (attempt ${attempt + 1} of ${MAX_FIXES})…`);
        await api.aiFix(project, text, target, errors, rtl.path, tb.path);
        add("Fix saved.", "ok");
      }
    } catch (e) { add((e as Error).message, "err"); }
    setBusy(false);
  };

  return (<>
    <h1>AI Design</h1>
    {!project && <p className="err">Create or select a project first (Projects page).</p>}
    <Panel title="Hardware specification" right={<div className="chips">{Object.keys(EX).map(k => <button key={k} onClick={() => setText(EX[k])}>{k}</button>)}</div>}>
      <textarea value={text} onChange={e => setText(e.target.value)} rows={5} />
      <div className="row">
        <button className="primary" onClick={run} disabled={busy || !project}>{busy ? "Working…" : "Write RTL + testbench and verify"}</button>
      </div>
      <p className="muted">The AI writes the design and the testbench. The real simulator then checks them. If it fails, the AI gets the error and tries to fix it, up to {MAX_FIXES} times. Files are saved in the selected project (project: {project || "none"}); files with the same name are replaced.</p>
    </Panel>
    {log.length > 0 && <Panel title="Progress"><div className="term" style={{ height: "auto", minHeight: 80 }}>
      {log.map((l, i) => <div key={i} className={l.k === "ok" ? "ok" : l.k === "err" ? "err" : ""}>{l.t}</div>)}</div></Panel>}
  </>);
}
