"""Static server for the project + PUT /frames/<dir>/<file>.png to save rendered frames (local only)."""
import os, re, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


class H(SimpleHTTPRequestHandler):
    def end_headers(self):   # always serve the freshly built files (no stale main.caml / PNGs in the viewer)
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_PUT(self):
        m = re.fullmatch(r"/frames/([\w.-]+)/([\w.-]+\.(?:png|json))", self.path)
        if not m:
            self.send_error(400); return
        d = os.path.join(ROOT, "frames", m.group(1))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, m.group(2)), "wb") as fh:
            fh.write(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204); self.end_headers()


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
ThreadingHTTPServer(("127.0.0.1", port), partial(H, directory=ROOT)).serve_forever()
