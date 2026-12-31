# Mock Teleport v2 server

A fake "Teleport v2" mod server so the map client (`map2.html`) and the SSE
protocol can be developed and tested **without running The Long Dark**.

`mock_server.py` mirrors the mod's HTTP surface (contract as of mod v2.2.0)
byte-for-byte where it matters: same endpoints, same JSON shapes, same error
messages, same status codes, and the same SSE wire format. Anything that is
*test-only* is namespaced under `/mock/` so it can never be confused with the
real API.

## Quick start

```
python3 mock/mock_server.py [--port 8081] [--interval 0.2] [--keepalive 15]
                            [--auto 0] [--scenes A,B,C] [--client-dir DIR] [--verbose]
```

Then open **http://localhost:8081/mock/ui** — the control panel. It embeds the
real `map2.html` (same origin, `?server=same`) and lets you flip scene,
difficulty, config and the teleport gate with buttons; the embedded map updates
by SSE push, no reload.

| URL | What it is |
|---|---|
| `/` or `/index.html` | 302 → `/mock/ui` (control panel; it embeds the map) |
| `/mock/ui` | control panel (buttons + live map iframe) |
| `/map2.html?server=same` | the map client, talking to this origin |
| `/events` | the SSE stream (hello / scene / config / position + keepalives) |
| `/scene`, `/getconfig`, `/teleport` | the mod's real endpoints, mocked |
| `/mock/state` | current fake state (JSON, incl. live SSE client count) |
| `/mock/scene?name=X` | change the fake scene |
| `/mock/difficulty?mode=easy\|hard\|Error` | change difficulty |
| `/mock/config?poiRadius=42&enableTeleport=false&...` | change any config value |
| `/mock/auto?seconds=N[&scenes=a,b]` | auto-cycle scenes every N seconds (0 = off) |
| `/mock/hang?seconds=N` | delay `/scene` + `/getconfig` for N seconds — simulates a tabbed-away game (suspended loop starves the coroutine endpoints); 0 = off. Tests the client's fetch timeout (taxonomy #2). |
| `/mock/position?x=&y=&z=&facing=` | move / turn the fake player (PPB feed; `facing` = yaw degrees, converted to fx/fz like the mod). Omitted parts keep their current value. |
| `/mock/player?present=true\|false` | spawn / despawn the fake player (false = main menu: position events carry `null`, clients hide their blip) |

## Contract details worth knowing

* **`/getconfig` is string-typed** (`"enableTeleport": "True"`, `"portNumber":
  "8081"`) exactly like the mod's legacy endpoint; the **SSE `config`/`hello`
  payloads are typed** (real JSON numbers/bools). The client normalizes both.
* **`/teleport` gate policy**: only `/teleport` is gated by `enableTeleport`
  (503 + the mod's exact message). `/scene` and `/getconfig` stay 200 while
  teleport is off — same as the mod.
* **Teleport region check**: synthetic `MineTransitionZone_*` sections compare
  equal to their base scene (`MineTransitionZone`), mirroring the mod.
* **SSE `hello`** carries the full state (scene + difficulty + typed config +
  player position). The mock sends it immediately on connect; the real mod
  defers it to its evaluator's next tick (it must read Unity state on the main
  thread).
* **SSE `position`** (mod v2.2.0, mirrored here): every tick (~5 Hz), payload
  `{x,y,z,fx,fy,fz}` — world meters + the player transform's forward vector —
  or `null` when there is no player (main menu). Continuous state, so it is
  not change-driven; `null` also acts as an explicit "hide the blip" and as
  stream liveness between keepalives. The blip is placed by DIFFERENTIAL
  MAPPING (map P and P+ε·facing through the scene's affine; the pixel delta is
  the arrow rotation), so no yaw/north-angle convention is needed on the wire.
* **Keepalives**: a `: keepalive` comment every `--keepalive` seconds doubles as
  dead-client detection. The mock emits them from the per-connection handler
  thread; the mod emits them from its single OnUpdate-driven evaluator (since
  v2.2.0 the per-tick position event usually pre-empts them — they remain a
  fallback there, exactly like the mod).
* `/mock/auto` exists because scene changes in the real game happen while you
  walk; the auto-cycler simulates that for hands-off observation.

## Differences from the real mod (by design)

* No Unity, no main thread — a Python thread is the single evaluator writer.
* Each SSE connection gets its own queue here, so one dead/slow client can
  never stall another (the mod writes under one lock; wire behaviour to
  clients is identical).
* `/teleport` success reports the *requested* coords (the mod reports
  post-ground-snap coords; ground snapping is a no-op in the mock).
* No auth/token, no port-rebind behaviour (change `--port` and restart instead).

## Client URL modes (map2.html v2.1.1)

* `?server=same` — use the page's own origin (this is what `/` redirects to).
  Required when the page is served by anything other than the game machine's
  localhost (e.g. a proxied sandbox origin).
* `?server=http://host:port` — explicit origin (e.g. the game on another LAN
  machine). Pins the URL; the reported `portNumber` will NOT override it.
* no param — `http://localhost:<port or 8081>`, then the mod's reported
  `portNumber` keeps the client in sync (default moved to 8081 in v2.1.0;
  v1 keeps 8080, so the v2 client never targets v1).