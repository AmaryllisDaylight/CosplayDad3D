#!/usr/bin/env python3
"""
@CosplayDad3D Zero-Idle Printer Cockpit UI & Flask API Blueprint
================================================================
Drop-in Flask Blueprint for `cosplaydad/ops/command_center.py` (`:5055`)
AND standalone mobile/desktop preview server!

Routes provided by the blueprint:
  - `GET  /print-queue`                       : Responsive Dark-Foundry Zero-Idle Printer Cockpit UI
  - `GET  /api/print-queue/health`            : Instant blueprint health check
  - `GET  /api/print-queue/studio-health`     : Concurrent health strip (:5055 / :5056 / :5050)
  - `GET  /api/print-queue/recommend`         : Lane B Next Prints + Lane A Fast Wins + AMS spools + Calibration
  - `POST /api/print-queue/action`            : 1-tap start / done / snooze / skip / unskip / cancel / set-spools / open-in-bambu
  - `GET  /api/print-queue/thumb/<rel_path>`  : Strictly read-only Drive micro-thumbnail server (`~30-45 KB` cached JPEG)

R1 Upgrades:
  - Resized EXIF-normalized micro-thumbnails served from local cache (`?raw=1` optional).
  - Full WAI-ARIA modal focus management (`_lastFocusedEl` save/restore + Tab focus trap)
    and WAI-ARIA `tablist` keyboard navigation (`ArrowLeft`, `ArrowRight`, `Home`, `End`).
  - Embedded mode (`?embedded=1`) hiding duplicate sticky banner when hosted inside Command Center tab.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from flask import Blueprint, Flask, Response, abort, current_app, jsonify, request, send_file

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from queue_adapter import (
    ADAPTER_SCHEMA_VERSION,
    IMAGE_EXTS,
    QueueEngineAdapter,
    probe_studio_health,
)


COCKPIT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>@CosplayDad3D — Zero-Idle Printer Cockpit</title>
  <style>
    :root {
      --pq-bg: #080c14;
      --pq-panel: #101726;
      --pq-card: #151f33;
      --pq-card-hi: #1a2740;
      --pq-border: #25344d;
      --pq-border-hi: #38bdf8;
      --pq-text: #f1f5f9;
      --pq-muted: #94a3b8;
      --pq-cyan: #38bdf8;
      --pq-amber: #f59e0b;
      --pq-green: #10b981;
      --pq-green-bright: #34d399;
      --pq-purple: #a855f7;
      --pq-rose: #f43f5e;
      --pq-radius: 14px;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background: var(--pq-bg);
      color: var(--pq-text);
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }
    a { color: inherit; }
    button:focus-visible, a:focus-visible, input:focus-visible, select:focus-visible {
      outline: 2px solid var(--pq-cyan);
      outline-offset: 2px;
    }

    /* Live Studio Health Strip */
    .pq-health-strip {
      background: #060911;
      border-bottom: 1px solid var(--pq-border);
      padding: 8px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 0.78rem;
    }
    .pq-health-links {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }
    .pq-svc-pill {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 5px 11px;
      border-radius: 999px;
      background: var(--pq-panel);
      border: 1px solid var(--pq-border);
      text-decoration: none;
      font-weight: 700;
      color: var(--pq-text);
      transition: border-color 0.15s, background 0.15s;
      min-height: 32px;
    }
    .pq-svc-pill:hover { border-color: var(--pq-cyan); background: var(--pq-card); }
    .pq-dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: #64748b;
      box-shadow: 0 0 0 2px rgba(100,116,139,0.25);
      flex-shrink: 0;
    }
    .pq-dot.online {
      background: var(--pq-green-bright);
      box-shadow: 0 0 8px rgba(52,211,153,0.75);
    }
    .pq-dot.offline {
      background: var(--pq-rose);
      box-shadow: 0 0 6px rgba(244,63,94,0.5);
    }
    .pq-health-meta {
      display: flex;
      align-items: center;
      gap: 10px;
      color: var(--pq-muted);
      font-weight: 600;
    }

    /* Sticky Header */
    .pq-header {
      position: sticky;
      top: 0;
      z-index: 60;
      background: rgba(8, 12, 20, 0.94);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--pq-border);
      padding: 12px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .pq-brand {
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 1.15rem;
      font-weight: 900;
      letter-spacing: -0.01em;
    }
    .pq-brand .hl { color: var(--pq-amber); }
    .pq-brand-sub {
      font-size: 0.76rem;
      color: var(--pq-muted);
      font-weight: 600;
    }
    .pq-printer-group {
      display: inline-flex;
      gap: 6px;
      background: var(--pq-panel);
      padding: 4px;
      border-radius: 10px;
      border: 1px solid var(--pq-border);
    }
    .pq-printer-btn {
      background: transparent;
      color: var(--pq-muted);
      border: 1px solid transparent;
      padding: 8px 13px;
      border-radius: 7px;
      font-size: 0.82rem;
      font-weight: 800;
      cursor: pointer;
      min-height: 38px;
    }
    .pq-printer-btn.active {
      background: var(--pq-cyan);
      color: #041320;
      border-color: var(--pq-cyan);
    }

    .pq-main {
      max-width: 1580px;
      margin: 0 auto;
      padding: 16px 18px 64px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    /* Window Selector Pills */
    .pq-window-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 9px;
      align-items: stretch;
    }
    .pq-win-pill {
      flex: 1 1 165px;
      min-height: 52px;
      background: var(--pq-panel);
      color: var(--pq-text);
      border: 1px solid var(--pq-border);
      border-radius: 12px;
      padding: 10px 14px;
      cursor: pointer;
      text-align: left;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 2px;
      transition: transform 0.12s, border-color 0.15s, background 0.15s;
    }
    .pq-win-pill:hover { border-color: var(--pq-cyan); transform: translateY(-1px); }
    .pq-win-pill.active {
      background: linear-gradient(135deg, rgba(245,158,11,0.20), rgba(56,189,248,0.16));
      border-color: var(--pq-amber);
      box-shadow: 0 0 0 1px var(--pq-amber);
    }
    .pq-win-pill .pw-title { font-size: 0.94rem; font-weight: 900; }
    .pq-win-pill .pw-sub { font-size: 0.72rem; color: var(--pq-muted); font-weight: 600; }
    .pq-win-pill.fast-win.active {
      background: linear-gradient(135deg, rgba(16,185,129,0.22), rgba(56,189,248,0.14));
      border-color: var(--pq-green);
      box-shadow: 0 0 0 1px var(--pq-green);
    }

    /* Loaded 4-Slot AMS Spool Bar */
    .pq-ams-bar {
      background: var(--pq-panel);
      border: 1px solid var(--pq-border);
      border-radius: var(--pq-radius);
      padding: 12px 15px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .pq-ams-title {
      font-size: 0.82rem;
      font-weight: 800;
      color: var(--pq-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .pq-spool-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      flex: 1;
    }
    .pq-spool-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--pq-card);
      color: var(--pq-text);
      border: 1px solid var(--pq-border);
      border-radius: 999px;
      padding: 8px 13px;
      min-height: 44px;
      font-size: 0.82rem;
      font-weight: 700;
      cursor: pointer;
      transition: border-color 0.14s, background 0.14s;
    }
    .pq-spool-chip:hover { border-color: var(--pq-amber); background: var(--pq-card-hi); }
    .pq-swatch {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      border: 1.5px solid rgba(255,255,255,0.45);
      flex-shrink: 0;
    }
    .pq-slot-num {
      font-size: 0.7rem;
      font-weight: 900;
      color: var(--pq-amber);
      background: rgba(245,158,11,0.14);
      padding: 2px 6px;
      border-radius: 999px;
    }

    /* Active Jobs Banner */
    .pq-active-strip {
      background: linear-gradient(90deg, rgba(16,185,129,0.14), rgba(56,189,248,0.10));
      border: 1px solid rgba(16,185,129,0.5);
      border-radius: var(--pq-radius);
      padding: 12px 16px;
      display: none;
      flex-direction: column;
      gap: 8px;
    }
    .pq-active-strip.has-jobs { display: flex; }
    .pq-active-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    /* Section Header */
    .pq-sec-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .pq-sec-head h2 {
      margin: 0;
      font-size: 1.05rem;
      font-weight: 900;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .pq-sec-sub {
      font-size: 0.8rem;
      color: var(--pq-muted);
      font-weight: 600;
    }

    /* Decision Cards Grid */
    .pq-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 16px;
    }
    .pq-card {
      background: var(--pq-card);
      border: 1px solid var(--pq-border);
      border-radius: var(--pq-radius);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: border-color 0.15s, box-shadow 0.15s;
    }
    .pq-card.zero-swap {
      border-color: rgba(16,185,129,0.75);
      box-shadow: 0 0 0 1px rgba(16,185,129,0.28), 0 10px 28px rgba(0,0,0,0.32);
    }
    .pq-thumb {
      height: 196px;
      background: radial-gradient(circle at 50% 45%, #162238, #070b14);
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }
    .pq-thumb img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }
    .pq-thumb-fallback {
      color: var(--pq-muted);
      font-size: 0.84rem;
      font-weight: 700;
      text-align: center;
      padding: 16px;
    }
    .pq-badges-top {
      position: absolute;
      top: 9px;
      left: 9px;
      right: 9px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 6px;
      pointer-events: none;
    }
    .pq-badge {
      padding: 4px 9px;
      border-radius: 7px;
      font-size: 0.72rem;
      font-weight: 800;
      background: rgba(8, 12, 20, 0.90);
      border: 1px solid var(--pq-border);
      color: var(--pq-text);
      white-space: nowrap;
    }
    .pq-badge.zero {
      background: rgba(5, 46, 32, 0.94);
      border-color: var(--pq-green-bright);
      color: #6ee7b7;
    }
    .pq-badge.swap {
      background: rgba(48, 28, 5, 0.92);
      border-color: var(--pq-amber);
      color: #fde68a;
    }
    .pq-badge.rank {
      background: rgba(14, 34, 56, 0.94);
      border-color: var(--pq-cyan);
      color: #7dd3fc;
    }

    .pq-body {
      padding: 14px 15px 15px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      flex: 1;
    }
    .pq-title-row {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
    }
    .pq-card-title {
      margin: 0;
      font-size: 1rem;
      font-weight: 800;
      line-height: 1.3;
    }
    .pq-roi-btn {
      flex-shrink: 0;
      background: rgba(245,158,11,0.14);
      border: 1px solid rgba(245,158,11,0.55);
      color: #fde68a;
      border-radius: 8px;
      padding: 5px 9px;
      font-size: 0.76rem;
      font-weight: 900;
      cursor: pointer;
      min-height: 34px;
    }
    .pq-roi-btn:hover { background: rgba(245,158,11,0.26); }
    .pq-roi-popover {
      display: none;
      background: #0b1220;
      border: 1px solid var(--pq-amber);
      border-radius: 9px;
      padding: 10px 11px;
      font-size: 0.77rem;
      line-height: 1.45;
      color: var(--pq-text);
    }
    .pq-roi-popover.open { display: block; }
    .pq-roi-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 4px 10px;
      margin-bottom: 6px;
      font-weight: 700;
      color: #cbd5e1;
    }

    /* Prominent Clock & Filament Metrics */
    .pq-clock-box {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      background: rgba(0,0,0,0.28);
      border: 1px solid rgba(255,255,255,0.06);
      border-radius: 10px;
      padding: 9px 10px;
    }
    .pq-metric-lbl {
      font-size: 0.67rem;
      text-transform: uppercase;
      color: var(--pq-muted);
      font-weight: 700;
      letter-spacing: 0.03em;
    }
    .pq-metric-val {
      font-size: 0.92rem;
      font-weight: 900;
      color: var(--pq-text);
      margin-top: 2px;
    }
    .pq-metric-val.finish { color: var(--pq-cyan); }

    .pq-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 0.74rem;
    }
    .pq-chip {
      padding: 3px 8px;
      border-radius: 6px;
      background: rgba(255,255,255,0.06);
      color: #cbd5e1;
      font-weight: 700;
    }
    .pq-chip.p2s { background: rgba(56,189,248,0.16); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.35); }
    .pq-chip.a1m { background: rgba(16,185,129,0.16); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.35); }
    .pq-chip.no-fit { background: rgba(148,163,184,0.10); color: #64748b; text-decoration: line-through; }
    .pq-chip.spool { display: inline-flex; align-items: center; gap: 5px; }

    .pq-swap-note {
      font-size: 0.77rem;
      color: var(--pq-muted);
      background: rgba(255,255,255,0.03);
      border-left: 3px solid var(--pq-amber);
      padding: 6px 9px;
      border-radius: 0 6px 6px 0;
    }
    .pq-swap-note.zero { border-left-color: var(--pq-green); color: #a7f3d0; }

    /* Action Buttons (>= 44px touch targets) */
    .pq-actions {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
      margin-top: auto;
      padding-top: 4px;
    }
    .pq-btn {
      min-height: 44px;
      padding: 9px 11px;
      border-radius: 9px;
      border: 1px solid var(--pq-border);
      background: var(--pq-panel);
      color: var(--pq-text);
      font-size: 0.8rem;
      font-weight: 800;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      transition: border-color 0.14s, background 0.14s, transform 0.1s;
    }
    .pq-btn:hover { border-color: var(--pq-cyan); background: var(--pq-card-hi); }
    .pq-btn:active { transform: scale(0.98); }
    .pq-btn.primary { background: var(--pq-cyan); color: #041320; border-color: var(--pq-cyan); }
    .pq-btn.primary:hover { background: #7dd3fc; }
    .pq-btn.amber { background: var(--pq-amber); color: #1a0f02; border-color: var(--pq-amber); }
    .pq-btn.green { background: var(--pq-green); color: #031d13; border-color: var(--pq-green); }
    .pq-btn.ghost { color: var(--pq-muted); }

    .pq-weekend-summary {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 10px;
      background: var(--pq-panel);
      border: 1px solid var(--pq-border);
      border-radius: var(--pq-radius);
      padding: 14px;
    }
    .pq-kpi-num { font-size: 1.4rem; font-weight: 900; color: var(--pq-amber); }
    .pq-kpi-lbl { font-size: 0.74rem; color: var(--pq-muted); font-weight: 700; }

    /* Modals */
    .pq-modal-bg {
      position: fixed;
      inset: 0;
      background: rgba(4, 7, 15, 0.80);
      backdrop-filter: blur(4px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 250;
    }
    .pq-modal-bg.open { display: flex; }
    .pq-modal {
      background: var(--pq-panel);
      border: 1px solid var(--pq-border);
      border-radius: 16px;
      width: min(540px, 100%);
      max-height: 90vh;
      overflow-y: auto;
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      box-shadow: 0 22px 60px rgba(0,0,0,0.7);
    }
    .pq-modal-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--pq-border);
      padding-bottom: 10px;
    }
    .pq-modal-head h3 { margin: 0; font-size: 1.02rem; }
    .pq-field label {
      display: block;
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--pq-muted);
      margin-bottom: 5px;
    }
    .pq-input {
      width: 100%;
      min-height: 44px;
      background: var(--pq-bg);
      color: var(--pq-text);
      border: 1px solid var(--pq-border);
      border-radius: 9px;
      padding: 9px 12px;
      font-size: 0.9rem;
    }
    .pq-preset-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
    }
    .pq-preset-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 38px;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--pq-border);
      background: var(--pq-card);
      color: var(--pq-text);
      font-size: 0.77rem;
      font-weight: 700;
      cursor: pointer;
    }
    .pq-preset-btn:hover { border-color: var(--pq-amber); }

    .pq-toast {
      position: fixed;
      bottom: 20px;
      right: 20px;
      max-width: min(420px, calc(100vw - 32px));
      background: #0d172a;
      color: var(--pq-cyan);
      border: 1px solid var(--pq-cyan);
      border-radius: 11px;
      padding: 12px 16px;
      font-size: 0.85rem;
      font-weight: 700;
      display: none;
      z-index: 300;
      box-shadow: 0 12px 30px rgba(0,0,0,0.55);
    }

    body.pq-embedded .pq-header { position: static; }

    /* Mobile-First Responsive Breakpoints */
    @media (max-width: 720px) {
      .pq-header { padding: 10px 12px; }
      .pq-main { padding: 12px 12px 72px; }
      .pq-grid { grid-template-columns: 1fr; }
      .pq-win-pill { flex: 1 1 calc(50% - 6px); min-height: 50px; }
      .pq-actions { grid-template-columns: 1fr 1fr; }
      .pq-clock-box { grid-template-columns: repeat(3, 1fr); }
    }
  </style>
</head>
<body>
  <!-- Live Studio Health Strip -->
  <div class="pq-health-strip" role="region" aria-label="Studio Services Health">
    <div class="pq-health-links" id="pqHealthLinks">
      <a class="pq-svc-pill" href="http://127.0.0.1:5055" target="_blank" rel="noopener" data-svc="command_center">
        <span class="pq-dot" aria-hidden="true"></span><span>Command Center :5055</span>
      </a>
      <a class="pq-svc-pill" href="http://127.0.0.1:5056" target="_blank" rel="noopener" data-svc="armor_forge">
        <span class="pq-dot" aria-hidden="true"></span><span>Armor Forge :5056</span>
      </a>
      <a class="pq-svc-pill" href="http://127.0.0.1:5050" target="_blank" rel="noopener" data-svc="gem_image_studio">
        <span class="pq-dot" aria-hidden="true"></span><span>Gem Image Studio :5050</span>
      </a>
    </div>
    <div class="pq-health-meta">
      <span id="pqCalBadge">Calibration: 0 prints</span>
      <span id="pqGuardrailBadge">Exclusive: OFF · Public Queue</span>
    </div>
  </div>

  <!-- Cockpit Header -->
  <header class="pq-header">
    <div>
      <div class="pq-brand">
        <span>🔥 @CosplayDad3D <span class="hl">Zero-Idle Printer Cockpit</span></span>
      </div>
      <div class="pq-brand-sub" id="pqWindowSummary">Pick your time window — hit Print in 1 tap with minimal AMS swaps.</div>
    </div>
    <div class="pq-printer-group" role="group" aria-label="Target Printer">
      <button type="button" class="pq-printer-btn active" data-printer="p2s" aria-pressed="true">Bambu P2S</button>
      <button type="button" class="pq-printer-btn" data-printer="a1m" aria-pressed="false">A1 Mini</button>
      <button type="button" class="pq-printer-btn" data-printer="all" aria-pressed="false">Both</button>
    </div>
  </header>

  <main class="pq-main">
    <!-- Big Tap-Friendly Time Window Pills -->
    <nav class="pq-window-bar" id="pqWindowBar" role="tablist" aria-label="Print Time Window">
      <button type="button" class="pq-win-pill" role="tab" aria-selected="false" tabindex="-1" data-window="quick">
        <span class="pw-title">⚡ 1–2h Quick</span>
        <span class="pw-sub">Fast test &amp; pre-bedtime</span>
      </button>
      <button type="button" class="pq-win-pill active" role="tab" aria-selected="true" tabindex="0" data-window="daytime">
        <span class="pw-title">☀️ 3–6h Daytime</span>
        <span class="pw-sub">Finishes before evening</span>
      </button>
      <button type="button" class="pq-win-pill" role="tab" aria-selected="false" tabindex="-1" data-window="overnight">
        <span class="pw-title">🌙 Overnight (8–14h)</span>
        <span class="pw-sub">Wake up to finished hero</span>
      </button>
      <button type="button" class="pq-win-pill" role="tab" aria-selected="false" tabindex="-1" data-window="weekend">
        <span class="pw-title">🗓️ Weekend Batch</span>
        <span class="pw-sub">DP + Belady low-swap queue</span>
      </button>
      <button type="button" class="pq-win-pill fast-win" role="tab" aria-selected="false" tabindex="-1" data-window="already_printed" id="pqFastWinTab">
        <span class="pw-title" id="pqFastWinTabTitle">🚀 Already Printed (0)</span>
        <span class="pw-sub">Zero print hours to LIVE</span>
      </button>
    </nav>

    <!-- Loaded 4-Slot AMS Spools Bar -->
    <section class="pq-ams-bar" aria-label="Loaded 4-Slot AMS Spools">
      <div class="pq-ams-title" id="pqAmsLabel">Loaded 4-Slot AMS (P2S)</div>
      <div class="pq-spool-chips" id="pqSpoolChips"></div>
      <button type="button" class="pq-btn" id="pqRefreshBtn" aria-label="Refresh Queue">↻ Refresh</button>
    </section>

    <!-- Active Printing Jobs Strip -->
    <section class="pq-active-strip" id="pqActiveStrip" aria-label="Active Printing Jobs"></section>

    <!-- Primary Decision Cards Section -->
    <section aria-labelledby="pqPrimaryHeading">
      <div class="pq-sec-head">
        <h2 id="pqPrimaryHeading">🎯 Top Next Prints</h2>
        <span class="pq-sec-sub" id="pqPrimaryMeta">Loading catalog...</span>
      </div>
      <div id="pqWeekendMeta" style="margin-top:10px;display:none;"></div>
      <div class="pq-grid" id="pqPrimaryGrid" style="margin-top:12px;"></div>
    </section>

    <!-- Secondary Already-Printed Fast Wins Shelf -->
    <section id="pqFastWinShelf" aria-labelledby="pqFastHeading">
      <div class="pq-sec-head">
        <h2 id="pqFastHeading">🚀 Already Printed — Zero-Print Fast Wins</h2>
        <span class="pq-sec-sub" id="pqFastMeta">Ship these first with 0 printer hours</span>
      </div>
      <div class="pq-grid" id="pqFastGrid" style="margin-top:12px;"></div>
    </section>
  </main>

  <!-- Modal: Edit Loaded AMS Spool Slot -->
  <div class="pq-modal-bg" id="pqSpoolModal" role="dialog" aria-modal="true" aria-labelledby="pqSpoolModalTitle">
    <div class="pq-modal">
      <div class="pq-modal-head">
        <h3 id="pqSpoolModalTitle">Edit AMS Slot</h3>
        <button type="button" class="pq-btn" data-close-modal="pqSpoolModal" aria-label="Close Spool Editor">✕</button>
      </div>
      <div class="pq-field">
        <label for="pqSpoolInput">Spool Material &amp; Color</label>
        <input type="text" id="pqSpoolInput" class="pq-input" placeholder="e.g. PLA Matte Black, PLA Silk Gold, PETG Clear" />
      </div>
      <div class="pq-field">
        <label>Quick Workshop Presets</label>
        <div class="pq-preset-grid" id="pqSpoolPresets"></div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button type="button" class="pq-btn" data-close-modal="pqSpoolModal">Cancel</button>
        <button type="button" class="pq-btn amber" id="pqSaveSpoolBtn">Save Slot &amp; Re-Rank</button>
      </div>
    </div>
  </div>

  <!-- Modal: Mark Printed + Log Fit Telemetry -->
  <div class="pq-modal-bg" id="pqDoneModal" role="dialog" aria-modal="true" aria-labelledby="pqDoneModalTitle">
    <div class="pq-modal">
      <div class="pq-modal-head">
        <h3 id="pqDoneModalTitle">Mark Printed &amp; Log Telemetry</h3>
        <button type="button" class="pq-btn" data-close-modal="pqDoneModal" aria-label="Close Log Modal">✕</button>
      </div>
      <div id="pqDoneModelSub" style="font-size:0.84rem;color:var(--pq-muted);font-weight:700;"></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
        <div class="pq-field">
          <label for="pqActualHours">Actual Print Hours (optional)</label>
          <input type="number" step="0.1" min="0" id="pqActualHours" class="pq-input" placeholder="e.g. 4.3" />
        </div>
        <div class="pq-field">
          <label for="pqActualGrams">Actual Grams (optional)</label>
          <input type="number" step="1" min="0" id="pqActualGrams" class="pq-input" placeholder="e.g. 115" />
        </div>
      </div>
      <div class="pq-field">
        <label for="pqFitNote">Fit &amp; Tolerance Note (auto-calibrates clearances!)</label>
        <input type="text" id="pqFitNote" class="pq-input" placeholder="e.g. Silk PLA peg +0.05mm tight, clean supports" />
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button type="button" class="pq-btn" data-close-modal="pqDoneModal">Cancel</button>
        <button type="button" class="pq-btn green" id="pqSubmitDoneBtn">✅ Log Printed &amp; Calibrate</button>
      </div>
    </div>
  </div>

  <div class="pq-toast" id="pqToast" role="status" aria-live="polite"></div>

  <script>
    (function () {
      "use strict";

      const PQ_STATE = {
        window: "daytime",
        printer: "p2s",
        data: null,
        editingSlotIndex: 0,
        doneTarget: null,
        _lastFocusedEl: null,
      };

      if (typeof window !== "undefined" && window.location && /embedded=1/.test(window.location.search || "")) {
        if (document.body && document.body.classList) {
          document.body.classList.add("pq-embedded");
        }
      }

      function escHtml(val) {
        return String(val ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }

      function showToast(msg) {
        const el = document.getElementById("pqToast");
        if (!el) return;
        el.textContent = String(msg || "");
        el.style.display = "block";
        clearTimeout(PQ_STATE._toastTimer);
        PQ_STATE._toastTimer = setTimeout(() => { el.style.display = "none"; }, 2800);
      }

      function openModal(id) {
        PQ_STATE._lastFocusedEl = document.activeElement || null;
        const el = document.getElementById(id);
        if (el) el.classList.add("open");
      }

      function closeModal(id) {
        const el = document.getElementById(id);
        if (el) el.classList.remove("open");
        if (PQ_STATE._lastFocusedEl && typeof PQ_STATE._lastFocusedEl.focus === "function") {
          PQ_STATE._lastFocusedEl.focus();
          PQ_STATE._lastFocusedEl = null;
        }
      }

      async function pollStudioHealth() {
        try {
          const resp = await fetch("/api/print-queue/studio-health");
          if (!resp.ok) return;
          const payload = await resp.json();
          const services = payload.services || [];
          for (const svc of services) {
            const pill = document.querySelector(`[data-svc="${svc.id}"]`);
            if (!pill) continue;
            const dot = pill.querySelector(".pq-dot");
            if (dot) {
              dot.classList.toggle("online", !!svc.online);
              dot.classList.toggle("offline", !svc.online);
            }
            pill.title = `${svc.name} (${svc.url}) — ${svc.online ? "Online" : "Offline"} (${svc.detail})`;
          }
        } catch (_err) {
          // Non-fatal background health poll
        }
      }

      async function loadRecommendations() {
        const params = new URLSearchParams({
          window: PQ_STATE.window,
          printer: PQ_STATE.printer,
          top: PQ_STATE.window === "already_printed" ? "25" : "5",
        });
        try {
          const resp = await fetch(`/api/print-queue/recommend?${params.toString()}`);
          const payload = await resp.json();
          if (!resp.ok) throw new Error(payload.error || `HTTP ${resp.status}`);
          PQ_STATE.data = payload;
          renderAll();
          return payload;
        } catch (err) {
          showToast(`Queue load failed: ${err.message}`);
          return null;
        }
      }

      async function postAction(body) {
        const resp = await fetch("/api/print-queue/action", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          throw new Error(data.error || `Action failed (HTTP ${resp.status})`);
        }
        return data;
      }

      function renderAll() {
        const d = PQ_STATE.data;
        if (!d) return;

        const winDesc = (d.window && d.window.description) || "";
        const sumEl = document.getElementById("pqWindowSummary");
        if (sumEl) sumEl.textContent = winDesc || "Zero-Idle Printer Queue ready.";

        const fwTotal = Number(d.fast_wins_total || (d.fast_wins || []).length || 0);
        const fwTitle = document.getElementById("pqFastWinTabTitle");
        if (fwTitle) fwTitle.textContent = `🚀 Already Printed (${fwTotal})`;

        const cal = d.calibration || {};
        const calBadge = document.getElementById("pqCalBadge");
        if (calBadge) {
          const n = Number(cal.sample_count || 0);
          const tr = Number(cal.global_time_ratio || 1.0).toFixed(2);
          calBadge.textContent = `Calibration: ${n} print${n === 1 ? "" : "s"} (${tr}x time)`;
        }

        renderSpoolBar(d);
        renderActiveJobs(d);
        renderPrimaryView(d);
        renderFastWinShelf(d);
      }

      function renderSpoolBar(d) {
        const ls = d.loaded_spools || {};
        const activePr = ls.active_printer || "p2s";
        const lbl = document.getElementById("pqAmsLabel");
        if (lbl) lbl.textContent = `Loaded 4-Slot AMS (${activePr.toUpperCase()})`;

        const chips = ls.active || [];
        const wrap = document.getElementById("pqSpoolChips");
        if (!wrap) return;
        wrap.innerHTML = chips.map((s, idx) => `
          <button type="button" class="pq-spool-chip" data-action="edit-spool" data-slot-idx="${idx}" aria-label="Edit AMS Slot ${idx + 1}: ${escHtml(s.label)}">
            <span class="pq-slot-num">S${idx + 1}</span>
            <span class="pq-swatch" style="background:${escHtml(s.hex || "#64748b")}"></span>
            <span>${escHtml(s.label)}</span>
          </button>
        `).join("");
      }

      function renderActiveJobs(d) {
        const strip = document.getElementById("pqActiveStrip");
        if (!strip) return;
        const jobs = d.active_jobs || [];
        strip.classList.toggle("has-jobs", jobs.length > 0);
        if (!jobs.length) {
          strip.innerHTML = "";
          return;
        }
        strip.innerHTML = jobs.map((j) => `
          <div class="pq-active-row">
            <div>
              <strong>🖨️ Printing on ${escHtml(String(j.printer_id || "").toUpperCase())}:</strong>
              <span>${escHtml(j.code)} · ${escHtml(j.title)}</span>
              <span style="color:var(--pq-muted);margin-left:8px;">
                ${j.eta_label ? `ETA ${escHtml(j.eta_label)}` : `Started ${escHtml(j.started_at)}`}
              </span>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="pq-btn green" data-action="open-done" data-model-id="${escHtml(j.model_id)}" data-printer-id="${escHtml(j.printer_id || "p2s")}" data-title="${escHtml(j.title)}" data-est-hours="${escHtml(j.est_hours || "")}" data-est-grams="${escHtml(j.est_grams || "")}">✅ Mark Printed + Log Fit</button>
              <button type="button" class="pq-btn ghost" data-action="cancel" data-model-id="${escHtml(j.model_id)}">Cancel</button>
            </div>
          </div>
        `).join("");
      }

      function renderDecisionCard(item, idx, mode) {
        const sp = item.spool_plan || {};
        const isZero = !!sp.zero_swap;
        const swaps = Number(sp.swaps_needed || 0);
        const roi = item.roi_breakdown || {};
        const popId = `roi-pop-${mode}-${idx}`;
        const thumbHtml = item.thumb_url
          ? `<img src="${escHtml(item.thumb_url)}" alt="${escHtml(item.title)}" loading="lazy" />`
          : `<div class="pq-thumb-fallback">${escHtml(item.code || item.model_id)}<br/>No preview image</div>`;

        const swapBadge = isZero
          ? `<span class="pq-badge zero">⚡ ZERO SWAP</span>`
          : `<span class="pq-badge swap">🔄 ${swaps} Swap${swaps === 1 ? "" : "s"}</span>`;

        const fitP2s = item.fits_p2s !== false
          ? `<span class="pq-chip p2s">✓ P2S 256mm</span>`
          : `<span class="pq-chip no-fit">P2S</span>`;
        const fitA1m = item.fits_a1_mini
          ? `<span class="pq-chip a1m">✓ A1 Mini 180mm</span>`
          : `<span class="pq-chip no-fit">A1 Mini</span>`;

        const filChips = (item.filaments || []).map((f) =>
          `<span class="pq-chip spool">${escHtml(f)}</span>`
        ).join("");

        const hoursVal = Number(item.job_hours || 0).toFixed(1);
        const gramsVal = Math.round(Number(item.est_grams || 0));
        const finishVal = item.finish_label || "—";
        const roiLabel = roi.roi_per_hour != null
          ? `ROI ${Number(roi.roi_per_hour).toFixed(1)}/h`
          : `Score ${Math.round(Number(item.roi_score || 0))}`;

        return `
        <article class="pq-card ${isZero ? "zero-swap" : ""}">
          <div class="pq-thumb">
            ${thumbHtml}
            <div class="pq-badges-top">
              <span class="pq-badge rank">#${escHtml(item.rank || item.seq || idx + 1)} · ${escHtml(item.code || item.model_id)}</span>
              ${swapBadge}
            </div>
          </div>
          <div class="pq-body">
            <div class="pq-title-row">
              <h3 class="pq-card-title">${escHtml(item.title)}</h3>
              <button type="button" class="pq-roi-btn" data-action="toggle-roi" data-target="${popId}" aria-expanded="false" aria-controls="${popId}" title="Show ROI Score Breakdown">
                ${escHtml(roiLabel)} ▾
              </button>
            </div>
            <div class="pq-roi-popover" id="${popId}" role="region" aria-label="ROI Score Breakdown">
              <div class="pq-roi-grid">
                <span>ROI Score: ${escHtml(roi.roi_score ?? item.roi_score)}</span>
                <span>Demand: ${escHtml(roi.demand_score != null ? roi.demand_score + "/100" : "Catalog")}</span>
                <span>Window Fill: ${escHtml(roi.window_fill_pct != null ? roi.window_fill_pct + "%" : "—")}</span>
                <span>IP Safety: ${escHtml(roi.ip_safety_factor != null ? roi.ip_safety_factor + "x" : "1.0x")}</span>
              </div>
              <div>${escHtml(roi.why_it_won || (item.reasons || []).join(" · ") || "Ranked for zero-idle bed utilization and minimal AMS swaps.")}</div>
            </div>
            <div class="pq-clock-box">
              <div>
                <div class="pq-metric-lbl">Print Time</div>
                <div class="pq-metric-val">${escHtml(hoursVal)}h</div>
              </div>
              <div>
                <div class="pq-metric-lbl">Expected Finish</div>
                <div class="pq-metric-val finish">${escHtml(finishVal)}</div>
              </div>
              <div>
                <div class="pq-metric-lbl">Filament</div>
                <div class="pq-metric-val">${escHtml(gramsVal)}g</div>
              </div>
            </div>
            <div class="pq-chips">
              ${fitP2s}
              ${fitA1m}
              ${item.plate_note ? `<span class="pq-chip">${escHtml(item.plate_note)}</span>` : ""}
              ${filChips}
            </div>
            <div class="pq-swap-note ${isZero ? "zero" : ""}">
              ${escHtml(sp.match_summary || "Ready for AMS")}
            </div>
            <div class="pq-actions">
              <button type="button" class="pq-btn primary" data-action="open-in-bambu" data-tmf-path="${escHtml(item.tmf_path || "")}" ${item.tmf_path ? "" : "disabled"}>📂 Open .3mf</button>
              <button type="button" class="pq-btn amber" data-action="start" data-model-id="${escHtml(item.model_id)}" data-printer-id="${escHtml(item.printer_id || PQ_STATE.printer)}" data-est-hours="${escHtml(item.job_hours || "")}" data-est-grams="${escHtml(item.est_grams || "")}" data-material="${escHtml(item.material_family || "PLA")}">▶ Start Printing</button>
              <button type="button" class="pq-btn green" data-action="open-done" data-model-id="${escHtml(item.model_id)}" data-printer-id="${escHtml(item.printer_id || PQ_STATE.printer)}" data-title="${escHtml(item.title)}" data-est-hours="${escHtml(item.job_hours || "")}" data-est-grams="${escHtml(item.est_grams || "")}">✅ Mark Printed + Log Fit</button>
              <div style="display:grid;grid-template-columns:1fr auto;gap:6px;">
                <button type="button" class="pq-btn ghost" data-action="snooze" data-model-id="${escHtml(item.model_id)}">💤 Snooze 7d</button>
                <button type="button" class="pq-btn ghost" data-action="skip" data-model-id="${escHtml(item.model_id)}" aria-label="Skip ${escHtml(item.title)}" title="Skip from queue">⏭</button>
              </div>
            </div>
          </div>
        </article>`;
      }

      function renderFastWinCard(fw, idx) {
        const thumbHtml = fw.thumb_url
          ? `<img src="${escHtml(fw.thumb_url)}" alt="${escHtml(fw.title)}" loading="lazy" />`
          : `<div class="pq-thumb-fallback">${escHtml(fw.code)}<br/>No preview image</div>`;
        const stageLbl = fw.stage === "ready_to_upload" ? "🚀 Upload Ready" : "🎯 Has Real Photos";
        return `
        <article class="pq-card zero-swap">
          <div class="pq-thumb">
            ${thumbHtml}
            <div class="pq-badges-top">
              <span class="pq-badge rank">#${escHtml(fw.rank || idx + 1)} · ${escHtml(fw.code)}</span>
              <span class="pq-badge zero">${escHtml(stageLbl)}</span>
            </div>
          </div>
          <div class="pq-body">
            <h3 class="pq-card-title">${escHtml(fw.title)}</h3>
            <div class="pq-chips">
              <span class="pq-chip a1m">⏱ ~${escHtml(fw.est_minutes_to_live || 15)} min to LIVE</span>
              <span class="pq-chip">📸 ${escHtml(fw.real_photos || 0)} Real Photos</span>
              <span class="pq-chip">📦 ${escHtml(fw.profiles_3mf || 0)} .3MF</span>
            </div>
            <div class="pq-swap-note zero">${escHtml(fw.next_action || fw.why_it_won || "Already printed — publish now!")}</div>
            <div class="pq-actions">
              <button type="button" class="pq-btn primary" data-action="open-in-bambu" data-tmf-path="${escHtml(fw.tmf_path || "")}" ${fw.tmf_path ? "" : "disabled"}>📂 Open .3mf</button>
              <button type="button" class="pq-btn ghost" data-action="snooze" data-model-id="${escHtml(fw.model_id)}">💤 Snooze 7d</button>
            </div>
          </div>
        </article>`;
      }

      function renderPrimaryView(d) {
        const head = document.getElementById("pqPrimaryHeading");
        const meta = document.getElementById("pqPrimaryMeta");
        const grid = document.getElementById("pqPrimaryGrid");
        const wkMeta = document.getElementById("pqWeekendMeta");
        if (!grid) return;

        if (PQ_STATE.window === "already_printed") {
          if (wkMeta) wkMeta.style.display = "none";
          if (head) head.textContent = `🚀 Already Printed — Zero-Print Fast Wins (${d.fast_wins_total || 0})`;
          if (meta) meta.textContent = "0 printer hours required — upload these to MakerWorld (Exclusive = OFF)!";
          const fws = d.fast_wins || [];
          grid.innerHTML = fws.length
            ? fws.map((fw, i) => renderFastWinCard(fw, i)).join("")
            : `<div style="color:var(--pq-muted);padding:16px;">All printed models are live or snoozed!</div>`;
          return;
        }

        if (PQ_STATE.window === "weekend" && d.weekend_schedule) {
          const wk = d.weekend_schedule;
          if (head) head.textContent = `🗓️ Weekend Batch Queue (${wk.horizon_hours}h Horizon)`;
          if (meta) meta.textContent = `Policy: ${wk.eviction_policy} · ${wk.slots.length} sequenced prints`;
          if (wkMeta) {
            wkMeta.style.display = "block";
            wkMeta.innerHTML = `
              <div class="pq-weekend-summary">
                <div><div class="pq-kpi-num">${escHtml(wk.utilization_pct)}%</div><div class="pq-kpi-lbl">Bed Utilization</div></div>
                <div><div class="pq-kpi-num">${escHtml(wk.total_print_hours)}h</div><div class="pq-kpi-lbl">Scheduled Print Hours</div></div>
                <div><div class="pq-kpi-num">${escHtml(wk.total_spool_swaps)}</div><div class="pq-kpi-lbl">Total AMS Swaps</div></div>
                <div><div class="pq-kpi-num">${escHtml(wk.zero_swap_jobs)}/${escHtml(wk.slots.length)}</div><div class="pq-kpi-lbl">Zero-Swap Jobs</div></div>
                <div><div class="pq-kpi-num">${escHtml(Math.round(wk.total_grams || 0))}g</div><div class="pq-kpi-lbl">Total Filament</div></div>
              </div>`;
          }
          grid.innerHTML = wk.slots.length
            ? wk.slots.map((sl, i) => renderDecisionCard(sl, i, "wk")).join("")
            : `<div style="color:var(--pq-muted);padding:16px;">No eligible models fit this weekend horizon.</div>`;
          return;
        }

        if (wkMeta) wkMeta.style.display = "none";
        const recs = d.recommendations || [];
        if (head) head.textContent = `🎯 Top ${recs.length} Next Prints — ${(d.window && d.window.name || PQ_STATE.window).toUpperCase()}`;
        if (meta) meta.textContent = `${(d.counts && d.counts.eligible) || 0} eligible models for ${PQ_STATE.printer.toUpperCase()}`;
        grid.innerHTML = recs.length
          ? recs.map((r, i) => renderDecisionCard(r, i, "rec")).join("")
          : `<div style="color:var(--pq-muted);padding:16px;">No eligible prints fit this window &amp; printer. Try Daytime or Overnight!</div>`;
      }

      function renderFastWinShelf(d) {
        const shelf = document.getElementById("pqFastWinShelf");
        const grid = document.getElementById("pqFastGrid");
        if (!shelf || !grid) return;
        if (PQ_STATE.window === "already_printed") {
          shelf.style.display = "none";
          return;
        }
        shelf.style.display = "block";
        const fws = (d.fast_wins || []).slice(0, 5);
        grid.innerHTML = fws.length
          ? fws.map((fw, i) => renderFastWinCard(fw, i)).join("")
          : `<div style="color:var(--pq-muted);padding:12px;">No pending already-printed fast wins.</div>`;
      }

      function selectWindow(winKey) {
        PQ_STATE.window = winKey;
        document.querySelectorAll("[data-window]").forEach((b) => {
          const active = b.dataset.window === winKey;
          b.classList.toggle("active", active);
          b.setAttribute("aria-selected", active ? "true" : "false");
          b.setAttribute("tabindex", active ? "0" : "-1");
        });
        return loadRecommendations();
      }

      function openSpoolEditor(slotIdx) {
        const ls = (PQ_STATE.data && PQ_STATE.data.loaded_spools) || {};
        const active = ls.active || [];
        const presets = ls.presets || [];
        PQ_STATE.editingSlotIndex = slotIdx;

        const titleEl = document.getElementById("pqSpoolModalTitle");
        if (titleEl) titleEl.textContent = `Edit AMS Slot ${slotIdx + 1} (${(ls.active_printer || "p2s").toUpperCase()})`;
        const inp = document.getElementById("pqSpoolInput");
        if (inp) inp.value = (active[slotIdx] && active[slotIdx].label) || "";
        const pre = document.getElementById("pqSpoolPresets");
        if (pre) {
          pre.innerHTML = presets.map((p) => `
            <button type="button" class="pq-preset-btn" data-preset-spool="${escHtml(p.label)}">
              <span class="pq-swatch" style="background:${escHtml(p.hex)}"></span>
              <span>${escHtml(p.label)}</span>
            </button>
          `).join("");
        }
        openModal("pqSpoolModal");
        if (inp && typeof inp.focus === "function") setTimeout(() => inp.focus(), 20);
      }

      async function saveSpoolEdit() {
        const ls = (PQ_STATE.data && PQ_STATE.data.loaded_spools) || {};
        const active = (ls.active || []).map((s) => s.label);
        const inp = document.getElementById("pqSpoolInput");
        const val = ((inp && inp.value) || "").trim();
        if (!val) {
          showToast("Enter a filament label first.");
          return;
        }
        while (active.length <= PQ_STATE.editingSlotIndex) active.push("PLA Matte Black");
        active[PQ_STATE.editingSlotIndex] = val;
        try {
          await postAction({
            action: "set-spools",
            printer_id: ls.active_printer || "p2s",
            spools: active,
          });
          closeModal("pqSpoolModal");
          showToast(`Updated Slot ${PQ_STATE.editingSlotIndex + 1} -> ${val}`);
          await loadRecommendations();
        } catch (err) {
          showToast(err.message);
        }
      }

      function openDoneModal(btn) {
        PQ_STATE.doneTarget = {
          model_id: btn.dataset.modelId,
          printer_id: btn.dataset.printerId || "p2s",
          est_hours: btn.dataset.estHours || "",
          est_grams: btn.dataset.estGrams || "",
        };
        const sub = document.getElementById("pqDoneModelSub");
        if (sub) sub.textContent = `${btn.dataset.modelId} — ${btn.dataset.title || ""}`;
        const ah = document.getElementById("pqActualHours");
        const ag = document.getElementById("pqActualGrams");
        const fn = document.getElementById("pqFitNote");
        if (ah) ah.value = btn.dataset.estHours || "";
        if (ag) ag.value = btn.dataset.estGrams || "";
        if (fn) fn.value = "";
        openModal("pqDoneModal");
        if (fn && typeof fn.focus === "function") setTimeout(() => fn.focus(), 20);
      }

      async function submitDoneModal() {
        if (!PQ_STATE.doneTarget) return;
        const body = {
          action: "done",
          model_id: PQ_STATE.doneTarget.model_id,
          printer_id: PQ_STATE.doneTarget.printer_id,
          actual_hours: (document.getElementById("pqActualHours") || {}).value || "",
          actual_grams: (document.getElementById("pqActualGrams") || {}).value || "",
          est_hours: PQ_STATE.doneTarget.est_hours,
          est_grams: PQ_STATE.doneTarget.est_grams,
          fit_note: (document.getElementById("pqFitNote") || {}).value || "",
        };
        try {
          await postAction(body);
          closeModal("pqDoneModal");
          showToast(`Logged printed & updated calibration for ${PQ_STATE.doneTarget.model_id}!`);
          await loadRecommendations();
        } catch (err) {
          showToast(err.message);
        }
      }

      // Delegated Event Wiring (Zero Inline onclick XSS Surface!)
      document.addEventListener("click", async (ev) => {
        const winBtn = ev.target && ev.target.closest ? ev.target.closest("[data-window]") : null;
        if (winBtn) {
          await selectWindow(winBtn.dataset.window);
          return;
        }

        const prBtn = ev.target && ev.target.closest ? ev.target.closest("[data-printer]") : null;
        if (prBtn) {
          PQ_STATE.printer = prBtn.dataset.printer;
          document.querySelectorAll("[data-printer]").forEach((b) => {
            const active = b === prBtn;
            b.classList.toggle("active", active);
            b.setAttribute("aria-pressed", active ? "true" : "false");
          });
          await loadRecommendations();
          return;
        }

        const closeBtn = ev.target && ev.target.closest ? ev.target.closest("[data-close-modal]") : null;
        if (closeBtn) {
          closeModal(closeBtn.dataset.closeModal);
          return;
        }

        const presetBtn = ev.target && ev.target.closest ? ev.target.closest("[data-preset-spool]") : null;
        if (presetBtn) {
          const inp = document.getElementById("pqSpoolInput");
          if (inp) inp.value = presetBtn.dataset.presetSpool;
          return;
        }

        const actBtn = ev.target && ev.target.closest ? ev.target.closest("[data-action]") : null;
        if (!actBtn) return;
        const act = actBtn.dataset.action;

        if (act === "toggle-roi") {
          const pop = document.getElementById(actBtn.dataset.target);
          if (pop) {
            const isOpen = pop.classList.toggle("open");
            actBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
          }
          return;
        }

        if (act === "edit-spool") {
          openSpoolEditor(Number(actBtn.dataset.slotIdx || 0));
          return;
        }

        if (act === "open-done") {
          openDoneModal(actBtn);
          return;
        }

        try {
          if (act === "open-in-bambu") {
            const res = await postAction({ action: "open-in-bambu", tmf_path: actBtn.dataset.tmfPath });
            showToast(`Opened ${res.file_name} in Bambu Studio`);
          } else if (act === "start") {
            await postAction({
              action: "start",
              model_id: actBtn.dataset.modelId,
              printer_id: actBtn.dataset.printerId === "all" ? "p2s" : actBtn.dataset.printerId,
              est_hours: Number(actBtn.dataset.estHours || 0),
              est_grams: Number(actBtn.dataset.estGrams || 0),
              material: actBtn.dataset.material || "PLA",
            });
            showToast(`Started printing ${actBtn.dataset.modelId}!`);
            await loadRecommendations();
          } else if (act === "snooze") {
            await postAction({ action: "snooze", model_id: actBtn.dataset.modelId, days: 7 });
            showToast(`Snoozed ${actBtn.dataset.modelId} for 7 days`);
            await loadRecommendations();
          } else if (act === "skip") {
            await postAction({ action: "skip", model_id: actBtn.dataset.modelId, reason: "Skipped from Cockpit UI" });
            showToast(`Skipped ${actBtn.dataset.modelId}`);
            await loadRecommendations();
          } else if (act === "cancel") {
            await postAction({ action: "cancel", model_id: actBtn.dataset.modelId });
            showToast(`Cancelled active print ${actBtn.dataset.modelId}`);
            await loadRecommendations();
          }
        } catch (err) {
          showToast(err.message);
        }
      });

      const saveSpoolBtn = document.getElementById("pqSaveSpoolBtn");
      if (saveSpoolBtn) saveSpoolBtn.addEventListener("click", saveSpoolEdit);
      const submitDoneBtn = document.getElementById("pqSubmitDoneBtn");
      if (submitDoneBtn) submitDoneBtn.addEventListener("click", submitDoneModal);
      const refreshBtn = document.getElementById("pqRefreshBtn");
      if (refreshBtn) {
        refreshBtn.addEventListener("click", () => {
          pollStudioHealth();
          loadRecommendations();
        });
      }

      // WAI-ARIA Keyboard Tablist Arrow Navigation + Modal Escape & Focus Return
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          closeModal("pqSpoolModal");
          closeModal("pqDoneModal");
          return;
        }
        if (e.key === "ArrowRight" || e.key === "ArrowLeft" || e.key === "Home" || e.key === "End") {
          const tab = e.target && e.target.closest ? e.target.closest('[role="tab"][data-window]') : null;
          if (!tab) return;
          const tabs = Array.from(document.querySelectorAll('[role="tab"][data-window]'));
          const idx = tabs.indexOf(tab);
          if (idx < 0 || !tabs.length) return;
          let nextIdx = idx;
          if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
          else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
          else if (e.key === "Home") nextIdx = 0;
          else if (e.key === "End") nextIdx = tabs.length - 1;
          e.preventDefault();
          const nextTab = tabs[nextIdx];
          if (typeof nextTab.focus === "function") nextTab.focus();
          selectWindow(nextTab.dataset.window);
        }
      });

      window.PQ_COCKPIT = {
        state: PQ_STATE,
        escHtml,
        selectWindow,
        loadRecommendations,
        pollStudioHealth,
        openSpoolEditor,
        saveSpoolEdit,
        openDoneModal,
        submitDoneModal,
        renderDecisionCard,
      };
      pollStudioHealth();
      loadRecommendations();
      if (typeof setInterval === "function" && !window.__PQ_TEST_MODE__) {
        setInterval(pollStudioHealth, 15000);
      }
    })();
  </script>
</body>
</html>
"""


