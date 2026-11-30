from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    nombre_usuario = Column(String(100), nullable=False)
    apellido_usuario = Column(String(100), nullable=False)
    email_usuario = Column(String(150), nullable=False)
    alias_usuario = Column(String(100), unique=True, nullable=False)
    password_user = Column(String(255), nullable=False)
    img_ruta = Column(String(255))
    creado_en = Column(DateTime, server_default=func.now())
    estado = Column(Integer, default=1)

    tareas = relationship("Tarea", back_populates="usuario")


class Proyecto(Base):
    __tablename__ = "proyectos"

    id_proyecto = Column(Integer, primary_key=True)
    nombre_proyecto = Column(String(150), unique=True, nullable=False)
    descripcion_proyecto = Column(String(300))

    tareas = relationship("Tarea", back_populates="proyecto")


class Tipo(Base):
    __tablename__ = "tipos"

    id_tipo = Column(Integer, primary_key=True)
    nombre_tipo = Column(String(100), nullable=False)

    tareas = relationship("Tarea", back_populates="tipo")


class Estado(Base):
    __tablename__ = "estados"

    id_estado = Column(Integer, primary_key=True)
    nombre_estado = Column(String(100), nullable=False)

    tareas = relationship("Tarea", back_populates="estado")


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
