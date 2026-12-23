import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";

// Very small formatter: fixes indentation from begin/end, case/endcase,
// module/endmodule nesting. Not a full SystemVerilog formatter.
function basicFormat(src: string): string {
  const OPEN = /\b(module|begin|case|function|task)\b(?!.*\bend\1\b)/;
  const openKw = ["module", "begin", "case", "function", "task"];
  const closeKw = ["endmodule", "end", "endcase", "endfunction", "endtask"];
  let depth = 0;
  return src.split("\n").map(line => {
    const t = line.trim();
    if (!t) return "";
    const startsClose = closeKw.some(k => t === k || t.startsWith(k + " ") || t.startsWith(k + ";") || t.startsWith(k + ":"));
    if (startsClose) depth = Math.max(0, depth - 1);
    const out = "    ".repeat(depth) + t;
    const opensHere = openKw.some(k => new RegExp(`(^|[^a-zA-Z_])${k}\\b`).test(t)) &&
      !closeKw.some(k => t.startsWith(k));
    const endsSameLine = /\bend\w*\s*$/.test(t) && !/^end/.test(t);
    if (opensHere && !endsSameLine) depth += 1;
    return out;
  }).join("\n");
}

export default function RTLStudio() {
  const { project, setSim } = useProject();
  const [files, setFiles] = useState<string[]>([]);
  const [file, setFile] = useState("");
  const [code, setCode] = useState("");
  const [dirty, setDirty] = useState(false);
  const [log, setLog] = useState<string[]>(["[INFO] VELTRIX terminal ready"]);
  const say = (...l: string[]) => setLog(x => [...x, ...l]);

  const refresh = () => project ? api.files(project).then(setFiles).catch(e => say("[ERROR] " + e.message)) : Promise.resolve();
  const open = async (f: string) => { setFile(f); setCode((await api.readFile(project, f)).content); setDirty(false); };
  useEffect(() => { if (project) refresh().then(() => {}); setFile(""); setCode(""); }, [project]);
  useEffect(() => { if (!file && files[0]) open(files[0]); }, [files]);

  const save = async (silent = false) => {
    if (!file) return;
    await api.saveFile(project, file, code);
    setDirty(false);
    if (!silent) say(`[INFO] Saved ${file}`);
  };

  const newFile = async () => {
    const sub = window.prompt("New file path (e.g. src/fifo.sv or tb/fifo_tb.sv)");
    if (!sub) return;
    try {
      await api.newFile(project, sub);
      say(`[INFO] Created ${sub}`);
      await refresh();
      await open(sub);
    } catch (e) { say("[ERROR] " + (e as Error).message); }
  };

  const del = async (f: string) => {
    if (!window.confirm(`Delete ${f}? This cannot be undone.`)) return;
    try {
      await api.deleteFile(project, f);
      say(`[INFO] Deleted ${f}`);
      if (f === file) { setFile(""); setCode(""); }
      await refresh();
    } catch (e) { say("[ERROR] " + (e as Error).message); }
  };

  const format = () => { setCode(c => basicFormat(c)); setDirty(true); say("[INFO] Applied basic indentation formatting (not a full SV formatter)"); };

  const sim = async () => {
    if (dirty) await save(true);
    say("[INFO] Compiling and running testbench…");
    try {
      const r = await api.simulate(project);
      setSim(r);
      if (r.status === "TOOL_UNAVAILABLE") say("[ERROR] " + r.message);
      else {
        if (r.stderr) say(...r.stderr.split("\n").filter(Boolean).map(l => "[WARN] " + l));
        say(...r.stdout.split("\n").filter(Boolean), `[${r.status === "PASS" ? "PASS" : "FAIL"}] ${r.status}`);
      }
    } catch (e) { say("[ERROR] " + (e as Error).message); }
  };

  if (!project) return <><h1>RTL Studio</h1><p className="muted">Create or select a project first.</p></>;

  return (
    <div className="studio">
      <aside className="tree">
        <div className="k row" style={{ justifyContent: "space-between" }}>
          <span>{project}</span>
          <button onClick={newFile} title="New file">+ New</button>
        </div>
        {files.map(f => (
          <div key={f} className={"file " + (f === file ? "sel" : "")}>
            <span onClick={() => open(f)} style={{ flex: 1 }}>{f}{f === file && dirty ? " *" : ""}</span>
            <span className="del-x" title="Delete file" onClick={() => del(f)}>×</span>
          </div>
        ))}
        {files.length === 0 && <p className="muted">No files. Click + New.</p>}
      </aside>
      <div className="ed">
        <div className="toolbar">
          <button onClick={() => save()} disabled={!file}>Save</button>
          <button onClick={format} disabled={!file} title="Basic re-indent only">Format</button>
          <button disabled title="Phase 7">Generate RTL</button>
          <button disabled title="Phase 5">Analyze RTL</button>
          <button className="primary" onClick={sim}>Run simulation</button>
        </div>
        <Editor height="52vh" theme="vs-dark" language="systemverilog" path={file || "untitled.sv"} value={code}
          onChange={v => { setCode(v ?? ""); setDirty(true); }}
          options={{ minimap: { enabled: false }, fontSize: 13, fontFamily: "IBM Plex Mono", readOnly: !file }} />
        <div className="term">
          <div className="k">VELTRIX TERMINAL</div>
          {log.map((l, i) => <div key={i} className={l.startsWith("[PASS]") ? "ok" : l.startsWith("[FAIL]") || l.startsWith("[ERROR]") ? "err" : ""}>{l}</div>)}
        </div>
      </div>
    </div>
  );
}