def create_print_queue_blueprint(
    adapter: Optional[QueueEngineAdapter] = None,
    *,
    health_prober: Optional[Callable[[Dict[str, Any], float], Dict[str, Any]]] = None,
    self_port: int = 5055,
    blueprint_name: str = "print_queue_cockpit",
) -> Blueprint:
    """
    Create a self-contained Flask Blueprint for the Zero-Idle Printer Cockpit UI & API.
    Safe to mount directly onto `cosplaydad/ops/command_center.py` (`app.register_blueprint(bp)`)
    with zero route conflicts against existing Command Center endpoints.
    """
    engine = adapter or QueueEngineAdapter()
    bp = Blueprint(blueprint_name, __name__)

    @bp.route("/print-queue", methods=["GET"])
    def print_queue_page():
        return Response(COCKPIT_HTML, mimetype="text/html")

    @bp.route("/api/print-queue/health", methods=["GET"])
    def api_print_queue_health():
        return jsonify(
            {
                "ok": True,
                "service": "print_queue_cockpit",
                "schema_version": ADAPTER_SCHEMA_VERSION,
                "port": self_port,
            }
        )

    @bp.route("/api/print-queue/studio-health", methods=["GET"])
    def api_studio_health():
        payload = probe_studio_health(self_port=self_port, prober=health_prober)
        return jsonify(payload)

    @bp.route("/api/print-queue/recommend", methods=["GET"])
    def api_print_queue_recommend():
        window = request.args.get("window", "daytime")
        printer = request.args.get("printer", "p2s")
        spools_raw = request.args.get("spools", "").strip()
        spools_list = [s.strip() for s in spools_raw.split(",") if s.strip()] if spools_raw else None

        try:
            top = int(request.args.get("top", "5"))
        except ValueError:
            return jsonify({"ok": False, "error": "Invalid 'top' integer parameter."}), 400

        try:
            horizon_hours = float(request.args.get("horizon_hours", "36.0"))
        except ValueError:
            return jsonify({"ok": False, "error": "Invalid 'horizon_hours' parameter."}), 400

        max_hours_raw = request.args.get("max_hours", "").strip()
        max_hours: Optional[float] = None
        if max_hours_raw:
            try:
                max_hours = float(max_hours_raw)
            except ValueError:
                return jsonify({"ok": False, "error": "Invalid 'max_hours' parameter."}), 400

        finish_by = request.args.get("finish_by", "").strip() or None
        whole_kit = str(request.args.get("whole_kit", "")).strip().lower() in ("1", "true", "yes")
        force_refresh = str(request.args.get("refresh", "")).strip().lower() in ("1", "true", "yes")
        inc_vc = str(request.args.get("include_velvetcaliper", "")).strip().lower() in ("1", "true", "yes")

        try:
            payload = engine.recommend(
                window=window,
                printer=printer,
                spools_override=spools_list,
                top=top,
                horizon_hours=horizon_hours,
                max_hours=max_hours,
                finish_by=finish_by,
                whole_kit=whole_kit,
                include_velvetcaliper=inc_vc,
                force_refresh=force_refresh,
            )
            return jsonify(payload), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @bp.route("/api/print-queue/action", methods=["POST"])
    def api_print_queue_action():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "Expected JSON request body."}), 400
        dry_launch = bool(current_app.testing or data.get("dry_run", False))
        resp, status = engine.perform_action(data, dry_run_launch=dry_launch)
        return jsonify(resp), status

    @bp.route("/api/print-queue/thumb/<path:rel_path>", methods=["GET"])
    def api_print_queue_thumb(rel_path: str):
        raw_p = str(rel_path or "").strip()
        if "\x00" in raw_p or ".." in Path(raw_p).parts or raw_p.startswith(("/", "\\")):
            abort(403)
        droot = engine.drive_root.resolve()
        target = (droot / Path(raw_p)).resolve()
        if droot not in target.parents or not target.is_file():
            abort(404)
        if target.suffix.lower() not in IMAGE_EXTS:
            abort(403)
        want_raw = str(request.args.get("raw", "")).strip().lower() in ("1", "true", "yes")
        served = engine.get_served_thumb_file(target, raw=want_raw)
        resp = send_file(str(served))
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    return bp


