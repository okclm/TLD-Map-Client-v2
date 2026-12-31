#!/usr/bin/env python3
"""Mock "Teleport v2" mod server — develop/test the map client (map2.html) and the
SSE protocol without running The Long Dark.

Mirrors the mod's HTTP surface (contract as of mod v2.1.0):

  GET /scene        -> {"sceneName": "...", "experienceMode": "easy"|"hard"}
  GET /getconfig    -> legacy STRING-typed config (mirrors the mod exactly, incl. "True")
  GET /teleport     -> 200 / 400 / 409 / 503 with the mod's exact messages
                       (gate policy: only /teleport is gated by enableTeleport)
  GET /events       -> SSE stream: `hello` (full state, incl. player position) on
                       connect, `scene` / `config` events on change, `position`
                       every tick (~5 Hz: {x,y,z,fx,fy,fz} or null = no player —
                       the PPB feed, mod v2.2.0), ": keepalive" comment periodically.
                       Same wire format as the mod; see mock/README.md.

Test-only control endpoints (NOT part of the mod API), namespaced under /mock/:

  GET /mock/ui                           -> control panel (buttons + live map iframe)
  GET /mock/state                        -> current fake state (JSON, incl. SSE client count)
  GET /mock/scene?name=X                 -> change the fake scene
  GET /mock/difficulty?mode=easy|hard|Error -> change difficulty
  GET /mock/config?poiRadius=42&enableTeleport=false&portNumber=8085
                                        -> change any config value (typed in the JSON
                                           state; stringified in /getconfig like the mod)
  GET /mock/auto?seconds=N[&scenes=a,b] -> auto-cycle scenes every N seconds (0 = off)
  GET /mock/hang?seconds=N               -> delay /scene + /getconfig responses for N
                                            seconds — simulates a tabbed-away game whose
                                            suspended loop starves the coroutine endpoints
                                            (client game-state taxonomy #2); 0 = off
  GET /mock/position?x=&y=&z=&facing=    -> move the fake player / turn it (facing = yaw
                                            in degrees, Unity convention: forward =
                                            (sin(yaw), 0, cos(yaw)); the mock converts —
                                            the wire carries fx/fy/fz exactly like the
                                            mod). Omitted parts keep their current value.
  GET /mock/player?present=true|false    -> spawn/despawn the fake player (false = main
                                            menu: position events carry null, clients
                                            hide their blip)

The control panel (/mock/ui) is the easy way to drive all of the above: it embeds
map2.html in an iframe (same origin, ?server=same) and pushes state changes over
/mock/* — the map updates via SSE without a reload.

Also serves static files from the client repo (default: the mock's parent folder),
so the whole setup is same-origin:  http://localhost:PORT/map2.html

Usage:
  python3 mock/mock_server.py [--port 8081] [--interval 0.2] [--keepalive 15]
                              [--auto 0] [--scenes A,B,C] [--client-dir DIR] [--verbose]

Design notes (mock != implementation, mock == contract):
  * The mod's evaluator is a Unity main-thread coroutine and is the ONLY writer to
    the streams; here a Python thread is the single writer, but each SSE connection
    gets its own queue so a dead/slow client can never stall the others (the mod
    writes under one lock instead — wire behaviour to clients is identical).
  * The mod defers `hello` to its evaluator's next tick (it must read Unity state
    on the main thread); the mock sends `hello` immediately on connect.
  * /teleport success reports the REQUESTED coords (the mod reports post-ground-snap
    coords; ground snapping is a no-op here).
"""

import argparse
import json
import math
import mimetypes
import queue
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

DEFAULT_SCENES = [
    "MarshRegion",
    "AirfieldRegion",
    "AshCanyonRegion",
    "MineTransitionZone_AuroraMine",
    "MineTransitionZone_CHtoPV",
    "BlackrockRegion",
]


