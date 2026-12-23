import shutil
import subprocess
import tempfile
from pathlib import Path
import difflib
import os
import json
import re
import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import simulation_service as ss
from utils.paths import project_dir

router = APIRouter(prefix="/api/debug", tags=["debug"])

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = "qwen2.5-coder:3b"


class AnalyzeBody(BaseModel):
    project: str


class RepairBody(BaseModel):
    project: str
    apply: bool = False    

def read_folder(folder) -> str:
    if not folder.is_dir():
        return ""
    parts = []
    for f in sorted(folder.iterdir()):
        if f.suffix in (".sv", ".v"):
            parts.append(f"// FILE: {f.name}\n{f.read_text()}")
    return "\n\n".join(parts)


def load_project_files(project: str) -> dict:
    p = project_dir(project)
    if not p.is_dir():
        raise FileNotFoundError("Project not found.")
    return {"rtl": read_folder(p / "src"), "testbench": read_folder(p / "tb")}


def load_last_simulation(project: str) -> dict:
    r = ss.run(project)
    log = (r.get("stderr") or "") + "\n" + (r.get("stdout") or "")
    return {"status": r["status"], "log": log}

def ask_ollama(prompt: str, temperature: float = 0.1) -> str:
    r = requests.post(
        OLLAMA_URL.rstrip("/") + "/api/generate",
        json={"model": MODEL, "prompt": prompt, "stream": False,
              "options": {"temperature": temperature, "num_ctx": 4096}},
        timeout=300,
    )
    if r.status_code != 200:
        raise requests.RequestException(f"model=[{MODEL}] url=[{OLLAMA_URL}] -> {r.status_code}: {r.text}")
    return r.json()["response"]

def failing_lines(log: str) -> str:
    keys = ("FAIL", "error", "Error", "ERROR")
    lines = [l for l in log.splitlines() if any(k in l for k in keys)]
    return "\n".join(lines[:15]) or log[-800:]

def number_lines(code: str) -> str:
    return "\n".join(f"{i + 1}: {l}" for i, l in enumerate(code.splitlines()))

def build_prompt(rtl: str, tb: str, log: str) -> str:
    return f"""You are a Verilog debugging assistant.
A simulation failed. Find the single line in the RTL that causes the failure.

FAILED TESTS (compare Expected with Actual):
{failing_lines(log)}

RTL CODE (with line numbers):
{number_lines(rtl)[:3500]}

Task:
1. Read the failed tests. See what was expected and what the design gave.
2. Find the RTL line that produces the wrong result.
3. Give the line number, the wrong line copied from the RTL, and ONE corrected line.
4. Do not write more than one line in fixed_line.
5. fixed_line must keep the same label and form as buggy_line, and must change the code itself, not only the label.

Reply ONLY with JSON in this format:
{{"problem": "short title",
  "reason": "simple explanation",
  "line": 0,
  "buggy_line": "the wrong line from the RTL",
  "fixed_line": "the corrected line"}}"""


  


def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("no JSON in AI reply")
    return json.loads(m.group(0))

def norm(s) -> str:
    return re.sub(r"\s+", "", s or "")

def strip_num(s: str) -> str:
    return re.sub(r"^\s*\d+:\s?", "", s or "")  # remove a "13:" prefix

def split_label(s: str):
    m = re.match(r"^\s*([\w'`]+\s*:)(.*)$", s)
    return (m.group(1), m.group(2)) if m else ("", s)


def core(s: str) -> str:
    # the code only: no comment, no label like 2'b00:, no spaces
    return norm(split_label(re.sub(r"//.*", "", s))[1])

