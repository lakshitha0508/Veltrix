import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api import projects, ai, simulation, reports, rtl, verification, debug

app = FastAPI(title="VELTRIX API")
app.add_middleware(CORSMiddleware,
    allow_origins=os.getenv("VELTRIX_CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"], allow_headers=["*"])
for m in (projects, ai, simulation, reports, rtl, verification, debug):
    app.include_router(m.router)

@app.get("/api/health")
def health():
    import shutil
    return {"ok": True, "iverilog": bool(shutil.which("iverilog")), "verilator": bool(shutil.which("verilator"))}
