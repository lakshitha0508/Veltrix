from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/verification", tags=["verification"])

class GenerateBody(BaseModel):
    project: str

@router.post("/generate")
def generate(b: GenerateBody):
    # Planned for Phase 6 (AI-assisted testbench generation). Not implemented:
    # returning a real "not yet available" response rather than fabricated output.
    raise HTTPException(501, "Testbench generation is planned for Phase 6 and is not implemented yet.")
