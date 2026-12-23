from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import project_service as ps

router = APIRouter(prefix="/api/projects", tags=["projects"])

class NewProject(BaseModel):
    name: str
    template: str = "uart"

class FileBody(BaseModel):
    path: str
    content: str

def _guard(fn, *a):
    try:
        return fn(*a)
    except FileExistsError as e:
        raise HTTPException(409, str(e))
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("")
def create(b: NewProject):
    return _guard(ps.create, b.name, b.template)

@router.get("")
def list_projects():
    return ps.list_all()

@router.get("/{name}/files")
def files(name: str):
    return _guard(ps.tree, name)

@router.get("/{name}/file")
def read_file(name: str, path: str):
    return {"path": path, "content": _guard(ps.read, name, path)}

@router.put("/{name}/file")
def write_file(name: str, b: FileBody):
    _guard(ps.write, name, b.path, b.content)
    return {"saved": b.path}

class NewFile(BaseModel):
    path: str

@router.post("/{name}/file")
def new_file(name: str, b: NewFile):
    _guard(ps.create_file, name, b.path)
    return {"created": b.path}

@router.delete("/{name}/file")
def delete_file(name: str, path: str):
    _guard(ps.delete, name, path)
    return {"deleted": path}
