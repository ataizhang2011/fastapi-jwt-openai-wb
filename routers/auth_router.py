from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Usuario
from schemas import LoginRequest, RegisterRequest, GoogleLoginRequest, GitHubLoginRequest
from security import get_current_user
from services import auth_service

router = APIRouter(prefix="/api", tags=["Auth & Users"])


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.authenticate_user(db, data)
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.register_new_user(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth/google")
def google_login(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.authenticate_google(db, data.credential)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth/github")
def github_login(data: GitHubLoginRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.authenticate_github(db, data.code)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/me")
def get_me(current_user: Usuario = Depends(get_current_user)):
    return {
        "status": "success",
        "data": {
            "id_usuario": current_user.id_usuario,
            "alias": current_user.alias_usuario,
            "nombre": f"{current_user.nombre_usuario} {current_user.apellido_usuario}",
        },
    }


@router.get("/usuarios")
def get_usuarios(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return {"status": "success", "data": auth_service.get_all_users(db)}
