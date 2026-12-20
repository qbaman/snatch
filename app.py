from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import webbrowser

from engine import download, validate

HOST = '127.0.0.1:8731'
HOME = 'http://' + HOST
folder = Path.home() / 'Downloads'
if os.name == 'nt':
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
        folder = Path(os.path.expandvars(winreg.QueryValueEx(key, '{374DE290-123F-4565-9164-39C4925E467B}')[0]))

busy = threading.Lock()
state = dict(message='Ready', percent=0, running=False)


def run(options, target):
    def update(message, percent):
        state.update(message=message, percent=percent, running=True)
    try:
        path = download(options, target, update)
        state.update(message='Saved ' + path.name, percent=100, running=False)
    except ValueError as error:
        state.update(message=str(error), percent=0, running=False)
    except Exception as error:
        message = ('Check folder permissions and available space.' if isinstance(error, OSError)
                   else 'Conversion failed. Check FFmpeg and try another format.')
        state.update(message=message, percent=0, running=False)
    finally:
        busy.release()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, status=200):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8' if html else 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.server.server_port != 8731 or self.headers.get('Host') != HOST:
            return self.reply({}, 403)
        if self.path == '/':
            return self.reply(Path(__file__).with_name('index.html').read_bytes())
        if self.path == '/status':
            return self.reply(dict(state, folder=str(folder)))
        self.reply({}, 404)

    def do_POST(self):
        global folder
        phone = self.server.server_port == 8732
        if phone:
            expected = 'Bearer ' + self.server.token
            if not secrets.compare_digest(self.headers.get('Authorization', '').encode(), expected.encode()):
                return self.reply({'message': 'Check the Shortcut token.'}, 403)
        elif self.headers.get('Host') != HOST or self.headers.get('Origin') != HOME:
            return self.reply({}, 403)
        if self.headers.get_content_type() != 'application/json':
            return self.reply({}, 415)
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 8192:
                raise ValueError('Send a single link.')
            data = json.loads(self.rfile.read(length))
            if self.path == '/folder' and not phone:
                # Tk needs its own main thread, independent of the HTTP workers.
                selected = subprocess.check_output(
                    [sys.executable, __file__, '--choose', str(folder)]
                ).decode('utf8')
                if selected:
                    folder = Path(selected)
                return self.reply({'folder': str(folder)})
            if self.path != '/download':
                return self.reply({}, 404)
            options = validate(**data)
        except (TypeError, json.JSONDecodeError):
            return self.reply({'message': 'Check the Shortcut JSON fields.'}, 400)
        except ValueError as error:
            return self.reply({'message': str(error)}, 400)
        if not busy.acquire(False):
            return self.reply({'message': 'A download is already running.'}, 409)
        state.update(message='Checking link', running=True, percent=2)
        threading.Thread(target=run, args=(options, folder)).start()
        self.reply({'message': 'Started on PC'}, 202)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--choose']:
        import tkinter.filedialog
        selected = tkinter.filedialog.askdirectory(initialdir=sys.argv[2], mustexist=True)
        sys.stdout.buffer.write(selected.encode('utf8'))
        sys.exit()
    desktop = ThreadingHTTPServer(('127.0.0.1', 8731), Handler)
    if os.getenv('SNATCH_PHONE') == '1':
        key = Path.home() / '.snatch-token'
        if not key.exists():
            key.write_text(secrets.token_urlsafe(32))
        phone = ThreadingHTTPServer(('127.0.0.1', 8732), Handler)
        phone.token = key.read_text().strip()
        if len(phone.token) < 32:
            raise SystemExit('Remove the invalid .snatch-token file and restart.')
        threading.Thread(target=phone.serve_forever, daemon=True).start()
    print('Snatch is running at', HOME)
    webbrowser.open(HOME)
    desktop.serve_forever()
