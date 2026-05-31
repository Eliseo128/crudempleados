# Design Document: CRUD de Empleados con FastAPI y SQLModel

## Overview

La aplicación es un sistema web CRUD para gestionar empleados, construido sobre FastAPI como framework web y SQLModel como ORM/validador. Expone una API REST completa y una interfaz web renderizada con Jinja2. La base de datos es SQLite, elegida por su simplicidad y portabilidad para este tipo de aplicación.

El sistema sigue una arquitectura en capas:
- **Capa de presentación**: Jinja2 templates + CSS moderno
- **Capa de API**: FastAPI routers con validación automática
- **Capa de lógica de negocio**: `crudempleados.py` (repositorio CRUD)
- **Capa de datos**: SQLModel + SQLite a través de `conectabd.py`

---

## Architecture

```mermaid
graph TD
    Browser["Navegador (HTML/CSS/JS)"]
    FastAPI["FastAPI (main.py)"]
    Jinja2["Jinja2 Templates"]
    CRUD["Repositorio CRUD (crudempleados.py)"]
    Models["Modelos SQLModel (models.py)"]
    Schemas["Esquemas (esquema.py)"]
    DB["SQLite (empleados.db)"]
    ConnDB["Conexión BD (conectabd.py)"]

    Browser -->|HTTP GET /| FastAPI
    Browser -->|HTTP POST/PUT/DELETE /empleados| FastAPI
    FastAPI -->|Renderiza| Jinja2
    FastAPI -->|Valida con| Schemas
    FastAPI -->|Llama a| CRUD
    CRUD -->|Usa| Models
    CRUD -->|Sesión via| ConnDB
    ConnDB -->|SQLite| DB
    Models -->|Define tabla| DB
```

### Flujo de una petición típica (crear empleado)

```mermaid
sequenceDiagram
    participant C as Cliente
    participant F as FastAPI (main.py)
    participant S as Esquema (esquema.py)
    participant R as Repositorio (crudempleados.py)
    participant D as SQLite (conectabd.py)

    C->>F: POST /empleados {nombre, edad, correo}
    F->>S: Valida EmpleadoCreate
    S-->>F: Datos validados
    F->>R: crear_empleado(session, datos)
    R->>D: session.add(empleado)
    D-->>R: Empleado con id asignado
    R-->>F: EmpleadoRead
    F-->>C: HTTP 201 {id, nombre, edad, correo}
```

---

## Components and Interfaces

### `conectabd.py` — Conexión a la base de datos

```python
# Responsabilidades:
# - Crear el engine SQLite
# - Crear las tablas al iniciar
# - Proveer la función generadora de sesiones

DATABASE_URL = "sqlite:///./empleados.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

def create_db_and_tables() -> None:
    """Crea las tablas si no existen. Llamada en el startup de FastAPI."""

def get_session() -> Generator[Session, None, None]:
    """Generador de sesiones para inyección de dependencias en FastAPI."""
```

### `models.py` — Modelo SQLModel

```python
# Responsabilidades:
# - Definir la tabla 'empleado' en SQLite
# - Servir como modelo de validación base

class Empleado(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100)
    edad: int = Field(ge=18, le=99)
    correo: str = Field(unique=True)
```

### `esquema.py` — Esquemas de request/response

```python
# Responsabilidades:
# - EmpleadoCreate: esquema de entrada para POST/PUT (sin id)
# - EmpleadoRead: esquema de salida con id incluido
# - EmpleadoUpdate: esquema de actualización con campos opcionales

class EmpleadoCreate(SQLModel):
    nombre: str = Field(max_length=100)
    edad: int = Field(ge=18, le=99)
    correo: EmailStr

class EmpleadoUpdate(SQLModel):
    nombre: Optional[str] = Field(default=None, max_length=100)
    edad: Optional[int] = Field(default=None, ge=18, le=99)
    correo: Optional[EmailStr] = None

class EmpleadoRead(SQLModel):
    id: int
    nombre: str
    edad: int
    correo: str
```

### `crudempleados.py` — Repositorio CRUD

```python
# Responsabilidades:
# - Implementar las 5 operaciones CRUD
# - Manejar errores de integridad (correo duplicado)
# - Retornar objetos tipados

def crear_empleado(session: Session, empleado: EmpleadoCreate) -> Empleado
def obtener_empleados(session: Session) -> list[Empleado]
def obtener_empleado(session: Session, empleado_id: int) -> Optional[Empleado]
def actualizar_empleado(session: Session, empleado_id: int, datos: EmpleadoUpdate) -> Optional[Empleado]
def eliminar_empleado(session: Session, empleado_id: int) -> bool
```

