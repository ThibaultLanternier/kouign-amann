import unittest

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
