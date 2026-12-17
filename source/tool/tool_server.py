"""Local server for the position tool (tool.html) and the result gallery (index.html).
python tool_server.py [port]  ->  http://127.0.0.1:8766/tool.html
POST /save    body = {"model": {...}, "rect": {...}}          -> layout.json
POST /render  body = {"target": "ipad"|"iphone", "arts": [id], "mode": "tendies"|"apk"|"compose"?} -> runs make_tendies.py / android/build_apk.py / make_new.py in the background (out/render.log)
GET  /status  -> {"running": bool, "log": last lines}
"""
import json, os, re, subprocess, sys, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
job = None
started = ended = None


def progress(lines):
    """Last 'STEP i/n label' (make_tendies) and, inside it, last 'PART k/m name' (make_new.compose) of the job log."""
    step = part = None
    for ln in lines:
        m = re.match(r'(STEP|PART) (\d+)/(\d+) (.*)', ln)
        if m and m[1] == 'STEP':
            step, part = [int(m[2]), int(m[3]), m[4]], None
        elif m:
            part = [int(m[2]), int(m[3]), m[4]]
    return dict(step=step, part=part, upscaling=bool(lines) and 'AI upscale' in lines[-1])



class H(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith('/status'):
            global ended
            log = open('out/render.log', encoding='utf-8', errors='replace').read().splitlines() if os.path.exists('out/render.log') else []
            running = job is not None and job.poll() is None
            if job is not None and not running and ended is None:
                ended = time.time()
            return self.reply(dict(running=running, log=log[-12:], progress=progress(log),
                                   elapsed=round((time.time() if running else ended or 0) - started, 1) if started else None,
                                   ok=job.returncode == 0 if job is not None and not running else None))
        return super().do_GET()

    def do_POST(self):
        global job, started, ended
        data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        if self.path == '/save':
            json.dump(data, open('layout.json', 'w', encoding='utf-8'), indent=1)
            return self.reply(dict(ok=True))
        if self.path == '/render':
            if job is not None and job.poll() is None:
                return self.reply(dict(ok=False, msg='이미 만드는 중이에요'), 409)
            target = data.get('target'); arts = [a for a in data.get('arts', []) if re.fullmatch(r'\w+', str(a))]
            if target not in ('ipad', 'iphone'):
                return self.reply(dict(ok=False, msg='기기를 알 수 없어요'), 400)
            mode = data.get('mode')
            cmd = (['make_tendies.py', target] if mode == 'tendies'          # the whole composition as one .tendies wallpaper
                   else ['android/build_apk.py', target] if mode == 'apk'     # lock + home screen as an Android live wallpaper
                   else ['make_new.py', 'compose', target] if mode == 'compose'   # only its pictures + text layer
                   else ['make_new.py', target, *arts])                      # single pictures
            with open('out/render.log', 'w', encoding='utf-8') as log:      # the child keeps its own handle
                job = subprocess.Popen([sys.executable, '-u', *cmd], stdout=log, stderr=subprocess.STDOUT)
            started, ended = time.time(), None
            return self.reply(dict(ok=True))
        self.reply(dict(ok=False), 404)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    print(f'http://127.0.0.1:{port}/tool.html', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