class FakeGameState:
    """The fake game: scene, difficulty and mod config, guarded by one lock."""

    def __init__(self, port: int, scenes):
        # RLock: mutations call snapshot()-style helpers that take the same lock;
        # a plain Lock would deadlock on the first nested acquisition.
        self.lock = threading.RLock()
        self.scene_name = "MarshRegion"
        self.experience_mode = "easy"
        # config (mirrors TeleportSettings fields + the mod's actual-port reporting)
        self.port_number = port
        self.enable_teleport = True
        self.ground_snapping_yoffset = 0
        self.poi_radius = 25
        self.map_refresh_seconds = 30
        # auto-cycle
        self.scenes = list(scenes) if scenes else list(DEFAULT_SCENES)
        self.auto_seconds = 0.0
        self._auto_index = 0
        self._auto_last = time.monotonic()
        # /mock/hang: monotonic deadline until which /scene + /getconfig stop responding
        # (simulates a suspended game loop — see _maybe_hang)
        self.hang_until = 0.0
        # v2.2.0: fake player for the PPB position feed. present=False mirrors the main
        # menu (no player spawned -> position payload null). `facing` is yaw in degrees,
        # Unity convention forward = (sin(yaw), 0, cos(yaw)) — the mock converts; the
        # wire carries fx/fy/fz exactly like the mod.
        self.player_present = True
        self.player_pos = [0.0, 0.0, 0.0]
        self.player_yaw = 0.0

    # -- snapshot helpers ----------------------------------------------------

    def _position_obj(self):
        """Wire shape of the mod's position payload (or None when no player)."""
        if not self.player_present:
            return None
        x, y, z = self.player_pos
        yaw = math.radians(self.player_yaw)
        return {"x": x, "y": y, "z": z,
                "fx": math.sin(yaw), "fy": 0.0, "fz": math.cos(yaw)}

    def snapshot(self):
        with self.lock:
            return {
                "sceneName": self.scene_name,
                "experienceMode": self.experience_mode,
                "config": {
                    "portNumber": self.port_number,
                    "enableTeleport": self.enable_teleport,
                    "groundSnappingYoffset": self.ground_snapping_yoffset,
                    "poiRadius": self.poi_radius,
                    "mapRefreshSeconds": self.map_refresh_seconds,
                },
                "position": self._position_obj(),
            }

    def config_strings(self):
        """Legacy /getconfig contract: every value stringified (like the mod's .ToString()).
        Python's str(True) == "True" matches C#'s bool.ToString()."""
        with self.lock:
            return {
                "portNumber": str(self.port_number),
                "enableTeleport": str(self.enable_teleport),
                "groundSnappingYoffset": str(self.ground_snapping_yoffset),
                "poiRadius": str(self.poi_radius),
                "mapRefreshSeconds": str(self.map_refresh_seconds),
            }

    # -- mutations (from /mock/*) ---------------------------------------------

    def set_scene(self, name):
        with self.lock:
            self.scene_name = name
            self._auto_index = self.scenes.index(name) if name in self.scenes else self._auto_index
            self._auto_last = time.monotonic()

    def set_difficulty(self, mode):
        with self.lock:
            self.experience_mode = mode

    def set_config(self, key, value):
        """key/value already cast by the handler; returns the new config dict."""
        with self.lock:
            setattr(self, {
                "portNumber": "port_number",
                "enableTeleport": "enable_teleport",
                "groundSnappingYoffset": "ground_snapping_yoffset",
                "poiRadius": "poi_radius",
                "mapRefreshSeconds": "map_refresh_seconds",
            }[key], value)
        # NOTE: snapshot() outside the `with` — it re-acquires the lock (RLock makes
        # that safe, but keeping the nesting out is the cleaner contract).
        return dict(self.snapshot()["config"])

    def maybe_auto_advance(self):
        with self.lock:
            if (self.auto_seconds > 0 and self.scenes
                    and time.monotonic() - self._auto_last >= self.auto_seconds):
                self._auto_index = (self._auto_index + 1) % len(self.scenes)
                self.scene_name = self.scenes[self._auto_index]
                self._auto_last = time.monotonic()
                return True
            return False

    def set_position(self, x, y, z):
        with self.lock:
            self.player_pos = [x, y, z]

    def set_yaw(self, deg):
        with self.lock:
            self.player_yaw = deg % 360.0

    def set_player_present(self, present):
        with self.lock:
            self.player_present = present


class SseRegistry:
    """Connected SSE client queues (one per connection)."""

    def __init__(self):
        self._qs = []
        self._lock = threading.Lock()

    def register(self, q):
        with self._lock:
            self._qs.append(q)

    def unregister(self, q):
        with self._lock:
            try:
                self._qs.remove(q)
            except ValueError:
                pass

    def queues(self):
        with self._lock:
            return list(self._qs)

    def count(self):
        with self._lock:
            return len(self._qs)


