import json, time
from utils.paths import project_dir
from services import simulation_service as ss
from services.project_service import tree

def build(name: str) -> dict:
    p = project_dir(name)
    if not p.is_dir():
        raise FileNotFoundError("Project not found.")
    meta_f = p / ".veltrix" / "project.json"
    meta = json.loads(meta_f.read_text()) if meta_f.is_file() else {}
    sim = ss.last_result(name)
    files = tree(name)
    ran = sim is not None
    passed_all = ran and sim["status"] == "PASS"
    now = time.time()
    return {
        "doc_id": f"VLX-VR-{name.upper()}-{time.strftime('%Y%m%d', time.gmtime(now))}",
        "revision": "A",
        "project": name,
        "rtl_files": [f for f in files if f.startswith("src/")],
        "tb_files": [f for f in files if f.startswith("tb/")],
        "simulator": "Icarus Verilog (iverilog / vvp)",
        "simulation": sim,
        "disposition": "NOT VERIFIED (no simulation on record)" if not ran
                       else ("VERIFIED - all test cases passed" if passed_all else "NOT VERIFIED - open failures"),
        "ai_diagnosis": "not available in this release",
        "coverage": "not measured",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        "project_meta": meta,
    }
