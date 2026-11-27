"""Minimal JSON-lines socket bridge so an AI agent can drive the check.

Runs a server on 127.0.0.1:9107 inside Blender. One JSON object per line:
  {"cmd": "run_check", "params": {"clearance": 0.5}}
Commands: ping, list_parts, list_fasteners, set_order {part, order},
          set_insert_dir {part, direction}, run_check {clearance}, get_report,
          clear_flags.
Replies are one JSON object per line: {"ok": true, "result": ...} or
{"ok": false, "error": "..."}.

bpy is not thread-safe, so the server thread only queues commands; a
bpy.app.timer executes them on the main thread and the handler thread blocks
on an Event for the result.
"""
import json
import queue
import socketserver
import threading

import bpy

HOST, PORT = "127.0.0.1", 9107
_queue = queue.Queue()
_server = None
_report_cache = None


def _execute(cmd, params):
    global _report_cache
    import bpy
    from .simulation import assembly_parts, fastener_objects, run_check
    from . import report as report_mod

    if cmd == "ping":
        return {"version": "0.1.0"}
    if cmd == "list_parts":
        return [{"name": p.name, "order": int(p["aoc_order"]),
                 "insert_dir": list(p.get("aoc_insert_dir", (0, 0, -1)))}
                for p in assembly_parts()]
    if cmd == "list_fasteners":
        return [{"name": f.name, "stage": int(f["aoc_stage"])} for f in fastener_objects()]
    if cmd == "set_order":
        obj = bpy.data.objects[params["part"]]
        obj["aoc_order"] = int(params["order"])
        return True
    if cmd == "set_insert_dir":
        obj = bpy.data.objects[params["part"]]
        obj["aoc_insert_dir"] = tuple(float(x) for x in params["direction"])
        return True
    if cmd == "run_check":
        ctx = bpy.context
        _report_cache = run_check(ctx, clearance=float(params.get("clearance", 0.5)))
        return _report_cache["summary"]
    if cmd == "get_report":
        return _report_cache or {"error": "no check run yet"}
    if cmd == "clear_flags":
        report_mod.clear_flags(list(bpy.data.objects))
        return True
    raise ValueError("unknown cmd %r" % cmd)


def _pump():
    """Main-thread timer: execute queued commands."""
    while True:
        try:
            fn, params, done, box = _queue.get_nowait()
        except queue.Empty:
            break
        try:
            box["response"] = {"ok": True, "result": _execute(fn, params)}
        except Exception as e:  # noqa: BLE001 - surface everything to the client
            box["response"] = {"ok": False, "error": str(e)}
        finally:
            done.set()
    return 0.05  # re-register every 50 ms


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            try:
                req = json.loads(line.decode("utf-8"))
                done, box = threading.Event(), {}
                _queue.put((req["cmd"], req.get("params", {}), done, box))
                if not done.wait(timeout=120):
                    raise TimeoutError("command timed out")
                resp = box["response"]
            except Exception as e:  # noqa: BLE001
                resp = {"ok": False, "error": str(e)}
            self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server():
    global _server
    if _server is None:
        _server = _Server((HOST, PORT), _Handler)
        threading.Thread(target=_server.serve_forever, daemon=True).start()
        bpy.app.timers.register(_pump, persistent=True)
    return _server


def stop_server():
    global _server
    if _server is not None:
        _server.shutdown()
        _server = None
        if bpy.app.timers.is_registered(_pump):
            bpy.app.timers.unregister(_pump)
