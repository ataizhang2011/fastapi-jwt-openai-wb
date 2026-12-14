import os
from datetime import datetime
import bcrypt
import requests as http_requests
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from sqlalchemy.orm import Session

from config import settings
from models import Usuario
from schemas import LoginRequest, RegisterRequest
from security import create_access_token


def build_auth_response(user: Usuario) -> dict:
    """统一组装登录/注册成功后的返回数据结构"""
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


def _get_or_create_oauth_user(
    db: Session, email: str, base_alias: str, given_name: str, family_name: str, picture: str
) -> Usuario:
    """Google 与 GitHub 共用的第三方账号自动绑定/注册逻辑"""
    user = db.query(Usuario).filter(Usuario.email_usuario == email).first()
    if user:
        return user

    alias = base_alias
    if db.query(Usuario).filter(Usuario.alias_usuario == alias).first():
        alias = f"{base_alias}_{int(datetime.now().timestamp())}"

    random_pw = bcrypt.hashpw(os.urandom(16), bcrypt.gensalt()).decode("utf-8")
    user = Usuario(
        nombre_usuario=given_name,
        apellido_usuario=family_name,
        email_usuario=email,
        alias_usuario=alias,
        password_user=random_pw,
        img_ruta=picture[:250],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, data: LoginRequest) -> dict:
    user = db.query(Usuario).filter(Usuario.alias_usuario == data.user).first()
    if not user or not bcrypt.checkpw(
        data.pass_.encode("utf-8"), user.password_user.encode("utf-8")
    ):
        raise PermissionError("Usuario o contraseña incorrectos")
    return build_auth_response(user)


def register_new_user(db: Session, data: RegisterRequest) -> dict:
    if db.query(Usuario).filter(Usuario.alias_usuario == data.alias).first():
        raise ValueError("El usuario (alias) ya está en uso")
    if db.query(Usuario).filter(Usuario.email_usuario == data.email).first():
        raise ValueError("El correo ya está registrado")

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
    return build_auth_response(nuevo_usuario)


def authenticate_google(db: Session, credential: str) -> dict:
    if not settings.GOOGLE_CLIENT_ID:
        raise RuntimeError("Falta configurar GOOGLE_CLIENT_ID")

    try:
        idinfo = id_token.verify_oauth2_token(
            credential, google_requests.Request(), settings.GOOGLE_CLIENT_ID
        )
    except ValueError:
        raise PermissionError("Token de Google inválido o expirado")

    email = idinfo.get("email")
    if not email:
        raise ValueError("La cuenta de Google no tiene email")

    user = _get_or_create_oauth_user(
        db=db,
        email=email,
        base_alias=email.split("@")[0],
        given_name=idinfo.get("given_name", "Usuario"),
        family_name=idinfo.get("family_name", "Google"),
        picture=idinfo.get("picture", ""),
    )
    return build_auth_response(user)


def authenticate_github(db: Session, code: str) -> dict:
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise RuntimeError("Falta configurar GitHub OAuth en el servidor")

    token_res = http_requests.post(
        "https://github.com",
        headers={"Accept": "application/json"},
        data={
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "code": code,
        },
        timeout=10,
    ).json()

    access_token = token_res.get("access_token")
    if not access_token:
        raise PermissionError("Código de GitHub inválido o expirado")

    gh_headers = {"Authorization": f"Bearer {access_token}"}
    gh_user = http_requests.get("https://github.com", headers=gh_headers, timeout=10).json()

    email = gh_user.get("email")
    if not email:
        emails_res = http_requests.get("https://github.com", headers=gh_headers, timeout=10).json()
        primary = next((e["email"] for e in emails_res if e.get("primary") and e.get("verified")), None)
        email = primary or f"{gh_user.get('login')}@github.local"

    gh_login = gh_user.get("login", "github_user")
    full_name = gh_user.get("name") or gh_login
    name_parts = full_name.split(" ", 1)
    given_name = name_parts[0]
    family_name = name_parts[1] if len(name_parts) > 1 else "GitHub"

    user = _get_or_create_oauth_user(
        db=db,
        email=email,
        base_alias=gh_login,
        given_name=given_name,
        family_name=family_name,
        picture=gh_user.get("avatar_url") or "",
    )
    return build_auth_response(user)


def get_all_users(db: Session) -> list[dict]:
    users = db.query(Usuario).all()
    return [
        {
            "id_usuario": u.id_usuario,
            "alias_usuario": u.alias_usuario,
            "nombre_completo": f"{u.nombre_usuario} {u.apellido_usuario}",
        }
        for u in users
    ]
