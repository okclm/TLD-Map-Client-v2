# V2 POI Editor — Phase 1 Design (browser-only, client repo)

Status: **design proposal, 2026-12-31** — not yet implemented.
Companion to `V2-POTENTIAL-CHANGES.md` (task list / pipeline vision). Phase 1 = editor
first; capture loop (mod endpoint) is Phase 2 and deliberately excluded here.

## 1. Goals and constraints

- Replace the manual chain — edit master list → SceneList2JSON → paste circles in Inkscape
  → place 3+ golden circles → SvgPoiTransformer → SVG2JSON → copy JSONs into the repo →
  commit/push — with **in-browser placement, live refit, and file export**.
- **Client-only.** No mod changes, no IL2CPP surface, no new server. Phase 1 adds zero
  runtime risk to the shipped client.
- **No server required.** Must work from the user's `file://` tab and the GitHub Pages tab
  (both are established workflows). Therefore: no build step, no npm, no modules that
  break on `file://` (classic `<script>` only, or fully self-contained).
- **Contracts are frozen.** The editor reads and writes exactly the formats the shipped
  client and the legacy tools already speak:
  - `pois/{scene}.json` — array of `{scene, x, y, z, svgX, svgY, label}`
    (svgX/svgY = pixel position on the map image)
  - `affine/{scene}_affine.json` — `{region, affineMatrix{A,B,Tx,C,D,Ty}, generatedAt
    (local time), calibPointCount, layerOffsetX, layerOffsetY}`
  - `regions-to-mapURL.json` — scene → `{easy, hard}` image URLs (read-only in Phase 1)
  - `master-poi-list.txt` — `scene=` / `tp x y z ; title` / `;` comments (read-only catalog)
  - `{scene}_SVGCircle.txt` — legacy Inkscape circle blocks (exported for round-trip
    compatibility with the frozen toolchain)
- **Originals stay frozen.** All work happens in the Qwen copies / this repo.

## 2. Architecture

- **`editor.html`** — a new standalone page in the client repo, sibling of `map2.html`.
  Separate file so the shipped client is untouched; Phase 1 does NOT embed the editor in
  map2.html (no `?edit=1` mode yet — revisit after Phase 1 proves out).
- **Self-contained math.** The editor needs three small pieces that map2.html already has:
  world→pixel (affine forward), pixel→world (affine inverse, singular-guarded on det), and
  a least-squares 6-parameter fit. Phase 1 duplicates ~100 lines into editor.html with a
  KEEP-IN-SYNC comment (same pattern as the two desc parsers). A shared js file is a
  Phase-2+ refactor candidate once the editor stabilizes; `file://` + ES modules is the
  reason to avoid it now.
- **Least-squares fit:** solve the 6×6 normal equations with Gaussian elimination
  (mathematically the same least-squares solution as SvgPoiTransformer's MathNet QR fit;
  the golden regression test in §7 enforces agreement within float epsilon).
- **Data loading (read-only):** fetch live from the repo's raw.githubusercontent URLs
  (same CORS posture as map2.html — GitHub raw sends `Access-Control-Allow-Origin: *`).
  Fallback: local file pickers for offline/`file://` use when the network is unavailable.
- **State:** in-memory editing session; unsaved-changes badge; no autosave in Phase 1
  (export is the commit point). A simple single-level undo (last action) is in scope;
  full history stack is not.

## 3. Features (Phase 1 scope)

1. **Scene picker** — all 151 `regions-to-mapURL.json` keys (including the synthetic
   `MineTransitionZone_AuroraMine` / `_CHtoPV`), with:
   - easy/hard image toggle (25 scenes differ; verified all pairs share pixel dimensions,
     so ONE per-scene affine is valid for both flavors — the editor must WARN if a
     future easy/hard pair ever differs in dimensions);
   - badges: has pois? has affine? has master-list entries? unplaced-POI count.
2. **Map canvas** — image at natural size, wheel-zoom + drag-pan, live pixel readout,
   overlay decorations (legend/stick-north) are part of the image, not re-drawn.
3. **POI layer** — existing pois-json markers (label + index); master-list POIs for the
   scene that are NOT in the pois json render as hollow/dim "unplaced" markers at their
   last-known svgX/svgY if any, else off-canvas list panel.
4. **Calibration ("golden circle") mode** — the heart of the tool:
   - click a master-list POI marker on the map where it truly is → anchor (world x/y/z,
     pixel) created; OR type/paste world coords for a free anchor;
   - anchors list with per-point residual, add/remove;
   - **bootstrap-from-pois**: "refit from current POIs" uses the existing pois json's
     (x,y,z)+(svgX,svgY) pairs as anchors — pois json is self-calibrating (AirfieldRegion's
     26 entries ARE its 26 calibration points). This is also the regression golden test.
