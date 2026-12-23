from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.ai_service import get_provider, AIError
from services import project_service as ps

router = APIRouter(prefix="/api/rtl", tags=["rtl"])

class GenerateBody(BaseModel):
    project: str
    spec: str

@router.post("/generate")
def generate(b: GenerateBody):
    """Generate RTL from a specification via the configured AI provider and
    save it into the project's src/ folder. Requires Ollama running."""
    try:
        design = get_provider().design_from_spec(b.spec)
    except AIError as e:
        raise HTTPException(503, str(e))
    path = f"src/{design['module_name']}.sv"
    try:
        ps.write(b.project, path, design["rtl"])
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(400, str(e))
    return {"saved": path, **design}
