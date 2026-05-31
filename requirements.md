# Requirements Document

## Estado del Proyecto

**✅ Implementado y funcionando** — Todos los requisitos han sido implementados y verificados.

- Servidor: `uvicorn main:app --reload` → `http://127.0.0.1:8000`
- API REST: `http://127.0.0.1:8000/docs`
- Entorno: Python 3.14 + dependencias instaladas vía `pip install -r requirements.txt`

## Introduction

Este documento describe los requisitos para una aplicación web CRUD de empleados construida con FastAPI y SQLModel. La aplicación permite gestionar un registro de empleados con operaciones de creación, lectura, actualización y eliminación, expuestas tanto a través de una API REST como de una interfaz web moderna con Jinja2.

## Glossary

- **Sistema**: La aplicación web CRUD de empleados basada en FastAPI.
- **Empleado**: Entidad principal del sistema con campos id, nombre, edad y correo.
- **API**: Interfaz de programación REST expuesta por FastAPI.
- **BD**: Base de datos SQLite gestionada mediante SQLModel.
- **Interfaz_Web**: Página HTML servida por Jinja2 que permite interactuar con el sistema desde el navegador.
- **CRUD**: Conjunto de operaciones Crear, Leer, Actualizar y Eliminar sobre la entidad Empleado.
- **Repositorio**: Capa de acceso a datos implementada en `crudempleados.py`.
- **Sesión**: Objeto de sesión de SQLModel que gestiona la conexión activa a la BD.

---

## Requirements

### Requirement 1: Gestión del modelo de datos de Empleado

**User Story:** Como desarrollador, quiero un modelo de datos bien definido para la entidad Empleado, para que el sistema pueda almacenar y validar la información de cada empleado de forma consistente.

#### Acceptance Criteria

1. THE Sistema SHALL definir la entidad Empleado con los campos: `id` (entero, clave primaria, autoincremental), `nombre` (cadena, obligatorio, máximo 100 caracteres), `edad` (entero, obligatorio, entre 18 y 99), y `correo` (cadena, obligatorio, formato de correo electrónico válido, único).
2. THE Sistema SHALL utilizar SQLModel para definir el modelo de forma que sirva tanto como tabla de base de datos como esquema de validación.
3. WHEN se intenta crear un Empleado con un correo ya registrado, THE Sistema SHALL rechazar la operación y retornar un error con código HTTP 409.
4. WHEN se intenta crear un Empleado con edad fuera del rango 18–99, THE Sistema SHALL rechazar la operación y retornar un error con código HTTP 422.
5. WHEN se intenta crear un Empleado con un correo con formato inválido, THE Sistema SHALL rechazar la operación y retornar un error con código HTTP 422.

---

### Requirement 2: Conexión y configuración de la base de datos

**User Story:** Como desarrollador, quiero una capa de conexión a la base de datos centralizada, para que todos los componentes del sistema accedan a la BD de forma consistente y segura.

#### Acceptance Criteria

1. THE Sistema SHALL utilizar SQLite como motor de base de datos, almacenando el archivo en la ruta `./empleados.db`.
2. THE Sistema SHALL crear las tablas necesarias automáticamente al iniciar la aplicación si no existen.
3. WHEN la aplicación inicia y la conexión a la BD es exitosa, THE Sistema SHALL verificar que las tablas existen antes de aceptar peticiones.
4. THE Sistema SHALL proveer una función generadora de sesiones de BD que sea utilizada como dependencia inyectable en FastAPI.
5. IF la conexión a la BD falla al iniciar, THEN THE Sistema SHALL registrar el error en los logs y detener el inicio de la aplicación sin intentar verificar las tablas.
6. IF la creación de tablas u otras operaciones de BD fallan al iniciar (sin ser fallo de conexión), THEN THE Sistema SHALL registrar el error en los logs y continuar el inicio de la aplicación.

---

### Requirement 3: Operación Crear Empleado

**User Story:** Como usuario, quiero poder registrar nuevos empleados en el sistema, para que su información quede almacenada y disponible para consulta.

#### Acceptance Criteria

1. WHEN se envía una petición POST a `/empleados` con datos válidos de un empleado, THE Sistema SHALL crear el registro en la BD y retornar el empleado creado con su `id` asignado y código HTTP 201.
2. WHEN se envía una petición POST a `/empleados` con campos faltantes, inválidos o con JSON malformado, THE Sistema SHALL retornar un error de validación con código HTTP 422 y detalles de los campos inválidos.
3. THE Sistema SHALL aceptar el cuerpo de la petición en formato JSON con los campos `nombre`, `edad` y `correo`.
4. WHEN un empleado es creado exitosamente, THE Sistema SHALL retornar la representación completa del empleado incluyendo el `id` generado.

---

### Requirement 4: Operación Leer Empleado(s)

**User Story:** Como usuario, quiero poder consultar la lista de empleados y los detalles de un empleado específico, para que pueda visualizar la información almacenada.

#### Acceptance Criteria

