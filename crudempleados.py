from typing import Optional

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from esquema import EmpleadoCreate, EmpleadoUpdate
from models import Empleado


def crear_empleado(session: Session, empleado: EmpleadoCreate) -> Empleado:
    """Crea un nuevo empleado en la BD.

    Raises:
        HTTPException 409: Si el correo ya está registrado (IntegrityError).
    """
    db_empleado = Empleado.model_validate(empleado)
    session.add(db_empleado)
    try:
        session.commit()
        session.refresh(db_empleado)
        return db_empleado
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="El correo ya está registrado")


def obtener_empleados(session: Session) -> list[Empleado]:
    """Retorna la lista completa de empleados registrados."""
    return list(session.exec(select(Empleado)).all())


def obtener_empleado(session: Session, empleado_id: int) -> Optional[Empleado]:
    """Retorna un empleado por su id o None si no existe."""
    return session.get(Empleado, empleado_id)


def actualizar_empleado(
    session: Session, empleado_id: int, datos: EmpleadoUpdate
) -> Optional[Empleado]:
    """Actualiza parcialmente los campos de un empleado existente.

    Raises:
        HTTPException 409: Si el nuevo correo ya está registrado por otro empleado.

    Returns:
        El empleado actualizado, o None si no se encontró el id.
    """
    db_empleado = session.get(Empleado, empleado_id)
    if db_empleado is None:
        return None

    campos_a_actualizar = datos.model_dump(exclude_unset=True)
    db_empleado.sqlmodel_update(campos_a_actualizar)
    session.add(db_empleado)
    try:
        session.commit()
        session.refresh(db_empleado)
        return db_empleado
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="El correo ya está registrado")


def eliminar_empleado(session: Session, empleado_id: int) -> bool:
    """Elimina un empleado por su id.

    Returns:
        True si el empleado existía y fue eliminado; False si no se encontró.
    """
    db_empleado = session.get(Empleado, empleado_id)
    if db_empleado is None:
        return False
    session.delete(db_empleado)
    session.commit()
    return True
