import { createContext, useContext, useState, ReactNode } from "react";
import type { SimResult } from "../types";
interface Ctx { project: string; setProject: (p: string) => void; sim: SimResult | null; setSim: (s: SimResult | null) => void }
const C = createContext<Ctx>(null!);
export function ProjectProvider({ children }: { children: ReactNode }) {
  const [project, setP] = useState(localStorage.getItem("veltrix.project") ?? "");
  const [sim, setSim] = useState<SimResult | null>(null);
  const setProject = (p: string) => { localStorage.setItem("veltrix.project", p); setP(p); setSim(null); };
  return <C.Provider value={{ project, setProject, sim, setSim }}>{children}</C.Provider>;
}
export const useProject = () => useContext(C);
