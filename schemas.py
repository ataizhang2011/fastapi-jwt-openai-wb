from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field

# 1. Validation of login request parameters
class LoginRequest(BaseModel):
    user: str
    pass_: str = Field(alias="pass")  # 因为 pass 是 Python 关键字，用 alias="pass" 接收前端的 pass 字段


# 2. Task Response Model (automatically converts ORM objects to JSON)
class TareaOut(BaseModel):
    id_tarea: int
    nombre_tarea: str
    descripcion_tarea: str
    nombre_proyecto: str
    nombre_tipo: str
    nombre_estado: str
    assigned_to: str
    id_usuario: int
    fecha_ini: Optional[datetime] = None
    fecha_actua: Optional[datetime] = None

    # Allow Pydantic to directly read SQLAlchemy model attributes and @property-decorated methods.
    model_config = ConfigDict(from_attributes=True)

# 3. Prompting and Structured Output Models for AI Task Decomposition
class AIBreakdownRequest(BaseModel):
    requirement: str

class SubTaskSuggestion(BaseModel):
    nombre_tarea: str
    descripcion_tarea: str
    tipo: str

class AIBreakdownResponse(BaseModel):
    tasks: List[SubTaskSuggestion]

class BatchCreateTasksRequest(BaseModel):
    proyecto_nombre: str = "Proyecto General"  # Default project name; it will be created automatically if it does not exist
    tasks: List[SubTaskSuggestion]

class TareaCreate(BaseModel):
    tarea: str
    proyecto: str
    descripcion: str
    tipo: str
    estado: str = "pendiente"
    id_usuario: int

class TareaUpdateEstado(BaseModel):
    estado: str

class GoogleLoginRequest(BaseModel):
    credential: str  # fontend  Google return id_token

class RegisterRequest(BaseModel):
    nombre: str
    apellido: str
    email: str
    alias: str
    password: str

class GitHubLoginRequest(BaseModel):
    code: str