5. **Live refit + residual HUD** — refit runs on every anchor change (cheap: N×6 solve);
   HUD shows per-point residual px and mean/max, colored on the PPB trust-gate scale
   (green < 20 px, yellow < 100 px = `PPB_TRUST_MEAN_PX`, red ≥ 100). "Some maps are not
   perfect; we manually adjust" becomes *visible* adjustment: residuals say where the map
   lies, and the nudge tools (§6) say what to do about it.
6. **Placement & nudging** — click to place a POI (pixel→world via inverse affine; label
   from master list or inline edit), drag to nudge (world coords recompute live, residual
   updates), delete. Presence-based validation everywhere (the x==0 sentinel lesson:
   never treat 0 as missing).
7. **Export** (downloads; Phase 1 has no git push):
   - `pois/{scene}.json`, `{scene}_affine.json` (generatedAt = local time, matching the
     transformer's v0.0.5 convention), `{scene}_SVGCircle.txt` (legacy round-trip).
8. **Pre-export validation panel** — required keys present; no duplicate (x,y,z);
   calibPointCount ≥ 3; det(affine) far from singular; residual stats; easy/hard dimension
   equality when images differ; master-list scene-name sanity (no stray parens — the
   MineConcentratorBuilding lesson). Warnings block export unless explicitly overridden.

## 4. What Phase 1 deliberately does NOT do

- No writing to the master list (catalog edits stay in the list file / git).
- No git push, no GitHub API (export-and-copy is the Phase-1 commit flow).
- No mod endpoint / in-game capture (Phase 2); no in-game POI identification.
- No SVG import/parsing of legacy maps (anchors come from clicks, typed coords, or pois
  bootstrap — not from re-parsing Inkscape files).
- No multi-select bulk ops, no full undo history, no per-difficulty affines.

## 5. Old → new workflow map

| Step | Old (frozen toolchain) | New (Phase 1 editor) |
|---|---|---|
| Catalog | edit master list in Notepad++ | unchanged (list stays the catalog) |
| Place POIs on map | paste circles in Inkscape, hand-place 3+ | click-place in browser, live residuals |
| Fit affine | SvgPoiTransformer (MathNet QR) | live JS refit (normal equations, same solution) |
| Emit pois json | SVG2JSON from placed circles | direct export from editor state |
| Land in repo | copy files, commit, push | download files, copy into repo, commit, push |
| Verify | eyeball + trust gate | residual HUD + validation panel + CDP golden test |

The legacy tools remain available as a **cross-check**: run both the editor export and the
old chain on the same anchors and diff — agreement is the trust signal (mirrors the
v1-era principle that two independent paths agreeing beats one path being right).

## 6. First test case: MineConcentratorBuilding

Chosen because it is small (1 master-list POI: "Exit to ZOC upper rail bridge"), its
typo'd scene name is freshly fixed, its base image is already deployed
(`images/mineconcentratorbuilding.png`, 2048×2048, byte-identical to the Maps copy, in
the DB with easy=hard), and its SVG has zero circles — a clean slate. Known unknown:
the image is a community line-art floor plan (from `okclm2/Desktop`); whether its
proportions match the game's interior world geometry is UNVERIFIED — exactly the question
the editor's residual HUD answers in minutes instead of the old chain's hours. If the fit
residuals are bad, the map is "not affine-friendly" and that becomes a measured fact
instead of a recollection.

## 7. Test plan (CDP harness extension)

- **Golden regression:** open editor.html against the mock, load AirfieldRegion,
  bootstrap anchors from its 26 pois entries, refit → compare to the shipped
  `affine/AirfieldRegion_affine.json` (expect agreement within ~1e-6; this also proves
  the JS fit matches MathNet QR on real data).
- Contract tests: exported pois/affine/SVGCircle files parse and match repo formats
  (field-by-field); scene picker lists 151 keys incl. synthetics; dimension-equality
  warning fires on a synthetic mismatched pair.
- Validation panel: each warning class fires on a planted defect (duplicate POI, 2-anchor
  fit, singular det, stray-paren scene name).
- Zero-value safety: a POI at x=0/z=0 survives place→export→reload (the parser-bug lesson,
  as an editor test).
- `file://` smoke: editor.html opens and loads local fixture files with no network.

## 8. Open questions for the user

1. `editor.html` at repo root next to `map2.html` — OK? (Alternative: subfolder `editor/`.)
2. Export = browser downloads → manual copy into the repo for Phase 1 — acceptable, or
   should Phase 1 include a "copy to clipboard as JSON" convenience?
3. Anchor entry UX: click-master-list-marker vs type-coords vs both — both is assumed;
   confirm neither is overkill.
4. Should the editor also *read* the legacy `{scene}_transformed.txt` files as an anchor
   source (they exist for 53 scenes), or is pois-bootstrap + clicks sufficient?
