"""Private local server for the Windows desktop client."""
import mimetypes
import os
import sys
import threading
import socket
from pathlib import Path

import uvicorn


class DesktopServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started:
            print(f"READY {sockets[0].getsockname()[1]}", flush=True)
            # The shell holds a pipe open. End the server even on abnormal shell exit.
            def monitor():
                try:
                    sys.stdin.buffer.read(1)
                finally:
                    self.should_exit = True
            threading.Thread(target=monitor, daemon=True).start()


def main():
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    root = Path(__file__).resolve().parent
    base = Path(os.environ["LOCALAPPDATA"])
    if (root / "payroll.py").is_file():
        os.environ["PM_HOME"] = str(Path.home() / ".payrunmirror")
        os.environ.pop("PM_POSTGRES", None)
        from server import app, init
        init()
    else:
        from retrofit.api import create_app
        app = create_app(base / "RetrofitDelta" / "Data" / "workspace.sqlite")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(app, host="127.0.0.1", port=0, access_log=False,
                                log_level="warning", timeout_graceful_shutdown=60)
        DesktopServer(config).run(sockets=[sock])


if __name__ == "__main__":
    main()
