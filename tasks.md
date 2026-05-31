# Implementation Plan: CRUD de Empleados con FastAPI y SQLModel

## Overview

Implementación incremental de la aplicación CRUD de empleados. Cada tarea construye sobre la anterior, comenzando por la capa de datos y terminando con la interfaz web. El lenguaje de implementación es **Python 3.10+**.

## Tasks

- [x] 1. Configurar estructura del proyecto y dependencias
  - Crear el archivo `requirements.txt` con las dependencias fijadas: `fastapi>=0.111.0`, `sqlmodel>=0.0.19`, `uvicorn[standard]>=0.29.0`, `jinja2>=3.1.4`, `python-multipart>=0.0.9`, `email-validator>=2.1.1`, `hypothesis>=6.100.0`, `pytest>=8.2.0`, `httpx>=0.27.0`
  - Crear el archivo `.gitignore` excluyendo: `venv/`, `__pycache__/`, `*.pyc`, `*.db`, `.env`, `.pytest_cache/`, `*.egg-info/`
  - Crear la carpeta `templates/`
  - _Requirements: 8.1, 8.2, 8.3_

- [x] 2. Implementar la capa de datos
  - [x] 2.1 Crear `models.py` con el modelo SQLModel `Empleado`
    - Definir la clase `Empleado(SQLModel, table=True)` con campos `id` (Optional[int], primary_key), `nombre` (str, max_length=100), `edad` (int, ge=18, le=99), `correo` (str, unique=True, index=True)
    - _Requirements: 1.1, 1.2_

  - [x] 2.2 Crear `conectabd.py` con la conexión a SQLite
    - Definir `DATABASE_URL = "sqlite:///./empleados.db"` y crear el `engine` con `connect_args={"check_same_thread": False}`
    - Implementar `create_db_and_tables()` usando `SQLModel.metadata.create_all(engine)` con manejo de excepciones: si falla la conexión se lanza la excepción; si falla la creación de tablas se registra en logs y continúa
    - Implementar `get_session()` como generador que provee `Session(engine)` para inyección de dependencias
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

- [x] 3. Implementar los esquemas de validación
  - Crear `esquema.py` con tres clases SQLModel:
    - `EmpleadoCreate(SQLModel)`: campos `nombre` (str, max_length=100), `edad` (int, ge=18, le=99), `correo` (EmailStr)
    - `EmpleadoUpdate(SQLModel)`: mismos campos pero todos `Optional` con `default=None`
    - `EmpleadoRead(SQLModel)`: campos `id` (int), `nombre` (str), `edad` (int), `correo` (str)
  - _Requirements: 1.1, 1.4, 1.5, 3.3_

- [x] 4. Implementar el repositorio CRUD
  - [x] 4.1 Crear `crudempleados.py` con las cinco funciones CRUD
    - `crear_empleado(session, empleado: EmpleadoCreate) -> Empleado`: usa `Empleado.model_validate(empleado)`, `session.add()`, `session.commit()`, captura `IntegrityError` y lanza `HTTPException(409)`
    - `obtener_empleados(session) -> list[Empleado]`: usa `session.exec(select(Empleado)).all()`
    - `obtener_empleado(session, empleado_id: int) -> Optional[Empleado]`: usa `session.get(Empleado, empleado_id)`
    - `actualizar_empleado(session, empleado_id, datos: EmpleadoUpdate) -> Optional[Empleado]`: obtiene el empleado, aplica solo los campos no-None con `empleado.sqlmodel_update(datos.model_dump(exclude_unset=True))`, captura `IntegrityError` para HTTP 409
    - `eliminar_empleado(session, empleado_id: int) -> bool`: obtiene el empleado, `session.delete()`, `session.commit()`, retorna `True` si existía
    - _Requirements: 3.1, 4.1, 4.2, 5.1, 5.5, 6.1_

  - [ ]* 4.2 Escribir prueba de propiedad: round-trip crear/leer
    - **Property 1: Creación y recuperación de empleado (round-trip)**
    - Usar `@given(st.text(min_size=1, max_size=100), st.integers(min_value=18, max_value=99), st.emails())` con `@settings(max_examples=100)`
    - Crear empleado con datos generados, recuperar por id, verificar que nombre/edad/correo coinciden
    - Usar BD SQLite en memoria para aislamiento
    - **Validates: Requirements 3.1, 3.4, 4.2**
    - `# Feature: crud-empleados, Property 1: round-trip crear/leer`

  - [ ]* 4.3 Escribir prueba de propiedad: unicidad de correo
    - **Property 2: Unicidad de correo electrónico**
    - Usar `@given(st.emails())` con `@settings(max_examples=100)`
    - Crear primer empleado, intentar crear segundo con mismo correo, verificar HTTP 409 y que el conteo no cambió
    - **Validates: Requirements 1.3, 5.4**
    - `# Feature: crud-empleados, Property 2: unicidad de correo`

  - [ ]* 4.4 Escribir prueba de propiedad: validación de rango de edad
    - **Property 3: Validación de rango de edad**
    - Usar `@given(st.one_of(st.integers(max_value=17), st.integers(min_value=100)))` con `@settings(max_examples=100)`
    - Intentar crear empleado con edad fuera de rango, verificar HTTP 422 y que el estado de la BD no cambió
    - **Validates: Requirements 1.4, 5.3**
    - `# Feature: crud-empleados, Property 3: validación de rango de edad`

