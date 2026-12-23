import { useEffect, useState } from "react";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";
export default function Reports() {
  const { project, sim } = useProject();
  const [files, setFiles] = useState<string[]>([]);
  const [who, setWho] = useState({ prep: "", rev: "", app: "" });
  useEffect(() => { if (project) api.files(project).then(setFiles).catch(() => setFiles([])); }, [project]);
  const now = new Date();
  const ymd = now.toISOString().slice(0, 10);
  const docId = `VLX-VR-${(project || "NONE").toUpperCase()}-${ymd.replace(/-/g, "")}`;
  const ran = !!sim && sim.status !== "TOOL_UNAVAILABLE";
  const pass = ran && sim!.status === "PASS";
  const failed = (sim?.results ?? []).filter(t => !t.passed);
  const disposition = !ran ? "NOT VERIFIED (no simulation on record)" : pass ? "VERIFIED - all test cases passed" : "NOT VERIFIED - open failures";
  const report = { doc_id: docId, revision: "A", project: project || null, simulation: sim ? { status: sim.status, tests: sim.tests, passed: sim.passed, failed: sim.failed } : "not run", generated: now.toISOString() };
  const json = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: "application/json" })); a.download = `${docId}.json`; a.click(); };
  const T = ({ rows }: { rows: [string, string][] }) => <table className="kv"><tbody>{rows.map(([k, v]) => <tr key={k}><th>{k}</th><td>{v}</td></tr>)}</tbody></table>;
  return (<>
    <div className="noprint"><h1>Reports</h1>
      <div className="row"><button className="primary" onClick={() => window.print()}>Export PDF</button><button onClick={json}>Export JSON</button></div>
      <p className="muted">Export PDF opens the print window: set the destination to "Save as PDF". Fill in the sign-off names below before exporting.</p></div>
    <article className="report">
      <header className="tblock">
        <div className="tt"><div className="co">VELTRIX</div><div className="dt">Engineering Verification Report</div></div>
        <T rows={[["Document ID", docId], ["Revision", "A (auto-generated draft)"], ["Date", ymd], ["Classification", "Internal"]]} />
      </header>
      <h3>1. Purpose and scope</h3>
      <p>This report records the RTL simulation verification of the design under test listed in section 2, as executed by the VELTRIX verification environment.</p>
      <h3>2. Design under test</h3>
      <T rows={[["Project", project || "none"], ["Language", "SystemVerilog / Verilog"]]} />
      <table className="grid"><thead><tr><th>File</th><th>Role</th></tr></thead><tbody>
        {files.filter(f => /\.(sv|v|vh)$/.test(f)).map(f => <tr key={f}><td>{f}</td><td>{f.startsWith("tb/") ? "Testbench" : "RTL source"}</td></tr>)}
        {files.length === 0 && <tr><td colSpan={2}>No files found</td></tr>}</tbody></table>
      <h3>3. Verification environment</h3>
      <T rows={[["Simulator", "Icarus Verilog (iverilog / vvp)"], ["Compile options", "-g2012"], ["Method", "Directed, self-checking testbench"], ["Run time", sim?.runtime_s != null ? `${sim.runtime_s} s` : "-"]]} />
      <h3>4. Results summary</h3>
      <T rows={[["Overall result", ran ? sim!.status : "NOT RUN"], ["Test cases", ran ? String(sim!.tests) : "-"], ["Passed", ran ? String(sim!.passed) : "-"], ["Failed", ran ? String(sim!.failed) : "-"], ["Functional coverage", "Not measured"], ["Assertions", "Not measured"]]} />
      <h3>5. Test case results</h3>
      <table className="grid"><thead><tr><th>ID</th><th>Description</th><th>Result</th></tr></thead><tbody>
        {(sim?.results ?? []).map((t, i) => <tr key={i}><td>TC-{String(i + 1).padStart(2, "0")}</td><td>{t.name}</td><td>{t.passed ? "PASS" : "FAIL"}</td></tr>)}
        {!(sim?.results?.length) && <tr><td colSpan={3}>No results recorded</td></tr>}</tbody></table>
      <h3>6. Failures and analysis</h3>
      {failed.length ? <ul>{failed.map((t, i) => <li key={i}>{t.name}</li>)}</ul> : <p>No failures recorded.</p>}
      <p>Automated AI diagnosis: not available in this release.</p>
      <h3>7. Conclusion</h3>
      <p><b>Disposition: {disposition}</b></p>
      <table className="grid sign"><thead><tr><th>Role</th><th>Name</th><th>Signature</th><th>Date</th></tr></thead><tbody>
        {([["Prepared by", "prep"], ["Reviewed by", "rev"], ["Approved by", "app"]] as const).map(([r, k]) => <tr key={k}><td>{r}</td><td><input value={who[k]} onChange={e => setWho({ ...who, [k]: e.target.value })} /></td><td></td><td></td></tr>)}</tbody></table>
      <h3>Appendix A. Simulator log</h3>
      <pre>{ran ? (sim!.stdout || "(no output)") + (sim!.stderr ? "\n" + sim!.stderr : "") : "(no simulation on record)"}</pre>
      <h3>Revision history</h3>
      <table className="grid"><thead><tr><th>Rev</th><th>Date</th><th>Description</th></tr></thead><tbody><tr><td>A</td><td>{ymd}</td><td>Initial automated issue</td></tr></tbody></table>
    </article></>);
}
