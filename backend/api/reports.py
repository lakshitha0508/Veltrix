from fastapi import APIRouter, HTTPException
from services import report_service as rs

router = APIRouter(prefix="/api/reports", tags=["reports"])

@router.get("/{project}")
def get_report(project: str):
    try:
        return rs.build(project)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
