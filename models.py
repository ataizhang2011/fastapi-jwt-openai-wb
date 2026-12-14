# Import the table field definition ( Column), data types (integer, fixed-length string, long text, date and time), foreign key constraints ( ForeignKey), and 
# database built-in function tools ( func, used to get the current time in the database).
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
# Import an ORM relational mapping tool to implement table-to-table queries at the Python object level 
# (e.g., directly pointing to the project object belonging to a task object).
from sqlalchemy.orm import relationship
# Importing a declarative base class Basewill cause all classes that inherit from it to be recognized by SQLAlchemy as database table models.
from database import Base

# Define a user model class that inherits from [class name Base].
class Usuario(Base):
    # Specifies the actual table name corresponding to this model in the database usuarios
    __tablename__ = "usuarios"

    # Primary key field, integer, auto-increment (SQLAlchemy enables auto-increment for integer primary keys by default), and create an index to speed up queries.
    id_usuario = Column(Integer, primary_key=True, index=True)
    nombre_usuario = Column(String(100), nullable=False)
    apellido_usuario = Column(String(100), nullable=False)
    email_usuario = Column(String(150), nullable=False)
    alias_usuario = Column(String(100), unique=True, nullable=False)
    password_user = Column(String(255), nullable=False)
    img_ruta = Column(String(255))
    creado_en = Column(DateTime, server_default=func.now())# Use this server_default=func.now()to allow the MySQL database to automatically populate the current timestamp when inserting records.
    estado = Column(Integer, default=1)
    
    tareas = relationship("Tarea", back_populates="usuario")# Defines Tareaa one-to-many relationship with the (task) table. back_populates="usuario"This indicates a mutual association between the two tables, allowing you to user.tareasdirectly retrieve a user's complete task list.


class Proyecto(Base):
    __tablename__ = "proyectos"

    id_proyecto = Column(Integer, primary_key=True)
    nombre_proyecto = Column(String(150), unique=True, nullable=False)
    descripcion_proyecto = Column(String(300))

    tareas = relationship("Tarea", back_populates="proyecto")# Reverse association: you can view all tasks under a project via `proyecto.tareas`.


class Tipo(Base):
    __tablename__ = "tipos"

    id_tipo = Column(Integer, primary_key=True)
    nombre_tipo = Column(String(100), nullable=False)

    tareas = relationship("Tarea", back_populates="tipo")# Link all tasks of this type in reverse.


class Estado(Base):
    __tablename__ = "estados"

    id_estado = Column(Integer, primary_key=True)
    nombre_estado = Column(String(100), nullable=False)

    tareas = relationship("Tarea", back_populates="estado")# Reverse-associate all tasks in this state.

# The `tareas` table sits at the center of the entire database schema, 
# linking the four aforementioned tables via four foreign keys (a classic star schema).
class Tarea(Base):
    __tablename__ = "tareas"

    id_tarea = Column(Integer, primary_key=True)
    nombre_tarea = Column(String(150), unique=True, nullable=False)
    descripcion_tarea = Column(Text, nullable=False)
    id_proyecto = Column(Integer, ForeignKey("proyectos.id_proyecto"), nullable=False)
    id_tipo = Column(Integer, ForeignKey("tipos.id_tipo"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_estado = Column(Integer, ForeignKey("estados.id_estado"), nullable=False)
    fecha_ini = Column(DateTime, server_default=func.now())
    fecha_actua = Column(DateTime, server_default=func.now(), onupdate=func.now())
# With four ORM association attributes, once you have a task object `t`, you can directly access the complete `Proyecto` object via `t.proyecto`—
# rather than just getting back a sterile, numeric foreign key.
    proyecto = relationship("Proyecto", back_populates="tareas")
    tipo = relationship("Tipo", back_populates="tareas")
    usuario = relationship("Usuario", back_populates="tareas")
    estado = relationship("Estado", back_populates="tareas")

    # Retain the existing convenience attributes to facilitate automatic reading by Pydantic.
    @property
    def nombre_proyecto(self):
        return self.proyecto.nombre_proyecto if self.proyecto else ""

    @property
    def nombre_tipo(self):
        return self.tipo.nombre_tipo if self.tipo else ""

    @property
    def nombre_estado(self):
        return self.estado.nombre_estado if self.estado else ""

    @property
    def assigned_to(self):
        return f"{self.usuario.nombre_usuario} {self.usuario.apellido_usuario}" if self.usuario else ""
