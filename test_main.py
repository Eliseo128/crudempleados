"""
Suite de pruebas para CRUD Empleados.

Combina:
- Pruebas unitarias con pytest + TestClient (httpx)
- Pruebas de propiedades (PBT) con hypothesis

La BD de pruebas es SQLite en memoria (sqlite:///:memory:) para aislamiento.
"""
import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings, strategies as st
from sqlmodel import Session, SQLModel, create_engine, StaticPool

# Importamos los módulos del proyecto
import conectabd
from main import app
from models import Empleado


# ──────────────────────────────────────────────────────────────
# Fixtures: BD en memoria aislada por cada prueba
# ──────────────────────────────────────────────────────────────

@pytest.fixture(name="session")
def session_fixture():
    """Provee una sesión SQLite en memoria aislada."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    """Provee un TestClient con la BD en memoria sobreescribiendo get_session."""
    def get_session_override():
        yield session

    app.dependency_overrides[conectabd.get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


# ──────────────────────────────────────────────────────────────
# Pruebas Unitarias (casos concretos)
# ──────────────────────────────────────────────────────────────

class TestCrearEmpleado:
    def test_crear_empleado_valido_retorna_201(self, client):
        """Crear empleado con datos válidos → HTTP 201 con id asignado."""
        resp = client.post("/empleados", json={
            "nombre": "Ana García", "edad": 30, "correo": "ana@test.com"
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["id"] is not None
        assert data["nombre"] == "Ana García"
        assert data["edad"] == 30
        assert data["correo"] == "ana@test.com"

    def test_crear_empleado_correo_duplicado_retorna_409(self, client):
        """Crear dos empleados con el mismo correo → HTTP 409."""
        client.post("/empleados", json={
            "nombre": "Pedro", "edad": 25, "correo": "dup@test.com"
        })
        resp = client.post("/empleados", json={
            "nombre": "Luis", "edad": 28, "correo": "dup@test.com"
        })
        assert resp.status_code == 409
        assert "correo" in resp.json()["detail"].lower()

    def test_crear_empleado_edad_menor_18_retorna_422(self, client):
        """Crear empleado con edad < 18 → HTTP 422."""
        resp = client.post("/empleados", json={
            "nombre": "Joven", "edad": 17, "correo": "joven@test.com"
        })
        assert resp.status_code == 422

    def test_crear_empleado_edad_mayor_99_retorna_422(self, client):
        """Crear empleado con edad > 99 → HTTP 422."""
        resp = client.post("/empleados", json={
            "nombre": "Anciano", "edad": 100, "correo": "anciano@test.com"
        })
        assert resp.status_code == 422

    def test_crear_empleado_correo_invalido_retorna_422(self, client):
        """Crear empleado con correo de formato inválido → HTTP 422."""
        resp = client.post("/empleados", json={
            "nombre": "María", "edad": 30, "correo": "no-es-un-correo"
        })
        assert resp.status_code == 422

    def test_crear_empleado_nombre_vacio_retorna_422(self, client):
        """Crear empleado con nombre vacío → HTTP 422."""
        resp = client.post("/empleados", json={
            "nombre": "", "edad": 30, "correo": "vacio@test.com"
        })
        assert resp.status_code == 422


class TestLeerEmpleados:
    def test_lista_vacia_retorna_200_con_lista_vacia(self, client):
        """Lista sin empleados → HTTP 200 + lista vacía."""
        resp = client.get("/empleados")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_listar_empleados_con_datos(self, client):
        """Lista con empleados → retorna todos los empleados."""
        client.post("/empleados", json={"nombre": "A", "edad": 20, "correo": "a@t.com"})
        client.post("/empleados", json={"nombre": "B", "edad": 21, "correo": "b@t.com"})
        resp = client.get("/empleados")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_obtener_empleado_existente_retorna_200(self, client):
        """Obtener empleado por id existente → HTTP 200 con datos correctos."""
        created = client.post("/empleados", json={
            "nombre": "Carlos", "edad": 35, "correo": "carlos@t.com"
        }).json()
        resp = client.get(f"/empleados/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "Carlos"

    def test_obtener_empleado_inexistente_retorna_404(self, client):
        """Obtener empleado con id que no existe → HTTP 404."""
        resp = client.get("/empleados/99999")
        assert resp.status_code == 404


class TestActualizarEmpleado:
    def test_actualizar_empleado_valido_retorna_200(self, client):
        """Actualizar empleado existente → HTTP 200 con datos actualizados."""
        emp = client.post("/empleados", json={
            "nombre": "Original", "edad": 25, "correo": "orig@t.com"
        }).json()
        resp = client.put(f"/empleados/{emp['id']}", json={"nombre": "Actualizado"})
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "Actualizado"

    def test_actualizar_empleado_inexistente_retorna_404(self, client):
        """Actualizar id inexistente → HTTP 404."""
        resp = client.put("/empleados/99999", json={"nombre": "X"})
        assert resp.status_code == 404

    def test_actualizar_correo_duplicado_retorna_409(self, client):
        """Actualizar correo con uno ya registrado por otro → HTTP 409."""
        client.post("/empleados", json={"nombre": "E1", "edad": 20, "correo": "e1@t.com"})
        e2 = client.post("/empleados", json={"nombre": "E2", "edad": 21, "correo": "e2@t.com"}).json()
        resp = client.put(f"/empleados/{e2['id']}", json={"correo": "e1@t.com"})
        assert resp.status_code == 409

    def test_actualizar_edad_invalida_retorna_422(self, client):
        """Actualizar con edad fuera de rango → HTTP 422."""
        emp = client.post("/empleados", json={
            "nombre": "Test", "edad": 30, "correo": "test@t.com"
        }).json()
        resp = client.put(f"/empleados/{emp['id']}", json={"edad": 5})
        assert resp.status_code == 422


class TestEliminarEmpleado:
    def test_eliminar_empleado_existente_retorna_200(self, client):
        """Eliminar empleado existente → HTTP 200 con mensaje."""
        emp = client.post("/empleados", json={
            "nombre": "Para borrar", "edad": 40, "correo": "borrar@t.com"
        }).json()
        resp = client.delete(f"/empleados/{emp['id']}")
        assert resp.status_code == 200
        assert "mensaje" in resp.json()

    def test_eliminar_empleado_inexistente_retorna_404(self, client):
        """Eliminar id inexistente → HTTP 404."""
        resp = client.delete("/empleados/99999")
        assert resp.status_code == 404


class TestInterfazWeb:
    def test_interfaz_web_retorna_200(self, client):
        """GET / → HTTP 200 con HTML."""
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]

    def test_docs_disponibles(self, client):
        """GET /docs → HTTP 200 (Swagger UI disponible)."""
        resp = client.get("/docs")
        assert resp.status_code == 200


# ──────────────────────────────────────────────────────────────
# Pruebas de Propiedades (PBT con Hypothesis)
# ──────────────────────────────────────────────────────────────

def make_client_for_property():
    """Crea un TestClient con BD en memoria para pruebas de propiedad."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    session = Session(engine)

    def get_session_override():
        yield session

    app.dependency_overrides[conectabd.get_session] = get_session_override
    return TestClient(app), session


