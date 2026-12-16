#!/usr/bin/env python3
"""Mehrere Website-Reels nacheinander/parallel: eine URL pro Zeile in einer Liste (# = Kommentar).

    python3 batch.py sites.txt --dir ~/Pictures/2026/202612/20261216_Website-Reels --music ... --jobs 3

Dateiname je Seite: Reel_<host>_NNN.mp4 (nächste freie Nummer, nichts wird überschrieben).
Ergebnis und Fehler stehen in <dir>/protokoll.txt.
"""
import argparse, concurrent.futures as cf, os, re, subprocess, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))


def name_for(url):
    u = urlparse(url)
    host = u.netloc.replace('.zumpelars.de', '').replace('zumpelars.de', 'zumpelars')
    path = u.path.strip('/').replace('/', '-')
    return re.sub(r'[^A-Za-z0-9._-]', '_', host + ('-' + path if path else ''))


def free(d, base):
    n = 1
    while os.path.exists(os.path.join(d, f'{base}_{n:03d}.mp4')):
        n += 1
    return os.path.join(d, f'{base}_{n:03d}.mp4')


def run(url, a):
    out = free(a.dir, 'Reel_' + name_for(url))
    cmd = [sys.executable, os.path.join(HERE, 'site_reel.py'), url, '--out', out, '--still']
    if a.music:
        cmd += ['--music', a.music, '--music-offset', str(a.music_offset)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return url, p.returncode, (p.stdout.strip().splitlines() or [''])[-1] if p.returncode == 0 else p.stderr.strip()[-800:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('liste'); ap.add_argument('--dir', required=True)
    ap.add_argument('--music'); ap.add_argument('--music-offset', type=float, default=0.0)
    ap.add_argument('--jobs', type=int, default=3)
    a = ap.parse_args()
    a.dir = os.path.abspath(os.path.expanduser(a.dir)); os.makedirs(a.dir, exist_ok=True)
    urls = [l.split('#')[0].strip() for l in open(a.liste) if l.split('#')[0].strip()]
    log = open(os.path.join(a.dir, 'protokoll.txt'), 'a')
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for url, rc, msg in ex.map(lambda u: run(u, a), urls):
            line = f"{'OK ' if rc == 0 else 'FEHLER'} {url}  {msg}"
            print(line, flush=True); log.write(line + '\n'); log.flush()


if __name__ == '__main__':
    main()
