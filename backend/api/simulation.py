from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import simulation_service as ss

router = APIRouter(prefix="/api/simulation", tags=["simulation"])

class Run(BaseModel):
    project: str

@router.post("/run")
def run(b: Run):
    try:
        return ss.run(b.project)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