def pick_fix(rtl: str, data: dict):
    rtl_lines = rtl.splitlines()

    # take the first changed line from fixed_line
    fixed = ""
    for raw in (data.get("fixed_line") or "").splitlines():
        line = strip_num(raw)
        if line.strip() and not line.strip().startswith("//"):
            fixed = line.strip()
            break
    if not fixed:
        return None

    buggy = norm(strip_num(data.get("buggy_line")))
    try:
        asked = int(data.get("line"))
    except (TypeError, ValueError):
        asked = 0

    # 1) exact text match (if many, use the one nearest to the line number)
    same = [i for i, l in enumerate(rtl_lines) if buggy and norm(l) == buggy]
    if same:
        i = min(same, key=lambda k: abs(k + 1 - asked)) if asked else same[0]
    else:
        # 2) most similar line to the fixed line
        names = [l for l in rtl_lines if l.strip() and not l.strip().startswith("//")]
        close = difflib.get_close_matches(fixed, [l.strip() for l in names], n=1, cutoff=0.6)
        if not close:
            return None
        i = next(k for k, l in enumerate(rtl_lines) if l.strip() == close[0])

        buggy_line = rtl_lines[i].strip()
    label = split_label(buggy_line)[0]
    if label and not split_label(fixed)[0]:
        fixed = label + " " + fixed  # put the label back
    if core(buggy_line) == core(fixed):
        return None  # same code, so no real change
    return i + 1, buggy_line, fixed

def simulate_dir(p: Path) -> dict:
    srcs = [str(f.relative_to(p)) for d in ("src", "tb") if (p / d).is_dir()
            for f in sorted((p / d).iterdir()) if f.suffix in (".sv", ".v")]
    (p / "simulation").mkdir(exist_ok=True)
    try:
        c = subprocess.run(["iverilog", "-g2012", "-o", "simulation/sim.vvp", *srcs],
                           cwd=p, capture_output=True, text=True, timeout=60)
        if c.returncode != 0:
            return {"status": "COMPILE_ERROR", "log": c.stderr + c.stdout}
        r = subprocess.run(["vvp", "simulation/sim.vvp"],
                           cwd=p, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "log": "Timed out"}
    out = r.stdout
    ok = r.returncode == 0 and "PASS" in out and "FAIL" not in out
    return {"status": "PASS" if ok else "FAIL", "log": r.stderr + "\n" + out}


def locate(rtl: str, line_no: int):
    # find which file a line belongs to, and its position inside that file
    lines = rtl.splitlines()
    i = line_no - 1
    h = i
    while h >= 0 and not lines[h].startswith("// FILE: "):
        h -= 1
    if h < 0:
        return None
    return lines[h][len("// FILE: "):].strip(), i - h - 1


def patch_file(path: Path, k: int, new_line: str):
    lines = path.read_text().splitlines()
    indent = re.match(r"\s*", lines[k]).group(0)
    lines[k] = indent + new_line.strip()
    path.write_text("\n".join(lines) + "\n")

@router.post("/analyze")
def analyze(b: AnalyzeBody):
    try:
        files = load_project_files(b.project)
        sim = load_last_simulation(b.project)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))

    if sim["status"] == "PASS":
        raise HTTPException(400, "Simulation passed. Nothing to debug.")
    if sim["status"] == "TOOL_UNAVAILABLE":
        raise HTTPException(400, "iverilog/vvp not found. Cannot run simulation.")

    prompt = build_prompt(files["rtl"], files["testbench"], sim["log"])

    result = None
    last_raw = ""
    warning = None
    for _ in range(2):
        try:
            last_raw = ask_ollama(prompt)
            data = parse_json(last_raw)
        except (ValueError, json.JSONDecodeError):
            prompt += "\nYour last answer was not valid JSON. Reply with JSON only."
            continue
        except requests.RequestException as e:
            raise HTTPException(503, f"Ollama error: {e}")

        picked = pick_fix(files["rtl"], data)
        if picked:
            data["line"], data["buggy_line"], data["fixed_line"] = picked
            result = data
            warning = None
            break

        result = data
        warning = "Not verified: could not match the fix to a line in the code."
        prompt += "\nYour last answer was wrong. Copy buggy_line exactly from the RTL and write ONE different corrected line in fixed_line."

    if result is None:
        raise HTTPException(502, f"AI gave an unreadable answer. Raw reply: {last_raw[:500]}")

    return {
        "project": b.project,
        "status": "analyzed",
        "diagnosis": result,
        "warning": warning,
        "debug": {
            "sim_status": sim["status"],
            "failing": failing_lines(sim["log"]),
        },
    }

MUTATIONS = [
    (r"(?<=\s)\+(?=\s)", "-"),
    (r"(?<=\s)-(?=\s)", "+"),
    (r"(?<!&)&(?!&)", "|"),
    (r"(?<!\|)\|(?!\|)", "&"),
    (r"\^", "|"),
    (r"&&", "||"),
    (r"\|\|", "&&"),
    (r"==", "!="),
    (r"!=", "=="),
    (r"\bposedge\b", "negedge"),
    (r"\bnegedge\b", "posedge"),
]
SKIP_RE = re.compile(r"^(module|endmodule|input|output|inout|wire|reg|logic|parameter|localparam|`)\b")