# Feature: crud-empleados, Property 1: round-trip crear/leer
@settings(max_examples=50)
@given(
    nombre=st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('L', 'N', 'Zs'))),
    edad=st.integers(min_value=18, max_value=99),
    correo=st.emails(),
)
def test_round_trip_crear_leer(nombre, edad, correo):
    """Property 1: Crear y luego recuperar un empleado debe retornar los mismos datos."""
    client, _ = make_client_for_property()
    try:
        resp_crear = client.post("/empleados", json={
            "nombre": nombre.strip() or "X",
            "edad": edad,
            "correo": correo,
        })
        if resp_crear.status_code != 201:
            return  # Datos inválidos según el modelo — skip
        emp = resp_crear.json()
        resp_leer = client.get(f"/empleados/{emp['id']}")
        assert resp_leer.status_code == 200
        leido = resp_leer.json()
        assert leido["nombre"] == emp["nombre"]
        assert leido["edad"] == edad
        # email-validator normaliza el dominio a minúsculas (RFC 5321),
        # por lo que comparamos contra el correo ya almacenado (normalizado).
        assert leido["correo"] == emp["correo"]
    finally:
        app.dependency_overrides.clear()


# Feature: crud-empleados, Property 2: unicidad de correo
@settings(max_examples=50)
@given(correo=st.emails())
def test_unicidad_correo(correo):
    """Property 2: Crear dos empleados con el mismo correo debe retornar HTTP 409."""
    client, _ = make_client_for_property()
    try:
        r1 = client.post("/empleados", json={"nombre": "Emp1", "edad": 25, "correo": correo})
        if r1.status_code != 201:
            return  # correo rechazado por validación — skip
        total_antes = len(client.get("/empleados").json())
        r2 = client.post("/empleados", json={"nombre": "Emp2", "edad": 26, "correo": correo})
        assert r2.status_code == 409
        total_despues = len(client.get("/empleados").json())
        assert total_despues == total_antes
    finally:
        app.dependency_overrides.clear()


