"""Portable Windows edition: serve the normal workspace on loopback only."""
from __future__ import annotations

import argparse
from http.client import HTTPException, HTTPSConnection
import io
import json
import multiprocessing
import os
from pathlib import Path
import re
from socketserver import ThreadingMixIn
import subprocess
import sys
from threading import Thread
from urllib.request import urlopen
import webbrowser
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from figurecheck import __version__, __build_timestamp__

PORT = 48751
ADDRESS = "127.0.0.1"


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    request_queue_size = 16
    allow_reuse_address = False


class LocalRequest(WSGIRequestHandler):
    def get_stderr(self):
        return io.StringIO()

    def log_message(self, *_):
        pass


def latest_offline_version():
    """Only the public manifest is requested. Never pass a local header, file, token or URL."""
    client = HTTPSConnection("figurecheck.app", timeout=8)
    try:
        client.request("GET", "/release.json", headers={"Accept": "application/json"})
        response = client.getresponse()
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0] != "application/json":
            raise ValueError
        manifest = json.loads(response.read(16_384))
        package = manifest.get("offline_windows", {})
        version = package.get("version")
        if version is None:
            return None
        if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", version):
            raise ValueError
        return version
    finally:
        client.close()


def local_only(application, port, quit_server):
    host = f"{ADDRESS}:{port}"

    def serve(environ, respond):
        def message(status, data):
            respond(status, [("Content-Type", "application/json"), ("Content-Length", str(len(data))),
                             ("Cache-Control", "no-store")])
            return [data]

        path, method = environ.get("PATH_INFO"), environ.get("REQUEST_METHOD")
        if (environ.get("REMOTE_ADDR") != ADDRESS or environ.get("HTTP_HOST") != host
                or environ.get("HTTP_SEC_FETCH_SITE", "") not in ("", "same-origin", "none")
                or environ.get("HTTP_ORIGIN", "") not in ("", "http://" + host)):
            return message("403 Forbidden", b"{}")
        if path == "/offline/version":
            return message("200 OK", json.dumps({"edition": "FigureCheck Offline",
                                                 "version": __version__, "build": __build_timestamp__}).encode())
        if path == "/offline/update":
            if (method != "POST" or environ.get("HTTP_X_FIGURECHECK") != "check-version"
                    or environ.get("CONTENT_LENGTH") not in ("", "0", None)):
                return message("403 Forbidden", b"{}")
            try:
                return message("200 OK", json.dumps({"version": latest_offline_version()}).encode())
            except (HTTPException, OSError, AttributeError, ValueError, RecursionError, TypeError):
                return message("503 Service Unavailable", b"{}")
        if path == "/offline/quit":
            if method != "POST" or environ.get("HTTP_X_FIGURECHECK") != "close":
                return message("403 Forbidden", b"{}")
            quit_server()
            return message("200 OK", b"{}")
        if path == "/offline/ai" and method == "POST":
            from figurecheck.web import offline_ai
            status, body = offline_ai.respond(environ)
            return message(f"{status.value} {status.phrase}", body)
        if path.startswith("/help/") or path in ("/feedback", "/auth/callback"):
            return message("404 Not Found", b"{}")
        if method == "POST" and (not re.fullmatch(r"[0-9]{1,9}", environ.get("CONTENT_LENGTH", ""))):
            return message("400 Bad Request", b"{}")

        def headers(status, values, *a):
            if any(k.lower() == "content-security-policy" for k, _ in values):
                values = [(k, v) for k, v in values if k.lower() != "content-security-policy"]
                values.append(("Content-Security-Policy",
                               "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                               "script-src 'self' 'unsafe-inline'; connect-src 'self'; form-action 'self'; "
                               "base-uri 'self'; frame-ancestors 'none'"))
            return respond(status, values, *a)
        return application(environ, headers)
    return serve


def open_window(url):
    for folder in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        for path in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
            browser = Path(os.environ.get(folder, "")) / path
            if browser.is_absolute() and browser.is_file():
                subprocess.Popen([str(browser), "--app=" + url])
                return
    webbrowser.open(url)


def main():
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(description="FigureCheck Offline")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=PORT, choices=range(1024, 65536), metavar="PORT")
    args = parser.parse_args()
    os.environ["FIGURECHECK_OFFLINE"] = "1"
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    for name in ("OPENAI_API_KEY", "FIGURECHECK_SUPABASE_URL", "FIGURECHECK_SUPABASE_PUBLISHABLE_KEY",
                 "FIGURECHECK_WINDOWS_DOWNLOAD_URL", "FIGURECHECK_BUILD_CHECKS"):
        os.environ.pop(name, None)
    from figurecheck.web import releases
    checks = Path(releases.__file__).with_name("validation.json")
    if checks.is_file():
        os.environ["FIGURECHECK_BUILD_CHECKS"] = str(checks)
    base = f"http://{ADDRESS}:{args.port}"
    try:
        server = make_server(ADDRESS, args.port, None, server_class=LocalServer, handler_class=LocalRequest)
    except OSError:
        try:
            with urlopen(base + "/offline/version", timeout=3) as response:
                existing = json.load(response)
            if existing.get("edition") == "FigureCheck Offline" and existing.get("build") == __build_timestamp__:
                if not args.no_browser:
                    open_window(base + "/app")
                return
        except (OSError, ValueError, AttributeError):
            pass
        raise RuntimeError("Port already in use. Close the previous offline edition before starting this version.") from None

    from figurecheck.web.wsgi import application
    server.set_app(local_only(application, args.port, lambda: Thread(target=server.shutdown, daemon=True).start()))
    with server:
        if not args.no_browser:
            open_window(base + "/app")
        server.serve_forever(poll_interval=.25)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if "--no-browser" in sys.argv or sys.platform != "win32":
            raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"FigureCheck could not start.\n{error}", "FigureCheck Offline", 16)
