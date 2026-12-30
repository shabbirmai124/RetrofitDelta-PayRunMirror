"""Run the single-user local dashboard."""

import argparse
import threading
import webbrowser

import uvicorn

from retrofit.api import create_app


class LocalServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started and options.open:
            threading.Thread(
                target=webbrowser.open,
                args=(f"http://127.0.0.1:{options.port}/",),
                daemon=True,
            ).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local RetrofitDelta dashboard")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    options = parser.parse_args()
    if not 1 <= options.port <= 65535:
        parser.error("Choose a port between 1 and 65535")
    LocalServer(uvicorn.Config(create_app(), host="127.0.0.1", port=options.port)).run()