# Feature: crud-empleados, Property 3: validación de rango de edad
@settings(max_examples=50)
@given(edad=st.one_of(st.integers(max_value=17), st.integers(min_value=100)))
def test_validacion_edad(edad):
    """Property 3: Crear empleado con edad fuera de [18,99] debe retornar HTTP 422."""
    client, _ = make_client_for_property()
    try:
        total_antes = len(client.get("/empleados").json())
        resp = client.post("/empleados", json={
            "nombre": "Test", "edad": edad, "correo": "prop3@test.com"
        })
        assert resp.status_code == 422
        total_despues = len(client.get("/empleados").json())
        assert total_despues == total_antes
    finally:
        app.dependency_overrides.clear()


# Feature: crud-empleados, Property 4: eliminación y ausencia posterior
@settings(max_examples=50)
@given(edad=st.integers(min_value=18, max_value=99), correo=st.emails())
def test_eliminacion_ausencia(edad, correo):
    """Property 4: Eliminar un empleado y luego recuperarlo por id debe retornar HTTP 404."""
    client, _ = make_client_for_property()
    try:
        r = client.post("/empleados", json={"nombre": "Borrar", "edad": edad, "correo": correo})
        if r.status_code != 201:
            return
        emp_id = r.json()["id"]
        total_antes = len(client.get("/empleados").json())
        del_resp = client.delete(f"/empleados/{emp_id}")
        assert del_resp.status_code == 200
        get_resp = client.get(f"/empleados/{emp_id}")
        assert get_resp.status_code == 404
        total_despues = len(client.get("/empleados").json())
        assert total_despues == total_antes - 1
    finally:
        app.dependency_overrides.clear()


# Feature: crud-empleados, Property 5: actualización parcial preserva campos no modificados
@settings(max_examples=50)
@given(
    edad_orig=st.integers(min_value=18, max_value=98),
    nueva_edad=st.integers(min_value=18, max_value=99),
)
def test_actualizacion_parcial(edad_orig, nueva_edad):
    """Property 5: Actualizar solo la edad no debe cambiar nombre ni correo."""
    client, _ = make_client_for_property()
    try:
        correo_unico = f"prop5_{edad_orig}_{nueva_edad}@test.com"
        r = client.post("/empleados", json={
            "nombre": "NombreOriginal", "edad": edad_orig, "correo": correo_unico
        })
        if r.status_code != 201:
            return
        emp = r.json()
        upd = client.put(f"/empleados/{emp['id']}", json={"edad": nueva_edad})
        assert upd.status_code == 200
        updated = upd.json()
        assert updated["nombre"] == emp["nombre"]
        assert updated["correo"] == emp["correo"]
        assert updated["edad"] == nueva_edad
    finally:
        app.dependency_overrides.clear()


# Feature: crud-empleados, Property 6: lista refleja estado real
@settings(max_examples=30)
@given(correos=st.lists(st.emails(), min_size=0, max_size=6, unique=True))
def test_lista_estado_real(correos):
    """Property 6: La lista de empleados debe reflejar exactamente los creados y no eliminados."""
    client, _ = make_client_for_property()
    try:
        ids_creados = []
        for i, correo in enumerate(correos):
            r = client.post("/empleados", json={
                "nombre": f"Emp{i}", "edad": 20 + (i % 50), "correo": correo
            })
            if r.status_code == 201:
                ids_creados.append(r.json()["id"])

        assert len(client.get("/empleados").json()) == len(ids_creados)

        # Eliminar la mitad y verificar
        mitad = ids_creados[: len(ids_creados) // 2]
        for emp_id in mitad:
            client.delete(f"/empleados/{emp_id}")

        restantes = len(ids_creados) - len(mitad)
        assert len(client.get("/empleados").json()) == restantes
    finally:
        app.dependency_overrides.clear()
