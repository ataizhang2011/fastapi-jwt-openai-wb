from typing import Optional
from sqlalchemy.orm import Session, joinedload
from models import Tarea, Proyecto, Tipo, Estado
from schemas import TareaCreate, BatchCreateTasksRequest


def format_tarea(t: Tarea) -> dict:
    return {
        "id_tarea": t.id_tarea,
        "nombre_tarea": t.nombre_tarea,
        "descripcion_tarea": t.descripcion_tarea,
        "proyecto": t.nombre_proyecto,
        "tipo": t.nombre_tipo,
        "estado": t.nombre_estado,
        "assigned_to": t.assigned_to,
        "id_usuario": t.id_usuario,
    }


def list_tareas(db: Session, id_usuario: Optional[int] = None) -> list[dict]:
    query = db.query(Tarea).options(
        joinedload(Tarea.proyecto),
        joinedload(Tarea.tipo),
        joinedload(Tarea.usuario),
        joinedload(Tarea.estado),
    )
    if id_usuario:
        query = query.filter(Tarea.id_usuario == id_usuario)
    return [format_tarea(t) for t in query.all()]


def create_single_tarea(db: Session, req: TareaCreate) -> None:
    proyecto = db.query(Proyecto).filter(Proyecto.nombre_proyecto == req.proyecto).first()
    if not proyecto:
        proyecto = Proyecto(nombre_proyecto=req.proyecto)
        db.add(proyecto)
        db.flush()

    tipo = db.query(Tipo).filter(Tipo.nombre_tipo.ilike(req.tipo)).first() or db.query(Tipo).first()
    estado = db.query(Estado).filter(Estado.nombre_estado.ilike(req.estado)).first() or db.query(Estado).first()

    nueva = Tarea(
        nombre_tarea=req.tarea,
        descripcion_tarea=req.descripcion,
        id_proyecto=proyecto.id_proyecto,
        id_tipo=tipo.id_tipo,
        id_usuario=req.id_usuario,
        id_estado=estado.id_estado,
    )
    db.add(nueva)
    db.commit()


def batch_create_tareas(db: Session, req: BatchCreateTasksRequest, user_id: int) -> int:
    proyecto = db.query(Proyecto).filter(Proyecto.nombre_proyecto == req.proyecto_nombre).first()
    if not proyecto:
        proyecto = Proyecto(nombre_proyecto=req.proyecto_nombre, descripcion_proyecto="Creado por IA")
        db.add(proyecto)
        db.flush()

    default_estado = db.query(Estado).filter(Estado.nombre_estado.ilike("pendiente")).first() or db.query(Estado).first()

    # 预先查出所有 Tipo 放入内存字典，避免在 for 循环中反复查询数据库
    all_tipos = db.query(Tipo).all()
    fallback_tipo = all_tipos[0] if all_tipos else None

    for item in req.tasks:
        matched_tipo = next(
            (t for t in all_tipos if item.tipo.lower() in t.nombre_tipo.lower()),
            fallback_tipo,
        )
        nueva = Tarea(
            nombre_tarea=item.nombre_tarea,
            descripcion_tarea=item.descripcion_tarea,
            id_proyecto=proyecto.id_proyecto,
            id_tipo=matched_tipo.id_tipo if matched_tipo else None,
            id_usuario=user_id,
            id_estado=default_estado.id_estado if default_estado else None,
        )
        db.add(nueva)

    db.commit()
    return len(req.tasks)


def update_tarea_estado(db: Session, id_tarea: int, estado_nombre: str) -> None:
    tarea = db.query(Tarea).filter(Tarea.id_tarea == id_tarea).first()
    if not tarea:
        raise LookupError("Tarea no encontrada")

    estado = db.query(Estado).filter(Estado.nombre_estado.ilike(estado_nombre)).first()
    if estado:
        tarea.id_estado = estado.id_estado
        db.commit()


def delete_tarea_by_id(db: Session, id_tarea: int) -> None:
    tarea = db.query(Tarea).filter(Tarea.id_tarea == id_tarea).first()
    if not tarea:
        raise LookupError("Tarea no encontrada")
    db.delete(tarea)
    db.commit()
