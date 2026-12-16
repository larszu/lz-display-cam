#!/usr/bin/env python3
"""Website-Reel: eine Seite hochkant am Stück herunterscrollen, mit Display-Cam-Look und Musik.

    python3 site_reel.py https://zumpelars.de/software-preview/ --out ~/Pictures/.../Reel_software_001.mp4 \
        --music "~/Projekte/Artlist/MADNICE - Till You Make It - Instrumental version.wav" --music-offset 3.14

Ablauf: Seite im Hochkant-Viewport (720x1280 @2x) laden, alle <details> öffnen, Bilder vorladen,
dann mit konstanter Geschwindigkeit (weiche Rampen) von oben bis unten scrollen, je Videobild ein
Screenshot (60 fps, virtuelle Uhr). Danach camlook.py (eine Kameraeinstellung, keine Schnitte,
keine Texte) und Musik mit Ausblende, Lautheit -14 LUFS. Ohne --music bleibt eine stille Tonspur.
"""
import argparse, math, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, '..', '..', 'skill', 'display-cam')
sys.path.insert(0, SKILL)

FPS = 60


def record(url, frames_dir, speed, tmin, tmax, hold_start, hold_end, wait):
    from rec import Recorder
    Recorder.FPS = FPS
    r = Recorder(out_dir=frames_dir, width=720, height=1280)
    try:
        r.page.emulate_media(color_scheme='light')
        r.page.goto(url, wait_until='load', timeout=60000)
        r.page.wait_for_timeout(int(wait * 1000))            # Loader / Intro-Animation abwarten
        r.page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        H = r.page.evaluate('document.documentElement.scrollHeight - innerHeight')
        for y in range(0, max(H, 0) + 1, 500):                 # lazy Bilder laden
            r.page.evaluate(f'window.scrollTo(0,{y})'); r.page.wait_for_timeout(200)
        r.page.evaluate('window.scrollTo(0,0)'); r.page.wait_for_timeout(1500)
        H = max(0, r.page.evaluate('document.documentElement.scrollHeight - innerHeight'))
        r.mx, r.my = 900, 1500                                 # Zeiger außerhalb des Bildes
        ramp = 1.2
        T = H / speed + ramp if H > 0 else 0.0
        T = min(max(T, tmin - hold_start - hold_end), tmax - hold_start - hold_end) if H > 0 else 0.0
        vmax = H / (T - ramp) if H > 0 else 0.0

        def pos(t):
            if t < ramp:
                return vmax * (t / 2 - ramp / (2 * math.pi) * math.sin(math.pi * t / ramp))
            if t > T - ramp:
                u = T - t
                return H - vmax * (u / 2 - ramp / (2 * math.pi) * math.sin(math.pi * u / ramp))
            return vmax * ramp / 2 + vmax * (t - ramp)

        r.start()
        hs = hold_start if H > 0 else max(tmin, hold_start + hold_end)
        for _ in range(int(hs * FPS)):
            r.page.wait_for_timeout(15); r._shot()
        for i in range(1, int(T * FPS) + 1):
            r.page.evaluate(f'window.scrollTo(0,{pos(i / FPS):.2f})'); r._shot()
        if H > 0:
            for _ in range(int(hold_end * FPS)):
                r.page.wait_for_timeout(15); r._shot()
        r.stop()
        return r.nframe / FPS, H
    finally:
        r.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('url')
    ap.add_argument('--out', required=True, help='Ziel-MP4 (wird nie überschrieben)')
    ap.add_argument('--music', help='Musikdatei (wav/mp3/m4a)')
    ap.add_argument('--music-offset', type=float, default=0.0, help='Startpunkt in der Musik (s)')
    ap.add_argument('--speed', type=float, default=330, help='Scrollgeschwindigkeit in px/s (Viewport 720 breit)')
    ap.add_argument('--min', type=float, default=12, help='Mindestlänge (s)')
    ap.add_argument('--max', type=float, default=60, help='Höchstlänge (s); längere Seiten scrollen schneller')
    ap.add_argument('--wait', type=float, default=5, help='Wartezeit nach dem Laden (Loader) in s')
    ap.add_argument('--seed', type=int, default=41)
    ap.add_argument('--keep-frames', action='store_true')
    ap.add_argument('--still', action='store_true', help='Standbild (Mitte) neben das Video legen')
    a = ap.parse_args()

    out = os.path.abspath(os.path.expanduser(a.out))
    if os.path.exists(out):
        sys.exit(f'{out} existiert schon – nichts überschrieben')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    work = tempfile.mkdtemp(prefix='site-reel-')
    frames = os.path.join(work, 'frames')
    try:
        dur, H = record(a.url, frames, a.speed, a.min, a.max, 1.3, 1.5, a.wait)
        dur = round(dur - 0.02, 2)
        look = os.path.join(work, 'look.mp4')
        cam = f'[[0,0.5,0.5,1.02],[{dur},0.5,0.5,1.02]]'
        cmd = [sys.executable, os.path.join(SKILL, 'camlook.py'), '--frames', frames, '--out', look,
               '--duration', str(dur), '--cam', cam, '--no-punch', '--fps', str(FPS), '--seed', str(a.seed),
               '--shake', '0.3', '--moire', '0.7']
        if a.still:
            cmd += ['--stills', f'{dur / 2:.1f}']
        subprocess.run(cmd, check=True, cwd=work)
        fo = max(0.0, dur - 0.5)
        if a.music:
            audio = ['-ss', str(a.music_offset), '-t', str(dur), '-i', os.path.expanduser(a.music)]
            af = f'[1:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=in:d=0.05,afade=out:st={max(0, dur - 2):.2f}:d=2,loudnorm=I=-14:TP=-1.5:LRA=11[a]'
        else:
            audio = ['-f', 'lavfi', '-t', str(dur), '-i', 'anullsrc=r=48000:cl=stereo']
            af = '[1:a]anull[a]'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', look, *audio, '-filter_complex',
                        f'[0:v]fade=out:st={fo:.2f}:d=0.5[v];{af}', '-map', '[v]', '-map', '[a]',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                        '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
        if a.still:
            for f in os.listdir(work):
                if f.endswith('.png'):
                    shutil.move(os.path.join(work, f), os.path.splitext(out)[0] + '.png')
        print(f'{out}  {dur:.1f} s  Seitenhöhe {H} px')
    finally:
        if a.keep_frames:
            print('Frames:', frames)
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
