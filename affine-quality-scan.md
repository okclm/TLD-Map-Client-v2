# Affine quality scan — PPB guard input

**Generated 2026-12-30** by `affine-quality-scan.py` (in this repo; re-runnable — it fetches the
POI jsons from `https://raw.githubusercontent.com/okclm/TLD-Map-Client-v2/master/pois/` (repointed from the frozen v1 URL on 2026-12-31) and reads
`affine/*_affine.json` locally). Table: `/tmp/opencode/affine_scan.txt` at generation time; this file
embeds the result so it survives.

## Method

For every POI in a region: predict its map pixel through the affine
(`pxX = A·x + B·z + Tx + layerOffsetX`, `pxY = C·x + D·z + Ty + layerOffsetY`) and measure the
residual against the **stored** `svgX`/`svgY` — the positions the map actually shows. Per the
authoring process (user, 2026-12-30), stored positions are the hand-adjusted visual truth: POIs
were placed by hand on schematic maps where the affine suggestions were ignored, and the affine
files were still generated but are vestigial there. So the residual is exactly the question PPB
cares about: *can this affine predict map positions?* Small residual ⇒ the affine agrees with
what the map shows ⇒ predictive. Huge residual ⇒ hand-placed ⇒ the affine is decorative ⇒ a
player blip placed through it would be wrong.

## Result

- **UNTRUSTED** (mean residual ≥ 100 px): 11 regions
- **SUSPECT** (50–99 px): 3 regions
- **OK** (< 50 px): 39 regions

(53 affine files are present in this repo and every one has POI data; git history shows no
deletions under `affine/`, so the 2026-12-29 orientation survey's "55" was a miscount — the
scan iterates over what exists.)

The healthy population clusters at ≤ ~47 px; the untrusted cluster starts at ~106 px. The bands
are a convention, not physics — the PPB guard's threshold is a tunable knob (see the mod task
list's Priority 3 blip section for the guard design).

## Notable evidence

- **HubCave** (user-flagged example): its map (`images/hubcave.jpg`, the community schematic
  "The Transition Cave") is a tunnel diagram whose own legend admits *"only a simplified outline
  … distances and directions is based on rough estimation"*. Residuals: mean 289 px, max 1117 px.
  The worst pair is structural: "Rope climb (bottom)" and "(top)" share world x,z (182,480 vs
  185,472) yet sit ~1600 px apart on the map — vertical cave structure an (x,z)-only affine
  cannot express, even on a good map. Multi-level caves are a structural PPB limit, not just a
  bad-map limit.

- **MiningRegion / MiningRegionMine** are the two files with non-zero `layerOffset` (with
  LongTransitionCave) — the format anticipated multi-layer maps, but a single affine + offset
  cannot represent layers; both MiningRegion files scan as untrusted anyway.

- **Open regions are healthy** (CoastalRegion 21, MarshRegion 21, AshCanyon 16, Rural 27, …),
  as are most small caves — the problem is region-specific, not format-wide.

- **Future path:** the separate spatially-accurate-map effort, once affines are re-derived from
  true maps, converts UNTRUSTED regions to OK. Nothing to patch in the current affines.

## Table (worst first)