def evaluator(state: FakeGameState, sse: SseRegistry, interval: float):
    """Single writer: pushes scene/config events to all connected clients on change,
    and the position event EVERY tick (mirrors the mod's evaluator, mod v2.2.2 ~5 Hz:
    position is continuous state, not change-driven; null payload = no player).
    Keepalives are emitted by each per-connection handler thread via its queue
    timeout, same as before."""
    last_scene = None
    last_diff = None
    last_cfg = None
    while True:
        time.sleep(interval)
        state.maybe_auto_advance()
        snap = state.snapshot()
        scene_name, diff, cfg = snap["sceneName"], snap["experienceMode"], snap["config"]

        scene_changed = (scene_name != last_scene) or (diff != last_diff)
        cfg_json = json.dumps(cfg)
        cfg_changed = (cfg_json != last_cfg)

        if scene_changed:
            data = json.dumps({"sceneName": scene_name, "experienceMode": diff})
            for q in sse.queues():
                q.put(("scene", data))
        if cfg_changed:
            for q in sse.queues():
                q.put(("config", cfg_json))
        # v2.2.0: position rides every tick — json.dumps(None) == "null", exactly
        # like the mod's "data: null" when there is no player.
        pos_json = json.dumps(snap["position"])
        for q in sse.queues():
            q.put(("position", pos_json))

        last_scene, last_diff, last_cfg = scene_name, diff, cfg_json


def base_scene(name: str) -> str:
    """Synthetic MineTransitionZone_* sections map to the base scene for the
    region check (mirrors the mod's teleport scene comparison)."""
    return "MineTransitionZone" if name.startswith("MineTransitionZone_") else name


class MockHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "TeleportV2Mock/2.1"

    # -- helpers ---------------------------------------------------------------

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")

    def _send_body(self, code: int, body: bytes, content_type: str = "text/plain; charset=utf-8"):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code: int, obj):
        self._send_body(code, json.dumps(obj).encode("utf-8"), "application/json")

    def log_message(self, fmt, *args):
        if getattr(self.server, "verbose", False):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def logline(self, msg):
        sys.stderr.write("[mock] %s\n" % msg)
        sys.stderr.flush()

    def _send_json_safe(self, code, obj, endpoint):
        """_send_json that tolerates an aborted client (hang tests): after the client's
        fetch timeout fires, the response write fails — expected, not an error."""
        try:
            return self._send_json(code, obj)
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.logline(f"hang: client aborted {endpoint} before the response "
                         "(expected in timeout tests)")
            return None

    def _maybe_hang(self, endpoint):
        """Simulate a tabbed-away game (client game-state taxonomy #2): when the game loop
        is suspended the mod's coroutine-backed endpoints stop responding. /mock/hang sets
        a deadline; requests arriving before it are delayed until it expires — the client's
        fetch timeout should fire first (that is the behaviour under test)."""
        state = self.server.state
        with state.lock:
            deadline = state.hang_until
        remaining = deadline - time.monotonic()
        if remaining > 0:
            self.logline(f"hang: delaying {endpoint} by {remaining:.1f}s (suspended game loop)")
            time.sleep(remaining)

    # -- routing -----------------------------------------------------------------

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/scene":
            self._maybe_hang("/scene")
            snap = self.server.state.snapshot()
            return self._send_json_safe(200, {"sceneName": snap["sceneName"],
                                              "experienceMode": snap["experienceMode"]}, "/scene")
        if path == "/getconfig":
            self._maybe_hang("/getconfig")
            return self._send_json_safe(200, self.server.state.config_strings(), "/getconfig")
        if path == "/teleport":
            return self._handle_teleport(qs)
        if path == "/events":
            return self._handle_sse()
        if path.startswith("/mock/"):
            return self._handle_mock(path, qs)
        if path in ("/", "/index.html"):
            # Land on the control panel (it embeds the map via ?server=same, so
            # "Open web app" gives the full experience in one click).
            self.send_response(302)
            self._cors()
            self.send_header("Location", "/mock/ui")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/map2.html":
            return self._send_file("map2.html")
        return self._send_file(path.lstrip("/"))

    # -- endpoints ----------------------------------------------------------------

    def _handle_teleport(self, qs):
        state = self.server.state
        with state.lock:
            enabled = state.enable_teleport
        if not enabled:
            return self._send_body(
                503, "Teleport service is disabled. Enable Teleport in the mod options.".encode())

        scene = qs.get("scene", [""])[0]
        try:
            x, y, z = float(qs["x"][0]), float(qs["y"][0]), float(qs["z"][0])
        except (KeyError, ValueError, IndexError):
            return self._send_body(400, "Invalid parameters or missing scene, x, y, z.".encode())
        if not scene:
            return self._send_body(400, "Invalid parameters or missing scene, x, y, z.".encode())

        with state.lock:
            current = state.scene_name
        if base_scene(scene).lower() != base_scene(current).lower():
            msg = (f"Wrong region: Current is '{current}', requested '{scene}'. "
                   f"Teleport ignored. Travel in-game to the correct region first.")
            return self._send_body(409, msg.encode())

        msg = f"Teleported in {current} to ({x:.2f}, {y:.2f}, {z:.2f})"
        self.logline(f"teleport OK: {msg}")
        return self._send_body(200, msg.encode())

    def _handle_sse(self):
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        q = queue.Queue()
        self.server.sse_registry.register(q)
        self.logline(f"SSE client connected ({self.server.sse_registry.count()} total)")

        def write_event(name, data):
            self.wfile.write(f"event: {name}\ndata: {data}\n\n".encode("utf-8"))
            self.wfile.flush()

        try:
            # hello = full state, immediately (see module docstring: the mod defers
            # hello to its evaluator tick because it must read Unity state).
            # v2.2.0: hello carries the player position too (null = no player).
            snap = self.server.state.snapshot()
            write_event("hello", json.dumps({
                "sceneName": snap["sceneName"],
                "experienceMode": snap["experienceMode"],
                "config": snap["config"],
                "position": snap["position"],
            }))
            keepalive = self.server.keepalive_seconds
            while True:
                try:
                    name, data = q.get(timeout=keepalive)
                except queue.Empty:
                    self.wfile.write(b": keepalive\n\n")   # comment line: liveness + idle-proof
                    self.wfile.flush()
                    continue
                write_event(name, data)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # client gone — normal for EventSource reconnects
        finally:
            self.server.sse_registry.unregister(q)
            self.logline(f"SSE client disconnected ({self.server.sse_registry.count()} remain)")

    def _handle_mock(self, path, qs):
        state = self.server.state

        if path == "/mock/state":
            snap = state.snapshot()
            snap["sseClients"] = self.server.sse_registry.count()
            with state.lock:
                snap["hangSecondsRemaining"] = max(0.0, state.hang_until - time.monotonic())
            return self._send_json(200, snap)

        if path in ("/mock/ui", "/mock", "/mock/"):
            return self._send_file("mock/ui.html")

        if path == "/mock/scene":
            name = qs.get("name", [""])[0]
            if not name:
                return self._send_json(400, {"error": "missing ?name="})
            state.set_scene(name)
            self.logline(f"scene -> {name}")
            return self._send_json(200, {"ok": True, "sceneName": name})

        if path == "/mock/difficulty":
            mode = qs.get("mode", [""])[0]
            if mode not in ("easy", "hard", "Error"):
                return self._send_json(400, {"error": "mode must be easy|hard|Error"})
            state.set_difficulty(mode)
            self.logline(f"difficulty -> {mode}")
            return self._send_json(200, {"ok": True, "experienceMode": mode})

        if path == "/mock/config":
            casts = {"portNumber": int, "groundSnappingYoffset": int, "poiRadius": int,
                     "mapRefreshSeconds": int}
            try:
                for key in qs:
                    if key not in casts and key != "enableTeleport":
                        return self._send_json(400, {"error": f"unknown config key '{key}'"})
                    raw = qs[key][0]
                    if key == "enableTeleport":
                        value = raw.strip().lower() in ("1", "true", "yes", "on")
                    else:
                        value = casts[key](raw)
                    state.set_config(key, value)
            except ValueError:
                return self._send_json(400, {"error": "bad value (expected integer)"})
            self.logline(f"config -> {state.snapshot()['config']}")
            return self._send_json(200, {"ok": True, "config": state.snapshot()["config"]})

        if path == "/mock/hang":
            try:
                seconds = float(qs.get("seconds", ["0"])[0])
            except ValueError:
                return self._send_json(400, {"error": "seconds must be a number"})
            seconds = max(0.0, seconds)
            with state.lock:
                state.hang_until = time.monotonic() + seconds
            self.logline(f"hang -> /scene + /getconfig delayed for {seconds:.0f}s")
            return self._send_json(200, {"ok": True, "hangSeconds": seconds})

        if path == "/mock/position":
            # v2.2.0: PPB test knob — move/turn the fake player. Omitted parts keep
            # their current values; facing is yaw degrees (mock converts to fx/fz).
            try:
                with state.lock:
                    cur = list(state.player_pos)
                    yaw = state.player_yaw
                if "x" in qs:
                    cur[0] = float(qs["x"][0])
                if "y" in qs:
                    cur[1] = float(qs["y"][0])
                if "z" in qs:
                    cur[2] = float(qs["z"][0])
                if "facing" in qs:
                    yaw = float(qs["facing"][0])
                state.set_position(*cur)
                state.set_yaw(yaw)
            except (KeyError, ValueError, IndexError):
                return self._send_json(400, {"error": "x/y/z/facing must be numbers"})
            self.logline(f"position -> {cur} facing {yaw:.1f} deg")
            return self._send_json(200, {"ok": True, "position": state.snapshot()["position"]})

        if path == "/mock/player":
            # v2.2.0: spawn/despawn the fake player (false = main menu: position
            # events carry null and clients hide their blip).
            present = qs.get("present", ["true"])[0].strip().lower() in ("1", "true", "yes", "on")
            state.set_player_present(present)
            self.logline(f"player present -> {present}")
            return self._send_json(200, {"ok": True, "playerPresent": present})

        if path == "/mock/auto":
            try:
                seconds = float(qs.get("seconds", ["0"])[0])
            except ValueError:
                return self._send_json(400, {"error": "seconds must be a number"})
            scenes = qs.get("scenes", [""])[0]
            with state.lock:
                state.auto_seconds = max(0.0, seconds)
                if scenes:
                    state.scenes = [s for s in scenes.split(",") if s]
                state._auto_last = time.monotonic()
            self.logline(f"auto-cycle -> every {state.auto_seconds}s over {state.scenes}")
            return self._send_json(200, {"ok": True, "autoSeconds": state.auto_seconds,
                                         "scenes": state.scenes})

        return self._send_json(404, {"error": f"unknown mock endpoint '{path}'"})

    def _send_file(self, rel: str):
        client_dir = Path(self.server.client_dir).resolve()
        try:
            p = (client_dir / rel).resolve()
            p.relative_to(client_dir)   # raises ValueError on path traversal
        except (ValueError, OSError):
            return self._send_body(404, b"Not found")
        if not p.is_file():
            return self._send_body(404, b"Not found")
        ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        if p.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        return self._send_body(200, p.read_bytes(), ctype)


