import type { Project, SimResult } from "../types";
const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
  return r.json();
}

export type Diagnosis = { problem: string; reason: string };
export type AnalyzeResult = { project: string; status: string; diagnosis: Diagnosis; warning: string | null };
export type RepairFix = { file: string; line: number; buggy_line: string; fixed_line: string; reason: string };
export type RepairResult = {
  project: string;
  status: "verified" | "not_verified";
  method: "ai" | "search" | null;
  fix: RepairFix | null;
  applied: boolean;
};

export const api = {
  health: () => call<{ ok: boolean; iverilog: boolean; verilator: boolean }>("/api/health"),
  projects: () => call<Project[]>("/api/projects"),
  createProject: (name: string, template = "uart") => call<Project>("/api/projects", { method: "POST", body: JSON.stringify({ name, template }) }),
  files: (p: string) => call<string[]>(`/api/projects/${p}/files`),
  readFile: (p: string, path: string) => call<{ content: string }>(`/api/projects/${p}/file?path=${encodeURIComponent(path)}`),
  saveFile: (p: string, path: string, content: string) => call(`/api/projects/${p}/file`, { method: "PUT", body: JSON.stringify({ path, content }) }),
  newFile: (p: string, path: string) => call<{ created: string }>(`/api/projects/${p}/file`, { method: "POST", body: JSON.stringify({ path }) }),
  deleteFile: (p: string, path: string) => call<{ deleted: string }>(`/api/projects/${p}/file?path=${encodeURIComponent(path)}`, { method: "DELETE" }),
  simulate: (project: string) => call<SimResult>("/api/simulation/run", { method: "POST", body: JSON.stringify({ project }) }),
  debugAnalyze: (project: string) => call<AnalyzeResult>("/api/debug/analyze", { method: "POST", body: JSON.stringify({ project }) }),
  debugRepair: (project: string, apply: boolean) => call<RepairResult>("/api/debug/repair", { method: "POST", body: JSON.stringify({ project, apply }) }),
  aiRtl: (project: string, spec: string) => call<{ path: string; module_name: string; code: string }>("/api/ai/rtl", { method: "POST", body: JSON.stringify({ project, spec }) }),
  aiTestbench: (project: string, spec: string, rtl_path: string) => call<{ path: string; module_name: string; code: string }>("/api/ai/testbench", { method: "POST", body: JSON.stringify({ project, spec, rtl_path }) }),
  aiFix: (project: string, spec: string, target: "rtl" | "tb", errors: string, rtl_path: string, tb_path: string) => call<{ path: string; target: string; code: string }>("/api/ai/fix", { method: "POST", body: JSON.stringify({ project, spec, target, errors, rtl_path, tb_path }) }),
  spec: (text: string) => call<{ module_name: string; architecture: string; rtl: string; verification_plan: string[] }>("/api/ai/specification", { method: "POST", body: JSON.stringify({ text }) }),
};
