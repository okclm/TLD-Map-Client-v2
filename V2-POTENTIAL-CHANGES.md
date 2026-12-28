# TLD Map Client v2 — Potential Changes

Running list of candidate changes for `map2.html` (Version 2).

**Baseline:** `map.html` version 1.0.66, copied to `map2.html` with the version string
bumped to `2.0.0` and the page title marked "v2". The baseline copy itself has no functional
changes. Line numbers below refer to the v1/v2 baseline copy (`map2.html`).

## Changelog

- **v2.0.1** — Polling now auto-starts after the initial load completes (no button click
  required), and the button initially reads "Pause Polling".

## Priority 1 — Bugs that affect behaviour

- [ ] **`logMessage()` crashes in Firefox** (~lines 603–613): parses `Error.stack` with
  `/at (\w+)/`, which only matches V8's `at funcName (file:line)` format. Firefox uses
  `funcName@file:line`, so the match returns `null` and `[1]` throws a `TypeError` —
  the script dies on its first call (line 152) and the map never loads. Even in Chrome
  it misreports the "function name" for top-level calls. Make the parsing defensive or
  just log a plain timestamp.
- [ ] **Zoom-toward-mouse math is wrong** (~lines 424–440):
  - `newScale` is computed before clamping but `scale` is clamped, so at the min/max zoom
    bounds the map *drifts* on every wheel event even though the scale didn't change.
  - `translateX -= mouseX * (newScale - scale)` doesn't keep the point under the cursor
    fixed, because the SVG scales around its center (`transform-origin: center center`).
    Correct anchor: offset of the mouse from the svg's center, adjusted by
    `translate += d * (1 - newScale / oldScale)`.
  - `transition: transform 0.1s ease-out` (line 40) makes `getBoundingClientRect()`
    return mid-transition geometry during rapid wheel events, further corrupting the anchor.
- [ ] **Drag lag:** the same 0.1s transform transition makes drag-panning lag behind the
  cursor. Disable the transition while dragging / wheel-zooming.
- [x] **Polling never starts automatically** — *fixed in v2.0.1:* polling auto-starts after
  the initial load completes (so `mapRefreshSeconds` already reflects the mod config), and
  the button initially reads "Pause Polling".
- [ ] **URL `scale`/`translateX`/`translateY` params are effectively dead:** they initialize
  the transform at lines 401–405 but `loadMapAndPois()` unconditionally overwrites them from
  the zoom database (~lines 263–270) and writes the DB values back into `urlScale` etc.
  Contradicts the "Override server values with URL params" comment (line 143). Decide the
  precedence (URL > database > default) and make it explicit.
- [ ] **`portNumber` is fetched but ignored** (~lines 163–170): `SERVER_URL` is hardcoded to
  `http://localhost:8080` (line 113), yet `/getconfig` already returns `portNumber`. Derive
  the server URL from the config so the client follows the mod's port.
- [ ] **Dragging from a POI can trigger an unintended teleport:** `mousedown` starts a drag
  (bubbles to the container), and a small drag ending on the same circle fires `click` on
  it. Track drag distance and suppress the click beyond a few pixels.
- [ ] **No touch support:** only mouse events, despite the `touch-action: none`
  "better touch handling" comment (line 26). Switch to Pointer Events for pan + pinch zoom.
- [ ] **Implicit globals:** `urlScale`, `urlTranslateX`, `urlTranslateY` (lines 148–150) and
  `scale`, `translateX`, `translateY` (lines 263–270, 401–405) are never declared with
  `let`. Declare them at the top with the other state variables.

## Priority 2 — Robustness

- [ ] Remove dead shadowed `urlScene`/`urlDifficulty` consts in `getCurrentGameState()`
  (~lines 174–176) — logged but never used; `finalScene`/`finalDifficulty` do the work.
- [ ] `logMessage(err)` at line 203 stringifies the Error object; use `err.message`
  (and `err.stack` if the trace is wanted).
