import unittest
from datetime import timedelta

from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.models.empresa import Empresa
from app.models.seguridad import Rol, Usuario, UsuarioRol
from app.utils.security import hash_password


class WebFrontendTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["SECRET_KEY"] = "test-flask-secret-longer-than-thirty-two-characters"
        self.app.config["JWT_SECRET_KEY"] = "test-jwt-secret-longer-than-thirty-two-characters"
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()

        company = Empresa(nombre="Empresa UI", base_latitud=-16.5, base_longitud=-68.1)
        role = Rol(nombre="Administrador")
        db.session.add_all([company, role, Rol(nombre="Operador"), Rol(nombre="Chofer")])
        db.session.flush()
        user = Usuario(
            empresa_id=company.id,
            nombre="Admin UI",
            email="admin@example.test",
            password_hash=hash_password("una-clave-segura-123"),
        )
        db.session.add(user)
        db.session.flush()
        db.session.add(UsuarioRol(usuario_id=user.id, rol_id=role.id))
        db.session.commit()
        self.company_id = company.id
        self.client = self.app.test_client()

    def test_root_redirects_to_login_and_temporary_menu_is_removed(self):
        response = self.client.get("/")
        removed_menu = self.client.get("/prueba")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login")
        self.assertEqual(removed_menu.status_code, 404)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def test_login_page_uses_local_assets_and_posts_http_only_jwt_cookies(self):
        page = self.client.get("/login")

        self.assertEqual(page.status_code, 200)
        self.assertIn(b"/static/vendor/bootstrap/css/bootstrap.min.css", page.data)
        self.assertNotIn(b"cdn.jsdelivr.net", page.data)
        self.assertIn("Content-Security-Policy", page.headers)

        response = self.client.post(
            "/login",
            data={
                "empresa_id": str(self.company_id),
                "email": "admin@example.test",
                "password": "una-clave-segura-123",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/admin")
        cookies = response.headers.getlist("Set-Cookie")
        access_cookie = next(
            cookie for cookie in cookies if cookie.startswith("access_token_cookie=")
        )
        self.assertIn("HttpOnly", access_cookie)
        self.assertTrue(any(cookie.startswith("csrf_access_token=") for cookie in cookies))

    def test_authenticated_pages_render_and_logout_requires_csrf(self):
        login = self.client.post(
            "/login",
            data={
                "empresa_id": str(self.company_id),
                "email": "admin@example.test",
                "password": "una-clave-segura-123",
            },
        )
        self.assertEqual(login.status_code, 302)

        dashboard = self.client.get("/admin")
        vehicles = self.client.get("/flota/vehiculos")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Buen d\xc3\xada, Admin", dashboard.data)
        self.assertEqual(vehicles.status_code, 200)
        self.assertIn(b"Veh", vehicles.data)

        missing_csrf = self.client.post("/logout", follow_redirects=False)
        self.assertEqual(missing_csrf.status_code, 302)

        csrf = self.client.get_cookie("csrf_access_token")
        logout = self.client.post(
            "/logout",
            data={"csrf_token": csrf.value},
            follow_redirects=False,
        )
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(logout.headers["Location"], "/login")

    def test_api_login_recovers_from_an_expired_browser_cookie(self):
        expired = create_access_token(
            identity="1",
            expires_delta=timedelta(seconds=-10),
            additional_claims={"empresa_id": self.company_id, "roles": ["Administrador"]},
        )
        self.client.set_cookie("access_token_cookie", expired)

        response = self.client.post(
            "/api/auth/login",
            json={
                "empresa_id": self.company_id,
                "email": "admin@example.test",
                "password": "una-clave-segura-123",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.json)


if __name__ == "__main__":
    unittest.main()