| Region | POIs | mean | median | max | rms | calib pts | class |
|---|---:|---:|---:|---:|---:|---:|---|
| MountainPassRegion | 26 | 766.3 | 496.8 | 2758.4 | 1068.1 | 26 | UNTRUSTED |
| AirfieldRegion | 26 | 628.4 | 415.0 | 6683.8 | 1388.5 | 26 | UNTRUSTED |
| MountainCaveB | 10 | 536.1 | 301.7 | 1817.0 | 735.4 | 10 | UNTRUSTED |
| Dam | 8 | 517.4 | 398.6 | 1371.4 | 672.2 | 8 | UNTRUSTED |
| BlackrockSteamTunnelsASurvival | 6 | 481.9 | 491.8 | 862.8 | 558.7 | 6 | UNTRUSTED |
| MiningRegion | 31 | 431.6 | 433.2 | 475.9 | 432.0 | 31 | UNTRUSTED |
| MiningRegionMine | 48 | 383.1 | 372.2 | 759.8 | 437.5 | 48 | UNTRUSTED |
| HubCave | 14 | 289.4 | 150.6 | 1117.3 | 417.7 | 13 | UNTRUSTED |
| MineTransitionZone | 21 | 270.4 | 221.9 | 546.0 | 304.2 | 18 | UNTRUSTED |
| MineTransitionZone_AuroraMine | 12 | 123.1 | 85.3 | 391.8 | 157.4 | 11 | UNTRUSTED |
| BlackrockMineA | 8 | 105.6 | 59.0 | 307.0 | 147.7 | 8 | UNTRUSTED |
| LongTransitionCave | 5 | 98.7 | 95.7 | 162.6 | 105.6 | 5 | SUSPECT |
| RiverValleyTransitionCave | 7 | 60.4 | 55.6 | 122.8 | 68.6 | 7 | SUSPECT |
| BlackrockInteriorASurvival | 7 | 59.3 | 54.6 | 121.8 | 68.3 | 7 | SUSPECT |
| MountainTownCaveA | 7 | 46.7 | 52.0 | 57.9 | 50.4 | 7 | OK |
| AshCaveB | 10 | 45.8 | 42.7 | 90.0 | 52.2 | 10 | OK |
| HighwayTransitionZone | 4 | 41.1 | 36.0 | 82.1 | 48.6 | 4 | OK |
| MountainCaveA | 6 | 38.1 | 34.2 | 68.3 | 44.0 | 6 | OK |
| LakeRegion | 30 | 36.4 | 28.5 | 130.1 | 47.6 | 30 | OK |
| AshMine | 7 | 35.9 | 28.6 | 64.1 | 41.6 | 7 | OK |
| TracksRegion | 10 | 35.0 | 31.7 | 91.2 | 45.6 | 3 | OK |
| DamCaveTransitionZone | 8 | 33.2 | 32.9 | 51.8 | 35.5 | 8 | OK |
| CaveD | 8 | 33.0 | 32.6 | 50.0 | 35.5 | 8 | OK |
| AshCaveA | 10 | 30.1 | 22.3 | 60.3 | 35.4 | 10 | OK |
| CanneryRegion | 31 | 28.9 | 24.1 | 83.3 | 35.6 | 31 | OK |
| IceCaveA | 11 | 28.0 | 29.2 | 62.4 | 31.4 | 11 | OK |
| RuralRegion | 32 | 27.3 | 26.9 | 54.5 | 30.1 | 32 | OK |
| HighwayMineTransitionZone | 10 | 27.3 | 28.9 | 44.6 | 30.1 | 10 | OK |
| RavineTransitionZone | 11 | 26.1 | 18.2 | 76.4 | 34.2 | 10 | OK |
| RiverValleyRegion | 30 | 24.9 | 17.9 | 81.1 | 31.8 | 30 | OK |
| IceCaveB | 15 | 23.5 | 21.3 | 51.5 | 27.2 | 15 | OK |
| HubRegion | 7 | 23.3 | 18.9 | 49.0 | 29.4 | 7 | OK |
| CanneryMarshTransitionCave | 10 | 23.3 | 22.2 | 44.8 | 25.3 | 10 | OK |
| CaveC | 6 | 22.6 | 16.1 | 76.5 | 34.6 | 5 | OK |
| CrashMountainRegion | 23 | 21.8 | 18.9 | 60.4 | 25.8 | 23 | OK |
| CanyonRoadCave | 6 | 21.4 | 23.9 | 34.1 | 24.0 | 6 | OK |
| CoastalRegion | 28 | 21.1 | 14.3 | 117.5 | 30.9 | 19 | OK |
| MarshRegion | 16 | 20.6 | 18.7 | 44.6 | 23.2 | 16 | OK |
| BlackrockRegion | 25 | 20.3 | 16.8 | 45.2 | 23.8 | 25 | OK |
| WhalingMine | 4 | 19.1 | 19.1 | 22.1 | 19.2 | 4 | OK |
| MountainTownRegion | 20 | 19.0 | 20.0 | 39.3 | 22.0 | 20 | OK |
| WhalingStationRegion | 13 | 18.8 | 16.6 | 40.3 | 22.3 | 13 | OK |
| MineTransitionZone_CHtoPV | 9 | 18.7 | 18.9 | 23.6 | 19.1 | 9 | OK |
| DamRiverTransitionZoneB | 6 | 16.9 | 17.0 | 27.7 | 18.7 | 6 | OK |
| AshCanyonRegion | 33 | 15.5 | 12.6 | 40.9 | 18.4 | 33 | OK |
| LongRailTransitionZone | 9 | 13.0 | 13.9 | 23.5 | 14.7 | 9 | OK |
| MountainPassCaveA | 9 | 11.2 | 9.2 | 23.6 | 12.9 | 9 | OK |
| MountainTownCaveB | 5 | 10.8 | 9.3 | 20.9 | 12.0 | 5 | OK |
| BlackrockCaveA | 9 | 10.1 | 7.1 | 22.0 | 12.1 | 9 | OK |
| BlackrockTransitionZone | 4 | 9.0 | 9.0 | 17.3 | 10.8 | 4 | OK |
| BlackrockPrisonSurvivalZone | 7 | 7.2 | 7.3 | 12.5 | 8.1 | 7 | OK |
| DamTransitionZone | 4 | 6.4 | 6.4 | 12.4 | 8.1 | 4 | OK |
| CanyonRoadTransitionZone | 4 | 5.6 | 3.9 | 11.3 | 6.5 | 4 | OK |

