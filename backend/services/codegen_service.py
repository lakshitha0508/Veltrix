"""AI code generation for projects: RTL, testbench and fixes.
AI output is treated as untrusted text: it is only ever saved as a source file and
compiled by the simulator. Dangerous constructs are rejected before saving."""
import re
from services.ai_service import get_provider, AIError
from services import project_service as ps

BLOCKED = ["$system", "$fopen", "$fwrite", "$fdisplay", "$fscanf", "$readmem", "$writemem", "`include"]
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,40}$")
WATCHDOG = ("    // Veltrix watchdog: stops runaway simulations\n"
            "    initial begin #1000000; $display(\"FAIL: watchdog timeout - testbench did not finish\"); $finish; end\n")

TB_RULES = (
    "\nTestbench rules (very important):\n"
    "- Put the clock line (always #5 clk = ~clk;) OUTSIDE every initial block.\n"
    "- Put all test steps and $display lines inside one initial begin ... end block.\n"
    "- Set clk = 0 at the start of the initial block.\n"
    "- Only read the outputs of the design. Never assign to them.\n"
    "- Before each check, wait with: @(posedge clk); #1\n"
    "- Check with: if (out !== expected) $display(\"FAIL: ...\"); else $display(\"PASS: ...\");\n"
    "- Never print PASS without comparing a value.\n"
)


def check_tb(code: str, rtl: str):
    """Look for common AI mistakes. Return a short problem text, or None if fine."""
    clean = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    clean = re.sub(r"//[^\n]*|\"[^\"\n]*\"", "", clean)
    # 1. The testbench must not assign to the design outputs
    for m in re.finditer(r"\boutput\b\s+(?:reg\s+|wire\s+)?(?:\[[^\]]+\]\s*)?(\w+)", rtl):
        n = m.group(1)
        if re.search(r"(?<![\w.])" + re.escape(n) + r"\s*<?=(?!=)", clean):
            return f"The testbench assigns to the design output '{n}'. Only read outputs."
    # 2. An 'always' block must not be inside an initial block
    in_init, pending, depth, start = False, False, 0, 0
    for t in re.findall(r"\b(initial|always|begin|end)\b", clean):
        if t == "initial":
            pending = True
        elif t == "begin":
            depth += 1
            if pending:
                in_init, start, pending = True, depth, False
        elif t == "end":
            if in_init and depth == start:
                in_init = False
            depth -= 1
        elif t == "always" and in_init:
            return "An 'always' block is inside an initial block. Move it outside."
    return None

def extract_code(text: str) -> str:
    m = re.search(r"```[A-Za-z]*\s*\n(.*?)```", text, re.S)
    code = (m.group(1) if m else text).strip()
    if not re.search(r"\bmodule\b", code) or "endmodule" not in code:
        raise AIError("AI reply did not contain a Verilog module.")
    for b in BLOCKED:
        if b in code:
            raise AIError(f"AI code rejected for safety: it contains {b}")
    return code

def module_name(code: str) -> str:
    m = re.search(r"\bmodule\s+([A-Za-z_]\w*)", code)
    name = m.group(1) if m else "design"
    return name if NAME_RE.match(name) else "design"

def _ask(prompt: str) -> str:
    return get_provider().complete(prompt)

def _add_watchdog(code: str) -> str:
    if "watchdog" in code:
        return code
    i = code.rfind("endmodule")
    return code[:i] + WATCHDOG + code[i:]

def make_rtl(project: str, spec: str) -> dict:
    prompt = (
        "You are an experienced RTL design engineer. Write Verilog for this specification:\n"
        f"{spec}\n\nRules:\n- One module only. No testbench.\n"
        "- Use Verilog-2001 style. Use 'reg' for signals assigned inside always blocks and 'assign' for wires.\n"
        "- If the design is sequential, use ports clk and rst_n (active-low asynchronous reset).\n"
        "- Output only the code inside one ```verilog block."
    )
    code = extract_code(_ask(prompt))
    name = module_name(code)
    path = f"src/{name}.sv"
    ps.write(project, path, code + "\n")
    return {"path": path, "module_name": name, "code": code}


def make_testbench(project: str, spec: str, rtl_path: str) -> dict:
    if not rtl_path.startswith("src/"):
        raise ValueError("rtl_path must be inside src/")
    rtl = ps.read(project, rtl_path)
    name = module_name(rtl)
    prompt = (
        "You are a verification engineer. Write a self-checking Verilog testbench for this module.\n"
        f"Specification: {spec}\n\nModule under test:\n```verilog\n{rtl}\n```\n\n"
        f"Rules:\n- Name the testbench module {name}_tb and instantiate {name} by port name.\n"
        "- Drive inputs with 'reg' and observe outputs with 'wire'.\n"
        "- If there is a clock, generate it with always #5 clk = ~clk;\n"
        "- Make at least 5 checks. For every check print exactly one line using $display.\n"
        "- End the test with $finish.\n"
        + TB_RULES +
        "- Output only the code inside one ```verilog block."
    )
    code = extract_code(_ask(prompt))
    problem = check_tb(code, rtl)
    if problem:
        # ask the AI one more time, and tell it what was wrong
        code = extract_code(_ask(
            prompt + f"\n\nYour last answer had this problem: {problem}\n"
            "Write the complete testbench again and fix it."
        ))
    if not re.search(r"\b" + re.escape(name) + r"\s*(#\s*\([^)]*\)\s*)?\w+\s*\(", code):
        raise AIError("Testbench does not instantiate the design module.")
    code = _add_watchdog(code)
    path = f"tb/{name}_tb.sv"
    ps.write(project, path, code + "\n")
    return {"path": path, "module_name": name, "code": code}
    

def fix(project: str, spec: str, target: str, errors: str, rtl_path: str, tb_path: str) -> dict:
    if target not in ("rtl", "tb"):
        raise ValueError("target must be 'rtl' or 'tb'")
    if not rtl_path.startswith("src/") or (tb_path and not tb_path.startswith("tb/")):
        raise ValueError("bad file path")
    rtl = ps.read(project, rtl_path)
    tb = ps.read(project, tb_path) if tb_path else ""
    what = "design (RTL)" if target == "rtl" else "testbench"
    prompt = (
        f"A Verilog {what} has a problem. Fix it.\nSpecification: {spec}\n\n"
        f"RTL:\n```verilog\n{rtl}\n```\n\nTestbench:\n```verilog\n{tb}\n```\n\n"
        f"Simulator output:\n{errors[:3000]}\n\n"
        f"Return the complete corrected {what} only, in one ```verilog block. "
        "Keep the same module name. Use 'reg' for signals assigned in always/initial blocks and 'assign' for wires. "
        "Testbench checks must print lines starting with PASS: or FAIL:."
        + (TB_RULES if target == "tb" else "")
    )
    code = extract_code(_ask(prompt))
    path = rtl_path if target == "rtl" else tb_path
    if target == "rtl" and module_name(code) != module_name(rtl):
        raise AIError("AI changed the module name while fixing.")
    if target == "tb":
        code = _add_watchdog(code)
    ps.write(project, path, code + "\n")
    return {"path": path, "target": target, "code": code}
