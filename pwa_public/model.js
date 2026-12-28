/**
 * @CosplayDad3D MakerWorld-Style Model Detail Page Renderer (`model.js`)
 * =====================================================================
 * Renders any direct-hosted model from `/models_catalog.json` into a full
 * MakerWorld-patterned 2-column detail page with interactive 4:3 gallery +
 * 360° video loop, selectable Multi-Color AMS / Zero-Waste / Single-Color
 * .3MF Print Profiles, STL & PDF file tree, BOM table, and live Q&A hooks.
 */
(function () {
  "use strict";

  let MODEL = null;
  let ALL_MODELS = [];
  let slideIdx = 0;
  let selectedProfileId = "";
  let activeTab = "overview";

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    const el = document.getElementById("mToast");
    if (!el) return;
    el.textContent = msg;
    el.style.display = "block";
    clearTimeout(window._mToastT);
    window._mToastT = setTimeout(() => {
      el.style.display = "none";
    }, 3000);
  }

  window.openModelLightbox = function (src) {
    const lb = document.getElementById("mLightbox");
    const img = document.getElementById("mLightboxImg");
    if (!lb || !img || !src) return;
    img.src = src;
    lb.classList.add("open");
  };

  window.closeModelLightbox = function () {
    const lb = document.getElementById("mLightbox");
    if (lb) lb.classList.remove("open");
  };

  window.copyModelUrl = function () {
    const shareUrl = MODEL && MODEL.url
      ? new URL(MODEL.url, window.location.origin).toString()
      : window.location.href;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(shareUrl).then(() => showToast("🔗 Direct model link copied!"));
    } else {
      prompt("Copy link:", shareUrl);
    }
  };

  function getTargetModelId() {
    if (window.CD3D_MODEL_ID) return String(window.CD3D_MODEL_ID).trim();
    const params = new URLSearchParams(window.location.search);
    if (params.get("id")) return params.get("id").trim();
    const seg = window.location.pathname.replace(/^\/+|\/+$/g, "").split("/")[0];
    return seg || "";
  }

  function renderGallery() {
    const gallery = MODEL.gallery || [];
    if (!gallery.length) return;
    if (slideIdx < 0) slideIdx = gallery.length - 1;
    if (slideIdx >= gallery.length) slideIdx = 0;

    const item = gallery[slideIdx];
    const stage = document.getElementById("mStageMedia");
    const cap = document.getElementById("mCaption");
    const counter = document.getElementById("mCounter");
    const expandBtn = document.getElementById("mExpandBtn");

    if (item.type === "video") {
      stage.innerHTML = `
        <video src="${esc(item.src)}" poster="${esc(item.poster || "")}" autoplay loop muted playsinline controls></video>
      `;
      if (expandBtn) expandBtn.style.display = "none";
    } else {
      stage.innerHTML = `
        <img src="${esc(item.src)}" alt="${esc(item.caption || MODEL.title)}" onclick="openModelLightbox('${esc(item.src)}')" />
      `;
      if (expandBtn) {
        expandBtn.style.display = "inline-block";
        expandBtn.onclick = () => openModelLightbox(item.src);
      }
    }

    if (cap) cap.textContent = item.caption || MODEL.title;
    if (counter) counter.textContent = `${slideIdx + 1} / ${gallery.length}`;

    document.querySelectorAll(".m-thumb").forEach((el, idx) => {
      el.classList.toggle("active", idx === slideIdx);
    });
  }

  window.stepGallery = function (delta) {
    slideIdx += delta;
    renderGallery();
  };

  window.jumpGallery = function (idx) {
    slideIdx = idx;
    renderGallery();
  };

  function buildThumbs() {
    const wrap = document.getElementById("mThumbs");
    const gallery = MODEL.gallery || [];
    wrap.innerHTML = gallery
      .map((item, i) => {
        const thumbSrc = item.type === "video" ? item.poster || MODEL.cover_image : item.src;
        return `
          <button class="m-thumb ${i === slideIdx ? "active" : ""}" onclick="jumpGallery(${i})" title="${esc(item.caption || "")}">
            <img src="${esc(thumbSrc)}" alt="Thumbnail ${i + 1}" loading="lazy" />
            ${item.type === "video" ? `<span class="m-thumb-play">▶ 360°</span>` : ""}
          </button>`;
      })
      .join("");
  }

  window.selectProfile = function (pid) {
    selectedProfileId = pid;
    renderProfilesSidebar();
  };

  function getSelectedProfile() {
    const profiles = MODEL.profiles || [];
    return profiles.find((p) => p.id === selectedProfileId) || profiles[0] || null;
  }

  function renderProfilesSidebar() {
    const profiles = MODEL.profiles || [];
    const sel = getSelectedProfile();
    const listEl = document.getElementById("mProfilesList");

    listEl.innerHTML = profiles
      .map((p) => {
        const isSel = sel && p.id === sel.id;
        const tone = p.badge_tone || "green";
      const colors = p.colors || [];
        const shortColor = (nm) => {
          const clean = String(nm || "")
            .replace(/\s*\([^)]*\)/g, "")
            .replace(/\b(PLA\+?|Tough\+?|Basic|Matte|Silk|Satin)\b/gi, "")
            .replace(/\s+/g, " ")
            .trim();
          return clean || nm;
        };
        const dots = colors
          .map(
            (c) =>
              `<span class="m-swatch-pill"><span class="m-dot" style="background:${esc(c.hex)};margin-right:0;"></span>${esc(shortColor(c.name))}</span>`
          )
          .join("");
        return `
          <button class="m-prof-item ${isSel ? "selected" : ""}" onclick="selectProfile('${esc(p.id)}')">
            <div class="m-prof-thumb">
              <img src="${esc(p.preview_img || p.plate_audit_img || MODEL.cover_image)}" alt="${esc(p.name)}" />
            </div>
            <div>
              <span class="m-badge ${esc(tone)}">${esc(p.badge || ".3MF PROFILE")}</span>
              <div class="m-prof-name">${esc(p.name)}</div>
              <div class="m-prof-meta">
                <span>${p.plates} Plate${p.plates === 1 ? "" : "s"}</span>
                <span>• ${esc(p.layer_height)}</span>
                <span>• ${esc(p.print_time)}</span>
              </div>
              <div class="m-swatch-row">${dots}</div>
            </div>
          </button>`;
      })
      .join("");

    if (!sel) return;

    const dlBtn = document.getElementById("mPrimaryDlBtn");
    const dlFn = document.getElementById("mDlFilename");
    const selBox = document.getElementById("mSelectedSummary");

    dlBtn.href = sel.download_url;
    dlBtn.innerHTML = `⬇ Download Selected .3MF (${esc(sel.size)})`;
    dlFn.textContent = sel.filename;

    const plateAuditBtn = sel.plate_audit_img
      ? `<div style="margin-top:8px;"><button type="button" class="m-btn" style="padding:5px 10px;font-size:0.75rem;" onclick="openModelLightbox('${esc(sel.plate_audit_img)}')">🔍 Inspect 3D Build-Plate Audit</button></div>`
      : "";

    selBox.innerHTML = `
      <div><strong style="color:#fff;">Selected Profile Specs:</strong> ${sel.plates} Plate${sel.plates === 1 ? "" : "s"} · ${esc(sel.objects)} · ${esc(sel.layer_height)} · ${esc(sel.walls)} · ${esc(sel.infill)} · Supports: <strong>${esc(sel.supports)}</strong></div>
      <div style="margin-top:6px;color:var(--muted);">${esc(sel.notes)}</div>
      ${plateAuditBtn}
    `;
  }

  window.switchModelTab = function (tab) {
    activeTab = tab;
    document.querySelectorAll(".m-tab-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-tab") === tab);
    });
    renderTabContent();
  };

  function renderTabContent() {
    const panel = document.getElementById("mTabPanel");
    if (!panel) return;

    if (activeTab === "overview") {
      const highlights = (MODEL.highlights || [])
        .map((h) => `<li>${esc(h)}</li>`)
        .join("");

      const fitPills = (MODEL.printer_fit || [])
        .map((f) => `<span class="m-tag m-tag-fit">✓ ${esc(f)}</span>`)
        .join("");

      const bomRows = (MODEL.bom || [])
        .map(
          (row) => `
          <tr>
            <td>${row.color ? `<span class="m-dot" style="background:${esc(row.color)};"></span>` : ""}<strong>${esc(row.item)}</strong></td>
            <td>${esc(row.qty)}</td>
            <td style="color:var(--muted);">${esc(row.notes)}</td>
          </tr>`
        )
        .join("");

      const steps = (MODEL.quick_steps || [])
        .map((s) => `<li>${esc(s)}</li>`)
        .join("");

      const tags = (MODEL.tags || [])
        .map((t) => `<span class="m-tag">#${esc(t)}</span>`)
        .join("");

      panel.innerHTML = `
        <h2>Model Overview</h2>
        <p style="margin:0 0 14px;color:#cbd5e1;font-size:0.93rem;">${esc(MODEL.subtitle)}</p>
        <ul class="m-checklist">${highlights}</ul>

        <h3>🖨️ Printer Compatibility &amp; Dimensions</h3>
        <div style="font-size:0.86rem;color:var(--muted);margin-bottom:6px;">Measured size: <strong style="color:var(--text);">${esc(MODEL.dimensions_mm)}</strong></div>
        <div class="m-pills-row">${fitPills}</div>

        <h3>🧵 Bill of Materials (Filaments &amp; Hardware)</h3>
        <div class="m-table-wrap">
          <table class="m-table">
            <thead><tr><th>Material / Part</th><th>Qty</th><th>Notes</th></tr></thead>
            <tbody>${bomRows}</tbody>
          </table>
        </div>

        <h3>🛠️ Quick-Start Print &amp; Assembly Steps</h3>
        <ol class="m-steps">${steps}</ol>

        <h3>🏷️ Tags</h3>
        <div class="m-pills-row">${tags}</div>
      `;
      return;
    }

    if (activeTab === "profiles") {
      const cards = (MODEL.profiles || [])
        .map((p) => {
          const colors = (p.colors || [])
            .map(
              (c) =>
                `<span class="m-swatch-pill"><span class="m-dot" style="background:${esc(c.hex)};margin-right:0;"></span>Slot ${c.slot}: ${esc(c.name)}</span>`
            )
            .join("");
          const plateList = (p.plate_breakdown || [])
            .map((line) => `<li>${esc(line)}</li>`)
            .join("");
          return `
            <div class="m-prof-detail-card">
              <div class="m-prof-detail-head">
                <div>
                  <span class="m-badge ${esc(p.badge_tone || "green")}">${esc(p.badge)}</span>
                  <h3 style="margin:6px 0 4px;">${esc(p.name)}</h3>
                  <div style="font-size:0.8rem;color:var(--muted);">
                    ${p.plates} Plate${p.plates === 1 ? "" : "s"} · ${esc(p.objects)} · ${esc(p.layer_height)} · ${esc(p.walls)} · ${esc(p.infill)} · Supports: <strong>${esc(p.supports)}</strong> · ${esc(p.print_time)} · ${esc(p.filament_g)}
                  </div>
                </div>
                <a class="m-btn m-btn-green" href="${esc(p.download_url)}" download>⬇ Download .3MF (${esc(p.size)})</a>
              </div>
              <div class="m-swatch-row" style="margin-bottom:10px;">${colors}</div>
              <p style="margin:0 0 10px;font-size:0.86rem;color:#cbd5e1;">${esc(p.notes)}</p>
              <ul class="m-checklist" style="margin-bottom:8px;">${plateList}</ul>
              ${
                p.plate_audit_img
                  ? `<img class="m-prof-detail-img" src="${esc(p.plate_audit_img)}" alt="3D Build Plate Audit for ${esc(p.name)}" loading="lazy" onclick="openModelLightbox('${esc(p.plate_audit_img)}')" />`
                  : ""
              }
            </div>`;
        })
        .join("");

      panel.innerHTML = `
        <h2>Included Bambu Studio <code>.3mf</code> Print Profiles (${(MODEL.profiles || []).length})</h2>
        <p style="margin:0 0 14px;color:var(--muted);font-size:0.86rem;">Every <code>.3mf</code> opens directly in Bambu Studio or OrcaSlicer with pre-oriented plates, filament colors, supports, and structural settings already configured. Click any 3D plate preview to zoom.</p>
        ${cards}
      `;
      return;
    }

    if (activeTab === "files") {
      const profRows = (MODEL.profiles || [])
        .map(
          (p) => `
          <div class="m-file-row">
            <div class="m-file-meta">
              <div class="m-file-name">🟢 ${esc(p.filename)}</div>
              <div class="m-file-desc">${esc(p.name)} • ${p.plates} Plate${p.plates === 1 ? "" : "s"} • ${esc(p.layer_height)} • ${esc(p.size)}</div>
            </div>
            <a class="m-btn m-btn-green" href="${esc(p.download_url)}" download>⬇ Download .3MF</a>
          </div>`
        )
        .join("");

      const extraRows = (MODEL.extra_downloads || [])
        .map((ex) => {
          const isPdf = ex.kind === "pdf";
          return `
            <div class="m-file-row">
              <div class="m-file-meta">
                <div class="m-file-name">${esc(ex.icon || "📁")} ${esc(ex.label)}</div>
                <div class="m-file-desc">${esc(ex.desc)} • ${esc(ex.size)}</div>
              </div>
              <a class="m-btn" href="${esc(ex.url)}" ${isPdf ? 'target="_blank" rel="noopener"' : "download"}>${isPdf ? "👁 Open PDF" : "⬇ Download"} (${esc(ex.size)})</a>
            </div>`;
        })
        .join("");

      panel.innerHTML = `
        <h2>Download <code>.3mf</code>, Raw STLs &amp; Build Guides</h2>
        <h3>Pre-Configured Bambu Studio <code>.3mf</code> Profiles</h3>
        ${profRows}
        <h3>Raw STL Packs, Printable Extras &amp; Illustrated PDF Guides</h3>
        ${extraRows}
      `;
      return;
    }

    if (activeTab === "qa") {
      panel.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px;">
          <div>
            <h2 style="margin:0 0 3px;">Builder Questions &amp; Print Help</h2>
            <span style="font-size:0.84rem;color:var(--muted);">Need slicer help, scaling tips, or wiring support for ${esc(MODEL.code)}?</span>
          </div>
          <a class="m-btn m-btn-green" href="/?ask=${encodeURIComponent(MODEL.code)}">➕ Ask a Question About ${esc(MODEL.code)}</a>
        </div>
        <div id="mQaThreads" style="color:var(--muted);font-size:0.87rem;">Loading matching questions from Builder Q&amp;A...</div>
      `;
      loadModelQaThreads();
    }
  }

  async function loadModelQaThreads() {
    const box = document.getElementById("mQaThreads");
    if (!box || !MODEL) return;
    try {
      const url =
        "https://firestore.googleapis.com/v1/projects/myairotica/databases/(default)/documents/cosplaydad_threads?pageSize=60";
      const res = await fetch(url);
      if (!res.ok) throw new Error("fetch failed");
      const data = await res.json();
      const codeLow = MODEL.code.toLowerCase();
      const shortLow = (MODEL.short_title || "").toLowerCase().split(" ")[0];
      const docs = (data.documents || [])
        .map((d) => {
          const f = d.fields || {};
          return {
            id: (d.name || "").split("/").pop(),
            title: (f.title && f.title.stringValue) || "",
            body: (f.body && f.body.stringValue) || "",
            model_code: (f.model_code && f.model_code.stringValue) || "",
            author: (f.author_name && f.author_name.stringValue) || "Builder",
          };
        })
        .filter((t) => {
          const hay = `${t.title} ${t.body} ${t.model_code}`.toLowerCase();
          return hay.includes(codeLow) || (shortLow && hay.includes(shortLow));
        });

      if (!docs.length) {
        box.innerHTML = `<div style="padding:18px;border:1px dashed var(--border);border-radius:12px;text-align:center;">
          No questions posted yet for <strong>${esc(MODEL.code)}</strong> — be the first to ask or check our <a href="/?tab=guides" style="color:var(--green-bright);">Build Guides &amp; Fit Calculator</a>!
        </div>`;
        return;
      }

      box.innerHTML = docs
        .map(
          (t) => `
          <a href="/?thread=${encodeURIComponent(t.id)}" style="display:block;text-decoration:none;padding:12px 14px;border:1px solid var(--border);border-radius:11px;margin-bottom:9px;background:var(--surface);">
            <div style="font-weight:800;color:var(--text);margin-bottom:3px;">${esc(t.title)}</div>
            <div style="font-size:0.8rem;color:var(--muted);">By ${esc(t.author)} — click to view full thread &amp; reply →</div>
          </a>`
        )
        .join("");
    } catch (_) {
      box.innerHTML = `Visit the <a href="/?tab=help" style="color:var(--green-bright);">Builder Q&amp;A Forum</a> for direct help with this model.`;
    }
  }

  function renderSecondaryActions() {
    const wrap = document.getElementById("mSecondaryBtns");
    const extras = MODEL.extra_downloads || [];
    const primaryZip = extras.find((e) => e.kind === "zip");
    const primaryPdf =
      extras.find(
        (e) =>
          e.kind === "pdf" &&
          (e.url.toLowerCase().includes("build_guide") || e.label.toLowerCase().includes("build guide"))
      ) ||
      extras.find(
        (e) =>
          e.kind === "pdf" &&
          !e.url.toLowerCase().includes("16_faces") &&
          !e.url.toLowerCase().includes("python_code")
      ) ||
      extras.find((e) => e.kind === "pdf");
    const facesPdf = extras.find((e) => e.url.toLowerCase().includes("16_faces"));

    const btns = [];
    if (primaryZip) {
      btns.push(
        `<a class="m-btn" href="${esc(primaryZip.url)}" download>📦 Raw STLs (${esc(primaryZip.size)})</a>`
      );
    }
    if (primaryPdf) {
      btns.push(
        `<a class="m-btn" href="${esc(primaryPdf.url)}" target="_blank" rel="noopener">📖 Build Guide (PDF)</a>`
      );
    }
    if (facesPdf) {
      btns.push(
        `<a class="m-btn" style="grid-column:1/-1;border-color:rgba(244,72,152,0.55);color:#ff9ccc;" href="${esc(facesPdf.url)}" target="_blank" rel="noopener">🎭 Open 16 Printable Faces PDF (100% Scale)</a>`
      );
    }
    wrap.innerHTML = btns.join("");
  }

  function renderRelatedCard() {
    const box = document.getElementById("mRelatedCard");
    if (!box || !MODEL.related_model_id) {
      if (box) box.style.display = "none";
      return;
    }
    const rel = ALL_MODELS.find((m) => m.id === MODEL.related_model_id);
    if (!rel) {
      box.style.display = "none";
      return;
    }
    box.style.display = "block";
    box.innerHTML = `
      <div style="font-size:0.72rem;font-weight:800;color:var(--cyan);letter-spacing:0.04em;text-transform:uppercase;margin-bottom:5px;">✨ Matching Release</div>
      <p>${esc(MODEL.related_callout || rel.subtitle)}</p>
      <a class="m-btn" style="width:100%;border-color:rgba(56,189,248,0.5);color:#7dd3fc;" href="${esc(rel.url)}">View ${esc(rel.short_title)} (${esc(rel.code)}) →</a>
    `;
  }

  async function init() {
    try {
      const res = await fetch("/models_catalog.json");
      if (!res.ok) throw new Error("Failed to load catalog");
      const data = await res.json();
      ALL_MODELS = data.models || [];
    } catch (err) {
      document.getElementById("mAppRoot").innerHTML = `<div class="container" style="padding:60px 18px;text-align:center;"><h2>Could not load model catalog</h2><p><a href="/" class="m-btn m-btn-green">← Return to @CosplayDad3D Models</a></p></div>`;
      return;
    }

    const key = getTargetModelId().toLowerCase();
    MODEL =
      ALL_MODELS.find(
        (m) =>
          m.id.toLowerCase() === key ||
          m.slug.toLowerCase() === key ||
          m.code.toLowerCase() === key
      ) || ALL_MODELS[0];

    if (!MODEL) return;

    document.title = `${MODEL.title} — @CosplayDad3D Free 3D Models`;
    document.getElementById("mBreadcrumbCat").textContent = MODEL.category || "Cosplay Props";
    document.getElementById("mBreadcrumbTitle").textContent = `${MODEL.code} — ${MODEL.short_title}`;
    document.getElementById("mModelTitle").textContent = MODEL.title;
    document.getElementById("mModelBadges").innerHTML = [
      `<span class="m-badge">${esc(MODEL.code)}</span>`,
      ...(MODEL.badges || []).map((b) => `<span class="m-badge cyan">${esc(b)}</span>`),
    ].join("");
    document.getElementById("mProfilesCountLabel").textContent = `Print Profiles (${(MODEL.profiles || []).length})`;
    document.getElementById("mTabProfilesCount").textContent = String((MODEL.profiles || []).length);
    document.getElementById("mLicenseText").textContent = MODEL.license || "Free Personal Cosplay Use";
    document.getElementById("mDimensionsSide").textContent = MODEL.dimensions_mm || "";

    const rec = (MODEL.profiles || []).find((p) => p.recommended) || (MODEL.profiles || [])[0];
    selectedProfileId = rec ? rec.id : "";

    buildThumbs();
    renderGallery();
    renderProfilesSidebar();
    renderSecondaryActions();
    renderRelatedCard();
    renderTabContent();

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") window.closeModelLightbox();
      else if (e.key === "ArrowLeft") window.stepGallery(-1);
      else if (e.key === "ArrowRight") window.stepGallery(1);
    });
  }

  init();
})();
