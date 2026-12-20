import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

SITES = ('youtube.com', 'youtu.be', 'instagram.com', 'x.com', 'twitter.com', 'tiktok.com')
HEIGHTS = ('best', '1080', '720', '480')


def validate(url, fmt='mp4', quality='best', audio=True):
    if not isinstance(url, str) or len(url) > 4096:
        raise ValueError('Paste one video link.')
    parts = urlsplit(url.strip())
    if (parts.scheme not in ('https', 'http') or parts.username is not None
            or not any(parts.netloc.lower() == s or parts.netloc.lower().endswith('.' + s)
                       for s in SITES) or '\\' in url):
        raise ValueError('Paste a YouTube, Instagram, X or TikTok link.')
    if fmt not in ('mp4', 'mp3') or quality not in HEIGHTS or type(audio) is not bool:
        raise ValueError('Check the format, quality and audio options.')
    return url.strip(), fmt, quality, audio


def explain(log):
    msg = log.lower()
    for words, message in [
        (('private video', 'private account'), 'This video is private. Check your access.'),
        (('age-restricted', 'confirm your age'), 'This video needs age verification.'),
        (('login', 'log in', 'sign in', 'cookies'), 'This site may require sign-in. See the browser cookies notes in the README.'),
        (('unsupported url', 'no suitable'), 'Unsupported link. Try the original video page.'),
        (('timed out', 'network', 'resolve', 'connection', 'certificate'), 'Network problem. Check your connection and try again.'),
        (('403', '429', 'blocked'), 'The site blocked the request. Try again later.'),
        (('requested format',), 'No matching stream. Try Best quality or turn off audio.'),
        (('no space',), 'The destination drive is full.'),
    ]:
        if any(word in msg for word in words):
            return message
    return 'Could not download this video. Check the link or update yt-dlp.'


def download(options, folder, progress):
    url, fmt, quality, audio = options
    cap = '' if quality == 'best' else f'[height<={quality}]'
    selector = 'ba/b' if fmt == 'mp3' else f'bv*{cap}+ba/b{cap}'
    if fmt == 'mp4' and not audio:
        selector = f'bv{cap}/b{cap}'
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        cmd = [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--compat-options', 'no-certifi', '--no-playlist',
               '--playlist-items', '1', '--windows-filenames', '--restrict-filenames',
               '--newline', '--no-colors', '--encoding', 'utf-8', '--no-simulate',
               '--progress', '--progress-template', 'download:P%(progress._percent_str)s',
               '--print', 'after_move:FILE%(filepath)s', '--merge-output-format', 'mkv',
               '-f', selector, '-P', tmp, '-o', '%(title).70s_%(id).32s.%(ext)s']
        if os.getenv('SNATCH_BROWSER'):
            cmd.extend(['--cookies-from-browser', os.environ['SNATCH_BROWSER']])
        source = None
        log = ''
        with subprocess.Popen(cmd + ['--', url], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding='utf8', errors='replace') as proc:
            for line in proc.stdout:
                log = (log + line)[-6000:]
                if match := re.match(r'P\s*([\d.]+)%', line):
                    progress('Downloading', int(float(match[1]) * .88))
                if line.startswith('FILE'):
                    source = Path(line[4:].strip())
        if proc.returncode or not source or source.parent.resolve() != Path(tmp).resolve():
            raise ValueError(explain(log))
        progress('Converting audio' if fmt == 'mp3' else 'Preparing video', 92)
        output = Path(tmp) / ('result.' + fmt)
        args = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(source)]
        if fmt == 'mp3':
            args += ['-map', '0:a:0', '-c:a', 'libmp3lame', '-q:a', '0']
        else:
            probe = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
                                             '-of', 'json', str(source)])
            streams = json.loads(probe)['streams']
            video = next((s for s in streams if s['codec_type'] == 'video'), None)
            if not video:
                raise ValueError('This link has no video.')
            copy = video['codec_name'] in ('h264', 'hevc', 'av1', 'vp9', 'mpeg4')
            args += ['-map', '0:v:0', '-c:v', 'copy' if copy else 'libx264', '-movflags', '+faststart']
            if audio:
                aud = next((s for s in streams if s['codec_type'] == 'audio'), None)
                if not aud:
                    raise ValueError('No audio found. Turn off audio and try again.')
                args += ['-map', '0:a:0', '-c:a', 'copy' if aud['codec_name'] == 'aac' else 'aac']
            else:
                args += ['-an']
        subprocess.run(args + [str(output)], check=True, stderr=subprocess.PIPE)
        dest = folder / f'{source.stem}.{fmt}'
        i = 1
        while dest.exists():
            dest = folder / f'{source.stem} ({i}).{fmt}'
            i += 1
        output.rename(dest)
        return dest
