"""Serve the site locally, with browsers revalidating every file on each load.

Run as `uv run python -m stopping_sim.serve web 8000`.
"""

from __future__ import annotations

import functools
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    """Static file handler that marks every response `Cache-Control: no-cache`."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    root, port = sys.argv[1], int(sys.argv[2])
    handler = functools.partial(Handler, directory=root)
    with ThreadingHTTPServer(("", port), handler) as server:
        print(f"Serving {root} at http://localhost:{port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