### `main.py` — Punto de entrada FastAPI

```python
# Responsabilidades:
# - Crear la instancia FastAPI
# - Registrar el evento de startup (create_db_and_tables)
# - Montar archivos estáticos en /static → templates/
# - Definir todos los endpoints REST
# - Definir el endpoint de la interfaz web (GET /)

app = FastAPI(title="CRUD Empleados", version="1.0.0")

# Endpoints REST:
# POST   /empleados          → crear_empleado_endpoint
# GET    /empleados          → listar_empleados_endpoint
# GET    /empleados/{id}     → obtener_empleado_endpoint
# PUT    /empleados/{id}     → actualizar_empleado_endpoint
# DELETE /empleados/{id}     → eliminar_empleado_endpoint
# GET    /                   → interfaz_web_endpoint

# NOTA: TemplateResponse usa la firma moderna de Starlette >= 0.36:
#   templates.TemplateResponse(request=request, name="index.html", context={...})
# La firma antigua {"request": request, ...} como dict posicional
# produce TypeError en versiones recientes de Starlette/Jinja2.
```

#### Compatibilidad con Starlette moderno

A partir de Starlette 0.36+, `TemplateResponse` cambió su firma. El contexto se pasa
como keyword argument `context=` y el `request` como argumento nombrado separado:

```python
# ✅ Correcto (Starlette >= 0.36)
return templates.TemplateResponse(
    request=request,
    name="index.html",
    context={"empleados": lista_empleados},
)

# ❌ Obsoleto (Starlette < 0.36) — produce TypeError en versiones recientes
return templates.TemplateResponse(
    "index.html",
    {"request": request, "empleados": lista_empleados},
)
```

---

## Data Models

### Tabla `empleado` en SQLite

| Campo   | Tipo    | Restricciones                        |
|---------|---------|--------------------------------------|
| id      | INTEGER | PRIMARY KEY, AUTOINCREMENT, NOT NULL |
| nombre  | VARCHAR | NOT NULL, MAX 100 chars              |
| edad    | INTEGER | NOT NULL, CHECK(edad >= 18 AND edad <= 99) |
| correo  | VARCHAR | NOT NULL, UNIQUE                     |

### Esquemas de API

**EmpleadoCreate** (request body para POST):
```json
{
  "nombre": "Ana García",
  "edad": 30,
  "correo": "ana@empresa.com"
}
```

**EmpleadoRead** (response para GET/POST/PUT):
```json
{
  "id": 1,
  "nombre": "Ana García",
  "edad": 30,
  "correo": "ana@empresa.com"
}
```

**EmpleadoUpdate** (request body para PUT — todos los campos opcionales):
```json
{
  "nombre": "Ana García López",
  "edad": 31
}
```

### Manejo de errores HTTP

| Situación                        | Código HTTP | Cuerpo de respuesta                          |
|----------------------------------|-------------|----------------------------------------------|
| Correo duplicado                 | 409         | `{"detail": "El correo ya está registrado"}` |
| Empleado no encontrado           | 404         | `{"detail": "Empleado no encontrado"}`       |
| Datos inválidos / JSON malformado| 422         | Detalle automático de FastAPI/Pydantic       |
| Eliminación exitosa              | 200         | `{"mensaje": "Empleado eliminado correctamente"}` |

---

## Correctness Properties

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas del sistema — esencialmente, una declaración formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre las especificaciones legibles por humanos y las garantías de corrección verificables por máquinas.*

### Property 1: Creación y recuperación de empleado (round-trip)

*Para cualquier* conjunto de datos válidos de empleado (`nombre`, `edad`, `correo`), crear el empleado y luego recuperarlo por su `id` debe retornar un objeto con los mismos valores de `nombre`, `edad` y `correo`.

**Validates: Requirements 3.1, 3.4, 4.2**

### Property 2: Unicidad de correo electrónico

*Para cualquier* empleado existente en la BD, intentar crear un segundo empleado con el mismo `correo` debe resultar en un error HTTP 409, y el número total de empleados en la BD no debe incrementarse.

**Validates: Requirements 1.3, 5.4**

### Property 3: Validación de rango de edad

*Para cualquier* valor entero fuera del rango [18, 99], intentar crear o actualizar un empleado con esa edad debe resultar en un error HTTP 422, y el estado de la BD no debe cambiar.

**Validates: Requirements 1.4, 5.3**

### Property 4: Eliminación y ausencia posterior

*Para cualquier* empleado existente, eliminarlo y luego intentar recuperarlo por su `id` debe retornar HTTP 404, y la lista total de empleados debe decrementar en exactamente uno.

**Validates: Requirements 6.1, 6.2, 4.3**

