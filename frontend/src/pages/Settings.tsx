import { Panel } from "../components/Bits";
export default function Settings() {
  return (<><h1>Settings</h1><Panel title="Connections"><p>API: <code>{import.meta.env.VITE_API_URL ?? "http://localhost:8000"}</code> (set VITE_API_URL)</p>
    <p className="muted">Ollama URL and model are set in backend/.env (OLLAMA_URL, OLLAMA_MODEL).</p></Panel></>);
}
