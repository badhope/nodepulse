"""Persistent client for the vendored MIT submorph engine (Node/WASM bridge)."""
from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

# 分享链接解析/序列化与多格式导出统一交给仓库内置的 MIT 开源引擎 submorph（WebAssembly，离线运行）。
# 通过一个常驻 Node 子进程批量调用（collector/submorph_bridge.mjs → site/vendor/submorph/node.js）。
NODE_BIN = os.environ.get("NODE_BIN") or shutil.which("node") or "node"
SUBMORPH_HELPER = Path(__file__).resolve().parent / "submorph_bridge.mjs"
_SUBMORPH_PROC: subprocess.Popen | None = None
_SUBMORPH_LOCK = threading.Lock()


class SubmorphError(RuntimeError):
    """The vendored engine rejected the input (parse error, empty input, unsupported target)."""


def _start_submorph() -> subprocess.Popen:
    if not SUBMORPH_HELPER.exists():
        raise RuntimeError(f"submorph bridge missing: {SUBMORPH_HELPER}")
    try:
        return subprocess.Popen(
            [NODE_BIN, str(SUBMORPH_HELPER)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Node.js 18+ is required for the vendored submorph engine; install Node or set NODE_BIN"
        ) from exc


def _stop_submorph() -> None:
    global _SUBMORPH_PROC
    proc = _SUBMORPH_PROC
    _SUBMORPH_PROC = None
    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


atexit.register(_stop_submorph)


def submorph_convert(input_text: str, target: str, options: dict | None = None) -> dict:
    """Run one conversion through the persistent Node bridge; thread-safe."""
    global _SUBMORPH_PROC
    request = json.dumps({"input": input_text, "target": target, "options": options or {}}, ensure_ascii=False) + "\n"
    with _SUBMORPH_LOCK:
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                if _SUBMORPH_PROC is None or _SUBMORPH_PROC.poll() is not None:
                    _SUBMORPH_PROC = _start_submorph()
                proc = _SUBMORPH_PROC
                if proc.stdin is None or proc.stdout is None:
                    raise RuntimeError("submorph bridge pipes unavailable")
                proc.stdin.write(request)
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    err = ""
                    try:
                        if proc.stderr is not None:
                            err = (proc.stderr.read() or "")[:400].strip()
                    except Exception:
                        pass
                    raise RuntimeError(f"submorph bridge exited unexpectedly {err}".strip())
                resp = json.loads(line)
                if not resp.get("ok"):
                    raise SubmorphError(f"submorph {target} failed: {resp.get('error') or resp.get('code')}")
                return resp
            except SubmorphError:
                raise
            except (BrokenPipeError, OSError, ValueError) as exc:
                last_exc = exc
                _stop_submorph()
                if attempt == 1:
                    break
        raise RuntimeError(f"submorph bridge error: {last_exc}") from last_exc


def ensure_submorph() -> None:
    """Fail fast at collector startup if Node or the vendored engine is unavailable."""
    resp = submorph_convert("trojan://pw@example.com:443#smoke", "mihomo", {"addDefaults": False})
    if "proxies:" not in str(resp.get("output") or ""):
        raise RuntimeError("submorph smoke test produced unexpected output")
