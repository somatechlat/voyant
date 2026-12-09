"""Shared test helpers for the deep-research test suite.

`http_server` runs a REAL local HTTP server so failure-path tests exercise the
production client stack over real sockets — no mocking of the code under test.
"""

from contextlib import contextmanager

import pytest


@pytest.fixture
def http_server():
    """Factory for a real local HTTP server returning a fixed status/body.

    Usage:
        with http_server(200, b'{"results": []}') as (base_url, captured):
            ...

    `captured` is a list of dicts recording each request
    (method, path, headers, body) the server received.
    """
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    @contextmanager
    def _factory(status: int = 200, body: bytes = b"{}"):
        captured: list[dict] = []

        class Handler(BaseHTTPRequestHandler):
            def _respond(self):
                length = int(self.headers.get("Content-Length", 0) or 0)
                captured.append(
                    {
                        "method": self.command,
                        "path": self.path,
                        "headers": dict(self.headers),
                        "body": self.rfile.read(length) if length else b"",
                    }
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            # Names mandated by http.server.BaseHTTPRequestHandler dispatch.
            do_GET = _respond  # noqa: N815
            do_POST = _respond  # noqa: N815

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}", captured
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    return _factory
