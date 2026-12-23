import { Panel, Sample } from "../components/Bits";
import { useProject } from "../hooks/useProject";
// Replace with real VCD data in Phase 5; keep the Signal shape.
export interface Signal { name: string; bits: number[] }
const z = (n: number) => Array(n).fill(0);
const SAMPLE: Signal[] = [
  { name: "clk", bits: Array.from({ length: 40 }, (_, i) => i % 2) },
  { name: "rst_n", bits: [...z(4), ...Array(36).fill(1)] },
  { name: "tx_start", bits: [...z(6), 1, 1, ...z(32)] },
  { name: "tx", bits: [1,1,1,1,1,1,1,1,0,0,1,0,1,1,0,0,1,0,1,1,...Array(20).fill(1)] },
  { name: "busy", bits: [...z(7), ...Array(13).fill(1), ...z(20)] },
];
export function Waveform({ signals }: { signals: Signal[] }) {
  const W = 14, H = 40;
  return <div className="wave"><svg width={signals[0].bits.length * W + 90} height={signals.length * H + 10}>
    {signals.map((s, r) => <g key={s.name} transform={`translate(0,${r * H + 6})`}>
      <text x="4" y="22" className="lbl">{s.name}</text>
      <path d={s.bits.map((b, i) => `${i ? "L" : "M"}${80 + i * W},${b ? 6 : 28} L${80 + (i + 1) * W},${b ? 6 : 28}`).join(" ")} fill="none" stroke="var(--acc)" strokeWidth="1.5" /></g>)}
  </svg></div>;
}
export default function Simulation() {
  const { sim } = useProject();
  return (<><h1>Simulation</h1>
    <Panel title="Run status">{sim ? <div>Status: <b className={sim.status === "PASS" ? "ok" : "err"}>{sim.status}</b> · runtime {sim.runtime_s ?? "–"} s</div> : <span className="muted">Run a simulation from RTL Studio or Verification.</span>}</Panel>
    <Panel title="Waveform" right={<Sample />}><Waveform signals={SAMPLE} /></Panel></>);
}
