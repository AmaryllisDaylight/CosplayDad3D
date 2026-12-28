"""
Rina-chan Board OS — Raspberry Pi Zero 2 W Fullscreen Expression Controller
===========================================================================
Zero third-party apps! 100% open-source Python controller for the 8-inch 4:3 IPS LCD (1024x768).

Features:
  - Instant fullscreen 1024x768 PNG / animated GIF playback (drop any images into ./faces/)
  - 4 physical earcup GPIO buttons (Next, Prev, Favorite/Blush, Brightness cycle)
  - Built-in local Wi-Fi web remote (http://rina.local:8080) with live face thumbnails
    and one-tap switching from any phone browser — NO app store or cloud required!
  - Optional software PWM / dim-overlay brightness control so the white face never blinds cameras.

Wiring (Right Earcup Control Pod -> Pi Zero 2 W 40-pin header, active-LOW internal pull-ups):
  BTN_NEXT     -> GPIO 17 (Pin 11) + GND
  BTN_PREV     -> GPIO 27 (Pin 13) + GND
  BTN_FAVORITE -> GPIO 22 (Pin 15) + GND
  BTN_BRIGHT   -> GPIO 23 (Pin 16) + GND
"""

from __future__ import annotations

import http.server
import json
import os
import socketserver
import threading
import time
from pathlib import Path
from typing import List

try:
    import pygame
except ImportError:
    pygame = None

try:
    from PIL import Image, ImageSequence
except ImportError:
    Image = None

try:
    import RPi.GPIO as GPIO
except ImportError:
    GPIO = None

FACES_DIR = Path(__file__).resolve().parent / "faces"
SCREEN_W, SCREEN_H = 1024, 768
WEB_PORT = 8080

PIN_NEXT = 17
PIN_PREV = 27
PIN_FAV = 22
PIN_BRIGHT = 23

BRIGHTNESS_LEVELS = [1.0, 0.78, 0.58, 0.40]


class FaceState:
    def __init__(self, faces_dir: Path):
        self.faces_dir = faces_dir
        self.files: List[Path] = sorted(
            [p for p in faces_dir.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif")]
        )
        self.index = 0
        self.bright_idx = 0
        self.lock = threading.Lock()
        self.dirty = True

    def current_file(self) -> Path | None:
        with self.lock:
            if not self.files:
                return None
            return self.files[self.index % len(self.files)]

    def step(self, delta: int):
        with self.lock:
            if self.files:
                self.index = (self.index + delta) % len(self.files)
                self.dirty = True

    def set_index(self, idx: int):
        with self.lock:
            if self.files:
                self.index = max(0, min(len(self.files) - 1, idx))
                self.dirty = True

    def set_favorite(self):
        with self.lock:
            for i, p in enumerate(self.files):
                if "blush" in p.stem.lower() or "happy" in p.stem.lower():
                    self.index = i
                    self.dirty = True
                    return
            if self.files:
                self.index = 0
                self.dirty = True

    def cycle_brightness(self):
        with self.lock:
            self.bright_idx = (self.bright_idx + 1) % len(BRIGHTNESS_LEVELS)
            self.dirty = True

    def brightness(self) -> float:
        with self.lock:
            return BRIGHTNESS_LEVELS[self.bright_idx]


def _start_web_server(state: FaceState):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path == "/" or self.path.startswith("/?"):
                buttons = []
                with state.lock:
                    cur = state.index
                    files = list(state.files)
                for i, p in enumerate(files):
                    cls = "btn active" if i == cur else "btn"
                    label = p.stem.replace("_", " ").title()
                    buttons.append(
                        f'<button class="{cls}" onclick="pick({i})">'
                        f'<img src="/img/{i}" alt="{label}"><br>{label}</button>'
                    )
                html = f"""<!doctype html>
<html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rina-chan Board Remote</title>
<style>
body{{font-family:system-ui,sans-serif;background:#16181f;color:#f2f4f8;margin:0;padding:16px;text-align:center}}
h1{{color:#ff78b8;font-size:1.3rem;margin:4px 0 12px}}
.bar{{display:flex;gap:8px;justify-content:center;margin-bottom:14px}}
.bar button{{padding:12px 18px;border:0;border-radius:10px;background:#2b3040;color:#fff;font-size:1rem;font-weight:700}}
.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;max-width:520px;margin:0 auto}}
.btn{{background:#242836;border:2px solid #394054;border-radius:12px;padding:8px;color:#fff;font-weight:600}}
.btn.active{{border-color:#ff78b8;box-shadow:0 0 12px #ff78b866}}
.btn img{{width:100%;border-radius:6px;background:#fff}}
</style></head><body>
<h1>Rina-chan Board Remote</h1>
<div class="bar">
  <button onclick="api('/api/prev')">Prev</button>
  <button onclick="api('/api/next')">Next</button>
  <button onclick="api('/api/bright')">Brightness</button>
</div>
<div class="grid">{''.join(buttons)}</div>
<script>
async function pick(i){{await fetch('/api/set?i='+i);location.reload();}}
async function api(u){{await fetch(u);location.reload();}}
</script></body></html>"""
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(html.encode("utf-8"))
            elif self.path.startswith("/img/"):
                try:
                    idx = int(self.path.split("/img/")[1])
                    p = state.files[idx]
                    data = p.read_bytes()
                    ctype = "image/gif" if p.suffix.lower() == ".gif" else "image/png"
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.end_headers()
                    self.wfile.write(data)
                except Exception:
                    self.send_error(404)
            elif self.path.startswith("/api/next"):
                state.step(+1)
                self._ok()
            elif self.path.startswith("/api/prev"):
                state.step(-1)
                self._ok()
            elif self.path.startswith("/api/bright"):
                state.cycle_brightness()
                self._ok()
            elif self.path.startswith("/api/set?i="):
                idx = int(self.path.split("i=")[1].split("&")[0])
                state.set_index(idx)
                self._ok()
            else:
                self.send_error(404)

        def _ok(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"index": state.index, "brightness": state.brightness()}).encode())

    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("0.0.0.0", WEB_PORT), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    print(f"[RinaOS] Local Web Remote live at http://0.0.0.0:{WEB_PORT}")