- [ ] `fetch(...).then(r => r.json())` never checks `r.ok` (lines 245, 255, 302) — a 404
  from raw.githubusercontent yields a confusing `SyntaxError`. Add a small `getJson(url)`
  helper that throws on non-ok responses.
- [ ] `serverData.experienceMode.toLowerCase()` (~line 573) throws if the field is missing;
  guard with `?.toLowerCase()`.
- [ ] `getImageDimensions` failure (~lines 284–291) leaves the previous scene's `viewBox`
  in place (only SVG contents are cleared), and `img.onerror = reject` rejects with an
  `Event`, so the log prints `[object ErrorEvent]`.
- [ ] `enableTeleport` config is logged but unused — if teleport is disabled in the mod,
  POIs are still clickable and will fail. Disable POI clicks or show a hint.
- [ ] **"Empty" scene (main menu / loading) blanks the map** *(found during v2.0.1 step-5
  testing)*: when the game reports scene `Empty` there is no entry in the region map
  database, so `loadMapAndPois()` clears the SVG and stops at "No map URL found for
  Empty". Polling copes fine (no reload loop once `currentScene` is "Empty"), but the
  screen goes blank with only a status note. Consider keeping the previous map on screen
  with a status message (e.g. "Game at main menu — map unavailable") instead of clearing,
  or showing a dedicated placeholder.
- [ ] Validate `poi.svgX` / `poi.svgY` are finite before rendering circles (lines 306–307);
  missing fields currently produce invisible `cx="undefined"` circles.
- [ ] `/scene` + `/getconfig` are fetched sequentially and the logic is duplicated between
  `getCurrentGameState()` and `processPolling()` — extract one function and use
  `Promise.all` to halve poll latency.
- [ ] Replace `alert()` on teleport errors (lines 379, 383) with status-element messages,
  consistent with commit 62978db which moved the success message out of `alert`.

## Priority 3 — Cosmetic

- [ ] `<p id="status">` has the browser's default 1em margin, so the status box sits lower
  than the intended `top: 10px`. Add `margin: 0` to the CSS (or revert to a `<div>`).
- [ ] `<button id="pause-poll">` sits in normal flow above the 100vh container, nudging the
  map down. Position it absolutely or fold it into the status area.
- [ ] POI hover fade is only defined on the `:hover` rule — opacity snaps back on
  mouse-out. Add the transition to the base `.poi` rule for a symmetric fade.

## Priority 4 — Maintainability

- [ ] Delete ~60 lines of commented-out dead code (lines 100, 125–126, 187–188, 209–229,
  341, 372–374, 385–387, 400–405, 417–419, 479–485, 495–515, 521–530, 535–548, 556–579,
  608–612, 627–628). Git history preserves it.
- [ ] Consider git tags instead of the `map.1.0.17.html` / `map.1.0.51.html` snapshot files
  plus the hand-maintained `version` string.
- [ ] Data URLs (`REGIONS_JSON_URL`, `POIS_BASE_URL`, `REGIONS_ZOOM_TRANS_URL`, lines
  116–118) are hardcoded to upstream `okclm/TLD-Map-Client/master`. This repo is the
  "Qwen Websockets" variant — make the data origin configurable or point it at the correct
  repo/branch if data ever diverges.
- [ ] README is stale: it points to `wwwroot/map.html`, but there is no `wwwroot/` folder
  in this repo.
- [ ] The `version:`-prefixed status updates are repeated in ~8 places — extract a small
  `setStatus()` helper so formatting stays consistent.

## Future / architectural

- [ ] **Replace polling with WebSockets (or SSE)** — the whole point of this workspace
  ("TLD-Map-Client - Qwen Websockets"). The mod would push scene/difficulty/config changes
  instead of the client polling `/scene` + `/getconfig` every N seconds. Instant
  scene-change notifications would also make the "Wrong region" teleport recovery
  (alert + reload, lines 377–380) unnecessary.
- [ ] Keyboard accessibility for POIs (focusable circles, Enter to teleport), if desired.