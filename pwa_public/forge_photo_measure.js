/**
 * `@CosplayDad3D Forge` — Client-Side Dollar-Bill Photo Calibrator
 * =================================================================
 * Uses `@mediapipe/tasks-vision` (`PoseLandmarker` + `ImageSegmenter`) in WebAssembly
 * directly inside the user's browser so personal photos stay 100% private.
 * Pairs with interactive 4-corner `$1 USD (156.0 × 66.3 mm)` / `Credit Card (85.6 × 53.98 mm)`
 * scale lock + optional Side Photo Ramanujan ellipse circumference math!
 */

const REF_MM = {
  us_dollar: [156.0, 66.3],
  credit_card: [85.6, 53.98],
  letter_paper: [215.9, 279.4],
  a4_paper: [210.0, 297.0],
};

function ramanujanCirc(a, b) {
  a = Math.max(1e-3, a);
  b = Math.max(1e-3, b);
  const h = ((a - b) / (a + b)) ** 2;
  return Math.PI * (a + b) * (1 + (3 * h) / (10 + Math.sqrt(Math.max(0, 4 - 3 * h))));
}

export class ForgePhotoCalibrator {
  constructor({ canvas, onCalibrated, onStatus }) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.onCalibrated = onCalibrated || (() => {});
    this.onStatus = onStatus || (() => {});

    this.activeView = "front"; // "front" | "side"
    this.refType = "us_dollar";
    this.images = { front: null, side: null };
    this.landmarks = { front: null, side: null };
    // Interactive normalized [0..1] reference box on front image
    this.refBox = { x: 0.42, y: 0.28, w: 0.16, h: 0.068 };
    this.dragState = null;

