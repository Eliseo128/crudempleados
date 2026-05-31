from typing import Optional

from pydantic import EmailStr
from sqlmodel import Field, SQLModel


class EmpleadoCreate(SQLModel):
    """Esquema de entrada para crear un nuevo empleado (POST)."""
    nombre: str = Field(min_length=1, max_length=100)
    edad: int = Field(ge=18, le=99)
    correo: EmailStr


class EmpleadoUpdate(SQLModel):
    """Esquema de entrada para actualizar un empleado (PUT). Todos los campos son opcionales."""
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=100)
    edad: Optional[int] = Field(default=None, ge=18, le=99)
    correo: Optional[EmailStr] = None


class EmpleadoRead(SQLModel):
    """Esquema de salida con id incluido para todas las respuestas de lectura."""
    id: int
    nombre: str
    edad: int
    correo: str
