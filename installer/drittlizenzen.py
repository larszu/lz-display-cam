#!/usr/bin/env python3
"""Erzeugt THIRD_PARTY_NOTICES.txt (Fremdbestandteile des Plugins mit Lizenztexten).

    python3 installer/drittlizenzen.py                     # Datei neu schreiben
    python3 installer/drittlizenzen.py --pruefen ofx/build # Exit 1 bei fehlenden oder veralteten Hinweisen

ofx/build.sh ruft --pruefen nach dem Kompilieren auf. Grundlage sind die .d-Dateien des Compilers: Darin
steht jede Datei, die in das Plugin eingegangen ist. Kommt eine davon weder aus dem Repo noch aus macOS
noch aus TEILE, bricht der Build ab. Das gilt auch, wenn sich der Lizenztext im OpenFX-SDK geändert hat
oder das Programm eine Bibliothek braucht, die nicht zu macOS gehört.
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "THIRD_PARTY_NOTICES.txt"
SDK = "/DaVinci Resolve/Developer/OpenFX/"

# (Pfad im OpenFX-SDK, Name, Lizenz, Quelle, Text in licenses/)
TEILE = [
    ("Support/", "OpenFX Support Library (C++-Hülle, einkompiliert)", "BSD-3-Clause",
     "https://github.com/AcademySoftwareFoundation/openfx/tree/main/Support", "openfx-support.txt"),
    ("OpenFX-1.4/include/", "OpenFX-Schnittstelle (Header)", "BSD-3-Clause",
     "https://github.com/AcademySoftwareFoundation/openfx", "openfx.txt"),
    ("OpenFX-1.4/include/ofxKeySyms.h", "Tastennamen aus X11 (Header ofxKeySyms.h)", "MIT (X Consortium), HPND (Digital)",
     "https://github.com/AcademySoftwareFoundation/openfx/blob/main/include/ofxKeySyms.h", "ofxkeysyms-x11.txt"),
]

KOPF = """LZ Display Cam – Lizenzen von Drittanbietern / Third-party notices
Lars Zumpe Medienproduktion · https://github.com/larszu/lz-display-cam

Erzeugt mit installer/drittlizenzen.py. Nicht von Hand bearbeiten.

Diese Fremdbestandteile stecken im OpenFX-Plugin. Für sie gelten ihre eigenen Lizenzen.
Die DCTL-Fassung enthält keine Fremdbestandteile.
These third-party components are part of the OpenFX plugin and keep their own licences.
The DCTL version contains none.
"""


def erzeugen():
    teile = [KOPF]
    for _, name, lizenz, quelle, text in TEILE:
        teile.append(f"{'=' * 78}\n{name}\nLizenz: {lizenz}\nQuelle: {quelle}\n{'=' * 78}\n\n"
                     + (REPO / "licenses" / text).read_text(encoding="utf-8").strip() + "\n")
    return "\n".join(teile)


def kompilierte_dateien(build):
    listen = sorted(build.glob("*.d"))
    if len(listen) < len(list(build.glob("*.o"))) or not listen:
        raise SystemExit(f"In {build} fehlen .d-Dateien des Compilers (-MD)")
    for d in listen:
        regel = d.read_text(encoding="utf-8").replace("\\\n", " ").split(":", 1)[1]
        for pfad in re.findall(r"(?:\\.|\S)+", regel):
            yield pfad.replace("\\ ", " ")


def fehlende_hinweise(build):
    fehlt = set()
    for pfad in kompilierte_dateien(build):
        if SDK in pfad:
            if not pfad.split(SDK, 1)[1].startswith(tuple(t[0] for t in TEILE)):
                fehlt.add(pfad)
            elif "/Support/" in pfad:
                lizenz = Path(pfad.split(SDK, 1)[0] + SDK + "Support/LICENSE")
                eigene = (REPO / "licenses" / "openfx-support.txt").read_text(encoding="utf-8").split()
                if lizenz.read_text(encoding="utf-8").split() != eigene:
                    fehlt.add(f"{lizenz}: Text weicht von licenses/openfx-support.txt ab")
        elif not re.search(r"/(MacOSX[\d.]*\.sdk|XcodeDefault\.xctoolchain|CommandLineTools)/", pfad):
            if REPO not in (REPO / "ofx" / pfad).resolve().parents:
                fehlt.add(pfad)
    for binaer in build.glob("*.ofx.bundle/Contents/MacOS/*"):
        aus = subprocess.run(["otool", "-L", str(binaer)], check=True, capture_output=True, text=True).stdout
        fehlt |= {f"Bibliothek {b}" for b in re.findall(r"^\t(\S+)", aus, re.M)
                  if not b.startswith(("/System/Library/", "/usr/lib/"))}
    return sorted(fehlt)


def main():
    neu = erzeugen()
    if "--pruefen" not in sys.argv[1:]:
        ZIEL.write_text(neu, encoding="utf-8")
        return
    if fehlt := fehlende_hinweise(Path(sys.argv[-1]).resolve()):
        raise SystemExit("Lizenzhinweise fehlen (installer/drittlizenzen.py):\n  " + "\n  ".join(fehlt))
    if not ZIEL.exists() or ZIEL.read_text(encoding="utf-8") != neu:
        raise SystemExit(f"{ZIEL.name} ist veraltet: python3 installer/drittlizenzen.py")


if __name__ == "__main__":
    main()