### Property 5: Actualización parcial preserva campos no modificados

*Para cualquier* empleado existente y cualquier subconjunto de campos a actualizar, los campos no incluidos en la actualización deben mantener sus valores originales tras la operación PUT.

**Validates: Requirements 5.1, 5.5**

### Property 6: Lista completa refleja el estado real

*Para cualquier* secuencia de operaciones de creación y eliminación, la lista retornada por GET `/empleados` debe contener exactamente los empleados que han sido creados y no eliminados.

**Validates: Requirements 4.1, 4.4**

---

## Error Handling

### Estrategia general

- **Errores de validación (422)**: Manejados automáticamente por FastAPI/Pydantic. No requieren código adicional.
- **Recurso no encontrado (404)**: El repositorio retorna `None`; el endpoint lanza `HTTPException(status_code=404)`.
- **Conflicto de unicidad (409)**: El repositorio captura `IntegrityError` de SQLAlchemy y lanza `HTTPException(status_code=409)`.
- **Fallo de conexión a BD**: Capturado en el evento `startup` de FastAPI; se registra en logs y se detiene la aplicación.
- **Otros errores de BD en startup**: Se registran en logs pero la aplicación continúa.

### Manejo de `IntegrityError` en el repositorio

```python
from sqlalchemy.exc import IntegrityError

def crear_empleado(session: Session, empleado: EmpleadoCreate) -> Empleado:
    db_empleado = Empleado.model_validate(empleado)
    session.add(db_empleado)
    try:
        session.commit()
        session.refresh(db_empleado)
        return db_empleado
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="El correo ya está registrado")
```

---

## Testing Strategy

### Enfoque dual: pruebas unitarias + pruebas de propiedades

La estrategia combina:
- **Pruebas unitarias**: Verifican ejemplos concretos, casos límite y condiciones de error.
- **Pruebas de propiedades (PBT)**: Verifican propiedades universales sobre rangos amplios de entradas usando `hypothesis`.

### Librería de PBT

Se usará **[Hypothesis](https://hypothesis.readthedocs.io/)** (Python), la librería estándar de property-based testing para Python.

```
hypothesis>=6.100.0
```

Cada prueba de propiedad se configura con mínimo 100 iteraciones:
```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=100)
@given(...)
def test_property_N(...):
    ...
```

### Configuración de pruebas

- Framework: **pytest**
- BD de pruebas: SQLite en memoria (`sqlite:///:memory:`)
- Cada prueba usa una sesión aislada para evitar contaminación de estado

### Etiquetado de pruebas de propiedad

Cada prueba de propiedad debe incluir un comentario de referencia:
```python
# Feature: crud-empleados, Property N: <texto de la propiedad>
```

### Pruebas unitarias (ejemplos concretos)

- Crear empleado con datos válidos → HTTP 201
- Crear empleado con correo duplicado → HTTP 409
- Crear empleado con edad fuera de rango → HTTP 422
- Obtener empleado inexistente → HTTP 404
- Eliminar empleado existente → HTTP 200 + mensaje
- Eliminar empleado inexistente → HTTP 404
- Actualizar empleado con correo de otro → HTTP 409
- Lista vacía → HTTP 200 + `[]`

### Pruebas de propiedades (universales)

Cada propiedad del diseño se implementa como una prueba de propiedad independiente:

| Prueba                          | Propiedad | Requisitos |
|---------------------------------|-----------|------------|
| `test_round_trip_crear_leer`    | Property 1 | 3.1, 3.4, 4.2 |
| `test_unicidad_correo`          | Property 2 | 1.3, 5.4 |
| `test_validacion_edad`          | Property 3 | 1.4, 5.3 |
| `test_eliminacion_ausencia`     | Property 4 | 6.1, 6.2, 4.3 |
| `test_actualizacion_parcial`    | Property 5 | 5.1, 5.5 |
| `test_lista_estado_real`        | Property 6 | 4.1, 4.4 |

### Diseño de la interfaz web (`templates/index.html` + `templates/style.css`)

- Paleta de colores: gradiente moderno (azul-violeta), tarjetas con sombra, tipografía sans-serif.
- Tabla responsiva con hover effects.
- Formulario de creación siempre visible; formulario de edición aparece en modal con overlay semitransparente.
- Operaciones CRUD desde la web usan `fetch` (JavaScript) para llamar a la API REST sin recargar la página completa.
- Mensajes de éxito/error mostrados con notificaciones toast en la esquina superior derecha.
- El bloque `<script>` está envuelto en `{% raw %}...{% endraw %}` para evitar que Jinja2 interprete la sintaxis `{{ }}` de JavaScript/JSDoc como expresiones de template.
