import functools
import http.server
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

from engine import download, validate


class Tests(unittest.TestCase):
    def test_validation(self):
        for url in ('file:///tmp/a', 'https://youtube.com.fake.org', 'https://x.com@localhost'):
            with self.assertRaises(ValueError):
                validate(url)
        validate('https://vm.tiktok.com/example')

    def test_media(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                            'color=size=180x320:duration=1', '-f', 'lavfi', '-i',
                            'sine=duration=1', '-c:v', 'libx264', '-c:a', 'aac',
                            str(root / 'sample.mp4')], check=True)
            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=temp)
            with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                self.addCleanup(server.shutdown)
                url = f'http://127.0.0.1:{server.server_port}/sample.mp4'
                for fmt, audio, codecs in [('mp4', True, ['h264', 'aac']),
                                           ('mp4', False, ['h264']), ('mp3', True, ['mp3'])]:
                    events = []
                    out = download((url, fmt, 'best', audio), root / 'out',
                                   lambda msg, pct: events.append(msg))
                    info = subprocess.check_output(['ffprobe', '-loglevel', 'error',
                                                    '-show_streams', '-of', 'json', str(out)])
                    streams = json.loads(info)['streams']
                    self.assertEqual([s['codec_name'] for s in streams], codecs)
                    if fmt == 'mp4':
                        self.assertEqual(streams[0]['display_aspect_ratio'], '9:16')
                    self.assertIn('Downloading', events)
                self.assertEqual(len(list((root / 'out').iterdir())), 3)
