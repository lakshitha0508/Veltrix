import json, re, shutil, subprocess, time
from utils.paths import project_dir

def last_result(name: str) -> dict | None:
    f = project_dir(name) / "simulation" / "last_result.json"
    return json.loads(f.read_text()) if f.is_file() else None

def run(name: str) -> dict:
    p = project_dir(name)
    if not p.is_dir():
        raise FileNotFoundError("Project not found.")
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        return {"status": "TOOL_UNAVAILABLE", "message": "iverilog/vvp not found on PATH.",
                "tests": 0, "passed": 0, "failed": 0, "stdout": "", "stderr": "", "exit_code": None}
    srcs = [str(f.relative_to(p)) for d in ("src", "tb") for f in sorted((p / d).iterdir()) if f.suffix in (".sv", ".v")]
    t0 = time.time()
    try:
        c = subprocess.run(["iverilog", "-g2012", "-o", "simulation/sim.vvp", *srcs],
                           cwd=p, capture_output=True, text=True, timeout=60)
        if c.returncode != 0:
            return {"status": "COMPILE_ERROR", "tests": 0, "passed": 0, "failed": 0,
                    "stdout": c.stdout, "stderr": c.stderr, "exit_code": c.returncode}
        r = subprocess.run(["vvp", "simulation/sim.vvp"], cwd=p, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "tests": 0, "passed": 0, "failed": 0, "stdout": "", "stderr": "Timed out", "exit_code": None}
    lines = r.stdout.splitlines()
    # Accepts "[PASS] name" (Veltrix v2 style) and "PASS: name" (V1 style)
    rx = re.compile(r"^\[?(PASS|FAIL)\]?:?\s*(.*)$")
    results = [{"name": m.group(2), "passed": m.group(1) == "PASS"}
               for m in (rx.match(l) for l in lines) if m]
    failed = sum(not x["passed"] for x in results)
    return {"status": "PASS" if r.returncode == 0 and results and not failed and "VELTRIX_STATUS: FAIL" not in r.stdout else "FAIL",
            "tests": len(results), "passed": len(results) - failed, "failed": failed, "results": results,
            "runtime_s": round(time.time() - t0, 2), "stdout": r.stdout, "stderr": r.stderr, "exit_code": r.returncode}