def register_print_queue(
    app: Flask,
    adapter: Optional[QueueEngineAdapter] = None,
    *,
    health_prober: Optional[Callable[[Dict[str, Any], float], Dict[str, Any]]] = None,
    self_port: int = 5055,
) -> Blueprint:
    """Drop-in 1-line registration helper for `cosplaydad/ops/command_center.py`."""
    bp = create_print_queue_blueprint(
        adapter=adapter,
        health_prober=health_prober,
        self_port=self_port,
    )
    app.register_blueprint(bp)
    return bp


def create_standalone_app(
    adapter: Optional[QueueEngineAdapter] = None,
    *,
    health_prober: Optional[Callable[[Dict[str, Any], float], Dict[str, Any]]] = None,
    self_port: int = 5058,
) -> Flask:
    """Create a standalone preview Flask app (used for local preview & pytest)."""
    app = Flask(__name__)
    register_print_queue(app, adapter=adapter, health_prober=health_prober, self_port=self_port)

    @app.route("/", methods=["GET"])
    def _root_redirect():
        return Response(COCKPIT_HTML, mimetype="text/html")

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="@CosplayDad3D Zero-Idle Printer Cockpit Preview")
    parser.add_argument("--port", type=int, default=int(os.environ.get("COCKPIT_PREVIEW_PORT", "5058")))
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    preview_app = create_standalone_app(self_port=args.port)
    print(f"@CosplayDad3D Zero-Idle Printer Cockpit Preview -> http://{args.host}:{args.port}/print-queue")
    preview_app.run(host=args.host, port=args.port, debug=False)
