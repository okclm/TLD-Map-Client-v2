#!/usr/bin/env python3
"""Affine validation: historical affine vs a fresh least-squares refit from the
stored (hand-validated) POI positions.

Logic: stored svgX/svgY are the user's hand-adjusted visual truth on the map.
- refit residual small  => positions are affine-consistent => map is metric =>
  the historical affine file is wrong/stale (fixable: use the refit)
- refit residual large  => no single affine explains the positions => the map
  is schematic => truly untrusted
Also reports similarity quality of the historical linear part (orthogonality
dot of the two column vectors, and length ratio): a true top-down map
projection is ~ rotation + uniform scale => dot ~ 0, ratio ~ 1.
"""
import glob
import json
import math
import os
import statistics
import urllib.request

DATA = "https://raw.githubusercontent.com/okclm/TLD-Map-Client-v2/master"
AFFINE_DIR = "/home/agent/workspace/TLD-Map-Client - Qwen Websockets/affine"


def solve3(M, b):
    """Gaussian elimination with partial pivoting for a 3x3 system."""
    M = [row[:] + [bb] for row, bb in zip(M, b)]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        for r in range(col + 1, 3):
            f = M[r][col] / M[col][col]
            for c in range(col, 4):
                M[r][c] -= f * M[col][c]
    x = [0.0] * 3
    for r in (2, 1, 0):
        s = M[r][3] - sum(M[r][c] * x[c] for c in range(r + 1, 3))
        x[r] = s / M[r][r]
    return x


def lsq_affine(pts, targets):
    """Least-squares fit of px = A*x + B*z + Tx (and same for py) over pts=[(x,z)]."""
    out = []
    for ti in range(2):
        M = [[0.0] * 3 for _ in range(3)]
        b = [0.0] * 3
        for (x, z), t in zip(pts, targets):
            row = [x, z, 1.0]
            for i in range(3):
                for j in range(3):
                    M[i][j] += row[i] * row[j]
                b[i] += row[i] * t[ti]
        sol = solve3(M, b)
        if sol is None:
            return None
        out.append(sol)
    return out  # [ (A,B,Tx), (C,D,Ty) ]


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
    except Exception:
        continue
    pts = [(p["x"], p["z"]) for p in pois]
    sx = [p["svgX"] for p in pois]
    sy = [p["svgY"] for p in pois]

    hist_errs = [math.hypot(A * x + B * z + Tx - s_x, C * x + D * z + Ty - s_y)
                 for (x, z), s_x, s_y in zip(pts, sx, sy)]
    hist_mean = statistics.mean(hist_errs)

    fit = lsq_affine(pts, list(zip(sx, sy)))
    if fit is None:
        rows.append((region, len(pois), hist_mean, None, None, None, "singular"))
        continue
    (rA, rB, rTx), (rC, rD, rTy) = fit
    refit_errs = [math.hypot(rA * x + rB * z + rTx - s_x, rC * x + rD * z + rTy - s_y)
                  for (x, z), s_x, s_y in zip(pts, sx, sy)]
    refit_mean = statistics.mean(refit_errs)

    # similarity quality of the historical linear part: columns (A,C) and (B,D)
    c1 = (A, C)
    c2 = (B, D)
    n1 = math.hypot(*c1)
    n2 = math.hypot(*c2)
    dot = (c1[0] * c2[0] + c1[1] * c2[1]) / (n1 * n2) if n1 and n2 else float("nan")
    ratio = max(n1, n2) / min(n1, n2) if n1 and n2 else float("nan")

    if hist_mean < 50:
        cls = "OK"
    elif refit_mean < 50:
        cls = "STALE-AFFINE (fixable)"
    else:
        cls = "SCHEMATIC"
    rows.append((region, len(pois), hist_mean, refit_mean, dot, ratio, cls))

print(f"{'region':36s} {'n':>3s} {'hist':>7s} {'refit':>7s} {'orth':>6s} {'aniso':>6s}  class")
for region, n, hist, refit, dot, ratio, cls in sorted(rows, key=lambda r: -(r[2] or -1)):
    ref = f"{refit:7.1f}" if refit is not None else "      -"
    d = f"{dot:6.2f}" if dot == dot else "   nan"
    ra = f"{ratio:6.2f}" if ratio == ratio else "   nan"
    print(f"{region:36s} {n:3d} {hist:7.1f} {ref} {d} {ra}  {cls}")