import { ReactNode } from "react";
export const Panel = ({ title, children, right }: { title: string; children: ReactNode; right?: ReactNode }) => (
  <section className="panel"><header><span>{title}</span>{right}</header><div className="body">{children}</div></section>);
export const Stat = ({ label, value, tone }: { label: string; value: string; tone?: "ok" | "warn" | "err" }) => (
  <div className="stat"><div className="k">{label}</div><div className={"v " + (tone ?? "")}>{value}</div></div>);
export const Sample = () => <span className="sample">sample data</span>;
