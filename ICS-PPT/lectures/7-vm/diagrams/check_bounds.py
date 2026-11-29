#!/usr/bin/env python3
"""Report figure content that runs off its own canvas.

Right-aligned CJK labels hung off the left of an axis are the usual way this
happens, and the renderer clips them without a word.  A grid whose last row is
computed from a loop counter is the other way, and that one clips a box rather
than a label, so rectangles are checked as well.  Reads every SVG named on the
command line (default: all of ../assets), writes one line per offence.

A scheme's variant (name.dark.svg) is the same drawing in other colours, so
by default only the pictures are read. For each of them the variants are
compared instead: one missing, or one on another canvas, is an offence, and so
is a variant left behind by a picture that is gone.
"""

import html
import pathlib
import re
import sys

from svgkit import ASSETS, SCHEMES, pictures

VIEW = re.compile(r'<svg[^>]*viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"')

PAT = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*font-size="([\d.]+)"'
                 r'[^>]*text-anchor="(\w+)"[^>]*>([^<]*)</text>')

RECT = re.compile(r'<rect x="([-\d.]+)" y="([-\d.]+)" '
                  r'width="([\d.]+)" height="([\d.]+)"')


def advance(s, size):
    """Rough text width: CJK is one em, latin about 0.55."""
    return sum(1.0 if ord(c) > 0x2e80 else 0.55 for c in s) * size


def offences(path):
    src = path.read_text(encoding="utf-8")
    m = VIEW.search(src)
    if not m:
        return [(path.name, "no viewBox")]
    x0, y0, w, h = (float(v) for v in m.groups())
    out = []
    for x, y, size, anchor, body in PAT.findall(src):
        x, y, size = float(x), float(y), float(size)
        wide = advance(html.unescape(body), size)
        left = {"end": x - wide, "middle": x - wide / 2}.get(anchor, x)
        right = left + wide
        if left < x0 + 2 or right > x0 + w - 2 or y > y0 + h - 2 or y < y0 + size:
            out.append((path.name, f"x {left:.0f}..{right:.0f} y {y:.0f} "
                                   f"(canvas {w:.0f}x{h:.0f})  {body!r}"))
    for x, y, rw, rh in RECT.findall(src):
        x, y, rw, rh = float(x), float(y), float(rw), float(rh)
        if x < x0 or y < y0 or x + rw > x0 + w or y + rh > y0 + h:
            out.append((path.name, f"rect {x:.0f},{y:.0f} {rw:.0f}x{rh:.0f} "
                                   f"(canvas {w:.0f}x{h:.0f})"))
    return out


def canvas(path):
    m = VIEW.search(path.read_text(encoding="utf-8"))
    return m.groups() if m else None


def variants(paths):
    """What is wrong with the scheme variants of these pictures."""
    out = []
    for path in paths:
        for scheme in SCHEMES:
            twin = path.with_name(f"{path.stem}.{scheme}.svg")
            if not twin.exists():
                out.append((path.name, f"no {twin.name}"))
            elif canvas(twin) != canvas(path):
                out.append((twin.name, f"canvas differs from {path.name}"))
    for twin in sorted(set(ASSETS.glob("*.svg")) - set(paths)):
        if not twin.with_name(f"{twin.stem.rpartition('.')[0]}.svg").exists():
            out.append((twin.name, "variant of no picture"))
    return out


def main(argv):
    paths = [pathlib.Path(a) for a in argv[1:]]
    bad = []
    if not paths:
        paths = pictures()
        bad = variants(paths)
    bad += [o for p in paths for o in offences(p)]
    for name, msg in bad:
        print(f"{name}: {msg}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
