from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Usuario
from schemas import TareaCreate, TareaUpdateEstado, BatchCreateTasksRequest
from security import get_current_user
from services import tarea_service

router = APIRouter(prefix="/api/tareas", tags=["Tareas"])


@router.get("")
def get_tareas(
    id_usuario: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return {"status": "success", "data": tarea_service.list_tareas(db, id_usuario)}


@router.post("")
def create_tarea(
    req: TareaCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    tarea_service.create_single_tarea(db, req)
    return {"status": "success", "message": "Tarea creada"}


@router.post("/batch")
def batch_create_tareas(
    req: BatchCreateTasksRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    count = tarea_service.batch_create_tareas(db, req, current_user.id_usuario)
    return {"status": "success", "message": f"{count} tareas creadas"}


@router.put("/{id_tarea}")
def update_tarea_estado(
    id_tarea: int,
    req: TareaUpdateEstado,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    try:
        tarea_service.update_tarea_estado(db, id_tarea, req.estado)
        return {"status": "success"}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{id_tarea}")
def delete_tarea(
    id_tarea: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    try:
        tarea_service.delete_tarea_by_id(db, id_tarea)
        return {"status": "success"}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
