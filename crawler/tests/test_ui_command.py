import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

# kouign-amann-ui.py is not importable by name because of the hyphens
_SCRIPT_PATH = Path(__file__).resolve().parent.parent / "kouign-amann-ui.py"
_spec = importlib.util.spec_from_file_location("kouign_amann_ui", _SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
kouign_amann_ui = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kouign_amann_ui)


class TestUiCommand(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()

    @patch("uvicorn.run")
    def test_defaults_bind_localhost_8000(self, uvicorn_run):
        result = self.runner.invoke(kouign_amann_ui.main, [])

        self.assertEqual(0, result.exit_code)
        uvicorn_run.assert_called_once()
        self.assertEqual("127.0.0.1", uvicorn_run.call_args.kwargs["host"])
        self.assertEqual(8000, uvicorn_run.call_args.kwargs["port"])

    @patch("uvicorn.run")
    def test_host_and_port_options(self, uvicorn_run):
        result = self.runner.invoke(
            kouign_amann_ui.main, ["--host", "0.0.0.0", "--port", "9000"]
        )

        self.assertEqual(0, result.exit_code)
        self.assertEqual("0.0.0.0", uvicorn_run.call_args.kwargs["host"])
        self.assertEqual(9000, uvicorn_run.call_args.kwargs["port"])

    @patch("uvicorn.run")
    def test_invalid_port_is_a_usage_error(self, uvicorn_run):
        result = self.runner.invoke(kouign_amann_ui.main, ["--port", "notanumber"])

        self.assertNotEqual(0, result.exit_code)
        self.assertIn("Invalid value for '--port'", result.output)
        uvicorn_run.assert_not_called()

    @patch("uvicorn.run")
    def test_out_of_range_port_is_a_usage_error(self, uvicorn_run):
        result = self.runner.invoke(kouign_amann_ui.main, ["--port", "70000"])

        self.assertNotEqual(0, result.exit_code)
        uvicorn_run.assert_not_called()