## Validation pass (2026-12-30, second script: `affine-refit-validate.py`)

Question (user): can incorrect affine data itself produce false "untrusted" results? Method:
refit a fresh least-squares affine from the stored (hand-validated) positions and compare
residuals; also report similarity quality of the historical linear part (orthogonality dot of
the two column vectors, length ratio — a true top-down projection is ~rotation + uniform scale,
so dot ≈ 0 and ratio ≈ 1).

Findings:

- **51 of 53: hist == refit** (to 0.1 px) ⇒ the historical file IS the least-squares fit of the
  stored positions — the authoring pipeline's final re-generation is consistent; the affine
  generator code is not the culprit in those regions.
- **2 stale-affine files (fixable):** BlackrockSteamTunnelsASurvival hist 481.9 → refit **14.8**;
  MiningRegion hist 431.6 → refit **21.0**. Historical ≠ best fit ⇒ stale/buggy iteration, but the
  stored positions ARE affine-consistent ⇒ the maps are metric ⇒ PPB is restorable today by
  shipping the refit as the affine. (MiningRegion's non-zero layerOffset appears unnecessary —
  the offset-free refit fits at 21 px.)
- **AirfieldRegion (hist 628.4 == refit 628.4):** the map is a metric topographic map with
  world-coordinate rulers printed in the margins. Per-POI pattern: stored svgY matches the affine
  prediction within a few px everywhere (⇒ world coords and the vertical geometry are sound) while
  stored svgX scatters 100–900 px (⇒ the horizontal placements are the broken party), plus one
  garbage point ("Cave with bed and double campfire. Primary" stored svgX = −3720, off-image,
  6684 px). Repairable: re-derive svgX from the rulers and refit. NOT an affine-code failure.
- **MountainPassRegion (hist 766.3 == refit 766.3):** also topographic with rulers, but
  hand-drawn ("original map design by KRUEGER, updated by ROBSKI, v1.33 Jul 2023") with artistic
  distortion — stored-vs-predicted offsets vary spatially on BOTH axes — plus four "Cave A–D to …"
  POIs duplicated between the main map and the bottom-right inset, which no single projection can
  represent. Genuinely not affine-consistent ⇒ untrusted until the spatially-accurate-map effort
  replaces it.
- **MountainCaveB** is a third anomaly class: historical linear part near-degenerate (orth dot
  1.00, anisotropy 5.51) — a calibration failure rather than a map property.

