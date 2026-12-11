"""The wallpaper tool as a desktop program: the static site (site/) served from this computer, plus the one thing
a web page cannot do, talking to an iPhone/iPad over USB.

    python desktop/app.py            (or the packaged AstraeWallpaper.exe, see desktop/build.py)

It opens the tool in a window of its own (pywebview). The page asks this program for the connected device (site/js/device.js):
  GET  /api/device        -> what is connected: model, iOS version -> which wallpaper file it needs, Developer Mode,
                             whether Erosion is installed, the container names Erosion's Settings ask for
                             (Erosion cannot always find them itself; installation_proxy simply reports them)
                             and whether Erosion already has them. Shows the Developer Mode switch if it is off
  POST /api/made          -> the public site counts what was made here; a local copy counts nothing
It only reads from the device. Importing the wallpaper into Erosion from here was tried and dropped: Erosion's
preferences cannot be changed from outside (iOS keeps them cached and writes the old ones back over the file), which
left its wallpaper list pointing at a folder that was gone and Apply failing. Moving the wallpaper file, installing
Erosion (Apple ID) and the taps inside Erosion stay with the user.
"""
import asyncio, json, os, plistlib, re, sys, threading, webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('ASTRAE_SITE') or os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(HERE)), 'site')
APPS = {'posterboard': 'com.apple.PosterBoard', 'phone': 'com.apple.mobilephone'}
UUID = re.compile('/Application/([0-9A-Fa-f-]{36})')
PORT, TITLE = 47127, 'Astrae Oratio 배경화면 구성'


async def connect():
    from pymobiledevice3.lockdown import create_using_usbmux
    return await create_using_usbmux()


def problem(e):
    """A connection error as something the user can act on."""
    n = type(e).__name__
    if n in ('NoDeviceConnectedError', 'DeviceNotFoundError', 'ConnectionFailedToUsbmuxdError', 'ConnectionRefusedError'):
        return 'none', '기기가 안 보여요. 케이블로 연결하고 잠금을 풀어 주세요.'
    if 'Pair' in n or 'Password' in n or 'Trust' in n:
        return 'trust', '기기 화면에서 "이 컴퓨터를 신뢰"를 누르고 잠금을 풀어 주세요.'
    return 'error', f'기기 정보를 읽지 못했어요 ({n})'


def erosion_of(apps):
    return next((b for b, a in apps.items() if 'erosion' in (b + str(a.get('CFBundleDisplayName', ''))).lower()), None)


async def device():
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
    try:
        ld = await connect()
    except Exception as e:
        state, msg = problem(e)
        return dict(state=state, message=msg)
    try:
        kind, ver = ld.product_type or '', ld.product_version
        v = tuple(int(x) for x in re.findall('[0-9]+', ver)[:2]) + (0, 0)
        out = dict(state='ok', name=ld.all_values.get('DeviceName', ''), type=kind, version=ver,
                   target='ipad' if kind.startswith('iPad') else 'iphone',
                   file=None if v[:2] >= (27, 3) else 'ios27' if v[0] >= 27 else 'ios26')     # 27.3+: no importer works
        try:
            out['devmode'] = bool(await ld.get_developer_mode_status())
        except Exception:
            out['devmode'] = None
        async with InstallationProxyService(ld) as ip:
            out['erosion'] = erosion_of(await ip.get_apps(application_type='User'))
            found = await ip.get_apps(bundle_identifiers=list(APPS.values()))
        for key, bundle in APPS.items():
            m = UUID.search(str(found.get(bundle, {}).get('Container', '')))
            out[key] = m.group(1) if m else None
        if out['devmode'] is False:          # the switch is hidden until a developer app was run once: show it
            try:
                from pymobiledevice3.services.amfi import AmfiService
                await AmfiService(ld).reveal_developer_mode_option_in_ui()
            except Exception:
                pass
        out['hash_set'] = await hash_set(ld, out['erosion'], out['posterboard'])
        return out
    except Exception as e:
        return dict(state='error', message=problem(e)[1])
    finally:
        await ld.close()


async def hash_set(ld, erosion, value):
    """Whether Erosion already has the PosterBoard value in its Settings (True/False), None = cannot tell.
    Erosion keeps it in its preferences; a sideloaded (development-signed) app lets the computer read its container."""
    if not (erosion and value):
        return None
    from pymobiledevice3.services.house_arrest import HouseArrestService
    try:
        afc = await HouseArrestService.create(ld, erosion)
        try:
            prefs = plistlib.loads(await afc.get_file_contents(f'Library/Preferences/{erosion}.plist'))
        finally:
            await afc.close()
        return prefs.get('pbContainerHash') == value
    except Exception:
        return None


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=SITE, **k)

    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Only pages this program serves may use the device: another site open in the browser must not."""
        host, origin = self.headers.get('Host', ''), self.headers.get('Origin')
        return host.split(':')[0] in ('127.0.0.1', 'localhost') and (not origin or urlparse(origin).netloc == host)

    def do_GET(self):
        if urlparse(self.path).path == '/api/device':
            return self.reply(asyncio.run(device())) if self.local() else self.reply({}, 403)
        return super().do_GET()

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if urlparse(self.path).path == '/api/made':
            self.send_response(204)
            return self.end_headers()
        self.reply({}, 404)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store' if self.path.startswith('/api/') else 'no-cache')
        super().end_headers()


class Server(ThreadingHTTPServer):
    allow_reuse_address = False          # on Windows "reuse" lets a second copy take a port that is already in use


def serve():
    """Start serving in the background; returns the address. The port is fixed so that the layout the page saves
    (localStorage belongs to one address) is still there the next time; if it is taken, any free one."""
    if not os.path.exists(os.path.join(SITE, 'index.html')):
        sys.exit(f'site 폴더를 찾지 못했어요: {SITE}')
    try:
        srv = Server(('127.0.0.1', int(os.environ.get('ASTRAE_PORT') or PORT)), H)
    except OSError:
        srv = Server(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{srv.server_address[1]}/'


def main():
    url = serve()
    if os.environ.get('ASTRAE_NO_WINDOW'):                   # the server alone, for checking it
        print(url, flush=True)
        return threading.Event().wait()
    try:
        import webview                                       # pywebview: on Windows the Edge WebView2 that ships with it
    except ImportError:
        webbrowser.open(url)                                 # run from source without pywebview: the default browser
        print(url, '이 창을 닫으면 프로그램이 꺼져요.', flush=True)
        return threading.Event().wait()
    webview.settings['ALLOW_DOWNLOADS'] = True               # the wallpaper file and the PNG are downloads: a save dialog
    webview.create_window(TITLE, url, width=1440, height=920, min_size=(1000, 640))
    # not private: the page keeps the layout in localStorage, which a private window forgets
    webview.start(private_mode=False, storage_path=os.path.join(os.environ.get('LOCALAPPDATA') or HERE, 'AstraeWallpaper'))


if __name__ == '__main__':
    main()
