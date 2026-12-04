"""Förhandsvisning av webbkartan: en liten webbserver som bara svarar på den egna datorn (127.0.0.1) och bara lämnar
ut filerna i den exporterade mappen. Ren Python.

En webbläsare öppnar inte webbkartan direkt från disk (``file://``): PDF.js och skriptmoduler kräver en webbserver.
Servern körs i en egen tråd tills pluginet stängs eller en ny förhandsvisning startas."""
from __future__ import annotations

import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

HOST = "127.0.0.1"
# Windows register kan ge fel medietyp för .js och .mjs, och då vägrar webbläsaren köra modulerna
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".pdf": "application/pdf", ".svg": "image/svg+xml"}


class _Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **TYPES}

    def log_message(self, format, *args):  # noqa: A002 - QGIS konsol behöver inte varje anrop
        pass

    def list_directory(self, path):  # ingen mapplistning
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # en ny export syns direkt
        super().end_headers()


class PreviewServer:
    def __init__(self):
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.folder: Optional[Path] = None

    def start(self, folder: str | Path) -> str:
        """Startar (eller flyttar) servern till ``folder`` och returnerar adressen till ``index.html``."""
        self.stop()
        self.folder = Path(folder).resolve()
        handler = functools.partial(_Handler, directory=str(self.folder))
        self._server = ThreadingHTTPServer((HOST, 0), handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, name="rita-webbkarta", daemon=True)
        self._thread.start()
        return f"http://{HOST}:{self._server.server_address[1]}/index.html"

    @property
    def running(self) -> bool:
        return self._server is not None

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        self._server = None
        self._thread = None