def _setup_gpio(state: FaceState):
    if GPIO is None:
        print("[RinaOS] RPi.GPIO unavailable (desktop preview mode; use Left/Right/Up/Down/Esc keys).")
        return
    GPIO.setmode(GPIO.BCM)
    for pin, cb in [
        (PIN_NEXT, lambda ch: state.step(+1)),
        (PIN_PREV, lambda ch: state.step(-1)),
        (PIN_FAV, lambda ch: state.set_favorite()),
        (PIN_BRIGHT, lambda ch: state.cycle_brightness()),
    ]:
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.add_event_detect(pin, GPIO.FALLING, callback=cb, bouncetime=220)
    print("[RinaOS] 4x Earcup GPIO switches armed (BCM 17, 27, 22, 23).")


def _load_frames(path: Path):
    frames = []
    if path.suffix.lower() == ".gif" and Image is not None:
        im = Image.open(path)
        for fr in ImageSequence.Iterator(im):
            rgba = fr.convert("RGBA").resize((SCREEN_W, SCREEN_H), Image.Resampling.LANCZOS)
            surf = pygame.image.fromstring(rgba.tobytes(), (SCREEN_W, SCREEN_H), "RGBA")
            dur = max(0.05, float(fr.info.get("duration", 120)) / 1000.0)
            frames.append((surf, dur))
    else:
        surf = pygame.image.load(str(path))
        surf = pygame.transform.smoothscale(surf, (SCREEN_W, SCREEN_H))
        frames.append((surf, 1.0))
    return frames


def main():
    if pygame is None:
        raise RuntimeError("pygame is required: sudo apt install python3-pygame python3-pil")

    state = FaceState(FACES_DIR)
    if not state.files:
        raise RuntimeError(f"No PNG/GIF faces found in {FACES_DIR}. Run generate_faces.py first!")

    _setup_gpio(state)
    _start_web_server(state)

    pygame.init()
    pygame.mouse.set_visible(False)
    flags = pygame.FULLSCREEN if os.environ.get("RINA_WINDOWED") != "1" else 0
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
    pygame.display.set_caption("Rina-chan Board OS")

    dim_overlay = pygame.Surface((SCREEN_W, SCREEN_H))
    dim_overlay.fill((0, 0, 0))

    clock = pygame.time.Clock()
    frames = []
    frame_i = 0
    next_frame_t = 0.0
    running = True

    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key in (pygame.K_RIGHT, pygame.K_SPACE):
                    state.step(+1)
                elif ev.key == pygame.K_LEFT:
                    state.step(-1)
                elif ev.key == pygame.K_UP:
                    state.set_favorite()
                elif ev.key == pygame.K_b:
                    state.cycle_brightness()

        now = time.monotonic()
        if state.dirty:
            cur = state.current_file()
            if cur is not None:
                frames = _load_frames(cur)
                frame_i = 0
                next_frame_t = now + frames[0][1]
            with state.lock:
                state.dirty = False

        if frames:
            if len(frames) > 1 and now >= next_frame_t:
                frame_i = (frame_i + 1) % len(frames)
                next_frame_t = now + frames[frame_i][1]
            screen.blit(frames[frame_i][0], (0, 0))
            br = state.brightness()
            if br < 0.99:
                dim_overlay.set_alpha(int((1.0 - br) * 255))
                screen.blit(dim_overlay, (0, 0))
            pygame.display.flip()

        clock.tick(30)

    if GPIO is not None:
        GPIO.cleanup()
    pygame.quit()


if __name__ == "__main__":
    main()
