from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.ai_service import get_provider, AIError
from services import codegen_service as cg

router = APIRouter(prefix="/api/ai", tags=["ai"])

class Spec(BaseModel):
    text: str

class RtlReq(BaseModel):
    project: str
    spec: str

class TbReq(BaseModel):
    project: str
    spec: str
    rtl_path: str

class FixReq(BaseModel):
    project: str
    spec: str
    target: str
    errors: str
    rtl_path: str
    tb_path: str = ""

def _run(fn, *a):
    try:
        return fn(*a)
    except AIError as e:
        raise HTTPException(503, str(e))
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/specification")
def specification(s: Spec):
    return _run(lambda: get_provider().design_from_spec(s.text))

@router.post("/rtl")
def rtl(b: RtlReq):
    return _run(cg.make_rtl, b.project, b.spec)

@router.post("/testbench")
def testbench(b: TbReq):
    return _run(cg.make_testbench, b.project, b.spec, b.rtl_path)

@router.post("/fix")
def fix(b: FixReq):
    return _run(cg.fix, b.project, b.spec, b.target, b.errors, b.rtl_path, b.tb_path)