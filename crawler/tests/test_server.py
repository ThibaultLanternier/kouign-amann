import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from server import create_app


class TestServerApiRouting(unittest.TestCase):
    def setUp(self):
        # TestClient is not used as a context manager, so the lifespan
        # (which reads the user's configuration) is not triggered
        self.client = TestClient(create_app())

    def test_health_is_served_under_api_prefix(self):
        response = self.client.get("/api/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual({"status": "ok"}, response.json())

    def test_unprefixed_health_is_not_served_as_api(self):
        response = self.client.get("/health")

        self.assertNotEqual({"status": "ok"}, response.json())

    def test_cors_preflight_from_ui_dev_server_is_allowed(self):
        response = self.client.options(
            "/api/heaps",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual(
            "http://localhost:3000",
            response.headers.get("access-control-allow-origin"),
        )


class TestServerUiHosting(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        ui_dir = Path(self.tmp_dir.name)

        (ui_dir / "index.html").write_text("<html>home</html>")
        (ui_dir / "heaps").mkdir()
        (ui_dir / "heaps" / "index.html").write_text("<html>heaps</html>")
        (ui_dir / "_next").mkdir()
        (ui_dir / "_next" / "app.js").write_text("console.log('ui');")

        self.client = TestClient(create_app(ui_dir=ui_dir))

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_root_serves_ui_index(self):
        response = self.client.get("/")

        self.assertEqual(200, response.status_code)
        self.assertEqual("<html>home</html>", response.text)

    def test_page_route_serves_page_index(self):
        response = self.client.get("/heaps/")

        self.assertEqual(200, response.status_code)
        self.assertEqual("<html>heaps</html>", response.text)

    def test_static_asset_is_served_as_javascript(self):
        response = self.client.get("/_next/app.js")

        self.assertEqual(200, response.status_code)
        self.assertIn("javascript", response.headers["content-type"])

    def test_api_takes_precedence_over_ui(self):
        response = self.client.get("/api/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual({"status": "ok"}, response.json())


class TestServerWithoutUi(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(ui_dir=None))

    def test_api_is_served_without_ui(self):
        response = self.client.get("/api/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual({"status": "ok"}, response.json())

    def test_root_returns_404_without_ui(self):
        response = self.client.get("/")

        self.assertEqual(404, response.status_code)
