"""The wallpaper tool as a desktop program: the static site (site/) served from this computer, plus the one thing
a web page cannot do, talking to an iPhone/iPad over USB.

    python desktop/app.py            (or the packaged AstraeWallpaper.exe, see desktop/build.py)

It opens the tool in the default browser. The page asks this program for the connected device (site/js/device.js):
  GET  /api/device        -> what is connected: model, iOS version -> which wallpaper file it needs, Developer Mode,
                             whether Erosion is installed, the container names Erosion's Settings ask for
                             (Erosion cannot always find them itself; installation_proxy simply reports them)
                             and whether Erosion already has them. Shows the Developer Mode switch if it is off
  POST /api/device/install -> body = a .tendies file, ?name=...: import it into Erosion from here, switched on, and
                             fill in Erosion's container names (a sideloaded app is development-signed, so the
                             computer may read and write its container). Left on the device: Apply in Erosion
  POST /api/made          -> the public site counts what was made here; a local copy counts nothing
Signing/installing Erosion (Apple ID) and the taps inside Erosion stay with the user.
"""
import asyncio, io, json, os, plistlib, random, re, sys, threading, uuid, webbrowser, zipfile
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('ASTRAE_SITE') or os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(HERE)), 'site')
APPS = {'posterboard': 'com.apple.PosterBoard', 'phone': 'com.apple.mobilephone'}
UUID = re.compile('/Application/([0-9A-Fa-f-]{36})')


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


IDS = {'com.apple.posterkit.provider.contents.userInfo': 'wallpaperRepresentingIdentifier', 'Wallpaper.plist': 'identifier'}


async def install(name, data):
    """Do what Erosion's own "Import .tendies" does (its PBHandler.makeObjectFromTendies), from here: unpack the
    descriptors into Erosion's Documents/PosterBoard/Wallpapers/ImportedTendies_<name>_<uuid>/<new uuid>/, give them
    a fresh wallpaper id, and list the wallpaper in Erosion's preferences (tendiesArray) already switched on.
    The same write fills in the container names Erosion's Settings ask for. An earlier import of the same name is
    replaced. What is left on the device: open Erosion > Custom Wallpapers, Apply."""
    from pymobiledevice3.services.house_arrest import HouseArrestService
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        files = [n for n in z.namelist() if n.startswith('descriptors/') and n.count('/') >= 2 and not n.endswith('/')]
        descr = sorted({n.split('/')[1] for n in files})
        assert descr
    except Exception:
        return dict(ok=False, message='배경화면 파일을 읽지 못했어요.')
    try:
        ld = await connect()
    except Exception as e:
        return dict(ok=False, message=problem(e)[1])
    try:
        async with InstallationProxyService(ld) as ip:
            erosion = erosion_of(await ip.get_apps(application_type='User'))
            found = await ip.get_apps(bundle_identifiers=list(APPS.values()))
        if not erosion:
            return dict(ok=False, message='기기에 Erosion이 없어요. 먼저 설치해 주세요.')
        hashes = {k: UUID.search(str(found.get(b, {}).get('Container', ''))) for k, b in APPS.items()}
        afc = await HouseArrestService.create(ld, erosion)
        try:
            prefs_at = f'Library/Preferences/{erosion}.plist'
            try:
                prefs = plistlib.loads(await afc.get_file_contents(prefs_at))
            except Exception:
                prefs = {}                                   # Erosion was never opened: it starts from these
            title = os.path.splitext(name)[0]
            mine = dict(id=str(uuid.uuid4()).upper(), name=title, folderName=f'ImportedTendies_{title}_{str(uuid.uuid4()).upper()}',
                        descrNames=[], isOn=True, targetDescr='wpKit')
            root = 'Documents/PosterBoard/Wallpapers'
            for d in descr:
                new, wid = str(uuid.uuid4()).upper(), random.randint(9999, 99999)
                mine['descrNames'].append(new)
                for n in files:
                    if n.split('/')[1] != d:
                        continue
                    rel, body = n.split('/', 2)[2], z.read(n)
                    base = rel.rsplit('/', 1)[-1]
                    if base == 'com.apple.posterkit.provider.descriptor.identifier':
                        body = str(wid).encode()
                    elif base in IDS:
                        try:
                            info = plistlib.loads(body); info[IDS[base]] = wid
                            body = plistlib.dumps(info, fmt=plistlib.FMT_BINARY)
                        except Exception:
                            pass
                    path = f"{root}/{mine['folderName']}/{new}/{rel}"
                    await afc.makedirs(path.rsplit('/', 1)[0])
                    await afc.set_file_contents(path, body)
            old = json.loads(prefs.get('tendiesArray') or '[]')
            for o in old:
                if o.get('name') == title and str(o.get('folderName', '')).startswith('ImportedTendies_'):
                    try:
                        await afc.rm(f"{root}/{o['folderName']}", force=True)
                    except Exception:
                        pass
            prefs['tendiesArray'] = json.dumps([o for o in old if o.get('name') != title] + [mine], ensure_ascii=False)
            if hashes['posterboard']:
                prefs['pbContainerHash'] = hashes['posterboard'].group(1)
            if hashes['phone']:
                prefs['mpContainerHash'] = hashes['phone'].group(1)
            await afc.set_file_contents(prefs_at, plistlib.dumps(prefs, fmt=plistlib.FMT_BINARY))
        finally:
            await afc.close()
        return dict(ok=True, message='Erosion에 넣었어요.')
    except Exception as e:
        return dict(ok=False, message=f'넣지 못했어요 ({type(e).__name__}). 배경화면 파일 만들기로 받아서 직접 옮겨 주세요.')
    finally:
        await ld.close()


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
        u = urlparse(self.path)
        data = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if u.path == '/api/made':
            self.send_response(204)
            return self.end_headers()
        if u.path == '/api/device/install' and self.local():
            name = os.path.basename(parse_qs(u.query).get('name', ['astrae.tendies'])[0])
            if not re.fullmatch('[A-Za-z0-9_. -]+[.]tendies', name):
                return self.reply(dict(ok=False, message='파일 이름이 이상해요'), 400)
            return self.reply(asyncio.run(install(name, data)))
        self.reply({}, 404)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store' if self.path.startswith('/api/') else 'no-cache')
        super().end_headers()


def main():
    if not os.path.exists(os.path.join(SITE, 'index.html')):
        sys.exit(f'site 폴더를 찾지 못했어요: {SITE}')
    srv = ThreadingHTTPServer(('127.0.0.1', int(os.environ.get('ASTRAE_PORT') or 0)), H)
    url = f'http://127.0.0.1:{srv.server_address[1]}/'
    print(f'Astrae Oratio 배경화면 구성\n\n  {url}\n\n브라우저에 열렸어요. 이 창을 닫으면 프로그램이 꺼져요.', flush=True)
    if not os.environ.get('ASTRAE_NO_BROWSER'):
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
