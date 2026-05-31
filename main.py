from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

import crudempleados as repo
from conectabd import create_db_and_tables, get_session
from esquema import EmpleadoCreate, EmpleadoRead, EmpleadoUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida de la aplicación (startup/shutdown)."""
    create_db_and_tables()
    yield


app = FastAPI(
    title="CRUD Empleados",
    version="1.0.0",
    description="API REST para gestión de empleados con FastAPI y SQLModel.",
    lifespan=lifespan,
)

# Montar archivos estáticos en /static → templates/
app.mount("/static", StaticFiles(directory="templates"), name="static")

# Configurar motor de plantillas Jinja2
templates = Jinja2Templates(directory="templates")


# ──────────────────────────────────────────────────────────────
# Interfaz Web
# ──────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def interfaz_web(request: Request, session: Session = Depends(get_session)):
    """Sirve la interfaz web principal con la lista de empleados renderizada por Jinja2."""
    lista_empleados = repo.obtener_empleados(session)
    # Firma moderna compatible con Starlette >= 0.36
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"empleados": lista_empleados},
    )


# ──────────────────────────────────────────────────────────────
# Endpoints REST
# ──────────────────────────────────────────────────────────────

@app.post("/empleados", response_model=EmpleadoRead, status_code=201)
def crear_empleado_endpoint(
    empleado: EmpleadoCreate,
    session: Session = Depends(get_session),
):
    """Crea un nuevo empleado. Retorna 201 con el empleado creado incluyendo su id."""
    return repo.crear_empleado(session, empleado)


@app.get("/empleados", response_model=list[EmpleadoRead])
def listar_empleados_endpoint(session: Session = Depends(get_session)):
    """Retorna la lista completa de empleados registrados."""
    return repo.obtener_empleados(session)


@app.get("/empleados/{empleado_id}", response_model=EmpleadoRead)
def obtener_empleado_endpoint(
    empleado_id: int,
    session: Session = Depends(get_session),
):
    """Retorna los datos de un empleado por su id. Retorna 404 si no existe."""
    empleado = repo.obtener_empleado(session, empleado_id)
    if empleado is None:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    return empleado


@app.put("/empleados/{empleado_id}", response_model=EmpleadoRead)
def actualizar_empleado_endpoint(
    empleado_id: int,
    datos: EmpleadoUpdate,
    session: Session = Depends(get_session),
):
    """Actualiza parcialmente los datos de un empleado. Retorna 404 si no existe."""
    empleado = repo.actualizar_empleado(session, empleado_id, datos)
    if empleado is None:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    return empleado


@app.delete("/empleados/{empleado_id}")
def eliminar_empleado_endpoint(
    empleado_id: int,
    session: Session = Depends(get_session),
):
    """Elimina un empleado por su id. Retorna 404 si no existe."""
    eliminado = repo.eliminar_empleado(session, empleado_id)
    if not eliminado:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    return JSONResponse(content={"mensaje": "Empleado eliminado correctamente"})
