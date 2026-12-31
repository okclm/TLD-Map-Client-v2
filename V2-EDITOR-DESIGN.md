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
   - Plus a **copy-to-clipboard** button per artifact (convenience for quick verify/paste;
     downloads remain the primary path because filenames matter).
8. **Pre-export validation panel** — required keys present; no duplicate (x,y,z);
   calibPointCount ≥ 3; det(affine) far from singular; residual stats; easy/hard dimension
   equality when images differ; master-list scene-name sanity (no stray parens — the
   MineConcentratorBuilding lesson). Warnings block export unless explicitly overridden.
9. **Affine-less placement mode** (added 2026-12-31, from the MineConcentratorBuilding
   provenance discussion): some maps can never carry a usable affine — the plan view shows
   only exposed parts of ~7 overlapping floors, proportions unverified, possibly stylized.
   The pois format already supports decoupling: `x/y/z` (world, used for teleport) vs
   `svgX/svgY` (display position on the image). In affine-less mode the editor lets the
   user place markers **freely** for display while world coords come from typed entry or
   (Phase 2) in-game capture. The residual HUD switches off; the PPB blip is unavailable on
   such maps — which the shipped client already handles correctly (trust gate turns the blip
   off when affine is missing/untrusted; verified in-game for HubCave and interiors). This
   mode is what makes "manually place POIs that let you teleport" possible on non-affine
   maps — and it serves the MaintenanceShedB interior-POI idea and any future decomposed
   multi-floor map without touching the data contracts.
10. **Multi-floor synthetic families (forward-compat)** (added 2026-12-31): when a
    per-floor decomposed map exists (the planned MineConcentratorBuilding approach), model
    each floor as a **synthetic scene key** following the existing MineTransitionZone_*
    pattern — one DB key + image + pois + affine per floor, all mapping to the real Unity
    scene for gameplay. The editor's scene picker lists every DB key, so new synthetic
    families work with zero editor changes. MOD-side note: Teleport.cs currently
    special-cases only the `MineTransitionZone_` prefix for synthetic-name teleport
    validation; a new family (e.g. `MineConcentratorBuilding_Floor2`) needs a small mod
    rule extension — Phase 2+ work, recorded here so it isn't a surprise.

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

## 6. First-session candidate — and the MineConcentratorBuilding deferral

**MineConcentratorBuilding is deferred** (user decision, 2026-12-31, with provenance):
there is no good map of this region in the wild. The deployed image is an **in-game aerial
screenshot** (user flew above the building and captured it), run through an Inkscape
filter/slider to produce the line-art look; the `okclm2/Desktop` link in the SVG is an
artifact of that round-trip (dead relative path — the SVG was moved after creation). The
legend box + stick-north compass were added afterwards. Critically, the building has
**~7 overlapping floors** and the plan view shows only the exposed parts from above — so
it is **not affine-friendly**, and placing meaningful POIs on it is not possible yet. The
plan is a decomposed map with a section per floor (which is exactly the multi-floor
synthetic-key pattern of §3 item 10; until then, affine-less mode §3 item 9 covers
"manually place POIs that let you teleport"). The dead SVG link stays untouched as a
historical artifact; the byte-identical repo image is what the client serves.

**The line-art family is a standing category, not a one-off** (user, 2026-12-31): wherever
no map existed in the wild, this screenshot→Inkscape-filter approach generated a filler map
to keep the client screen populated. So affine-unfriendly-but-display-worthy images are a
normal inventory class, which is why affine-less mode (§3 item 9) is a core feature rather
than an edge case.

**Proposed first real editing session: MaintenanceShedB** (Bleak Inlet Maintenance
Workshop) — the interior the user has long pondered adding POIs to. Its image is already
deployed (`images/maintenanceshedb.png`, same legend/compass template and filtered
line-art lineage as the concentrator's), it currently has **zero POIs** (clean slate, and
the master list holds an intentional empty placeholder scene), and it is a single
structure — so it works in either mode: a simple fit if 3+ anchors can be established,
affine-less mode if the proportions refuse. It is the smallest motivated interior in the
inventory, which is what a first editing session should be.

The **golden regression test** (AirfieldRegion bootstrap-refit vs shipped affine) remains
the always-on correctness gate and needs no real-world scene at all.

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

## 8. Open questions — RESOLVED 2026-12-31 ("your calls", user)

1. **Location:** `editor.html` at repo root, sibling of `map2.html`. Rationale: the repo
   is flat by convention; root placement is simplest for both `file://` and Pages and
   avoids folder ceremony. Revisit only if the editor grows assets.
2. **Export:** downloads primary (filenames matter) **plus** copy-to-clipboard per
   artifact (§3 item 7). Both is cheap and covers quick-verify and paste workflows.
3. **Anchor UX:** both clicks and typed coords (§3 item 4). Clicking a master-list POI
   marker is the primary flow; typed coords exist for capture-style anchors (Phase 2's
   capture loop will emit coords; typing bridges until then).
4. **Legacy `{scene}_transformed.txt` as anchor source: NO.** Those (world, pixel) pairs
   are *derived from* the current affine — outputs, not independent anchors; refitting
   from them is circular. pois-bootstrap + clicks + typed coords is sufficient and honest.
