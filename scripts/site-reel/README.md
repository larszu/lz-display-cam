# site-reel – Website als Insta-Reel

Scrollt eine Webseite hochkant am Stück von oben nach unten durch und legt den
Display-Cam-Look darüber (Handy filmt Monitor). Keine Schnitte, keine Texte,
eine Kameraeinstellung, 1080×1920 bei 60 fps, Musik mit Ausblende auf −14 LUFS.

## Voraussetzungen

`python3` mit `playwright` (+ `playwright install chromium`), `numpy`,
`opencv-python-headless`, `pillow`, dazu `ffmpeg`. Aufnahme und Look kommen aus
`skill/display-cam/` (`rec.py`, `camlook.py --fps 60`).

## Eine Seite

```sh
python3 scripts/site-reel/site_reel.py https://zumpelars.de/software-preview/ \
  --out ~/Pictures/2026/202612/20261216_Website-Reels/Reel_software-preview_001.mp4 \
  --music "~/Projekte/Artlist/MADNICE - Till You Make It - Instrumental version.wav" \
  --music-offset 3.14 --still
```

- `--speed` Scrollgeschwindigkeit in px/s (Standard 330, Viewport 720 px breit)
- `--min` / `--max` Länge in s (12 / 60); längere Seiten scrollen schneller
- `--wait` Wartezeit für Loader nach dem Laden (5 s)
- `--still` legt ein Standbild aus der Mitte neben das Video
- Ohne `--music` bekommt das Video eine stille Tonspur.

Vor der Aufnahme werden alle `<details>` geöffnet und die Seite einmal ganz
durchgescrollt, damit lazy geladene Bilder da sind. Der Mauszeiger bleibt
außerhalb des Bildes. Vorhandene Dateien werden nie überschrieben.

## Viele Seiten

```sh
python3 scripts/site-reel/batch.py scripts/site-reel/sites-zumpelars.txt \
  --dir ~/Pictures/2026/202612/20261216_Website-Reels \
  --music "~/Projekte/Artlist/MADNICE - Till You Make It - Instrumental version.wav" \
  --music-offset 3.14 --jobs 4
```

Eine URL pro Zeile, `#` leitet Kommentare ein. Dateiname je Seite
`Reel_<host>_NNN.mp4` (nächste freie Nummer), Ergebnis in `protokoll.txt`.
Rechenzeit: etwa 25–30 s pro Videosekunde und Job auf einem M-Mac.
