# Veltrix V1 — AI-Assisted RTL Prototype

Veltrix V1 demonstrates:
User requirement -> RTL generation -> testbench generation -> simulation -> PASS/FAIL report.

The first version includes a deterministic ALU generator so the prototype works without an AI API.
An AI backend can be connected in the next step.

## Requirements
- Python 3
- Icarus Verilog (`iverilog`)
- VS Code

## Quick start
```bash
python3 veltrix.py
```

Enter:
```text
Design a 4-bit ALU supporting addition, subtraction, AND and OR
```

Veltrix creates:
```text
workspace/
  rtl/alu.v
  tb/alu_tb.v
  results/simulation.log
  results/report.json
```
