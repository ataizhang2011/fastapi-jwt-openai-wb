import os
import json
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from openai import AsyncOpenAI
from sqlalchemy.orm import Session, joinedload

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

import requests as http_requests

from database import get_db
from models import Usuario, Tarea, Proyecto, Tipo, Estado
from schemas import (
    LoginRequest,
    AIBreakdownRequest,
    AIBreakdownResponse,
    BatchCreateTasksRequest,
    TareaCreate,
    TareaUpdateEstado,
    GoogleLoginRequest,
    RegisterRequest,
    GitHubLoginRequest,
)

load_dotenv()

app = FastAPI(title="WorkingBetter AI API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://react-wb-azure.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv("SECRET_KEY", "working_better_secret_key_change_me")
ALGORITHM = "HS256"
security = HTTPBearer()


def create_access_token(alias: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=7)
    return jwt.encode({"sub": alias, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> Usuario:
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        alias = payload.get("sub")
        if not alias:
            raise HTTPException(status_code=401, detail="Token inválido")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Sesión expirada")

    user = db.query(Usuario).filter(Usuario.alias_usuario == alias).first()
    if not user:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return user


# 辅助函数：把 Tarea 转为原前端 Dashboard 期待的字典结构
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

@app.post("/api/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.alias_usuario == data.user).first()
    if not user or not bcrypt.checkpw(
        data.pass_.encode("utf-8"), user.password_user.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    token = create_access_token(user.alias_usuario)
    return {
        "status": "success",
        "token": token,
        "data": {
            "id_usuario": user.id_usuario,
            "alias": user.alias_usuario,
            "nombre": f"{user.nombre_usuario} {user.apellido_usuario}",
        },
    }


@app.get("/api/me")
def get_me(current_user: Usuario = Depends(get_current_user)):
    return {
        "status": "success",
        "data": {
            "id_usuario": current_user.id_usuario,
            "alias": current_user.alias_usuario,
            "nombre": f"{current_user.nombre_usuario} {current_user.apellido_usuario}",
        },
    }


@app.get("/api/usuarios")
def get_usuarios(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    users = db.query(Usuario).all()
    return {
        "status": "success",
        "data": [
            {
                "id_usuario": u.id_usuario,
                "alias_usuario": u.alias_usuario,
                "nombre_completo": f"{u.nombre_usuario} {u.apellido_usuario}",
            }
            for u in users
        ],
    }


@app.get("/api/tareas")
def get_tareas(
    id_usuario: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    query = db.query(Tarea).options(
        joinedload(Tarea.proyecto),
        joinedload(Tarea.tipo),
        joinedload(Tarea.usuario),
        joinedload(Tarea.estado),
    )
    if id_usuario:
        query = query.filter(Tarea.id_usuario == id_usuario)

    tareas = query.all()
    return {"status": "success", "data": [format_tarea(t) for t in tareas]}


@app.post("/api/tareas")
def create_tarea(
    req: TareaCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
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
    return {"status": "success", "message": "Tarea creada"}


@app.put("/api/tareas/{id_tarea}")
def update_tarea_estado(
    id_tarea: int,
    req: TareaUpdateEstado,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    tarea = db.query(Tarea).filter(Tarea.id_tarea == id_tarea).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")

    estado = db.query(Estado).filter(Estado.nombre_estado.ilike(req.estado)).first()
    if estado:
        tarea.id_estado = estado.id_estado
        db.commit()
    return {"status": "success"}


@app.delete("/api/tareas/{id_tarea}")
def delete_tarea(
    id_tarea: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    tarea = db.query(Tarea).filter(Tarea.id_tarea == id_tarea).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    db.delete(tarea)
    db.commit()
    return {"status": "success"}


@app.post("/api/ai/breakdown", response_model=AIBreakdownResponse)
async def ai_breakdown_task(
    req: AIBreakdownRequest,
    current_user: Usuario = Depends(get_current_user),
):
    api_key = os.getenv("LLM_API_KEY")
    default_gemini_url = "https://generativelanguage.googleapis.com" + "/v1beta/openai/"
    base_url = os.getenv("LLM_BASE_URL", default_gemini_url)
    model_name = os.getenv("LLM_MODEL", "gemini-4-hydrogen")

    if not api_key:
        raise HTTPException(status_code=500, detail="Falta configurar LLM_API_KEY en .env")

    client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    system_prompt = """
    Eres un Tech Lead senior. Divide el requerimiento del usuario en 3 a 5 subtareas técnicas concretas.
    Devuelve ESTRICTAMENTE un JSON válido con esta estructura:
    {
      "tasks": [
        {
          "nombre_tarea": "Título corto y único de la tarea",
          "descripcion_tarea": "Pasos técnicos breves para implementarla",
          "tipo": "frontend o backend o database o diseñado"
        }
      ]
    }
    """

    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Requerimiento: {req.requirement}"},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        parsed_data = json.loads(response.choices[0].message.content)
        return AIBreakdownResponse(**parsed_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error IA: {str(e)}")


@app.post("/api/tareas/batch")
def batch_create_tareas(
    req: BatchCreateTasksRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    proyecto = db.query(Proyecto).filter(Proyecto.nombre_proyecto == req.proyecto_nombre).first()
    if not proyecto:
        proyecto = Proyecto(nombre_proyecto=req.proyecto_nombre, descripcion_proyecto="Creado por IA")
        db.add(proyecto)
        db.flush()

    default_estado = db.query(Estado).filter(Estado.nombre_estado.ilike("pendiente")).first() or db.query(Estado).first()

    for item in req.tasks:
        tipo = db.query(Tipo).filter(Tipo.nombre_tipo.ilike(f"%{item.tipo}%")).first() or db.query(Tipo).first()
        nueva = Tarea(
            nombre_tarea=item.nombre_tarea,
            descripcion_tarea=item.descripcion_tarea,
            id_proyecto=proyecto.id_proyecto,
            id_tipo=tipo.id_tipo,
            id_usuario=current_user.id_usuario,
            id_estado=default_estado.id_estado,
        )
        db.add(nueva)

    db.commit()
    return {"status": "success", "message": f"{len(req.tasks)} tareas creadas"}

# google auth
@app.post("/api/auth/google")
def google_login(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    google_client_id = os.getenv("GOOGLE_CLIENT_ID")
    if not google_client_id:
        raise HTTPException(status_code=500, detail="Falta configurar GOOGLE_CLIENT_ID")

    try:
        # 1. Verify the signature, validity period, and audience (Client ID) of the `id_token` against Google's official public key.
        idinfo = id_token.verify_oauth2_token(
            data.credential, google_requests.Request(), google_client_id
        )
    except ValueError:
        raise HTTPException(status_code=401, detail="Token de Google inválido o expirado")

    # 2. Extract user information returned by Google
    email = idinfo.get("email")
    given_name = idinfo.get("given_name", "Usuario")
    family_name = idinfo.get("family_name", "Google")
    picture = idinfo.get("picture", "")

    if not email:
        raise HTTPException(status_code=400, detail="La cuenta de Google no tiene email")

    # 3. Account Linking: Querying existing users in MySQL by email address
    user = db.query(Usuario).filter(Usuario.email_usuario == email).first()

    if not user:
        # If this is the first time the email address is used to log in, a new user is automatically registered in MySQL.
        base_alias = email.split("@")[0]
        alias = base_alias
        # Prevent unique key conflicts for `alias_usuario`
        if db.query(Usuario).filter(Usuario.alias_usuario == alias).first():
            alias = f"{base_alias}_{int(datetime.now().timestamp())}"

        # Generate a random hash placeholder that cannot be used for standard password-based login.
        random_pw = bcrypt.hashpw(os.urandom(16), bcrypt.gensalt()).decode("utf-8")

        user = Usuario(
            nombre_usuario=given_name,
            apellido_usuario=family_name,
            email_usuario=email,
            alias_usuario=alias,
            password_user=random_pw,
            img_ruta=picture,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # 4. Issue a JWT token from own system (following the exact same process as a standard login)
    token = create_access_token(user.alias_usuario)
    return {
        "status": "success",
        "token": token,
        "data": {
            "id_usuario": user.id_usuario,
            "alias": user.alias_usuario,
            "nombre": f"{user.nombre_usuario} {user.apellido_usuario}",
        },
    }

@app.post("/api/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    # Check whether the username or email already exists
    if db.query(Usuario).filter(Usuario.alias_usuario == data.alias).first():
        raise HTTPException(status_code=400, detail="El usuario (alias) ya está en uso")
    if db.query(Usuario).filter(Usuario.email_usuario == data.email).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    hashed_pw = bcrypt.hashpw(data.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    nuevo_usuario = Usuario(
        nombre_usuario=data.nombre,
        apellido_usuario=data.apellido,
        email_usuario=data.email,
        alias_usuario=data.alias,
        password_user=hashed_pw,
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)

    # Issue a JWT immediately upon successful registration to enable automatic login.
    token = create_access_token(nuevo_usuario.alias_usuario)
    return {
        "status": "success",
        "token": token,
        "data": {
            "id_usuario": nuevo_usuario.id_usuario,
            "alias": nuevo_usuario.alias_usuario,
            "nombre": f"{nuevo_usuario.nombre_usuario} {nuevo_usuario.apellido_usuario}",
        },
    }

@app.post("/api/auth/github")
def github_login(data: GitHubLoginRequest, db: Session = Depends(get_db)):
    client_id = os.getenv("GITHUB_CLIENT_ID")
    client_secret = os.getenv("GITHUB_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=500, detail="Falta configurar GitHub OAuth en el servidor")

    # 1. Exchange the code received from the frontend for an access_token from GitHub.
    token_res = http_requests.post(
        "https://github.com",
        headers={"Accept": "application/json"},
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": data.code,
        },
        timeout=10,
    ).json()

    access_token = token_res.get("access_token")
    if not access_token:
        raise HTTPException(status_code=401, detail="Código de GitHub inválido o expirado")

    # 2. Retrieve GitHub user profile and primary email address using an access_token
    gh_headers = {"Authorization": f"Bearer {access_token}"}
    gh_user = http_requests.get("https://github.com", headers=gh_headers, timeout=10).json()
    
    email = gh_user.get("email")
    if not email:
        # If a user has hidden their public email address, call the `emails` API to retrieve their primary verified email address.
        emails_res = http_requests.get("https://github.com/emails", headers=gh_headers, timeout=10).json()
        primary = next((e["email"] for e in emails_res if e.get("primary") and e.get("verified")), None)
        email = primary or f"{gh_user.get('login')}@github.local"

    gh_login = gh_user.get("login", "github_user")
    full_name = gh_user.get("name") or gh_login
    name_parts = full_name.split(" ", 1)
    given_name = name_parts
    family_name = name_parts if len(name_parts) > 1 else "GitHub"
    picture = (gh_user.get("avatar_url") or "")[:250]

    # 3. Automatic account linking (shares the same MySQL user system as Google Login)
    user = db.query(Usuario).filter(Usuario.email_usuario == email).first()
    if not user:
        alias = gh_login
        if db.query(Usuario).filter(Usuario.alias_usuario == alias).first():
            alias = f"{gh_login}_{int(datetime.now().timestamp())}"

        random_pw = bcrypt.hashpw(os.urandom(16), bcrypt.gensalt()).decode("utf-8")
        user = Usuario(
            nombre_usuario=given_name,
            apellido_usuario=family_name,
            email_usuario=email,
            alias_usuario=alias,
            password_user=random_pw,
            img_ruta=picture,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(user.alias_usuario)
    return {
        "status": "success",
        "token": token,
        "data": {
            "id_usuario": user.id_usuario,
            "alias": user.alias_usuario,
            "nombre": f"{user.nombre_usuario} {user.apellido_usuario}",
        },
    }

# ================= Domain v2 Mounting & Auto Table Creation =================
from database import engine, Base
from app.domains.career import models as career_models
from app.domains.career.router import router as career_router

# Automatically create new tables (resume_analyses, mock_interviews) if they don't exist
Base.metadata.create_all(bind=engine)

# Mount the Career Domain v2 router (/api/v2/career/*)
app.include_router(career_router)

