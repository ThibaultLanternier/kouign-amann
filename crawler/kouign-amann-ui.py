import logging

import click
import uvicorn

from server import app

logger = logging.getLogger("app.ui")


@click.command()
@click.option(
    "--host",
    default="127.0.0.1",
    show_default=True,
    help="Address to listen on (use 0.0.0.0 to expose on the network).",
)
@click.option(
    "--port",
    default=8000,
    show_default=True,
    type=click.IntRange(1, 65535),
    help="Port to listen on.",
)
def main(host: str, port: int) -> None:
    """Start the Kouign-Amann web UI and its API."""
    logger.info(f"Kouign-Amann UI available at http://{host}:{port}/")

    # The app object is passed directly (no import string, no reload) so it
    # also works from a PyInstaller bundle
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
