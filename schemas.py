# It is a data validation and serialization layer based on Pydantic . Its role is to act as a "security inspector" and "format converter" for API interfaces, ensuring that the JSON data sent from the front end is valid and of the correct type, and to securely convert database objects into standard JSON and return them to the front end.
# 1 Importing Basic Modules：
# Import date and time types for use in validating or serializing timestamp fields.
from datetime import datetime
# Import type annotation, Optionalindicating that the field can be empty, Listindicating a list type
from typing import Optional, List
# • Import Pydantic's model base class BaseModel, configuration dictionary tool ConfigDict, and field customization configuration tool Field.
from pydantic import BaseModel, ConfigDict, Field


# 2 Login and Registration Validation Model
# Defines the request body structure for the normal login interface.
class LoginRequest(BaseModel):
    user: str#The front-end must pass in a string field user.
    pass_: str = Field(alias="pass")  # Since `pass` is a Python keyword, use `alias="pass"` to capture the `pass` field from the frontend.

# Defines the Google login request body, requiring the frontend to pass in a string credential(i.e., the one returned by the Google frontend SDK id_token).
class GoogleLoginRequest(BaseModel):
    credential: str  # fontend  Google return id_token

# Define the new user registration request body, and strictly validate the five required string fields
class RegisterRequest(BaseModel):
    nombre: str
    apellido: str
    email: str
    alias: str
    password: str

# Define the GitHub login request body, requiring the frontend to pass in the temporary authorization code obtained from the OAuth callback code.
class GitHubLoginRequest(BaseModel):
    code: str


# 3 Task Output Response Model(automatically converts ORM objects to JSON) Declare the required integer and string output fields. 
# Note that `<int> nombre_proyecto`, nombre_tipo`<string> `, nombre_estadoand assigned_to`<string>` have the same names as the four methods you models.pydefined in `<input> @property`.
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
    # his is the core configuration for Pydantic v2 (equivalent to the older version orm_mode = True). Enabling it allows Pydantic to not only parse Python dictionaries but also directly read properties (including @propertymethod return values) of SQLAlchemy database model instances and automatically serialize them into JSON.
    model_config = ConfigDict(from_attributes=True)

# Prompting and Structured Output Models for AI Task Decomposition
# These models are nested together, forming a complete data pipeline for AI to break down requirements:



# 4. AI Task Decomposition and Batch Ingestion Model
# Receive the requirement description text sent from the front end requirement.
class AIBreakdownRequest(BaseModel):
    requirement: str

# • Define the data structure for a single AI suggestion subtask, including the task title ( nombre_tarea), implementation step description ( descripcion_tarea), and task type ( tipo).
class SubTaskSuggestion(BaseModel):
    nombre_tarea: str
    descripcion_tarea: str
    tipo: str

# Define the response structure of the AI ​​decomposition interface. tasks: List[SubTaskSuggestion]This means that the returned data must contain a taskslist, and each item in the list must strictly conform to SubTaskSuggestionthe structure of the list (if the JSON returned by the large model is missing fields or has an incorrect type, Pydantic will immediately intercept and report an error).
class AIBreakdownResponse(BaseModel):
    tasks: List[SubTaskSuggestion]

# Defines the request body for batch creation of tasks.
class BatchCreateTasksRequest(BaseModel):
    # Default project name; it will be created automatically if it does not exist
    proyecto_nombre: str = "Proyecto General"
    # The model above is reused SubTaskSuggestionto receive a list of subtasks after confirmation or fine-tuning by the front-end user.
    tasks: List[SubTaskSuggestion]


# 5 Task Addition/Modification Request Model
# Defines the request body for manually creating a single task, including the task name, project name, description, type, status (default value is "pendiente"), and the assigned user ID ( id_usuario).
class TareaCreate(BaseModel):
    tarea: str
    proyecto: str
    descripcion: str
    tipo: str
    estado: str = "pendiente"
    id_usuario: int

# Defines the request body for updating the task status; only the target status name needs to be passed in from the front end estado.
class TareaUpdateEstado(BaseModel):
    estado: str