import os, re
from pathlib import Path

WORKSPACE = Path(os.getenv("VELTRIX_WORKSPACE", "./workspace")).resolve()
NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALLOWED_EXT = {".sv", ".v", ".vh", ".md", ".json", ".txt"}

def project_dir(name: str) -> Path:
    if not NAME_RE.match(name):
        raise ValueError("Project name: letters, digits, _ and - only (max 64).")
    p = (WORKSPACE / name).resolve()
    if not p.is_relative_to(WORKSPACE):
        raise ValueError("Path escapes workspace.")
    return p

def safe_file(name: str, rel: str) -> Path:
    base = project_dir(name)
    f = (base / rel).resolve()
    if not f.is_relative_to(base) or f.suffix not in ALLOWED_EXT or ".veltrix" in f.parts:
        raise ValueError("File path not allowed.")
    return f