1. WHEN se envía una petición GET a `/empleados`, THE Sistema SHALL retornar la lista completa de empleados registrados con código HTTP 200.
2. WHEN se envía una petición GET a `/empleados/{id}` con un `id` existente, THE Sistema SHALL retornar los datos del empleado correspondiente con código HTTP 200.
3. WHEN se envía una petición GET a `/empleados/{id}` con un `id` inexistente, THE Sistema SHALL retornar un error con código HTTP 404 y un mensaje descriptivo.
4. WHEN no existen empleados registrados, THE Sistema SHALL retornar una lista vacía con código HTTP 200.
5. THE Sistema SHALL retornar los datos de cada empleado incluyendo todos los campos: `id`, `nombre`, `edad` y `correo`.

---

### Requirement 5: Operación Actualizar Empleado

**User Story:** Como usuario, quiero poder modificar los datos de un empleado existente, para que la información del sistema se mantenga actualizada.

#### Acceptance Criteria

1. WHEN se envía una petición PUT a `/empleados/{id}` con datos válidos y un `id` existente, THE Sistema SHALL actualizar el registro en la BD y retornar el empleado actualizado con código HTTP 200.
2. WHEN se envía una petición PUT a `/empleados/{id}` con un `id` inexistente, THE Sistema SHALL retornar un error con código HTTP 404.
3. WHEN se envía una petición PUT a `/empleados/{id}` con datos inválidos, THE Sistema SHALL retornar un error de validación con código HTTP 422.
4. WHEN se actualiza el correo de un empleado con un correo ya registrado por otro empleado, THE Sistema SHALL rechazar la operación y retornar un error con código HTTP 409.
5. THE Sistema SHALL permitir actualizar cualquier combinación de campos (`nombre`, `edad`, `correo`) en una sola petición.

---

### Requirement 6: Operación Eliminar Empleado

**User Story:** Como usuario, quiero poder eliminar un empleado del sistema, para que los registros obsoletos no permanezcan en la base de datos.

#### Acceptance Criteria

1. WHEN se envía una petición DELETE a `/empleados/{id}` con un `id` existente, THE Sistema SHALL eliminar el registro de la BD y retornar un mensaje de confirmación con código HTTP 200.
2. WHEN un empleado es eliminado exitosamente, THE Sistema SHALL retornar un mensaje JSON confirmando la eliminación, por ejemplo `{"mensaje": "Empleado eliminado correctamente"}`.
3. WHEN se envía una petición DELETE a `/empleados/{id}` con un `id` inexistente, THE Sistema SHALL retornar un error con código HTTP 404 sin cuerpo de mensaje JSON.

---

### Requirement 7: Interfaz Web con Jinja2

**User Story:** Como usuario final, quiero una interfaz web moderna y funcional, para que pueda gestionar los empleados desde el navegador sin necesidad de usar herramientas de API directamente.

#### Acceptance Criteria

1. WHEN se accede a la ruta raíz `/`, THE Sistema SHALL servir la página `templates/index.html` renderizada con Jinja2 mostrando la lista actual de empleados.
2. THE Interfaz_Web SHALL mostrar un formulario para crear nuevos empleados con campos para `nombre`, `edad` y `correo`.
3. THE Interfaz_Web SHALL mostrar la lista de empleados en una tabla con columnas para `id`, `nombre`, `edad`, `correo` y acciones (editar, eliminar).
4. THE Interfaz_Web SHALL permitir eliminar un empleado directamente desde la tabla mediante un botón de acción.
5. THE Interfaz_Web SHALL permitir editar los datos de un empleado mediante un formulario de edición.
6. THE Sistema SHALL servir los archivos estáticos CSS desde `templates/style.css` para aplicar estilos modernos a la interfaz.
7. WHEN una operación CRUD se completa desde la interfaz web, THE Interfaz_Web SHALL actualizar la lista de empleados sin requerir recarga manual completa de la página.

---

### Requirement 8: Estructura del proyecto y configuración del entorno

**User Story:** Como desarrollador, quiero una estructura de proyecto clara y un entorno de desarrollo configurado, para que el proyecto sea fácil de instalar, ejecutar y mantener.

#### Acceptance Criteria

1. THE Sistema SHALL incluir un archivo `requirements.txt` con todas las dependencias del proyecto con versiones fijadas.
2. THE Sistema SHALL incluir un archivo `.gitignore` que excluya archivos de entorno virtual, caché de Python, la base de datos SQLite y otros archivos generados.
3. THE Sistema SHALL organizarse en los siguientes archivos: `main.py`, `models.py`, `esquema.py`, `crudempleados.py`, `conectabd.py`, `templates/index.html`, `templates/style.css`, `requirements.txt` y `.gitignore`.
4. THE Sistema SHALL ser ejecutable con el comando `uvicorn main:app --reload` desde la raíz del proyecto.
5. WHEN el servidor inicia correctamente, THE Sistema SHALL exponer la documentación automática de la API en `/docs` (Swagger UI) y `/redoc`.