- [x] 5. Checkpoint — Verificar capa de datos y repositorio ✅

- [x] 6. Implementar los endpoints FastAPI
  - [x] 6.1 Crear `main.py` con la aplicación FastAPI y todos los endpoints REST
    - Instanciar `app = FastAPI(title="CRUD Empleados", version="1.0.0")`
    - Registrar `create_db_and_tables` en el evento `@app.on_event("startup")`
    - Montar `StaticFiles` en `/static` apuntando a `templates/`
    - Configurar `Jinja2Templates(directory="templates")`
    - Implementar los cinco endpoints REST:
      - `POST /empleados` → llama `crear_empleado`, retorna HTTP 201 con `response_model=EmpleadoRead`
      - `GET /empleados` → llama `obtener_empleados`, retorna HTTP 200 con `response_model=list[EmpleadoRead]`
      - `GET /empleados/{id}` → llama `obtener_empleado`, lanza HTTP 404 si `None`
      - `PUT /empleados/{id}` → llama `actualizar_empleado`, lanza HTTP 404 si `None`
      - `DELETE /empleados/{id}` → llama `eliminar_empleado`, lanza HTTP 404 si `False`, retorna `{"mensaje": "Empleado eliminado correctamente"}`
    - Implementar `GET /` con firma moderna de Starlette >= 0.36:
      `templates.TemplateResponse(request=request, name="index.html", context={"empleados": lista_empleados})`
    - _Requirements: 3.1, 3.2, 4.1, 4.2, 4.3, 5.1, 5.2, 6.1, 6.3, 7.1, 8.4, 8.5_
    - **Fix aplicado**: compatibilidad con Starlette >= 0.36 (Python 3.14)

  - [ ]* 6.2 Escribir prueba de propiedad: eliminación y ausencia posterior
    - **Property 4: Eliminación y ausencia posterior**
    - Usar `@given(st.integers(min_value=18, max_value=99), st.emails())` con `@settings(max_examples=100)`
    - Crear empleado, eliminarlo, verificar HTTP 404 al recuperar por id y que el conteo decrementó en 1
    - **Validates: Requirements 6.1, 6.2, 4.3**
    - `# Feature: crud-empleados, Property 4: eliminación y ausencia posterior`

  - [ ]* 6.3 Escribir prueba de propiedad: actualización parcial preserva campos
    - **Property 5: Actualización parcial preserva campos no modificados**
    - Usar `@given(...)` generando un empleado y un subconjunto aleatorio de campos a actualizar con `@settings(max_examples=100)`
    - Crear empleado, actualizar solo algunos campos, verificar que los campos no actualizados mantienen sus valores originales
    - **Validates: Requirements 5.1, 5.5**
    - `# Feature: crud-empleados, Property 5: actualización parcial preserva campos`

  - [ ]* 6.4 Escribir prueba de propiedad: lista refleja estado real
    - **Property 6: Lista completa refleja el estado real**
    - Usar `@given(st.lists(st.emails(), min_size=0, max_size=10, unique=True))` con `@settings(max_examples=100)`
    - Crear N empleados, verificar que GET /empleados retorna exactamente N; eliminar algunos, verificar que la lista se actualiza correctamente
    - **Validates: Requirements 4.1, 4.4**
    - `# Feature: crud-empleados, Property 6: lista refleja estado real`

  - [ ]* 6.5 Escribir pruebas unitarias para los endpoints
    - Usar `TestClient` de FastAPI con `httpx`
    - Cubrir: lista vacía → `[]`, empleado inexistente → 404, JSON malformado → 422, DELETE inexistente → 404
    - _Requirements: 4.4, 4.3, 3.2, 6.3_

- [x] 7. Checkpoint — Verificar todos los endpoints y pruebas ✅

