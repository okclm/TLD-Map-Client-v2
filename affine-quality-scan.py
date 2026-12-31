#!/usr/bin/env python3
"""Affine-quality scan — PPB guard input (see affine-quality-scan.md for the
write-up and the 2026-12-30 results table).

For every affine file in affine/: fetch the region's POI json from the data
repo, predict each POI's map pixel through the affine
(pxX = A*x + B*z + Tx + layerOffsetX, pxY = C*x + D*z + Ty + layerOffsetY),
and measure the residual against the stored (hand-adjusted, visual-truth)
svgX/svgY. Large mean residual = the affine cannot predict map positions =
the region is UNTRUSTED for player-position-blip placement.

Usage:  python3 affine-quality-scan.py [output-file]
        (prints the table; optionally also writes it to output-file)
Needs Internet access to raw.githubusercontent.com.
"""
import glob
import json
import math
import os
import statistics
import sys
import urllib.request

DATA = "https://raw.githubusercontent.com/okclm/TLD-Map-Client-v2/master"
AFFINE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "affine")

rows = []
for path in sorted(glob.glob(os.path.join(AFFINE_DIR, "*_affine.json"))):
    region = os.path.basename(path)[:-len("_affine.json")]
    with open(path) as f:
        aff = json.load(f)
    m = aff["affineMatrix"]
    A, B, Tx = m["A"], m["B"], m["Tx"] + aff.get("layerOffsetX", 0)
    C, D, Ty = m["C"], m["D"], m["Ty"] + aff.get("layerOffsetY", 0)
    try:
        with urllib.request.urlopen(f"{DATA}/pois/{region}.json", timeout=30) as r:
            pois = json.loads(r.read().decode())
    except Exception as e:
        rows.append((region, 0, None, None, None, None, aff.get("calibPointCount"), f"no POI file ({e.__class__.__name__})"))
        continue
    errs = []
    for p in pois:
        px = A * p["x"] + B * p["z"] + Tx
        py = C * p["x"] + D * p["z"] + Ty
        errs.append(math.hypot(px - p["svgX"], py - p["svgY"]))
    if not errs:
        rows.append((region, 0, None, None, None, None, aff.get("calibPointCount"), "empty POI list"))
        continue
    rows.append((region, len(pois), statistics.mean(errs), statistics.median(errs),
                 max(errs), math.sqrt(statistics.mean(e * e for e in errs)),
                 aff.get("calibPointCount"), ""))

lines = [f"{'region':38s} {'n':>3s} {'mean':>7s} {'med':>7s} {'max':>7s} {'rms':>7s} {'cal':>4s}  note"]
for region, n, mean, med, mx, rms, cal, note in sorted(rows, key=lambda r: -(r[2] or -1)):
    if mean is None:
        lines.append(f"{region:38s} {n:3d} {'-':>7s} {'-':>7s} {'-':>7s} {'-':>7s} {str(cal):>4s}  {note}")
    else:
        lines.append(f"{region:38s} {n:3d} {mean:7.1f} {med:7.1f} {mx:7.1f} {rms:7.1f} {str(cal):>4s}  {note}")
text = "\n".join(lines)
print(text)
if len(sys.argv) > 1:
    with open(sys.argv[1], "w") as f:
        f.write(text + "\n")