Implication for PPB gating: the gate criterion ("can this affine place a point where the map
shows it?") is unchanged and still correct — incorrect affine data is a TRUE positive for gating.
The validation adds the failure taxonomy: stale-affine (fix by refit) / inconsistent stored X
(fix by ruler re-derivation) / hand-drawn or inset maps (unfixable without new maps).

**Post-fix (same day):** the two stale files were replaced with the refits (provenance in each
file's `note` / `supersededGeneratedAt`; MiningRegion's layerOffset dropped to 0). Re-running
`affine-quality-scan.py` puts both in OK (14.8 / 21.0 px) — UNTRUSTED is now **9** regions.
The table above is the pre-fix record and is kept as-is.

**Post-fix 2026-12-31 (AirfieldRegion transform-fix):** UNTRUSTED is now **8** regions.

- **How it was found:** the user's first editor session (editor.html v0.1.1) — a POI marker
  rendered way off the left map border. It is real data: the source SVG's "Cave with bed and
  double campfire" circle carries `transform="scale(-1,1)"` with raw `cx=-3720.2542`, so it
  *renders* at +3720.25 (inside the map, between Bunker Omega and Justy's Hovel) while the
  legacy parsers read the raw attribute and silently ignored the transform. A scan of all 155
  Maps SVGs found AirfieldRegion is the **only** file with a transformed circle.
- **The fix:** corrected that one stored position in `pois/AirfieldRegion.json`
  (svgX → +3720.2542, surgical single-occurrence edit) and refit the affine from all 26 pairs
  (normal equations; numpy cross-check 4.6e-13). Mean residual **628.4 → 20.1 px**, max 58.9 —
  squarely in the healthy population. Provenance recorded per the 2026-12-30 convention
  (`note` + `supersededGeneratedAt`). The matrix tells the story: A 1.1319 → 1.5092,
  B 0.2904 → −0.0012; C/D/Ty essentially unchanged.
- **Correction to the 2026-12-30 diagnosis above:** the validation pass attributed Airfield's
  "stored svgX scatters 100–900 px" to broken horizontal placement and proposed "re-derive svgX
  from the rulers and refit". That scatter was an **artifact of the poisoned fit** — one outlier
  drags the least-squares solution, and the per-point residuals are measured *against that
  solution*. After the single-point correction and refit, all 26 stored positions agree at
  20.1 px mean; no ruler re-derivation was needed. Lesson: a single outlier corrupts both the
  fit and every residual computed through it.
- **Remaining 8 UNTRUSTED — classification v2 (2027-01-01: outlier audit + the user's
  map knowledge; supersedes the 2026-12-31 first pass below):**
  - **Fixable in the editor — inset duplicates:** MountainPassRegion 766.3. The user's
    recollection is confirmed in the data: the four "Cave A–D to …" POIs in the lower-right
    inset are **exact (x,y,z) duplicates** of entries already placed on the main map (the
    user had placed them on the inset for the MountainPassCaveA cave entrances). Dropping
    the 4 inset copies: mean **12.7 px**, max 29.5 (n=22) — the main map IS spatially
    accurate, and the 2026-12-30 "hand-drawn artistic distortion" reading was itself an
    artifact of measuring against the poisoned fit (the Airfield lesson, again). Fix =
    drop/move the inset copies — **RESOLVED 2027-01-01 (post-fix section below): the
    user dropped the 4 inset copies in the editor; refit confirmed at 12.73 px —
    green band.**
  - **Single-point poisoning (Airfield pattern — cheap fix):** MountainCaveB 536.1 —
    **RESOLVED 2027-01-01 (post-fix section at the end of this file):** "Corner"
    confirmed a valid POI, just misplaced; re-placed by hand in the editor, refit →
    **42.0 px**. MineTransitionZone_AuroraMine 123.1 — "Elevator"; dropping it →
    99 px (borderline) — still open.
  - **Needs map replacement (user: not spatially accurate):** MiningRegionMine 383.1
    (hand-drawn; dropping 3 → 363 px, genuinely scattered), BlackrockMineA 105.6 (≥3 floors
    placed inaccurately relative to each other; dropping the 3 elevator-floor POIs → 16 px —
    the rest fit beautifully), Dam 517.4 (multi-floor interior), HubCave 289.4 (rope-climb
    pair structural; new map probably required — though PPB has reset affine's value, so
    worth revisiting).
  - **Genuinely scattered (editor recalibration session):** MineTransitionZone 270.4
    (dropping 3 → 198 px).
  - **Dam multi-region note:** the "Dam" scene borrows the `damrivertransitionzoneb` image;
    `regions-zoom-trans.json` maps 11 scenes onto sub-regions of shared maps via
    translate/scale, which `map2.html` applies as a **view** transform (CSS on the SVG) —
    POI coordinates still run through the scene affine to full-image pixels. The editor
    could adopt the same transforms as an initial-view focus (QoL candidate).
- **Authoring-provenance note (user, 2027-01-01):** affines were used opportunistically
  during the original authoring — where an affine helped place POIs, great; where it didn't,
  the remaining POIs were placed by eye and the affine left vestigial. That is the human
  mechanism behind this scan's taxonomy; the editor closes the loop by making residuals
  visible and refits cheap.
- AirfieldRegion post-fix row: `| AirfieldRegion | 26 | 20.1 | 18.4 | 58.9 | 24.3 | 26 | OK |`
  (rank 39/53 — healthy band). Full table: re-run `python3 affine-quality-scan.py`.

**Post-fix 2027-01-01 (MountainCaveB "Corner" reposition):** UNTRUSTED is now **7** regions.

- The user's in-game visit settled classification v2's open question: "Corner"
  (world coords 41.49, -5.01, -15.33) is a **valid POI, just misplaced** — stored at
  svgX 4113.95 / svgY 1461.11 in a 1931-px-wide image, far outside the drawn cave. The
  user re-placed it by hand in the editor to **(1189.61, 774.61)**, world coords kept
  as ground truth; refit (normal equations, n=10): mean **536.1 → 42.0 px**, median
  45.4, max 60.9, rms 45.2. Post-fix row:
  `| MountainCaveB | 10 | 42.0 | 45.4 | 60.9 | 45.2 | 10 | OK |` — healthy band, and
  the PPB blip re-enables (< 100 px gate). Corner's own residual is 25.4 px: the hand
  placement is consistent with the other nine; the remaining ~42 px scatter is
  inherent hand-drawn-map scatter (compare MountainTownCaveA 46.7 OK).
- The near-degeneracy flagged above is gone with the refit: orth dot **1.00 → 0.03** —
  the old linear part's two column vectors were nearly *parallel*, which is exactly why
  one outlier poisoned the whole fit — anisotropy (column-norm ratio) **5.51 → 1.09**,
  det −18.5 → −41.0. Provenance recorded per convention (`note` +
  `supersededGeneratedAt` in the affine file).
- **Editor side-effect found and fixed the same day (v0.1.2):** a place-mode POI drag
  re-computes the dragged POI's world coords through the *current* fit (`nudgeWorld`) —
  correct on a healthy fit (the Airfield pattern), but on a poisoned fit it silently
  corrupts ground-truth coords: the user's export carried Corner at x −321.1 / z 86.8
  vs the true 41.49 / −15.33 (y survived — the nudge only touches x/z). The data
  surgery was done outside the editor (repo file + refit script, diff-verified that
  only Corner moved), using the dragged position from that export. v0.1.2 makes the
  safe operation the drag itself: anchors now reference their bootstrapped POI, and a
  calibrate-mode anchor drag writes the new map position back to the POI with world
  coords untouched; POI delete drops the stale anchor with it.

**Post-fix 2027-01-01 (MountainPassRegion inset duplicates dropped):** UNTRUSTED is now **6** regions.

- The user's first self-directed editor session (v0.1.2): loaded MountainPassRegion and
  deleted the four inset "Cave A–D" copies (click marker → **delete selected**; v0.1.2
  drops the anchor with the POI and refits automatically). The red residual lines
  collapsed as predicted; the HUD read n=22 mean=12.73 px max=29.47 px. Independently
  recomputed from the exported files: mean **766.3 → 12.73 px**, median 12.3, max 29.5,
  rms 15.4 (n=22). Post-fix row:
  `| MountainPassRegion | 22 | 12.7 | 12.3 | 29.5 | 15.4 | 22 | OK |` — the largest
  conversion so far and the first to land in the **PPB green band** (< 20 px; Airfield
  landed at 20.1, yellow). Blip enabled.
- Pre-commit verification: the removal diff is exactly the 4 inset copies (one per
  label); the main-map twins are kept at their original svg positions; no other POI
  touched (svg within the export's 0.02 rounding); layerOffset 0/0 preserved; affine
  provenance recorded per convention (`note` + `supersededGeneratedAt`). The
  2026-12-30 "hand-drawn artistic distortion" verdict stays dead — third confirmation
  of the Airfield lesson (a poisoned fit masquerades as a map property).
- Editor friction fixed the same day (v0.1.3): the user wanted to copy the fit stats
  for the record; selecting the HUD text by mouse dies on mouse-release (the text node
  is replaced on refresh), costing a manual transcription. A "copy fit stats" button
  now writes scene/n/mean/median/max/rms/det to the clipboard programmatically.
- Remaining 6 UNTRUSTED: Dam 517.4, MiningRegionMine 383.1, HubCave 289.4,
  MineTransitionZone 270.4, MineTransitionZone_AuroraMine 123.1, BlackrockMineA 105.6.
