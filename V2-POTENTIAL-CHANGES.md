# TLD Map Client v2 — Potential Changes

Running list of candidate changes for `map2.html` (Version 2).

**Baseline:** `map.html` version 1.0.66, copied to `map2.html` with the version string
bumped to `2.0.0` and the page title marked "v2". The baseline copy was functionally
identical to v1. Line numbers below refer to the baseline copy unless noted.

## Changelog

- **v2.2.5** — Favicon: the green-blip sigil (2027-01-02). Original vector tab icon
  `favicon.svg` — drawn from scratch for v2: the trusted green player blip inside a compass
  ring, on a winter-night tile with a faint aurora — declared in `<head>` via
  `<link rel="icon" type="image/svg+xml" href="favicon.svg" />`. Silences the Pages tab's
  harmless default `/favicon.ico` probe 404. One SVG covers every display size (vector — no
  16/32/48 multi-size PNG ritual); PNG fallbacks deferred to the browser-compatibility pass
  only if a browser demands them. Visual review/iteration page: `favicon-preview.html`
  (committed; renders the icon 16–240 px on dark + light and in a mock tab).
- **v2.2.4** — In-flight guard no longer drops overlapping load requests (2027-01-01
  field report + latest.log analysis). User report: teleporting via the CoastalRegion POI
  "Exit cave to Pleasant Valley" — which lands ON the mine entrance trigger — auto-entered
  MineTransitionZone, and the tab showed the WRONG map (MineTransitionZone_AuroraMine);
  returning to CoastalRegion and re-entering showed the correct MineTransitionZone_CHtoPV.
  latest.log proved the mod misbehaved IDENTICALLY both times: the first evaluator tick
  after the cave transition still read the pre-transition FPS-rig position (z=1341.58 from
  the CoastalRegion landing), which the z-based section classifier (z>80 → AuroraMine)
  broadcast as wrong; the correct CHtoPV classification followed ~205 ms later. The wrong
  'scene' event (and the /scene poll the client's own scene handler then triggers) started
  a map load; the correcting event 205 ms later hit the v2.1.0 in-flight guard and was
  DROPPED as a "duplicate request" — and no further scene event was coming (player stayed
  put), so the wrong map stayed pinned with nothing to self-correct. Second entry: the
  (cache-warmed) wrong load finished inside the 205 ms window, so the correction triggered
  a fresh load — same bug, timing luck. Client fix: an overlapping request is now recorded
  and RE-RUN once the current load finishes (pending re-run); the re-run re-reads
  /scene + /getconfig and reloads only when the state key (scene|difficulty|poiRadius)
  differs from the last loaded one — a hello arriving during the initial page load becomes
  a no-op instead of a redundant reload, and any transient wrong state self-heals. The
  root cause is fixed mod-side (Teleport v2.2.3: 3-tick stability debounce on the
  MineTransitionZone_* section broadcast — a stale one-tick position read never reaches
  clients); this client change is defense-in-depth for the whole "correction arrives
  during a load" class (e.g. a section switch mid-load). Also answered from the same log:
  the multi-tab SSE ceiling question — the mod accepted 19/19 connection attempts (zero
  rejections; peak 13 simultaneous; the log's "write failed" bursts are tab closures being
  reaped); the user's failed tab attempts never reached the server, so the limit is the
  BROWSER's per-host connection budget — each map tab pins one SSE socket indefinitely, so
  close unused tabs. Verification note: `cdp_poi404_test.py` caught one regression in the
  first cut of this change — on the skip-redundant-load path `getCurrentGameState()` had
  already overwritten the status bar with "Connected …"; the last successfully composed
  status text is now saved and restored there (`lastLoadedStatus`). See also the mod repo's
  V2-POTENTIAL-CHANGES.md (v2.2.3).
- **v2.2.3** — Data-origin switch (user decision 2026-12-31; principle: "v1 is frozen,
  v2 is the new world"): `REGIONS_JSON_URL`, `POIS_BASE_URL`, `REGIONS_ZOOM_TRANS_URL`
  now point at `okclm/TLD-Map-Client-v2/master` — previously only `AFFINE_BASE_URL` was
  on v2 and the regions/POI data was served from the v1 archive repo (confirmed live by
  the in-game FarmHouseA/WoodCabinB POI 404s coming from v1). Pre-switch verification:
  v1 and v2 copies are content-identical (same 53 `pois/` files; both region DBs equal
  modulo line endings from `* text=auto` normalization) and v2/master hosts all three.
  The client now fetches nothing from v1 at runtime; v1 stays as the historical
  reference. `cdp_ppb_test.py` P0 enforces the principle: data-origin guard — all four
  URL constants must point at v2 (43 checks total). Housekeeping (same day, comment-only,
  no behavior change): the dead GitHub-Pages constants and the URL-params example comment
  were repointed from the v1 archive to the v2 Pages site (enabled and verified live by
  the user) — zero `TLD-Map-Client/` (v1) references remain in map2.html.
- **v2.2.2** — Status-bar nit from the user's in-game re-test of v2.2.1 (2026-12-31):
  the same-scene re-entry re-armed the blip, but the no-map interlude's "No map data
  for MainMenu_DLC01 — showing last map (CoastalRegion)" note stayed in the status bar
  after the player was already back and the blip working. `rearmPpbIfSuppressed` now
  also restores the status once the trust gate resolves, composed exactly like a fresh
  load of the scene (`Loaded: <scene> (<diff>) — N POIs`, or `POIs not found … Using
  map only.`, plus the trust note when the gate says no). P7 in `cdp_ppb_test.py` gains
  the matching assertion (42 checks total); connection + ppb drivers ALL PASS, 0 JS
  exceptions. No mod/mock changes this round.
- **v2.2.1** — Two connection/blip resilience fixes, both from the user's first in-game
  PPB test (2026-12-30/31). (1) **FORCED SSE RE-DIAL:** a dead game keeps EventSource in
  CONNECTING and the *browser's* retry backoff can stretch to minutes — in-game, the game
  was restarted but the page sat on a stale CoastalRegion map with no stream until a
  manual Ctrl+F5. Past the 30 s stale threshold the client now re-dials on its own clock
  every 10 s (`SSE_FORCED_REDIAL_MS`); the failure episode and the "Connection lost"
  status persist across re-dials (onopen clears both), so recovery lands within ~10 s of
  the game being back. (2) **SAME-SCENE PPB RE-ARM:** a game restart runs through the main
  menu, whose Empty hello suppresses the blip over the retained map; re-entering the SAME
  region then skips the map reload (scene-equality shortcut), so nothing re-armed the blip
  — it stayed dead until a manual reload (exactly what the user hit). The scene/hello
  skip branches now call `rearmPpbIfSuppressed(scene, diff)`, re-running the trust gate
  (`preparePpb`) against the just-rendered POIs; `loadedPois` hoisted to module scope for
  it. Also: wire-contract comment updated for the mod's 5 Hz feed (mod v2.2.2). New P7 in
  `cdp_ppb_test.py` covers the re-entry scenario (41 checks at the time).
- **v2.2.0** — Player position blip (PPB, user-requested; the mod side is mod v2.2.0).
  The map now draws a live "You are here" arrow: the mod pushes a `position` SSE event
  ~1 Hz ({x,y,z,fx,fy,fz} — world meters + the player's forward vector — or `null` when
  there is no player) plus `position` inside `hello` (reconnects resync the blip free).
  Placement is DIFFERENTIAL MAPPING (no north-angle extraction): P and P+ε·facing
  (ε = 5 m) go through the scene's affine; the pixel delta rotates the arrow —
  automatically correct per region (rotation/flip/scale; MarshRegion's measured 0.3°
  lean shows up in the test's expected rotation). Guard (option A — runtime residual
  self-check): `preparePpb` fetches the scene's affine on every map load — from the V2
  repo's raw URL, because the 2026-12-30 refits exist ONLY there (the v1 archive's
  copies are stale and would switch the blip off in exactly the regions (a) fixed) —
  computes the mean residual against the just-rendered POI positions, and arms the blip
  only below 100 px; no POI data or an affine 404 ⇒ blip OFF ("unverifiable is not
  verified"). The gate reason is appended to the status bar (HubCave: "— blip off — map
  not spatially accurate (affine residual 289 px)"). Blip lifecycle: lives in the map
  SVG (image-pixel space, pans/zooms with the map), painted above the POIs,
  pointer-events:none, `<title>` with live coords; disarmed on every map swap (a
  position tick can never redraw a stale blip onto the new map); suppressed on no-map
  scenes (the retained map never receives a blip for a player who is elsewhere); hidden
  on null position. Off-map positions clamp to the image edge (v1 choice). New
  `cdp_ppb_test.py` (39 checks: affine-exact geometry, rotation sweep, raw SSE contract,
  HubCave OFF + MiningRegion refit ON end-to-end, despawn/respawn, Empty suppression +
  recovery); full suite (7 drivers) ALL PASS, 0 JS exceptions. In-game verification:
  pending.
- **v2.1.3** — Empty-scene no-op + "waiting for game" screen (game-state taxonomy
  #3a/#5; item open since v2.0.1 testing, confirmed in-game 2026-12-30). TLD reports
  the raw scene `Empty` at the main menu and briefly during loading transitions; the
  mod passes it through verbatim and the client had no map for it — `loadMapAndPois()`
  cleared the SVG and sat on "No map URL found", blanking the page (~2 s flash
  mid-transition; a permanent blank when opened at the main menu). Now a scene with
  no map in the regions DB is a NO-OP: the SSE `scene`/`hello` handlers check the
  cached regions DB (`hasMapFor`) and skip the reload entirely — `currentScene`
  keeps the last real region (so teleports from the visible POIs stay valid), the
  map stays on screen with a status note ("No active region — showing last map
  (X)." / "No map data for X — showing last map (Y)."), and if no map has ever
  loaded a friendly "Waiting for game…" overlay appears and hides automatically
  when a region is entered. `loadMapAndPois` gained the same protection on the
  initial-load path plus defense-in-depth: the SVG is now cleared only once the
  replacement image is ready (atomic swap — normal scene changes no longer flash
  blank either), zoom/translate applies only when a map exists (a no-op can't reset
  pan/zoom), and the regions DB is cached for the handlers' check. New
  `cdp_empty_test.py` (mock-driven transition + main-menu open against real GitHub
  data, 26 checks); full suite (6 drivers) ALL PASS, 0 JS exceptions.
  Validated in-game the same day: a cold start with the game closed (state #1 —
  "Cannot connect" + SSE retry storm) self-healed the moment the game started
  (SSE auto-connected → `hello` → waiting screen — which also caught an unexpected
  `MainMenu_DLC01` menu scene via the generic no-map rule, and exercised the
  regions-DB-not-yet-cached fall-through exactly as designed); a save load popped
  the map in automatically; two round-trip region transitions (HighwayTransitionZone
  ↔ CoastalRegion) held the map with the brief "last map" status note and no blank
  flashes.
- **v2.1.2** — Error-path clarity for data fetches. First real-world 404 sighting
  (in-game 2026-12-30): a trip into QuonsetGasStation — a scene with a map image but
  no POI file — printed a red console error plus `POI load failed: SyntaxError:
  Unexpected non-whitespace character after JSON at position 3`: the bare
  `fetch().then(r => r.json())` never checked `r.ok`, so GitHub's "404: Not Found"
  body was parsed as JSON. New `getJson()` helper checks the HTTP status and throws
  `HTTP <status> for <url>`; the regions DB, zoom DB and POI fetches all go through
  it (and the two database-failure logs now carry the reason). The POI catch
  distinguishes the ANTICIPATED 404 — scenes without POI data are an expected
  absence, not a failure: "No POI data for X (HTTP 404) — using map only." vs
  "POI load failed (reason). Using map only."; the status bar keeps "POIs not found
  … Using map only." for both and the map stays visible either way. (The browser's
  own network-level 404 entry is unavoidable; the page-level messages — what caught
  the eye — are now honest.) New `cdp_poi404_test.py` verifies against real GitHub
  data (QuonsetGasStation graceful + MarshRegion control, 16 POIs). Full suite
  (5 drivers) ALL PASS, 0 JS exceptions.
- **v2.1.1** — Two connection-UX fixes from the game-state taxonomy. (1) Initial-load
  fetch timeout: `/scene` + `/getconfig` now abort after 5 s (AbortController); a
  timeout — the signature of a tabbed-away game, whose suspended loop starves the
  mod's coroutine endpoints (taxonomy #2) — shows "The game window appears to be
  inactive; click the game to resume." instead of hanging forever. When the game
  regains focus, the pending SSE `hello` completes the load automatically. (2)
  Stale-stream indicator: a dead game leaves EventSource in CONNECTING forever
  (connection-refused never reaches CLOSED), invisible to the 15 s watchdog; after
  30 s of continuous failure (and only after a successful open has happened), the
  status bar shows "Connection lost — retrying…" and restores the previous status
  on reconnect. Detection keys on error-episode persistence, NOT event traffic — a
  healthy quiet stream sends nothing but keepalive comments, which JS never sees —
  so transient blips never flash it. New debug knob `?staleMs=` (threshold override,
  like `?port=`). Mock gained `/mock/hang?seconds=N` (delays the coroutine endpoints
  — simulates a suspended game loop); new CDP driver `cdp_connection_test.py`
  covers both fixes incl. the healthy-quiet false-positive check.
- **v2.1.0** — SSE-only client: the polling fallback (v2.0.1–v2.0.5) is removed after
  in-game SSE verification passed (2026-12-29: scene pushes incl. MineTransitionZone
  synthesis, teleport-menu jumps, a real disconnect→reconnect→resync — all healthy).
  Removed: `processPolling`/`startPolling`/`stopPolling`, the visibilitychange pause and
  the "Pause Polling" button. Added: a 15 s watchdog that re-dials after EventSource
  gives up for good (readyState CLOSED — the endpoint stopped speaking SSE); without
  polling a dead stream would otherwise mean a dead page until manual reload.
  Default port moved 8080 → 8081 (v1 keeps 8080; the v2 client never targets v1):
  `?port=`/`?server=` overrides unchanged and the mod's reported portNumber still wins
  after connect. `mapRefreshSeconds` is kept for config parity but is now informational
  (no timer uses it). The mock server's default port moved to 8081 to match. Tested:
  full CDP suite (hello/scene/config pushes, outage→reconnect→resync, control panel,
  dropdown) + a new negative check "no polling activity in logs" — ALL PASS.
- **v2.0.5** — SSE push support (the client side of the approved transport; the mod
  ships `GET /events` in v2.1.0). `EventSource` handlers for `hello` (full-state
  resync on every connect/reconnect), `scene` (instant map reload on scene/difficulty
  change — no more waiting for the next poll) and `config` (typed JSON; applies
  poiRadius/mapRefreshSeconds/portNumber, reloads only when poiRadius changes).
  Polling stays on as an automatic fallback until SSE is trusted in-game. New:
  `?server=same` (the page's own origin — used by the new `mock/` server's redirect)
  and `?server=http://host:port` (pinned origin, e.g. the game on another LAN machine;
  the reported portNumber no longer overrides a pinned URL). A mod port rebind now
  reconnects the SSE stream. Config values are normalized to numbers, so the string
  `/getconfig` and the typed SSE payloads compare equal (fixes a latent string-vs-number
  comparison the two sources would otherwise disagree on). Added an in-flight guard to
  map loads (an SSE event and a poll tick can't double-load). Tested end-to-end in
  headless Chromium against `mock/mock_server.py` (hello/scene/config pushes, reloads,
  outage → EventSource auto-reconnect → resync, 0 JS exceptions) — see mock/README.md.
- **v2.0.4** — Two Priority-1 cleanups. (1) The view-transform state (`urlScale`,
  `urlTranslateX`, `urlTranslateY`, `scale`, `translateX`, `translateY`) is now declared
  with `let` alongside the other state variables instead of leaking as implicit globals.
  (2) The client follows the mod's HTTP port: `SERVER_URL` starts at the default
  (`http://localhost:8080`) or a new `?port=` URL override, and after every successful
  `/getconfig` the client switches to the reported `portNumber` (switches are logged),
  so teleport and subsequent polls use the mod's current port.
- **v2.0.3** — Interactive zoom/pan rework. Wheel zoom now keeps the map point under the
  cursor fixed: the anchor is the cursor offset from the svg's post-transform center and the
  translate update is `translate += anchor * (1 - newScale / oldScale)`, which is correct for
  the center `transform-origin`; the clamped scale is used consistently, so scrolling at the
  min/max zoom limits is a no-op instead of drifting the map. The 0.1s transform transition
  is disabled during drag-panning and wheel-zoom (restored 150 ms after the last interaction):
  panning no longer lags the cursor, and `getBoundingClientRect()` no longer returns
  mid-transition geometry during rapid wheel events. Double-click reset still animates (it
  explicitly restores the transition first).
- **v2.0.2** — `logMessage()` stack parsing is now cross-browser. Firefox used to throw a
  `TypeError` on the first call (killing the script before the map loaded) and Chrome/Edge
  misreported top-level calls as `file:152`. The caller frame is now found by searching for
  the `logMessage` frame instead of assuming a fixed index (V8 stacks have an `Error` header
  line; Firefox ones don't), both `at name (file:line:col)` and `name@file:line:col` formats
  are parsed, and unparseable frames fall back to `(anonymous)` / `?` instead of throwing.
  Also removed the dead shadowed `urlScene`/`urlDifficulty` consts and their useless
  `"URL override - Scene: "` log line from `getCurrentGameState()`.
- **v2.0.1** — Polling now auto-starts after the initial load completes (no button click
  required), and the button initially reads "Pause Polling".

## Decisions (deliberated, not planned)

- **Polling failure behaviour stays as-is** (v2.0.1 discussion): no auto-pause after
  consecutive failures, no retry backoff, no log suppression. Auto-pausing was rejected
  because it would lose the self-heal behaviour (the map reloads automatically when the mod
  comes back online); console noise during mod outages is considered a non-issue. The status
  bar also keeps showing the last successful load during an outage. *(Superseded in
  v2.1.0: polling is gone — EventSource auto-reconnect plus the 15 s watchdog provide
  the self-heal this decision protected.)*

## Game-state taxonomy (verified in-game 2026-12-29)

How the system behaves per game state. Built from the 2026-12-29 in-game session (the
tabbed-away discovery + `Latest.log` evidence) and source review; it drives the priority
of the items below (the Empty-scene no-op and the two connection-status candidates in
Priority 2).

| # | State | Mod listener | SSE evaluator | `/scene` & `/getconfig` | What the client shows |
|---|-------|--------------|---------------|-------------------------|------------------------|
| 1 | Not running | down | down | down | "Cannot connect to game" + EventSource retry; the watchdog covers the permanent-close case. Handled & tested. |
| 2 | Running, window inactive (tabbed away / minimized) | **alive** (thread-pool) | **suspended** (rides `OnUpdate`) | **hangs** (coroutine-starved) | Page already open: frozen last state, stream stays open — harmless. Page opened fresh: **hangs on `/scene`** (no fetch timeout — Priority 2 candidate). |
| 3a | Running, main menu (no game loaded) | alive | ticking | responds | Raw active-scene name passes through (the mod has no menu-specific logic; `Empty` is TLD's own report — and with DLCs installed the menu can also report names like `MainMenu_DLC01`, seen in-game 2026-12-30; the generic no-map rule handles all of them, nothing is special-cased). No map URL → *(fixed in v2.1.3: "Waiting for game…" overlay + status note; the map appears automatically when a region is entered)*. |
| 3b | Running, pause menu (in-game, `timeScale=0`) | alive | **ticking** (`OnUpdate` ignores timeScale) | responds | Fully healthy — the v2.1.1 fix case (the old coroutine froze here); verified in-game. |
| 4 | Running, actively playing | alive | ticking | responds | Full push behaviour. Verified extensively. |
| 5 | Loading / region transition | alive | ticking | responds | Brief intermediate scene name → possibly a transient push → *(fixed in v2.1.3: the no-op keeps the last map visible — no blank flash; the next push loads the new region)*. |
| 6 | Game crashed / exited (process gone) | down | down | down | EventSource gets connection-refused → `readyState` stays `CONNECTING` forever (never `CLOSED`) → the 15 s watchdog never fires. Page sits on a stale map, retrying silently — a gap exposed by the polling removal (Priority 2 candidate). |

Notes:
- State #2 was confirmed by log evidence: the evaluator's 1 Hz lines went silent from
  09:22:03 → 09:37:19 (window unfocused) and resumed the instant focus returned; the
  zombie SSE connections from a browser restart were then reaped on their first failed
  keepalive write ("Dropped 2 dead SSE client(s); 1 remain" — exactly one healthy client).
- State #2, second confirmation + the delayed-hello variant (2026-12-30): the map page
  was refreshed while the game window was inactive (user tabbed away ~70 s, then
  returned to the game). The page loaded instantly — REST runs on the thread pool, so
  `/scene` + `/getconfig` answered immediately and the SSE stream opened — but the
  `hello` (which the evaluator only delivers on its next `OnUpdate` tick, after the
  connection handler sets `PendingHello`) sat queued for the whole tab-away and popped
  in the moment focus returned. Benign by design: the client renders from REST at load
  and treats `hello` as confirmation, not as the source of truth. It also confirms the
  v2.1.1 stale indicator can't false-positive here: a tabbed-away stream is quiet but
  error-free (the evaluator isn't running, so there are no failed keepalive writes →
  no error episode → no indicator).
- No mod-side change is motivated by any state: its behaviour is either correct or a
  faithful reflection of a frozen game. Every action item above is client-side UX.

## Priority 1 — Bugs that affect behaviour

- [x] **`logMessage()` crashes in Firefox** — *fixed in v2.0.2:* the old V8-only regex
  (`/at (\w+)/` on stack line 2) threw in Firefox and misreported top-level calls in
  Chrome/Edge as `file`. Parsing now handles both engine formats, locates the caller frame
  robustly, and falls back to `(anonymous)` / `?` instead of throwing.
- [x] **Zoom-toward-mouse math is wrong** (~lines 424–440) — *fixed in v2.0.3:* the anchor
  is now the cursor offset from the svg's post-transform center and the translate update is
  `translate += anchor * (1 - newScale / oldScale)`, which is correct for the center
  `transform-origin`; the clamped scale is used consistently, so scrolling at the min/max
  limits is a no-op instead of drifting; and the transition is disabled during wheel-zoom,
  so `getBoundingClientRect()` no longer returns mid-transition geometry.
- [x] **Drag lag:** the same 0.1s transform transition made drag-panning lag behind the
  cursor — *fixed in v2.0.3:* the transition is disabled while dragging / wheel-zooming
  and restored 150 ms after the last interaction event (the double-click reset re-enables
  it explicitly, so it still animates).
- [x] **Polling never starts automatically** — *fixed in v2.0.1:* polling auto-starts after
  the initial load completes (so `mapRefreshSeconds` already reflects the mod config), and
  the button initially reads "Pause Polling".
- [ ] **URL `scale`/`translateX`/`translateY` params are effectively dead:** they initialize
  the transform at lines 401–405 but `loadMapAndPois()` unconditionally overwrites them from
  the zoom database (~lines 263–270) and writes the DB values back into `urlScale` etc.
  Contradicts the "Override server values with URL params" comment (line 143). Decide the
  precedence (URL > database > default) and make it explicit.
- [x] **`portNumber` is fetched but ignored** — *fixed in v2.0.4:* `SERVER_URL` starts at
  the default port (or a new `?port=` URL override) and follows the `portNumber` reported
  by `/getconfig` (switches are logged), so teleport and later polls use the mod's port.
- [ ] **Dragging from a POI can trigger an unintended teleport:** `mousedown` starts a drag
  (bubbles to the container), and a small drag ending on the same circle fires `click` on
  it. Track drag distance and suppress the click beyond a few pixels.
- [ ] **No touch support:** only mouse events, despite the `touch-action: none`
  "better touch handling" comment (line 26). Switch to Pointer Events for pan + pinch zoom.
- [x] **Implicit globals:** `urlScale`, `urlTranslateX`, `urlTranslateY` and
  `scale`, `translateX`, `translateY` were never declared with `let` — *fixed in v2.0.4:*
  all six are now declared at the top with the other state variables.

## Priority 2 — Robustness

- [x] Remove dead shadowed `urlScene`/`urlDifficulty` consts in `getCurrentGameState()`
  (~lines 174–176) — *fixed in v2.0.2:* removed along with the `"URL override - Scene: "`
  log line, which could never print a value because `logMessage` takes one argument.
- [ ] `logMessage(err)` at line 203 stringifies the Error object; use `err.message`
  (and `err.stack` if the trace is wanted).
- [x] `fetch(...).then(r => r.json())` never checks `r.ok` (lines 245, 255, 302) — a 404
  from raw.githubusercontent yields a confusing `SyntaxError`. Add a small `getJson(url)`
  helper that throws on non-ok responses. *(Fixed in v2.1.2 — `getJson()` used for the
  regions DB, zoom DB and POI fetch; the POI catch separates the anticipated 404
  (expected absence → graceful line) from real failures. First seen in-game
  2026-12-30 on QuonsetGasStation; `cdp_poi404_test.py` covers it.)*
- [ ] `serverData.experienceMode.toLowerCase()` (~line 573) throws if the field is missing;
  guard with `?.toLowerCase()`.
- [ ] `getImageDimensions` failure (~lines 284–291) leaves the previous scene's `viewBox`
  in place (only SVG contents are cleared), and `img.onerror = reject` rejects with an
  `Event`, so the log prints `[object ErrorEvent]`.
- [ ] `enableTeleport` config is logged but unused — if teleport is disabled in the mod,
  POIs are still clickable and will fail. Disable POI clicks or show a hint.
- [x] **"Empty" scene (main menu / loading) blanks the map** *(found during v2.0.1 step-5
  testing)*: when the game reports scene `Empty` there is no entry in the region map
  database, so `loadMapAndPois()` clears the SVG and stops at "No map URL found for
  Empty". The scene-change path copes fine (no reload loop once `currentScene` is
  "Empty"), but the screen goes blank with only a status note.
  **Preferred approach (user decision):** treat `Empty` as a no-op — ignore it and don't
  update the page, keeping the last real map visible. Implementation needs to decide where
  to short-circuit: in the SSE `scene`/`hello` handlers' change comparison (so
  `currentScene` keeps the last real region and no reload is triggered at all) and/or in
  `loadMapAndPois` (don't clear the SVG when there's no map URL). Also worth deciding what
  the page shows when it is opened while the game is still at the main menu (nothing has
  loaded yet). *(Wording updated in v2.1.0: `processPolling` no longer exists — the SSE
  handlers own the comparison now.)* *(2026-12-29: the Game-state taxonomy section above
  makes this a first-class state — main menu (#3a) and loading transitions (#5) both land
  here; the mod passes the raw active-scene name through with no menu-specific logic.
  The decided approach is unchanged.)*
  *(Real-world confirmation 2026-12-30: an in-game CoastalRegion → QuonsetGasStation
  trip reported `Empty` for ~2 s — the predicted blank flash, then self-corrected by
  the next scene push, no reload loop. The no-op fix would remove the flash entirely.)*
  *(Resolved in v2.1.3 — user decision 2026-12-30: friendly "waiting for game" screen
  for the main-menu-open case. Implemented as designed: the SSE scene/hello handlers
  short-circuit via `hasMapFor` (currentScene keeps the last real region; no reload;
  POI teleports stay valid) + a `loadMapAndPois` no-map branch (keeps the displayed
  map with a status note, or shows the waiting overlay when nothing has loaded).
  Bonus: the SVG clear became an atomic swap once the replacement image is ready, so
  normal scene changes no longer flash blank either, and zoom/translate applies only
  when a map exists (a no-op can't reset pan/zoom). Verified by `cdp_empty_test.py`
  — 26 checks: transition no-op + main-menu open + SSE recovery, real GitHub data.)*
- [x] **No fetch timeout on the initial load — a fresh page load hangs forever when the
  game is tabbed away** *(found 2026-12-29; Game-state taxonomy #2):* `getCurrentGameState()`
  awaits bare `fetch()` calls with no timeout/AbortController. When the game window is
  unfocused, TLD suspends the game loop and the mod's coroutine-based `/scene` never
  responds, so a freshly opened page spins indefinitely. Suggested: an ~5 s
  AbortController timeout on the initial `/scene` + `/getconfig` fetches and a friendly
  status — "The game window appears to be inactive; click the game to resume." (The
  endpoint is local, so 5 s is generous; no false positives.)
  *(Fixed in v2.1.1: both initial fetches go through `fetchWithTimeout` (5 s
  AbortController); the AbortError branch shows the inactive-game hint. Mock gained
  `/mock/hang`; `cdp_connection_test.py` P-A covers it.)*
- [x] **Stale-stream indicator — a dead game never trips the watchdog** *(found 2026-12-29;
  Game-state taxonomy #6):* if the game crashes or exits while the page is open,
  EventSource gets connection-refused, which keeps `readyState = CONNECTING` forever — it
  never reaches `CLOSED`, so the 15 s watchdog (CLOSED-only) never fires and the page sits
  on a stale map, retrying silently; the old polling fallback surfaced this as a failed
  poll. Suggested: track the time since the last successful SSE event or reconnect and,
  past ~30–60 s, show "Connection lost — retrying…" in the status bar (the last map stays
  visible). *(Fixed in v2.1.1 with a refinement of the suggestion: detection keys on
  error-EPISODE persistence (time since the first failure), not time-since-last-event —
  event traffic can't be the signal, since a healthy quiet stream only sends keepalive
  comments, invisible to JS, and episode persistence also keeps transient blips from
  flashing the indicator. 30 s default, `?staleMs=` override; previous status preserved
  and restored on reconnect. `cdp_connection_test.py` P-B covers it incl. the
  healthy-quiet false-positive check.)*
- [ ] Validate `poi.svgX` / `poi.svgY` are finite before rendering circles (lines 306–307);
  missing fields currently produce invisible `cx="undefined"` circles.
- [ ] `/scene` + `/getconfig` are fetched sequentially in `getCurrentGameState()` — use
  `Promise.all` to halve load latency. *(The duplication with `processPolling()` ended
  in v2.1.0 when polling was removed; only `getCurrentGameState()` remains.)*
- [ ] Replace `alert()` on teleport errors (lines 379, 383) with status-element messages,
  consistent with commit 62978db which moved the success message out of `alert`.
- [ ] **A scene change during an in-flight map load is skipped and never retried**
  *(observed 2026-12-30 while wiring PPB — pre-existing since the v2.1.0 in-flight
  guard)*: `loadCurrentGameStateAndMap()` returns early while a load is running (the
  guard stops interleaved SVG writes), `currentScene` only updates inside the load, and
  the evaluator sends `scene` only on change — so a region change during a load leaves
  the client on the old map until the NEXT change (or a reload). Rare in normal play
  (loads are ~1–2 s; region crossings are minutes apart), but the deferred MineTransitionZone
  Z>80 oscillation could trigger it repeatedly at a section border. PPB inherits this (the
  blip follows whichever map is displayed — a suppressed/stale blip is the least of it).
  Fix idea: remember the latest requested scene and re-run the load when the in-flight one
  finishes.

## New feature — player position blip (user-requested)

- [x] **"You are here" blip with a facing arrow:** *(done — v2.2.0. Server feed: SSE
  `position` event ~1 Hz + inside `hello` (mod v2.2.0) — the REST phase was skipped; the
  client is SSE-only since v2.1.0. North alignment: DIFFERENTIAL MAPPING, no angle
  extraction — map P and P+ε·facing (ε = 5 m) through the scene's affine; the pixel-space
  delta rotates the arrow, automatically correct per region's rotation/flip/scale.
  Off-map: clamped to the image edge (inset 12 px) — v1 choice, revisit if it reads
  confusingly in-game. The blip lives in the map SVG (image-pixel space, pans/zooms with
  the map), painted above the POIs, `pointer-events:none` so POI clicks pass through,
  `<title>` tooltip with live world coords. Lifecycle: disarmed on every map swap (a
  position tick can never redraw a stale blip onto the new map), re-armed by `preparePpb`
  after each load; suppressed (hidden) on no-map scenes — the retained map must never
  receive a blip for a player who is elsewhere; hidden on null position (main menu /
  player absent). Prerequisite was satisfied: the mod's facing-preservation bug (its
  Priority 1) is fixed in v2.0.0.)*
- [x] **PPB guard for affine-untrusted regions** *(recorded 2026-12-30, implemented in
  v2.2.0 — option A, runtime residual self-check)*: the affine
  files are not uniformly predictive — 11 of the 53 present were UNTRUSTED at scan time
  (9 after the same-day refit fix — see the scan doc's post-fix note); the scan criterion
  is mean residual of affine-predicted vs hand-placed POI positions ≥ 100 px, 3 more
  SUSPECT. HubCave is the poster child (its schematic map's own legend admits "rough
  estimation"); see `affine-quality-scan.md` + re-runnable `affine-quality-scan.py`
  in this repo. The blip gates on the runtime residual self-check — never draw a
  wrong-position arrow. Guard design + options: mod task list, Priority 3.
  Implementation (v2.2.0): `preparePpb(scene, pois)` runs on every map load — fetches the
  scene's affine (a NEW fetch: the client never loaded affines before; origin = the V2
  repo's raw URL because the 2026-12-30 refits exist ONLY there — the v1 archive's copies
  are stale, and a stale affine would make the guard correctly switch the blip off in
  exactly the regions (a) just fixed), computes the mean residual against the
  just-rendered POI array, and arms the blip only when it is < `PPB_TRUST_MEAN_PX` (100).
  No POI data (e.g. QuonsetGasStation) or an affine 404 => blip OFF ("unverifiable is not
  verified"). The gate reason is appended to the status bar ("— blip off — map not
  spatially accurate (affine residual 289 px)") and logged in full. Option B (data-side
  trust manifest) stays deferred to the spatially-accurate-map effort.
  Validation follow-up (2026-12-30, `affine-refit-validate.py`, results in
  `affine-quality-scan.md`): the historical affine IS the LSQ fit of the stored
  positions in 51/53 regions (generator code consistent); 2 stale files are
  fixable by refit (BlackrockSteamTunnelsASurvival 482→15, MiningRegion 432→21);
  AirfieldRegion = bad stored svgX (map is metric with rulers; Y perfect everywhere)
  → ruler-repairable; MountainPassRegion = hand-drawn map + inset duplicates →
  genuinely unfixable for now.

## Priority 3 — Cosmetic

- [ ] `<p id="status">` has the browser's default 1em margin, so the status box sits lower
  than the intended `top: 10px`. Add `margin: 0` to the CSS (or revert to a `<div>`).
- [x] `<button id="pause-poll">` sits in normal flow above the 100vh container, nudging the
  map down. — *moot in v2.1.0: the button (polling-only) was removed with the fallback.*
- [ ] POI hover fade is only defined on the `:hover` rule — opacity snaps back on
  mouse-out. Add the transition to the base `.poi` rule for a symmetric fade.
- [ ] **Rainy day (2027-01-02, user musing): extend the sigil to the other tool pages.**
  `editor.html`, `test_affine.html`, `test_affine2.html` (and any future tool page) have no
  favicon. Easiest and lightest: the same one-line `<link rel="icon" type="image/svg+xml"
  href="favicon.svg" />` per page — one sigil, whole family, zero new files. Fancier option:
  per-tool variants (blip / pencil / wrench). v1 `map.html` stays frozen — no icon there.
- [x] **Favicon — DONE in v2.2.5 (2027-01-02).** The "we can have an icon and don't" item
  (noted 2027-01-02 during the GitHub-tab console cleanup): `map2.html`'s `<head>` declared
  charset/viewport/title but no `<link rel="icon">`, so on the Pages tab the browser probed
  the conventional `/favicon.ico`, got a harmless 404, and logged it
  (`favicon.ico:1 GET … 404`). Resolution: original vector sigil `favicon.svg` — the green
  blip — wired into `<head>` with `<link rel="icon" type="image/svg+xml">`; see the v2.2.5
  Changelog entry. `favicon-preview.html` is committed as the visual review/iteration page.

## Priority 4 — Maintainability

- [ ] Delete ~60 lines of commented-out dead code (lines 100, 125–126, 187–188, 209–229,
  341, 372–374, 385–387, 400–405, 417–419, 479–485, 495–515, 521–530, 535–548, 556–579,
  608–612, 627–628). Git history preserves it.
- [ ] Consider git tags instead of the `map.1.0.17.html` / `map.1.0.51.html` snapshot files
  plus the hand-maintained `version` string.
- [x] **Data URLs — DONE in v2.2.3 (2026-12-31):** `REGIONS_JSON_URL`, `POIS_BASE_URL`,
  `REGIONS_ZOOM_TRANS_URL` switched to `okclm/TLD-Map-Client-v2/master` per the user's
  principle "v1 is frozen, v2 is the new world" (content-identity verified before the
  switch; v1 stays as reference and is never fetched from at runtime). The ppb driver's
  P0 data-origin guard enforces all four constants on v2. The commented-out
  GitHub-Pages constants + the URL-params example comment were repointed at the v2
  Pages site the same day (comment-only) — zero v1 URL references remain in map2.html.
- [ ] README is stale: it points to `wwwroot/map.html`, but there is no `wwwroot/` folder
  in this repo.
- [ ] The `version:`-prefixed status updates are repeated in ~8 places — extract a small
  `setStatus()` helper so formatting stays consistent.

## Future / architectural

- [x] **Replace polling with SSE push (approved — Server-Sent Events, not WebSockets; see the
  mod's `V2-POTENTIAL-CHANGES.md` Decisions section for why)** — *done in v2.1.0.* Client
  side shipped in v2.0.5 (`EventSource` + hello/scene/config handlers), mod side in
  Teleport v2.1.0 (`GET /events`), in-game verification passed 2026-12-29, and the
  polling fallback is deleted — SSE is the only transport, with a 15 s watchdog for the
  permanent-close case (see Changelog). Instant scene-change notifications also make the
  "Wrong region" teleport recovery (alert + reload) mostly moot, but it stays as a
  race-condition safety net (a teleport in flight while the scene flips can still 409).
- [ ] Keyboard accessibility for POIs (focusable circles, Enter to teleport), if desired.

## Fun & opportunities backlog (proposed 2026-12-31)

User after the v2.2.3 dual-tab test: "Might be time add more fun and opportunities!" —
and "I suspect we will do most of those before we finish." Ranked by payoff-to-risk;
all ride existing verified infrastructure (5 Hz position feed, trust-gated affines,
world-coordinate POIs, teleport):

- [ ] **Breadcrumb trail** (client-only, small) — recent-position history drawn as a
  polyline over the map; the mod task list's PPB nice-to-have ("recent-position
  history"), done client-side where the feed lands.
- [ ] **Nearest-POI panel** (client-only, medium) — live distances (world meters) from
  the blip to the nearest POIs, shown in a side panel; click = teleport (existing path).
- [ ] **Follow mode** (client-only, small) — toggle: the map keeps the blip centered
  while exploring (suppresses pan, or recenters on position events).
- [ ] **Vitals overlay + blip state color** (mod + client, medium-large) — mod extends
  the feed (health, fatigue, hunger, thirst, temperature, game time); client draws a
  compact HUD and the arrow's color reflects state. The mod list's other PPB
  nice-to-have ("blip colour/state from health or temperature").
- [ ] **Phone-on-the-couch** (client touch + LAN, medium) — touch support (turns the P1
  "no touch support" item into a feature); SSE already handles N clients, so a second
  tab/phone on the LAN just works.
- [ ] **Waypoints** (client-only, small-medium) — click-to-place custom markers,
  persisted in localStorage, per-region or global.
- [ ] **Interior coverage** (content, not code) — FarmHouseA/WoodCabinB-class scenes
  have no affine/POI data (blip correctly off); the pipeline-vision tooling below is
  what would make extending coverage cheap.

## Data pipeline modernization (vision — user background shared 2026-12-31)

Goal (user's words): "How to efficiently build / manage the data required for
TeleportV2 and TLD-Map-ClientV2 (map2.html)?" — make the POI/affine data pipeline
easier, more efficient, more streamlined; possibly in-game POI identification (Teleport
mod or a new mod) driving data generation, with a feedback loop for adjusting POI map
locations "in real time for a quicker iteration". User's caveat: current maps are not
always perfect and some will always need manual adjustment — the goal is cheaper
manual work, not zero.

Current chain (highly manual; the user's notes predate the v2 switch where they say
"TLD-Map-Client"):
1. `master poi list.txt` (in `My Coding\The Long Dark\Maps\`) = master catalog: scene,
   world x/y/z, description (the description guides placement).
2. **SceneList2JSON** (C#, VS2020, hardcoded paths; code under
   `My Coding\The Long Dark\Mods\SceneList2JSON` — NOT yet attached to this sandbox):
   master list → per-region `{Region}_SVGCircle.txt` (circles laid out in a
   checkerboard; description in the SVG object's Description field).
3. **Inkscape**: per-region .svg document carefully set to pixel units (page format +
   display units px, scale 1.0, viewBox = image px, layer1 transform zeroed, image node
   zeroed/resized, image locked, aspect "Preserve"); 3–5 "golden" circles hand-placed
   at visually correct spots; the remaining circles pasted in via Notepad++ before
   `</g>`.
4. **SvgPoiTransformer** (C#): derives the affine (game → svg) from the golden
   calibration points, transforms the rest → `{Region}_transformed.txt`; golden circles
   are skipped unless `-f` ("Backup the SVG file before you do that!"). The transformed
   circles are copied back into the .svg and eyeballed in Inkscape.
5. **SVG2JSON** (C#): circles → `{Region}.json` (scene, x/y/z, svgX/svgY, label) →
   upload to the repo `pois/`.
Pain points: four programs + Inkscape + Notepad++ in one loop; hardcoded paths; mm/px
and layer-transform traps; placement feedback exists only visually (no numbers during
iteration); no version history on the data; manual upload step. Note: the `affine/
*.json` files the PPB consumes encode the SAME game→pixel mapping the golden circles
calibrate — the pipeline maintains two artifacts of one mapping, and the client's
residual trust gate cross-checks them.

Target shape (proposed 2026-12-31 — discussion stage, not yet designed in detail):
- **The browser IS the editor.** map2.html already renders the same image + circles in
  the same pixel space with pan/zoom, and the affine is invertible (pixel ↔ world, with
  the singular-affine guard). An editor mode: drag markers / click-to-place with world
  coordinates shown in both directions, a live residual HUD (the trust metric as editing
  feedback), per-POI hand-truth preserved (the golden-circle philosophy: hand-placed
  markers are visual truth, affine suggestions never override them), export of pois json
  + affine json. Replaces steps 3–5 and the Inkscape setup ritual for all NEW work;
  legacy .svg files stay as history.
- **Live calibration loop.** The client already receives scene + world position at 5 Hz
  and knows every POI's world coords: proximity readout ("12 m from marker X") and
  walk-to-a-POI verification showing marker-vs-blip error in real time — the user's
  feedback loop with no new in-game UI (the browser is the UI; avoids IL2CPP UI risk).
- **Capture.** "Mark here" → the client POSTs {scene,x,y,z} to the mod (a small endpoint
  beside /teleport — the proven HTTP pattern; a recorder writes a staging file), or a
  zero-mod variant: clipboard copy of a json snippet. Coordinates-Grabber (already
  installed in the game) is the existing precedent for in-game coordinate capture.
- **Repo = single source of truth.** pois/, affine/, region DBs, images all in
  TLD-Map-Client-v2 (v2.2.3 made it the sole runtime data origin); git history replaces
  "backup before -f"; the trust-gate residual scan becomes the publish criterion —
  untrusted data doesn't ship.
- **Refit automation.** Captured calibration + golden POIs → least-squares affine refit
  → residual report (SvgPoiTransformer's job, driven by live data instead of hand
  pasting).

Phasing (proposal): **1)** editor mode (client-only, standalone value, zero mod risk) →
**2)** capture loop (client + small mod endpoint) → **3)** refit automation →
**4)** coverage sweep (interiors, master-list import).

Open questions before designing: the master list's role after migration (seed catalog
vs retired); hard/easy map flavors (the pois json is per-scene while images are
per-difficulty — the editor should make that dimension explicit); where the map JPGs
live (repo `images/`?); and attaching the coding-side `Mods\` tool sources
(SceneList2JSON, SvgPoiTransformer, SVG2JSON) + `Maps\master poi list.txt` to this
sandbox so import/export can match the real formats. — **RESOLVED 2026-12-31: all four
folders attached; tools inspected against source (below).**

### Tools inspected 2026-12-31 (folders attached; verified against source)

- **SceneList2JSON** (v0.0.4, namespace `PoiSvgGenerator`): master list (`scene=` /
  `tp x y z ; title` / `;` comments) → per-scene `{scene}_SVGCircle.txt` — cyan circles
  r=25 in 100-unit grid columns, `<desc>` carrying `scene/x/y/z` (F2) + title, plus a
  `<title>` element. Hardcoded input: `Maps\master poi list.txt`.
- **SvgPoiTransformer** (v0.0.5): **the affine source** — extracts every SVG circle
  whose `<desc>` parses (the hand-placed golden circles), subtracts the layer
  `translate()`, least-squares 6-param fit (MathNet QR), writes
  `{region}_transformed.txt` (skips POIs already in the SVG, matched on
  scene + x/y/z ±0.01, unless `-f`) AND `{region}_affine.json` — format identical to
  the client's consumed affine (region, affineMatrix A/B/Tx/C/D/Ty, generatedAt local,
  calibPointCount, layerOffsetX/Y). AirfieldRegion shows 26 calibration points — the
  "3–5 golden circles" grew organically. Fit is in group-relative space; the stored
  layerOffset is added back by the client (mapWorldToPixel) — the math chain is
  coherent: one mapping, three views.
- **SVG2JSON** (v0.0.2, namespace `SvgPoiExtractor` — the "SVGPoiExtractor" the
  transformer README names): circles + desc → `{region}.json` (scene, x/y/z, svgX,
  svgY, label) = the client's pois format. svgX/svgY = raw cx/cy + group offset; the
  dead mm→px conversion code beside it is the fossil of the units trap ("cxMm and cyMm
  are not MM at all — they are pixel units"). Wildcard input supported; label falls
  back to `inkscape:label`.
- **Maps** = the working hub: 155 .svg, 109 .json, 112 .png, 53 `_transformed.txt`
  (many 0 bytes = every POI already placed → all skipped, expected), authoritative
  `master poi list.txt` (50 KB), `TLD Base Maps/` (22 `map_bg_*.png` originals),
  `Documentation/` (the Inkscape-procedure screenshots referenced in the user's notes),
  `pois/` (7 staged exports incl. `_transformed.json` variants), `Old TLD-Client
  Stuff/` (v1 prototypes + "How to create the POI JSON.txt" — the v1 doc says EMBED the
  image and save Plain SVG; notes it at native 3203×3803 = the client's mapWidth/Height
  fallback), `Old Stuff/` (38 older pngs), `MiningRegion/` (17 per-POI named .png —
  purpose unconfirmed), `CreateSVG/` (5-line hello-world stub on the Svg NuGet package —
  abandoned experiment, not part of the chain).
- **Findings worth fixing regardless of the editor:** (1) both desc parsers silently
  DROP POIs with x==0 / z==0 (SVG2JSON also y==0) — legitimate on-axis coordinates
  would vanish; (2) the two programs carry slightly different desc parsers (transformer:
  single-line, label after the z= number; SVG2JSON: first line coords + remaining lines
  label) — drift risk; (3) two copies of the master list exist (Maps 50 KB Dec-23 vs
  the SceneList2JSON folder's 29 KB Jan-1) — the tools read the Maps one; which is
  canonical?; (4) all three programs hardcode the Maps path (their own Todo comments
  acknowledge it); (5) the v1 doc says embed the image, the current notes say link —
  the editor makes the choice moot.

### Workspace setup + master-list divergence (2026-12-31, user-confirmed)

- **The four attached folders are COPIES** of the user's working folders — the originals
  on the PC stay untouched. All tooling/pipeline work happens in these "Qwen" copies
  (the v1-frozen principle, extended to the toolchain: originals are read-only history).
  Nothing was filtered out of the copies — working, abandoned, and half-baked material
  is all fair game to inspect or reuse.
- **`Maps\MiningRegion\*.png` identified:** August-2024 MANUAL calibration references,
  predating the whole C# toolchain — 15 per-POI map crops (~940×968, one per POI name:
  Origin, Copter, Rope, …) + two full-map coordinate-overlay references
  ("with coordinates" 2048×2048, "with coordinates 89" 1823×1823). No tool reads them;
  they are the human-era evidence of how placement was done by hand. Historical asset.
- **The two `master poi list.txt` copies have genuinely DIVERGED** (measured 2026-12-31,
  scene-aware, keyed on scene+coords — not a formatting artifact):
  - **A = `Maps\master poi list.txt`** (Dec 23, 50 KB): 750 entries / 56 scenes, has the
    `; Filename:` header. **This is what the tools read** (hardcoded path) → operationally
    canonical.
  - **B = `SceneList2JSON - Qwen\master poi list.txt`** (Jan 1, 29 KB): 441 entries /
    36 scenes, no header.
  - Shared: 400 entries, of which **62 differ in title only** — e.g. same bear spawn:
    A "…creek DANGER!" vs B "…creek (safe)"; A "Spotter's Blind East of Airport" vs
    B "Hunter's Blind …"; A's titles skew safety-emphatic, B's skew terse.
  - **A-only: 350 entries** across 20 scenes B lacks entirely (HubCave,
    MineTransitionZone_CHtoPV/_AuroraMine, MountainTownCaveA/B, MountainCaveA/B,
    DamTransitionZone, …).
  - **B-only: 41 entries** — 11 stranded under a **bare `scene=` defect at line 419**
    (the "; Transition Cave ZOC / SP / Mazey the wolf" block lost its scene name; the
    entry titles point at MountainPassCaveA — likely a corrupted copy of a block A has
    under its proper name) + ~30 genuine additions/variants (RuralRegion 6,
    WhalingStationRegion 4, AshCanyon/Airfield/Coastal 3 each, …).
  - **Open question for the user:** which list reflects the latest intent (A's expanded
    coverage + DANGER!-style titles, or B's title polish + ~30 additions)? Whichever
    way, the fix is the pipeline's first data move: merge into ONE canonical list —
    ideally in the repo, as the single source of truth the vision calls for — and
    retire the loose copies. Do not merge unilaterally.
  - **RESOLVED 2026-12-31: A (Maps) is canonical — user decision, confirmed by evidence.**
    B's repo history shows `master poi list.txt` was added Jan 5, 2026 ("Add project
    files") and never touched again — a project-setup snapshot, exactly as the user
    recalled ("a year old"). A is the living master. Next data move: build the canonical
    list in the repo from A (with the MineConcentratorBuilding typo fix), preceded by a
    salvage scan of B's 41 unique entries against A (old ≠ worthless; cheap insurance).
    B stays archived in the Qwen tool folder.

### Hardcoded paths fixed + chain verified in-sandbox (2026-12-31)

- **ResolveMapsDir in all three Qwen tool copies** (local commits only — NOT pushed; the
  tool repos' `origin` is the frozen original): each hardcoded `D:\...\Maps\` replaced by
  `ResolveMapsDir()`; SceneList2JSON also accepts an optional CLI dir. Order: CLI arg →
  `TLD_MAPS_DIR` env → first EXISTING candidate (sandbox `/home/agent/workspace/Maps/`,
  then the PC original). Same source resolves correctly in both worlds. User confirmed:
  the Qwen folders are copies mounted into the sandbox; PC-side compilation is NOT expected
  ("that's Qwen world" — the sandbox builds and runs them).
- **Verification (net8.0, all three build clean):**
  - SceneList2JSON: regenerates all 57 `{scene}_SVGCircle.txt` **content-identical** to the
    shipped files (only LF-vs-CRLF differs; the Qwen Maps copies are now LF — harmless,
    the PC originals are frozen).
  - SvgPoiTransformer: reproduces `AirfieldRegion_affine.json` **bit-exact** (all 6 matrix
    params + calibPointCount 26).
  - SVG2JSON: reproduces `AirfieldRegion.json` **exactly** (26 entries, identical
    x/y/z/label set).
- **Two master-list oddities RESOLVED by the user (2026-12-31):**
  - `scene=MineConcentratorBuilding)` — confirmed cut/paste typo (closing `)` grabbed
    from the comment line above). Never really processed: `MineConcentratorBuilding.svg`
    exists in Maps but has **0 circles**. FIXED in the Qwen Maps copy: typo removed,
    circle file regenerated under the correct name (content verified identical modulo
    the typo), junk-named file deleted. Carry the fix into the canonical repo list at
    merge time. The scene is now unblocked for real processing whenever desired.
  - `scene=MaintenanceShedB` — NOT a bug: deliberate empty placeholder. The Bleak Inlet
    Maintenance Workshop (medium interior) has no POIs yet; the user set up the structure
    while pondering interior POIs to enable teleporting within the building, then never
    progressed it. The 0-byte circle file is correct behavior. Kept as-is; the interior-POI
    idea joins the coverage backlog (interiors were already a fun/opportunity item).

### Pipeline design decisions + repo audit (2026-12-31, user answers)

- **Canonical data lives in the CLIENT repo** (user-confirmed): matches the historic flow —
  manual-process output was copied into the client project and served by GitHub Pages.
- **Editor-first phasing confirmed** (Phase 1 browser editor before the capture loop).
- **Difficulty dimension is real and stays** (user-confirmed): ~6 in-game difficulty levels
  that map makers categorize as "easy"/"hard" (legend icons show the difference); displayed
  maps should align with the player's setting. The client ALREADY implements this:
  `regionsDb[scene][difficulty]`, mod-reported `experienceMode`, `?difficulty=` URL override;
  22 easy + 22 hard region images. pois/affine JSONs are per-scene and shared across
  difficulties. The editor must preserve: scene → {easy img, hard img} + shared pois/affine.
- **Map images live in the repo `images/`** (user-confirmed): base maps rarely change once
  set up; POI entries change often, images almost never.
- **GitHub case-sensitivity gotcha** (user-reported): Windows doesn't reliably detect
  case-only renames in git (AirField vs airfield); user standardized filenames to lowercase
  and forced case renames via git CLI when needed. AUDIT 2026-12-31: **no case collisions**
  in the repo (452 files). Convention found: images lowercase; pois/affine JSONs keep
  scene-name casing — and that casing is FUNCTIONAL: `poisUrl = POIS_BASE_URL + currentScene
  + '.json'` must match the game-reported scene name exactly (GitHub raw is case-sensitive).
  Any future renames of data files must go through git (`git mv`), never the file manager.
- **DEFECT FOUND + FIXED: incomplete v2.2.3 data-origin switch.** `regions-to-mapURL.json`
  (fetched FROM v2) had all 302 embedded image URLs pointing at the FROZEN v1 repo
  (`okclm/TLD-Map-Client/master/images/...`). All 302 files verified present in v2 `images/`
  and v2 raw URLs verified live (HTTP 200) → repointed every URL to v2. Both CDP suites
  re-run green (43 + 15 checks). The P0 guard only checked the four URL CONSTANTS in
  map2.html, not the DB's contents — lesson: guards should cover nested URLs too.
- **`regions-to-mapURL - Copy.json` is dead weight**: invalid JSON (comments, a `/*` block)
  of early Steam-Workshop-URL experiments. Client never reads it. Candidate for deletion —
  awaiting user OK (it's their historical file). **DELETED 2026-12-31 (`a974f14`, user OK).**

### DB deep-audit + MineTransitionZone synthesis + salvage scan (2026-12-31)

- **Deep audit of `regions-to-mapURL.json`** (hand-edited in Notepad++ per user — checked
  for silent edit issues): NO duplicate keys; all 151 entries have exactly `{easy, hard}`
  (the convention: same image listed twice when a region has no difficulty variants —
  126 same / 25 different, e.g. AirfieldTrailerB same vs AirfieldRegion different); all
  302 URLs match the v2 lowercase pattern; every pois file has a DB entry. **Coverage gap:
  `MountainPassCaveB` is in master list A (4 POIs) but has no DB entry and no map image**
  (caveA has both) — sweep-phase candidate.
- **MineTransitionZone synthetic scenes understood** (user bonus info + mod source): the mod
  synthesizes `MineTransitionZone_AuroraMine` / `_CHtoPV` from player position — the ACTIVE
  logic is a simple `playerPos.z > 80` split (user's own comment: "bad hack idea... not
  perfect but might be good enough"); the distance-to-entrances approach is commented out;
  no-position fallback = bare `MineTransitionZone` (no DB entry → client keeps last map,
  correct). Teleport requests with synthetic names are mapped back to the real Unity scene
  for validation. **Editor must support this pattern: one Unity scene → multiple synthetic
  keys, each with own map+pois; section logic lives in the mod.**
- **Salvage scan of B's 41 unique entries (categorized):**
  - **9 of the 11 "stranded" entries are HubCave** (exact coord+title matches in A) — the
    corrupted bare-`scene=` block was a mangled HubCave block, NOT MountainPassCaveA (earlier
    guess corrected). The other 2 ("Near ice lake tower where Mazey hangs out" ×2, distinct
    coords) are **genuine HubCave additions** A lacks.
  - **1** = B's `MineConcentratorBuilding)` entry — same coords+title as A's (typo-fixed)
    entry: the typo existed in BOTH lists (shared corrupted lineage). No action; confirms fix.
  - **3 title-matches with different coords** (Homesteader's Respite ±4m; Exit at S3 ±5m;
    'Transition Cave entrance to ZOC / SP / FA.' — B says MountainPassRegion, A says
    MiningRegion): likely superseded by A's later edits; the third is ambiguous (scene
    reassignment?). Recommend skip unless user says otherwise.
  - **27 true additions** A lacks entirely — incl. `AshCanyonRegion 0,130.66,0 'Game origin
    0,130,0'`, which is the REAL-WORLD instance of the desc-parser x==0/z==0 drop bug (that
    POI would vanish silently if processed today — parser fix is a prerequisite for adding
    it). Others: Default Spawn Point, 2× Mazey ice-lake, RuralRegion farmhouse porch/basement
    doors + piano + community center, WhalingStation Riken deck/bridge/entrance + Lighthouse
    top, Blackrock power-plant door + substation roof, etc.
  - **Pending user decision:** add the 27 (+2 Mazey) to the canonical list, or treat B as
    fully superseded? Recommendation: add them — they're plausible deliberate notes ("safe
    transport", door-level precision) and git makes them reversible.
  - **RESOLVED 2026-12-31: user approved — all 29 added.**

### Canonical master list built in the repo (2026-12-31)

- **`master-poi-list.txt`** (repo root, lowercase/no-spaces per the naming convention):
  A's bytes verbatim (incl. the MineConcentratorBuilding typo fix) + a 5-line provenance
  header + the 29 approved entries inserted **inline at the end of their existing scene
  blocks** (13 scenes; the 2 stranded Mazey entries remapped to HubCave — their B block had
  the bare-`scene=` defect). Raw lines taken byte-exact from B (spacing/titles preserved).
- **Verified:** 779 parsed entries (750 + 29), 56 scenes (scene set unchanged), titles and
  raw lines exact vs B; SceneList2JSON run over the canonical emits 780 circles (751 tp
  lines — A's one malformed line included — + 29) with spot-checks green (RuralRegion
  farmhouse doors, AshCanyon game-origin, WhalingStation Lighthouse top all present).
- **Flag for user review:** A's HubCave already contained a near-identical Mazey entry
  (`128.33,104.74,679.70` "Ice lake tower where Mazey hangs out…" — no "Near" prefix, so
  the exact-title matcher missed it). HubCave now has 3 tower entries: A's original + the
  two "Near …" variants ~15–40 m away. Kept as approved; user may want to prune/merge.
  - **RESOLVED 2026-12-31 — user's memory confirmed by the file itself.** A's HubCave block
    already contained BOTH salvaged coords (`138.34…667.99`, `94.79…650.44`) **commented
    out** — the user's own "tweaking the exact position" trail: the old placements were
    retired in A, and B (Jan-2026 snapshot) predates that retirement. The scan missed the
    commented lines because parsers skip `;` comments. Active-entry confirmation method:
    **deployed `pois/HubCave.json`** (in-game ground truth) contains exactly one Mazey
    entry — `128.33,104.74,679.70` = A's original. The 2 salvaged entries are retired
    in place (commented with an explanatory note); canonical is now **777 active entries**;
    HubCave regenerates to 14 circles. Rule for the future: "currently active" = what the
    deployed pois JSON says, not what any master-list copy says.
- **Qwen Maps copy synced** to the canonical list (pre-change snapshot at
  `/tmp/opencode/master_poi_list.pre-canonical.txt`) and all circle files regenerated —
  the repo copy is now the single source of truth; Maps is a mirror of it.
- **Next step (prerequisite before SVG-processing anything):** fix the x==0/y==0/z==0
  desc-parser drops in SvgPoiTransformer + SVG2JSON — the canonical list now contains
  `AshCanyonRegion 0,130.66,0 'Game origin 0, 130, 0'`, which would vanish silently.
  - **DONE 2026-12-31 — root cause found, both parsers fixed, verified.** The validation
    code's own comment gave it away: "require scene + x + z (for 2D mapping)" — the affine
    fit uses only x/z, so the parser required those keys, but C# doubles default to 0.0,
    so `poi.x == 0` was a **proxy for "key missing"** that misfired on legitimately
    parsed axis coordinates (the sentinel-value bug; matches the user's "artifact of a
    difficult problem" recollection). Fix: explicit `hasX/hasY/hasZ` presence flags,
    requirements unchanged, value-independent. SvgPoiTransformer v0.0.7 (`ec3f5a5`),
    SVG2JSON v0.0.4 (`158bd5c`) — local Qwen commits, not pushed. Verified: AirfieldRegion
    regression bit-identical (only `generatedAt` differs — sandbox UTC vs PC -06:00);
    synthetic ZeroTest SVG (x=0&z=0, z=0, x=0 + control) → transformer calibPointCount 4
    (old: 1 valid point → fit crash), SVG2JSON emits 4/4 (old: 1). `Game origin 0,130.66,0`
    now survives the whole chain.

### Phase-1 editor design + MineConcentratorBuilding image check (2026-12-31)

- **Design proposal written: `V2-EDITOR-DESIGN.md`** (repo root). Headline decisions:
  standalone `editor.html` (shipped client untouched); client-only, no-server (file:// +
  Pages); frozen data contracts; least-squares via 6x6 normal equations (same solution as
  MathNet QR, enforced by a golden regression test); anchors via clicks / typed coords /
  **bootstrap-from-pois** (pois json is self-calibrating — its (x,y,z)+(svgX,svgY) pairs
  ARE the calibration points); residual HUD on the PPB trust-gate color scale; export =
  downloads (no git push in Phase 1); validation panel blocks bad exports. Golden test:
  refit AirfieldRegion from its 26 pois entries → must reproduce the shipped affine.
- **Verified geometry fact:** all 25 scenes whose easy/hard images differ share identical
  pixel dimensions → one per-scene affine is valid for both flavors; editor must warn on
  any future mismatched pair.
- **MineConcentratorBuilding image check (user question):** the SVG's base image is a
  LINK to `../../../../../okclm2/Desktop/MineConcentratorBuilding.png` (another account's
  desktop); byte-identical copies exist in `Maps/` and the repo's `images/`
  (`mineconcentratorbuilding.png`, 2048×2048, sha 839c6ce8…), already deployed in
  regions-to-mapURL (easy=hard, same file). Content: clean top-down line-art floor plan
  with legend box + stick-north compass — a community/redrawn map. Affine verdict:
  geometrically affine-FRIENDLY in shape (orthographic, straight walls), but the user's
  recollection stands in a sharper form: what's missing is not a good-looking map but
  CALIBRATION ANCHORS — no coordinate-overlay reference exists for this interior (unlike
  MiningRegion's "with coordinates" sheets), and a redrawn floor plan's proportions may
  not match the game's interior world geometry. That is an unverified hypothesis the
  editor's residual HUD turns into a measurement in minutes. Hence §6 of the design doc:
  MineConcentratorBuilding was proposed as the editor's first test case.
  - **UPDATE 2026-12-31 — deferred by user, provenance revealed.** No good map of this
    region exists in the wild: the image is an **in-game aerial screenshot** (user flew
    above the building) run through an Inkscape filter/slider to get the line-art look;
    the `okclm2/Desktop` link is an artifact of that round-trip (SVG moved after creation
    → dead relative path; left untouched as historical artifact). Legend + compass added
    afterwards. The building has **~7 overlapping floors**; the plan shows only exposed
    parts from above → not affine-friendly, POIs deferred until a decomposed per-floor map
    exists (→ multi-floor synthetic-key pattern; until then affine-less mode covers
    "manually place POIs that let you teleport"). Design doc §6 rewritten accordingly;
    first real editing session now proposed as **MaintenanceShedB** (deployed image, zero
    POIs, single structure, motivated interior).
  - **The line-art family is a standing category, not a one-off** (user): wherever no map
    existed in the wild, this screenshot→filter→line-art approach generated a filler map
    to keep the client screen populated. Expect more affine-unfriendly-but-display-worthy
    images; the editor's affine-less mode (§3 item 9) is therefore a core feature, not an
    edge case.
- **Phase-1 open questions resolved ("your calls", user):** editor.html at repo root;
  downloads + clipboard export; clicks AND typed coords for anchors; legacy
  `_transformed.txt` NOT an anchor source (circular — derived from the current affine).
- **Design additions from the provenance discussion:** affine-less placement mode (decouple
  svgX/svgY display from x/y/z world coords; residual HUD off; blip unavailable — trust
  gate already handles) and multi-floor synthetic families (per-floor DB keys like the
  existing MineTransitionZone_* pattern; MOD-side synthetic-prefix rule extension noted as
  Phase 2+ work).

### Phase-1 editor BUILT: editor.html v0.1.0 → v0.1.1 (2026-12-31) — 27/27 CDP checks

- **`editor.html`** shipped (`346f690`) per the design doc: scene picker (151 keys incl.
  synthetics) + easy/hard toggle; pan/zoom canvas + pixel readout; anchors (master-list
  click / typed coords / bootstrap-from-pois); live least-squares refit (6×6 normal
  equations) + residual HUD on trust-gate colors; place/nudge/delete; affine-less mode;
  validation panel; exports (pois/affine/SVGCircle, download + clipboard); `?dataBase=`
  override for local/offline; `window.__editor` test hooks.
- **`cdp_editor_test.py`** (harness, port 9229): 26/26 ALL PASS, incl. the golden
  regression (bootstrap AirfieldRegion's 26 pois → refit reproduces the shipped affine
  ≤1e-6 → the JS fit matches the legacy MathNet QR fit on real data) and synthetic
  perfect-data recovery (≤1e-9).
- **Two real bugs the suite caught and fixed before ship:** (1) symmetric-mirror terms in
  the normal equations accumulated the running SUM instead of the product (squared the
  accumulation → garbage fit); (2) `pixelToWorld` forgot to subtract Tx/Ty before inverting
  the linear part (round-trip error equalled the translation).
- **Third bug — caught in the user's FIRST LIVE SESSION, fixed as v0.1.1:** `<canvas>` is a
  *replaced element*, so `position:absolute; inset:0` positioned but never stretched it
  (used size fell back to the 300×150 intrinsic default) → the initial fit computed
  0.027× and the map rendered as a tiny stamp in a big empty pane. Fixed with explicit
  `width/height:100%`; new CDP guard "canvas fills its container". The user's console
  dump (`{canvas:[300,150], win:[1538,1274]}` via `window.__editor`) pinpointed it in one
  round-trip — the test-hook design paid off immediately.
- **DATA AUDIT (from the golden test's residual): stored svgX/svgY vs shipped affine,
  all 53 scenes.** 44 scenes consistent (5.6–98.7 px — and the table reproduces the
  in-game trust values exactly: Marsh 20.6, Coastal 21.1, Cannery 28.9, Mining 21.0,
  HubCave 289.4). **9 scenes over the 100 px trust gate, only HubCave previously known:**
  MountainPassRegion 766, AirfieldRegion 628, MountainCaveB 536, Dam 517,
  MiningRegionMine 383, MineTransitionZone 270, MineTransitionZone_AuroraMine 123,
  BlackrockMineA 106. On those maps the displayed POIs and the player blip disagree —
  displayed markers sit at stale positions relative to the blip mapping. This is the
  defect class the editor exists to fix (refit + re-place with live residuals); the
  editor's HUD already flags them (≥100 px warning). Candidate worklist for the editor's
  first real sessions (with MaintenanceShedB still the motivated first pick).
- **AIRFIELDREGION 628px ROOT CAUSE FOUND (2026-12-31, user session 1 — the user spotted
  the off-map marker visually):** the original SVG's "Cave with bed and double campfire"
  circle carries `transform="scale(-1,1)"` with raw cx=-3720.25 — it renders visually at
  +3720.25 (inside the map, between Bunker Omega and Justy's Hovel — geographically
  consistent), but the legacy parsers read the raw cx attribute and silently ignored
  transforms. Correcting that ONE point: refit mean **628.4 → 20.1 px** (max 58.9) — the
  hand-placed circles were fine all along; the least-squares fit was poisoned. Scan of all
  155 Maps SVGs: AirfieldRegion is the ONLY file with a transformed circle → the other 8
  audit suspects (MountainPassRegion 766, MountainCaveB 536, Dam 517, MiningRegionMine
  383, HubCave 289, MineTransitionZone 270/_AuroraMine 123, BlackrockMineA 106) are
  genuinely scattered data — the true editor-recalibration candidates.
  **EXECUTED 2026-12-31 (user OK: "clean up the data"):** `pois/AirfieldRegion.json`
  svgX −3720.2542 → +3720.2542 (surgical single-occurrence edit); affine refit from the
  corrected 26 pairs (normal equations; numpy cross-check 4.6e-13): mean **628.4 → 20.07px**,
  max 58.9 — at the green/yellow boundary, far inside the 100px blip gate, so blip and
  markers agree in-game. The matrix told the story: A 1.1319 → 1.5092, B 0.2904 → −0.0012
  (the outlier had been skewing the X mapping); C/D/Ty essentially unchanged. Optional
  hardening still open: transform-detection warning in SVG2JSON/transformer so future maps
  fail loudly.
- **The remaining 8 UNTRUSTED scenes — classification v2 (2027-01-01, outlier audit + user's
  map knowledge; full detail in `affine-quality-scan.md` post-fix addendum):**
  - **MountainPassRegion reclassified: fixable, not unfixable.** The four inset "Cave A–D"
    POIs are exact (x,y,z) duplicates of main-map entries; dropping them refits the main map
    at **12.7 px** (max 29.5) — the map IS spatially accurate, and the Dec-30 "hand-drawn
    distortion" reading was a poisoned-fit artifact. Fix = drop/move the 4 inset copies;
    planned as the user's next editor session.
  - Single-point poisoning: MountainCaveB ("Corner" off-canvas, drop→44px),
    MineTransitionZone_AuroraMine ("Elevator", drop→99px).
  - Needs map replacement (user: not spatially accurate): MiningRegionMine (hand-drawn),
    BlackrockMineA (3+ floors misplaced relative to each other), Dam (multi-floor),
    HubCave (structural; revisit — PPB reset affine's value).
  - Genuinely scattered (editor session): MineTransitionZone.
  - AirfieldRegion: FIXED and verified (scan 20.1px, rank 39/53; UNTRUSTED 9→8).
- **`regions-zoom-trans.json` mechanism recorded (user, 2027-01-01):** 11 scenes map onto
  sub-regions of shared maps (translate/scale per scene); `map2.html` applies them as a
  view-level CSS transform on the map SVG (already fetching from v2 since v2.2.3) — POI
  coordinates still run through the scene affine to full-image pixels. Editor QoL candidate:
  adopt the same transform as the initial view focus so the editing canvas matches the
  in-game view.
- **Authoring provenance (user, 2027-01-01):** affines were used opportunistically — where
  they helped placement, kept; where not, POIs went in by eye and the affine went vestigial.
  The scan taxonomy is the fossil record of that workflow; the editor closes the loop.
- **`test_affine2.html` fixed (v0.0.4, 2027-01-01):** repointed v1→v2 (it was still showing
  pre-fix data — the user's report) AND a latent bug fixed: "Calculated svgX/Y" now includes
  `layerOffsetX/Y` to match the client contract. Verified headless: AirfieldRegion's outlier
  row renders recorded 3720.25 / calculated 3771.80 / delta 51.5 (its per-axis thresholds are
  deliberately strict for eyeballing).- **"Unplaced" counts are the orphan backlog, by design (user explanation, 2027-01-01):**
  the master list is ALL game-side world-coordinate/name material, curated from the user's
  play knowledge; only the most interesting POIs were moved into the map-client arena via
  the mapping process (described by the user as tedious / difficult / error-risk), and not
  all were. Master entries without a POI — the editor's "unplaced N" badge (e.g.
  MountainPassRegion's 2: the Abandoned Mine West/East entrances, ends of the Reluctant
  Shortcut route next to MountainPassCaveB's "East Exit to Reluctant Shortcut") — are an
  intentional backlog, not errors. The editor surfaces them region by region; the user will
  address them as work progresses (place them, or drop from the master list if obsolete).
- **Future task (user request, 2027-01-01): streamline editor → deployment.** Current flow:
  editor export → browser downloads → copy into the repo folder → normalize formatting by
  hand (repo convention: 2-space indent, CRLF, no trailing newline; editor export: 4-space,
  LF, round2) → git commit → git push → raw.githubusercontent serves master to the game.
  User wants editor → GitHub streamlined, or at least editor → local project folders, then
  review, then push. Options to weigh later: (a) Chromium File System Access API
  (`showDirectoryPicker`) so the editor writes exports straight into a user-picked repo
  folder (permission + file:///-vs-Pages origin caveats); (b) a small local normalize-and-
  stage script (reformat exports to repo convention, show the diff, leave commit/push to
  human/assistant); (c) one export bundle (all three files + scene meta) feeding the proven
  surgery pattern (MountainCaveB, MountainPassRegion). Not now — recorded at user request.
