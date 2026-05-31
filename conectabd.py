import logging
from typing import Generator

from sqlmodel import Session, SQLModel, create_engine

logger = logging.getLogger(__name__)

DATABASE_URL = "sqlite:///./empleados.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def create_db_and_tables() -> None:
    """Crea las tablas en la BD si no existen.

    Llamada durante el evento startup de FastAPI.
    Si la conexión falla, la excepción se propaga (deteniendo el inicio).
    Si la creación de tablas falla, se registra el error y se continúa.
    """
    try:
        # Verificar la conexión primero
        with engine.connect():
            logger.info("Conexión a la base de datos establecida correctamente.")
    except Exception as exc:
        logger.error("Error al conectar a la base de datos: %s", exc)
        raise

    try:
        SQLModel.metadata.create_all(engine)
        logger.info("Tablas creadas/verificadas correctamente.")
    except Exception as exc:
        logger.error("Error al crear las tablas: %s. La aplicación continuará.", exc)


def get_session() -> Generator[Session, None, None]:
    """Generador de sesiones de BD para inyección de dependencias en FastAPI."""
    with Session(engine) as session:
        yield session
