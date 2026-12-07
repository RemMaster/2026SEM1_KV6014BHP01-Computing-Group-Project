import os
import webbrowser
from pathlib import Path
from database import initialise
from server import build_server


def main():
    base = Path(__file__).resolve().parent
    db = base / "instance" / "eventcrew.sqlite3"
    first = initialise(db, seed=True)
    cert, key = os.environ.get("EC_TLS_CERT"), os.environ.get("EC_TLS_KEY")
    try:
        server = build_server(db, port=8000, cert=cert, key=key)
    except OSError:
        server = build_server(db, port=0, cert=cert, key=key)
    url = f"{'https' if server.tls else 'http'}://127.0.0.1:{server.server_port}/"
    print(f"Eventcrew local security foundation: {url}", flush=True)
    print(f"Fictional account credentials: {base / 'instance' / 'DEMO-ACCOUNTS.txt'}", flush=True)
    print("Local HTTP is not production HTTPS. Stop with Ctrl+C.", flush=True)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
