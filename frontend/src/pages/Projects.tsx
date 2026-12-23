import { useEffect, useState } from "react";
import { Panel } from "../components/Bits";
import { api } from "../services/api";
import { useProject } from "../hooks/useProject";
import type { Project } from "../types";
export default function Projects() {
  const { project, setProject } = useProject();
  const [list, setList] = useState<Project[]>([]);
  const [name, setName] = useState("UART_CONTROLLER");
  const [tpl, setTpl] = useState("uart");
  const [err, setErr] = useState("");
  const load = () => api.projects().then(setList).catch(e => setErr(e.message));
  useEffect(() => { load(); }, []);
  const create = async () => { setErr(""); try { await api.createProject(name, tpl); setProject(name); load(); } catch (e) { setErr((e as Error).message); } };
  return (<><h1>Projects</h1>
    <Panel title="New project"><div className="row"><input value={name} onChange={e => setName(e.target.value)} /><select value={tpl} onChange={e => setTpl(e.target.value)}><option value="uart">UART transmitter</option><option value="alu">4-bit ALU (from V1)</option><option value="none">Empty</option></select><button className="primary" onClick={create}>Create project</button></div>
      <p className="muted">Creates src/, tb/, simulation/, reports/ and .veltrix/ with the chosen example design and testbench.</p>{err && <p className="err">{err}</p>}</Panel>
    <Panel title="Workspace">{list.length === 0 && <span className="muted">No projects yet.</span>}
      {list.map(p => <div key={p.name} className={"file " + (p.name === project ? "sel" : "")} onClick={() => setProject(p.name)}>{p.name} <span className="muted">rtl v{p.rtl_version}</span></div>)}</Panel></>);
}
