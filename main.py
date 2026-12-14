import socket
import threading
import time
import uvicorn
import webview

from backend.database import init_db
from backend.notifier import send_startup_toast
from backend.api import app


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port: int) -> None:
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


def main() -> None:
    init_db()
    send_startup_toast()

    port = find_free_port()
    server_thread = threading.Thread(target=start_server, args=(port,), daemon=True)
    server_thread.start()

    # Brief pause so FastAPI binds cleanly before PyWebView loads
    time.sleep(0.6)

    webview.create_window(
        title="ShelfLife — Warranty, Receipt & Subscription Vault",
        url=f"http://127.0.0.1:{port}",
        width=1180,
        height=780,
        min_size=(920, 620),
        background_color="#F8FAFC",
    )
    webview.start()


if __name__ == "__main__":
    main()