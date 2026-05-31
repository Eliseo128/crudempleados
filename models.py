from typing import Optional
from sqlmodel import SQLModel, Field


class Empleado(SQLModel, table=True):
    """Modelo de datos principal para la entidad Empleado.

    Sirve tanto como definición de tabla SQLite como esquema de validación base.
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100)
    edad: int = Field(ge=18, le=99)
    correo: str = Field(unique=True, index=True)