def main():
    ap = argparse.ArgumentParser(description="Mock Teleport v2 mod server (see module docstring)")
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--interval", type=float, default=0.2, help="evaluator tick seconds")
    ap.add_argument("--keepalive", type=float, default=15.0, help="SSE keepalive seconds")
    ap.add_argument("--auto", type=float, default=0.0, help="auto-cycle scenes every N s (0=off)")
    ap.add_argument("--scenes", default=",".join(DEFAULT_SCENES))
    ap.add_argument("--client-dir", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--verbose", action="store_true", help="log every HTTP request")
    args = ap.parse_args()

    state = FakeGameState(args.port, [s for s in args.scenes.split(",") if s])
    state.auto_seconds = args.auto
    sse = SseRegistry()

    server = ThreadingHTTPServer(("0.0.0.0", args.port), MockHandler)
    server.daemon_threads = True
    server.state = state
    server.sse_registry = sse
    server.client_dir = args.client_dir
    server.keepalive_seconds = args.keepalive
    server.verbose = args.verbose

    threading.Thread(target=evaluator, args=(state, sse, args.interval), daemon=True).start()

    print(f"Mock Teleport v2 server listening on http://0.0.0.0:{args.port}/")
    print(f"  control panel: http://localhost:{args.port}/mock/ui  (buttons + live map)")
    print(f"  map client:    http://localhost:{args.port}/map2.html?server=same")
    print(f"  SSE stream:    http://localhost:{args.port}/events")
    print(f"  test knobs:    http://localhost:{args.port}/mock/state  (see module docstring)")
    print(f"  client dir:    {server.client_dir}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
