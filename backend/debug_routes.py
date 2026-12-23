import subprocess
from pathlib import Path
from fastapi import APIRouter

router = APIRouter()

def clean(text):
    return text.replace("```systemverilog", "").replace("```verilog", "").replace("```", "").strip()

@router.post("/api/debug/{name}")
def debug(name: str):
    base = Path("projects") / name
    rtl_file = base / "up_counter.v"
    tb_file = base / "tb" / "up_counter_tb.sv"

    # 1. Run the simulation
    c = subprocess.run(
        ["iverilog", "-g2012", "-o", "sim", str(rtl_file), str(tb_file)],
        capture_output=True, text=True, cwd=base
    )
    if c.returncode == 0:
        r = subprocess.run(["vvp", "sim"], capture_output=True, text=True, cwd=base)
        return {"status": "ok", "log": r.stdout}

    error = c.stderr

    # 2. Ask the AI to fix the testbench
    prompt = f"""A Verilog testbench failed to compile.

RTL:
{rtl_file.read_text()}

Testbench:
{tb_file.read_text()}

Error:
{error}

Fix the testbench. Do not change the RTL.
Output the full fixed testbench. Code only."""

    fixed = clean(ask_ai(prompt))   # your existing AI function

    return {"status": "compile_error", "error": error, "fixed_tb": fixed}