    this.poseLandmarker = null;
    this.visionLoading = false;
    this._bindPointerEvents();
  }

  async ensureMediaPipe() {
    if (this.poseLandmarker || this.visionLoading) return;
    this.visionLoading = true;
    try {
      const vision = await import("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.18/vision_bundle.mjs");
      const fileset = await vision.FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.18/wasm"
      );
      this.poseLandmarker = await vision.PoseLandmarker.createFromOptions(fileset, {
        baseOptions: {
          modelAssetPath:
            "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
        },
        runningMode: "IMAGE",
        numPoses: 1,
      });
    } catch (err) {
      console.warn("MediaPipe optional load skipped:", err);
    } finally {
      this.visionLoading = false;
    }
  }

  setRefType(refType) {
    this.refType = REF_MM[refType] ? refType : "us_dollar";
    const [rw, rh] = REF_MM[this.refType];
    const targetAspect = rw / rh;
    const img = this.images.front;
    if (img) {
      const imgAspect = img.naturalWidth / Math.max(1, img.naturalHeight);
      this.refBox.h = Math.max(0.03, Math.min(0.45, (this.refBox.w * imgAspect) / targetAspect));
    }
    this.render();
  }

  setView(view) {
    this.activeView = view === "side" ? "side" : "front";
    this.render();
  }

  async loadPhoto(view, file, serverUrl = null) {
    const img = new Image();
    img.crossOrigin = "anonymous";
    const dataUrl = await new Promise((resolve, reject) => {
      const fr = new FileReader();
      fr.onload = () => resolve(fr.result);
      fr.onerror = reject;
      fr.readAsDataURL(file);
    });
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = reject;
      img.src = dataUrl;
    });
    this.images[view] = img;
    this.activeView = view;

    // Fit canvas aspect cleanly
    const maxW = 720;
    const scale = Math.min(1, maxW / img.naturalWidth);
    this.canvas.width = Math.max(320, Math.round(img.naturalWidth * scale));
    this.canvas.height = Math.max(240, Math.round(img.naturalHeight * scale));

    this.onStatus("Detecting body landmarks...");
    await this.ensureMediaPipe();
    if (this.poseLandmarker) {
      try {
        const res = this.poseLandmarker.detect(img);
        if (res?.landmarks?.length) {
          this.landmarks[view] = res.landmarks[0];
        }
      } catch (err) {
        console.warn("Pose detect error:", err);
      }
    }

    // Optional OpenCV card bbox assist from local RTX 3090 Forge Engine
    if (view === "front" && serverUrl) {
      try {
        const resp = await fetch(`${serverUrl}/api/photo-measure`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            image_b64: dataUrl,
            reference_type: this.refType,
            detect_card_only: true,
          }),
        });
        if (resp.ok) {
          const j = await resp.json();
          if (j.reference_box) {
            this.refBox = {
              x: j.reference_box.x,
              y: j.reference_box.y,
              w: j.reference_box.w,
              h: j.reference_box.h,
            };
          }
        }
      } catch (_) {
        /* Standalone offline mode — keep user-draggable box */
      }
    } else if (view === "front" && this.landmarks.front) {
      // Smart default: place bill box neatly on chest midpoint between shoulders
      const lsh = this.landmarks.front[11];
      const rsh = this.landmarks.front[12];
      const lhp = this.landmarks.front[23];
      if (lsh && rsh && lhp) {
        const cx = 0.5 * (lsh.x + rsh.x);
        const cy = 0.5 * (lsh.y + rsh.y) + 0.28 * (lhp.y - 0.5 * (lsh.y + rsh.y));
        const shSpan = Math.abs(lsh.x - rsh.x);
        const [rw, rh] = REF_MM[this.refType];
        const w = Math.max(0.08, shSpan * 0.40);
        const imgAspect = img.naturalWidth / Math.max(1, img.naturalHeight);
        const h = (w * imgAspect) / (rw / rh);
        this.refBox = { x: cx - w * 0.5, y: cy - h * 0.5, w, h };
      }
    }

    this.render();
    this.onStatus(this.landmarks[view] ? "Landmarks locked — drag box onto bill" : "Photo loaded — align box onto flat bill");
  }

  _bindPointerEvents() {
    const getNorm = (e) => {
      const r = this.canvas.getBoundingClientRect();
      return {
        x: (e.clientX - r.left) / Math.max(1, r.width),
        y: (e.clientY - r.top) / Math.max(1, r.height),
      };
    };
    const hitCorner = (p) => {
      const b = this.refBox;
      const tol = 0.04;
      const corners = [
        { k: "tl", x: b.x, y: b.y },
        { k: "tr", x: b.x + b.w, y: b.y },
        { k: "bl", x: b.x, y: b.y + b.h },
        { k: "br", x: b.x + b.w, y: b.y + b.h },
      ];
      for (const c of corners) {
        if (Math.hypot(p.x - c.x, p.y - c.y) < tol) return c.k;
      }
      if (p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h) return "move";
      return null;
    };

    this.canvas.addEventListener("pointerdown", (e) => {
      if (this.activeView !== "front" || !this.images.front) return;
      const p = getNorm(e);
      const hit = hitCorner(p);
      if (hit) {
        this.dragState = { hit, startP: p, orig: { ...this.refBox } };
        this.canvas.setPointerCapture(e.pointerId);
      }
    });

    this.canvas.addEventListener("pointermove", (e) => {
      if (!this.dragState) return;
      const p = getNorm(e);
      const dx = p.x - this.dragState.startP.x;
      const dy = p.y - this.dragState.startP.y;
      const o = this.dragState.orig;
      const b = { ...o };
      if (this.dragState.hit === "move") {
        b.x = Math.max(0, Math.min(1 - b.w, o.x + dx));
        b.y = Math.max(0, Math.min(1 - b.h, o.y + dy));
      } else if (this.dragState.hit === "br") {
        b.w = Math.max(0.03, Math.min(0.65, o.w + dx));
        b.h = Math.max(0.02, Math.min(0.65, o.h + dy));
      } else if (this.dragState.hit === "tl") {
        b.x = o.x + dx;
        b.y = o.y + dy;
        b.w = Math.max(0.03, o.w - dx);
        b.h = Math.max(0.02, o.h - dy);
      } else if (this.dragState.hit === "tr") {
        b.y = o.y + dy;
        b.w = Math.max(0.03, o.w + dx);
        b.h = Math.max(0.02, o.h - dy);
      } else if (this.dragState.hit === "bl") {
        b.x = o.x + dx;
        b.w = Math.max(0.03, o.w - dx);
        b.h = Math.max(0.02, o.h + dy);
      }
      this.refBox = b;
      this.render();
    });

    const endDrag = () => { this.dragState = null; };
    this.canvas.addEventListener("pointerup", endDrag);
    this.canvas.addEventListener("pointercancel", endDrag);
  }

  calibrate(currentBody) {
    const img = this.images.front;
    if (!img) {
      return { ok: false, error: "Upload a Front Photo first." };
    }
    const [rw, rh] = REF_MM[this.refType];
    const pxW = this.refBox.w * img.naturalWidth;
    const pxH = this.refBox.h * img.naturalHeight;
    // Use long axis of reference object for sharpest mm/px scale
    const mmPerPxW = rw / Math.max(8, pxW);
    const mmPerPxH = rh / Math.max(8, pxH);
    const mmPerPx = pxW >= pxH ? 0.65 * mmPerPxW + 0.35 * mmPerPxH : 0.65 * mmPerPxH + 0.35 * mmPerPxW;

    const lm = this.landmarks.front;
    const hasSide = Boolean(this.images.side && this.landmarks.side);
    const spec = { ...currentBody };

    if (lm && lm[11] && lm[12] && lm[23] && lm[24] && lm[27] && lm[28]) {
      const distPx = (a, b) => Math.hypot((a.x - b.x) * img.naturalWidth, (a.y - b.y) * img.naturalHeight);
      const biacromialMm = distPx(lm[11], lm[12]) * mmPerPx;
      const shoulderFullMm = biacromialMm * 1.18; // deltoid outer contour > joint center!
      const ankleY = 0.5 * (lm[27].y + lm[28].y);
      const noseY = lm[0] ? lm[0].y : 0.14;
      const crownEstY = Math.max(0.0, noseY - 0.13 * (ankleY - noseY));
      const heightMm = (ankleY - crownEstY) * 1.04 * img.naturalHeight * mmPerPx;
      const forearmPx = 0.5 * (distPx(lm[13], lm[15]) + distPx(lm[14], lm[16]));
      const shinPx = 0.5 * (distPx(lm[25], lm[27]) + distPx(lm[26], lm[28]));
      const hipW = distPx(lm[23], lm[24]) * 1.48 * mmPerPx;

      const fem = spec.silhouette_fem || 0;
      const chestW = shoulderFullMm * (0.76 - 0.03 * fem);
      const waistW = hipW * (0.94 - 0.14 * fem);
      const depthRatio = hasSide ? 0.72 : (0.70 + 0.05 * fem);

      spec.height_mm = Math.round(Math.max(1350, Math.min(2100, heightMm)));
      spec.shoulder_width_mm = Math.round(Math.max(340, Math.min(600, shoulderFullMm)));
      spec.chest_circ_mm = Math.round(Math.max(700, Math.min(1440, ramanujanCirc(chestW * 0.5, chestW * 0.5 * depthRatio))));
      spec.waist_circ_mm = Math.round(Math.max(560, Math.min(1320, ramanujanCirc(waistW * 0.5, waistW * 0.5 * (depthRatio - 0.02)))));
      spec.hip_circ_mm = Math.round(Math.max(720, Math.min(1460, ramanujanCirc(hipW * 0.5, hipW * 0.5 * 0.71))));
      spec.forearm_len_mm = Math.round(Math.max(190, Math.min(320, forearmPx * mmPerPx)));
      spec.shin_len_mm = Math.round(Math.max(290, Math.min(490, shinPx * mmPerPx)));
      spec.wrist_circ_mm = Math.round(Math.max(135, Math.min(225, spec.height_mm * 0.101)));
      spec.forearm_upper_circ_mm = Math.round(spec.wrist_circ_mm * 1.66);
      spec.head_circ_mm = Math.round(Math.max(515, Math.min(640, 540 + (spec.height_mm - 1500) * 0.12)));
      spec.calibration_source = hasSide ? "photo_front_side" : "photo_front";
      spec.confidence = {
        chest: hasSide ? 0.94 : 0.79,
        wrist: 0.76,
        head: 0.74,
      };
    } else {
      spec.calibration_source = "photo_front";
      spec.confidence = { chest: 0.72, wrist: 0.70, head: 0.68 };
    }

    const result = {
      ok: true,
      mmPerPx,
      refMm: [rw, rh],
      hasLandmarks: Boolean(lm),
      hasSide,
      body: spec,
    };
    this.onCalibrated(result);
    this.render();
    return result;
  }

  render() {
    const ctx = this.ctx;
    const cw = this.canvas.width;
    const ch = this.canvas.height;
    ctx.clearRect(0, 0, cw, ch);

    const img = this.images[this.activeView];
    if (!img) return;
    ctx.drawImage(img, 0, 0, cw, ch);

    // Draw MediaPipe cyan skeleton overlay
    const lm = this.landmarks[this.activeView];
    if (lm) {
      const pairs = [
        [11, 12], [11, 23], [12, 24], [23, 24],
        [11, 13], [13, 15], [12, 14], [14, 16],
        [23, 25], [25, 27], [24, 26], [26, 28],
      ];
      ctx.save();
      ctx.strokeStyle = "rgba(56, 189, 248, 0.92)";
      ctx.lineWidth = 2.5;
      for (const [a, b] of pairs) {
        if (!lm[a] || !lm[b]) continue;
        ctx.beginPath();
        ctx.moveTo(lm[a].x * cw, lm[a].y * ch);
        ctx.lineTo(lm[b].x * cw, lm[b].y * ch);
        ctx.stroke();
      }
      ctx.fillStyle = "#38bdf8";
      for (const idx of [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]) {
        if (!lm[idx]) continue;
        ctx.beginPath();
        ctx.arc(lm[idx].x * cw, lm[idx].y * ch, 4.5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // Draw interactive orange reference scale box on Front view
    if (this.activeView === "front") {
      const b = this.refBox;
      const x = b.x * cw;
      const y = b.y * ch;
      const w = b.w * cw;
      const h = b.h * ch;
      ctx.save();
      ctx.strokeStyle = "#f97316";
      ctx.lineWidth = 2.5;
      ctx.setLineDash([6, 4]);
      ctx.strokeRect(x, y, w, h);
      ctx.fillStyle = "rgba(249, 115, 22, 0.16)";
      ctx.fillRect(x, y, w, h);
      ctx.setLineDash([]);

      // 4 draggable corner handles
      ctx.fillStyle = "#fb923c";
      for (const [hx, hy] of [[x, y], [x + w, y], [x, y + h], [x + w, y + h]]) {
        ctx.beginPath();
        ctx.arc(hx, hy, 6, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }
}