def mutation_repair(root: Path, max_tests: int = 80):
    tmp = Path(tempfile.mkdtemp())
    tested = 0
    try:
        work = tmp / "p"
        shutil.copytree(root, work)
        for f in sorted((work / "src").iterdir()):
            if f.suffix not in (".sv", ".v"):
                continue
            lines = f.read_text().splitlines()
            for k, line in enumerate(lines):
                code, sep, comment = line.partition("//")
                if not code.strip() or SKIP_RE.match(code.strip()):
                    continue
                for pat, rep in MUTATIONS:
                    for m in re.finditer(pat, code):
                        if tested >= max_tests:
                            return None, tested
                        new_line = code[:m.start()] + rep + code[m.end():] + sep + comment
                        lines[k] = new_line
                        f.write_text("\n".join(lines) + "\n")
                        tested += 1
                        res = simulate_dir(work)
                        lines[k] = line  # put the old line back
                        if res["status"] == "PASS":
                            return {
                                "file": f.name,
                                "line": k + 1,
                                "buggy_line": line.strip(),
                                "fixed_line": new_line.strip(),
                                "reason": "Found by trying small changes. The simulation passes with this change.",
                            }, tested
            f.write_text("\n".join(lines) + "\n")
        return None, tested
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

@router.post("/repair")
def repair(b: RepairBody):
    try:
        files = load_project_files(b.project)
        sim = load_last_simulation(b.project)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))

    if sim["status"] == "PASS":
        raise HTTPException(400, "Simulation passed. Nothing to repair.")
    if sim["status"] == "TOOL_UNAVAILABLE":
        raise HTTPException(400, "iverilog/vvp not found. Cannot run simulation.")

    root = project_dir(b.project)
    base_prompt = build_prompt(files["rtl"], files["testbench"], sim["log"])
    prompt = base_prompt
    tried = []
    attempts = []
    winner = None

    for n, temp in enumerate([0.1], start=1):
        try:
            data = parse_json(ask_ollama(prompt, temp))
        except (ValueError, json.JSONDecodeError):
            attempts.append({"attempt": n, "result": "BAD_REPLY"})
            continue
        except requests.RequestException as e:
            raise HTTPException(503, f"Ollama error: {e}")

        picked = pick_fix(files["rtl"], data)
        where = locate(files["rtl"], picked[0]) if picked else None
        if not picked or not where:
            attempts.append({"attempt": n, "result": "NO_MATCH"})
            continue

        line_no, buggy, fixed = picked
        fname, k = where

        tmp = Path(tempfile.mkdtemp())
        try:
            work = tmp / "p"
            shutil.copytree(root, work)
            patch_file(work / "src" / fname, k, fixed)
            res = simulate_dir(work)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

        attempts.append({"attempt": n, "file": fname, "line": k + 1,
                         "buggy_line": buggy, "fixed_line": fixed,
                         "result": res["status"]})

        if res["status"] == "PASS":
            winner = {"file": fname, "line": k + 1, "buggy_line": buggy,
                      "fixed_line": fixed, "reason": data.get("reason", "")}
            break

        tried.append(f"{buggy}  ->  {fixed}")
        prompt = (base_prompt
                  + "\n\nThese fixes were tried, and the simulation still failed:\n"
                  + "\n".join(tried)
                  + "\nGive a DIFFERENT fix.\nFailed tests after the last fix:\n"
                  + failing_lines(res["log"]))

    method = "ai" if winner else None
    tested = 0
    if not winner:
        winner, tested = mutation_repair(root)
        if winner:
            method = "search"

    applied = False
    if winner and b.apply:
        target = root / "src" / winner["file"]
        shutil.copy(target, str(target) + ".bak")
        patch_file(target, winner["line"] - 1, winner["fixed_line"])
        applied = True

    return {
        "project": b.project,
        "status": "verified" if winner else "not_verified",
        "method": method,
        "fix": winner,
        "applied": applied,
        "search_tested": tested,
        "attempts": attempts,
    }