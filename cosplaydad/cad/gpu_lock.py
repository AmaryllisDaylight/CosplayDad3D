"""
Cross-Process Re-Entrant Blender GPU Mutex (`cosplaydad.cad.gpu_lock`)
======================================================================
Single canonical GPU serialization lock shared by every headless Blender
Cycles/OPTIX renderer, plate auditor, and mesh processor so concurrent
AutoLab sessions or studio scripts never VRAM-OOM on the single GPU.

Same-process nested calls are safely re-entrant (tracked per resolved lock
path) so calling a locked renderer from inside an already-locked batch block
never self-deadlocks, while separate processes wait cleanly with automatic
stale-PID recovery.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Dict, Iterator, Optional

GPU_LOCK_PATH = Path(tempfile.gettempdir()) / "cd3d_blender_gpu.lock"

_LOCK_GUARD = threading.Lock()
_THREAD_RLOCKS: Dict[Path, threading.RLock] = {}
_HELD_DEPTH: Dict[Path, int] = {}


def _get_thread_rlock(lp_key: Path) -> threading.RLock:
    with _LOCK_GUARD:
        tlock = _THREAD_RLOCKS.get(lp_key)
        if tlock is None:
            tlock = threading.RLock()
            _THREAD_RLOCKS[lp_key] = tlock
        return tlock


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        if os.name == "nt":
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not handle:
                return False
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            kernel32.CloseHandle(handle)
            return bool(ok and code.value == 259)  # STILL_ACTIVE
        os.kill(pid, 0)
        return True
    except Exception:
        return True


@contextlib.contextmanager
def acquire_blender_gpu_lock(
    timeout_s: float = 1200.0,
    poll_s: float = 1.2,
    stale_age_s: float = 900.0,
    lock_path: Optional[Path] = None,
) -> Iterator[Path]:
    """
    Exclusive cross-process AND cross-thread lock around `%TEMP%/cd3d_blender_gpu.lock`
    so only ONE Blender Cycles OPTIX / GPU job executes on the GPU at a time.

    Re-entrant strictly within the SAME thread: nested entries on the owning thread
    increment its depth counter and only unlink the OS lock file on outermost exit,
    while other threads in the same process serialize cleanly via a per-path `RLock`.
    """
    lp = Path(lock_path) if lock_path else GPU_LOCK_PATH
    lp_key = lp.resolve()
    tlock = _get_thread_rlock(lp_key)
    deadline = time.monotonic() + max(0.0, float(timeout_s))

    acquired_thread = tlock.acquire(timeout=max(0.0, float(timeout_s)))
    if not acquired_thread:
        raise TimeoutError(f"Timed out waiting for in-process GPU lock after {timeout_s:.0f}s: {lp}")

    try:
        cur_depth = _HELD_DEPTH.get(lp_key, 0)
        if cur_depth > 0:
            # Guaranteed same thread because `tlock` is an exclusive RLock!
            _HELD_DEPTH[lp_key] = cur_depth + 1
            try:
                yield lp
            finally:
                _HELD_DEPTH[lp_key] = max(1, _HELD_DEPTH.get(lp_key, 1) - 1)
            return

        lp.parent.mkdir(parents=True, exist_ok=True)
        acquired_os = False
        while not acquired_os:
            try:
                fd = os.open(str(lp), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, f"{os.getpid()}\n{time.time():.3f}\n".encode("ascii"))
                finally:
                    os.close(fd)
                acquired_os = True
                break
            except FileExistsError:
                # Recover stale locks only if holder PID is dead or file exceeds stale_age_s
                try:
                    age = time.time() - lp.stat().st_mtime
                    raw = lp.read_text(encoding="ascii", errors="ignore").strip().splitlines()
                    holder_pid = int(raw[0]) if raw and raw[0].isdigit() else -1
                    holder_dead = holder_pid > 0 and not _pid_alive(holder_pid)
                    # Never steal a lock held by a verified-alive PID solely on elapsed age!
                    if holder_dead or (holder_pid <= 0 and age > stale_age_s):
                        lp.unlink(missing_ok=True)
                        continue
                except Exception:
                    pass
                remaining = deadline - time.monotonic()
                if remaining <= 0.0:
                    raise TimeoutError(f"Timed out waiting for GPU lock after {timeout_s:.0f}s: {lp}")
                time.sleep(min(poll_s, remaining))

        _HELD_DEPTH[lp_key] = 1
        try:
            yield lp
        finally:
            _HELD_DEPTH.pop(lp_key, None)
            try:
                lp.unlink(missing_ok=True)
            except Exception:
                pass
    finally:
        tlock.release()