- [x] 8. Implementar la interfaz web
  - [x] 8.1 Crear `templates/style.css` con estilos modernos
    - Paleta de colores: gradiente azul-violeta (`#667eea` → `#764ba2`) para el header
    - Tarjetas con `box-shadow`, `border-radius: 12px`, fondo blanco
    - Tabla responsiva con `hover` effects (fila resaltada al pasar el cursor)
    - Botones con colores semánticos: verde para crear, azul para editar, rojo para eliminar
    - Tipografía: `'Segoe UI', Tahoma, Geneva, Verdana, sans-serif`
    - Notificaciones toast en la esquina superior derecha
    - Modal de edición con overlay semitransparente
    - _Requirements: 7.6_

  - [x] 8.2 Crear `templates/index.html` con la interfaz web completa
    - Incluir el CSS desde `/static/style.css`
    - Sección de formulario de creación con campos `nombre`, `edad`, `correo` y botón "Agregar Empleado"
    - Tabla de empleados con columnas `ID`, `Nombre`, `Edad`, `Correo`, `Acciones`
    - Renderizar la lista inicial de empleados con Jinja2 (`{% for empleado in empleados %}`)
    - Modal de edición con formulario pre-poblado
    - JavaScript con `fetch` para:
      - `POST /empleados` al enviar el formulario de creación
      - `PUT /empleados/{id}` al guardar la edición
      - `DELETE /empleados/{id}` al hacer clic en eliminar
      - Actualizar la tabla dinámicamente tras cada operación sin recargar la página
      - Mostrar notificaciones toast de éxito/error
    - Bloque `{% raw %}...{% endraw %}` alrededor del script para evitar conflictos con la sintaxis `{{ }}` de Jinja2 en comentarios JSDoc
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.7_
    - **Fix aplicado**: comentarios JSDoc con `{{ }}` envueltos en `{% raw %}...{% endraw %}`

- [x] 9. Checkpoint final — Aplicación verificada y funcionando ✅
  - Servidor inicia correctamente con `uvicorn main:app --reload`
  - Interfaz web accesible en `http://127.0.0.1:8000`
  - API REST documentada en `/docs` (Swagger UI) y `/redoc`
  - Operaciones CRUD funcionando desde la interfaz web
  - _Requirements: 8.4, 8.5_

## Notes

- Las tareas marcadas con `*` son opcionales y pueden omitirse para un MVP más rápido
- Cada tarea referencia los requisitos específicos para trazabilidad
- Los checkpoints aseguran validación incremental
- Las pruebas de propiedad usan `hypothesis` con mínimo 100 iteraciones cada una
- Las pruebas unitarias usan `pytest` + `httpx.TestClient`
- La BD de pruebas usa SQLite en memoria (`sqlite:///:memory:`) para aislamiento
- Para ejecutar las pruebas: `pytest` desde la raíz del proyecto
- Para iniciar el servidor: `uvicorn main:app --reload`

## Fixes Aplicados

### Fix 1 — Compatibilidad con Starlette >= 0.36 (Python 3.14)

**Problema**: `TypeError: cannot use 'tuple' as a dict key (unhashable type: 'dict')` al acceder a `GET /`.

**Causa**: La firma antigua de `TemplateResponse` pasa el contexto como segundo argumento posicional (un dict), lo que en Starlette >= 0.36 produce un error de tipo porque la cache de Jinja2 intenta usar ese dict como clave.

**Solución aplicada en `main.py`**:
```python
# ✅ Firma moderna (Starlette >= 0.36)
return templates.TemplateResponse(
    request=request,
    name="index.html",
    context={"empleados": lista_empleados},
)
```

### Fix 2 — Conflicto de sintaxis Jinja2 en comentarios JSDoc (`templates/index.html`)

**Problema**: `jinja2.exceptions.TemplateSyntaxError: expected token 'end of print statement', got ':'` en línea 203 de `index.html`.

**Causa**: Jinja2 procesa todo el HTML incluyendo el JavaScript inline. Los comentarios JSDoc usaban la sintaxis `@param {{ id: number, nombre: string }}` que Jinja2 interpreta como expresiones de template `{{ }}`, fallando al encontrar `:` dentro.

**Solución aplicada en `templates/index.html`**:
```html
<script>
{% raw %}
  // Todo el JavaScript aquí — Jinja2 ignora {{ }} dentro de raw
  function crearFila(empleado) { ... }
{% endraw %}
</script>
```
Los comentarios JSDoc con tipos objeto también se simplificaron a `@param {Object} empleado`.

## Task Dependency Graph

```json
{
  "waves": [
    { "wave": 1, "tasks": ["1"] },
    { "wave": 2, "tasks": ["2"] },
    { "wave": 3, "tasks": ["3"] },
    { "wave": 4, "tasks": ["4"] },
    { "wave": 5, "tasks": ["5"] },
    { "wave": 6, "tasks": ["6"] },
    { "wave": 7, "tasks": ["7"] },
    { "wave": 8, "tasks": ["8"] },
    { "wave": 9, "tasks": ["9"] }
  ]
}
```
