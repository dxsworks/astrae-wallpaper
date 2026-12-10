"""Local static server for site/:  python tools/serve.py [port]  ->  http://127.0.0.1:8791/
The site itself needs no server logic. The one extra here is for checking results: POST /_out/<name> stores the
body in out/<name> (git-ignored), so a .tendies the page assembled can be handed to tools/compare_tendies.py.
"""
import os, re, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'out')
os.chdir(os.path.join(ROOT, 'site'))


class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.webp': 'image/webp'}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass

    def do_POST(self):
        m = re.fullmatch(r'/_out/([\w.-]+)', self.path)
        if not m:
            return self.send_error(404)
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, m.group(1)), 'wb') as fh:
            fh.write(self.rfile.read(int(self.headers.get('Content-Length', 0))))
        self.send_response(204); self.end_headers()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    print(f'http://127.0.0.1:{port}/', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
