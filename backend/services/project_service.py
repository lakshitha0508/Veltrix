import json, time
from services.templates import ALU_RTL, ALU_TB
from utils.paths import WORKSPACE, project_dir, safe_file

DIRS = ["src", "tb", "simulation", "reports", ".veltrix"]

UART = """module uart_tx (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       tx_start,
    input  logic [7:0] tx_data,
    output logic       tx,
    output logic       busy
);
    typedef enum logic [1:0] {IDLE, START, DATA, STOP} state_t;
    state_t state;
    logic [2:0] idx;
    logic [7:0] sh;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= IDLE; tx <= 1'b1; busy <= 1'b0; idx <= '0; sh <= '0;
        end else case (state)
            IDLE:  begin tx <= 1'b1; busy <= 1'b0;
                     if (tx_start) begin sh <= tx_data; busy <= 1'b1; state <= START; end end
            START: begin tx <= 1'b0; idx <= '0; state <= DATA; end
            DATA:  begin tx <= sh[idx];
                     if (idx == 3'd7) state <= STOP; else idx <= idx + 3'd1; end
            STOP:  begin tx <= 1'b1; state <= IDLE; end
        endcase
    end
endmodule
"""
TB = """module uart_tx_tb;
    logic clk = 0, rst_n = 0, tx_start = 0, tx, busy;
    logic [7:0] tx_data = 8'hA5;
    uart_tx dut (.*);
    always #5 clk = ~clk;
    initial begin
        #22 rst_n = 1;
        #10 if (tx === 1'b1 && !busy) $display("[PASS] Reset behavior"); else $display("[FAIL] Reset behavior");
        @(posedge clk); tx_start = 1; @(posedge clk); tx_start = 0;
        repeat (2) @(posedge clk);
        if (busy) $display("[PASS] Start transmission"); else $display("[FAIL] Start transmission");
        repeat (20) @(posedge clk);
        if (!busy && tx === 1'b1) $display("[PASS] Idle behavior"); else $display("[FAIL] Idle behavior");
        $finish;
    end
endmodule
"""

def create(name: str, template: str = "uart") -> dict:
    p = project_dir(name)
    if p.exists():
        raise FileExistsError("Project already exists.")
    for d in DIRS:
        (p / d).mkdir(parents=True)
    meta = {"name": name, "created": time.time(), "rtl_version": 1, "tb_version": 1}
    (p / ".veltrix" / "project.json").write_text(json.dumps(meta, indent=2))
    if template == "uart":
        (p / "src" / "uart_tx.sv").write_text(UART)
        (p / "tb" / "uart_tx_tb.sv").write_text(TB)
    elif template == "alu":  # migrated from Veltrix V1
        (p / "src" / "alu.v").write_text(ALU_RTL)
        (p / "tb" / "alu_tb.v").write_text(ALU_TB)
    elif template != "none":
        raise ValueError("Unknown template.")
    return meta

def list_all() -> list:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    out = []
    for d in sorted(WORKSPACE.iterdir()):
        m = d / ".veltrix" / "project.json"
        if m.is_file():
            out.append(json.loads(m.read_text()))
    return out

def tree(name: str) -> list:
    p = project_dir(name)
    if not p.is_dir():
        raise FileNotFoundError("Project not found.")
    return sorted(str(f.relative_to(p)) for f in p.rglob("*")
                  if f.is_file() and ".veltrix" not in f.parts and f.suffix in {".sv", ".v", ".vh", ".md", ".json", ".txt", ".vcd"})

def read(name: str, rel: str) -> str:
    return safe_file(name, rel).read_text()

def write(name: str, rel: str, content: str) -> None:
    f = safe_file(name, rel)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)

def delete(name: str, rel: str) -> None:
    f = safe_file(name, rel)
    if not f.is_file():
        raise FileNotFoundError("File not found.")
    f.unlink()

def create_file(name: str, rel: str) -> None:
    f = safe_file(name, rel)
    if f.exists():
        raise FileExistsError("File already exists.")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("")
