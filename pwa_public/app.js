const PROJECT_ID = "myairotica";
const DB_BASE = `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents`;

const CATEGORIES = [
  ["all", "All Topics"],
  ["open_only", "⏳ Open Questions"],
  ["solved_only", "✅ Solved Guides"],
  ["Flinn's Lantern (MW_60)", "🏮 Flinn's Lantern (MW_60)"],
  ["Armor Sizing & Straps", "🛡️ Armor Sizing & Straps"],
  ["EmberCore LED Armor", "🔥 EmberCore LED Armor"],
  ["EmberStage Studio Rig", "💡 EmberStage Studio Rig"],
  ["Tabletop & OpenSCAD", "🎲 Tabletop & OpenSCAD"],
  ["Custom & Slicer Help", "🛠️ Custom & Slicer Help"],
];

let THREADS = [];
let activeCat = "all";
let stagedImageData = "";
let deferredInstallPrompt = null;

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  const btn = document.getElementById("installBtn");
  if (btn) {
    btn.style.display = "inline-flex";
    btn.onclick = async () => {
      deferredInstallPrompt.prompt();
      await deferredInstallPrompt.userChoice;
      btn.style.display = "none";
    };
  }
});

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.style.display = "block";
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { t.style.display = "none"; }, 2600);
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatRichText(raw) {
  let s = escapeHtml(raw);
  s = s.replace(/`([^`\n]+)`/g, "<code>$1</code>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  s = s.replace(/\n/g, "<br/>");
  return s;
}

function toFsVal(val) {
  if (typeof val === "boolean") return { booleanValue: val };
  if (typeof val === "number" && Number.isInteger(val)) return { integerValue: String(val) };
  if (typeof val === "number") return { doubleValue: val };
  return { stringValue: String(val ?? "") };
}

function fromFsDoc(doc) {
  const parts = (doc.name || "").split("/");
  const out = { id: parts[parts.length - 1] };
  const fields = doc.fields || {};
  for (const [k, v] of Object.entries(fields)) {
    if ("stringValue" in v) out[k] = v.stringValue;
    else if ("booleanValue" in v) out[k] = Boolean(v.booleanValue);
    else if ("integerValue" in v) out[k] = parseInt(v.integerValue, 10);
    else if ("doubleValue" in v) out[k] = Number(v.doubleValue);
    else out[k] = null;
  }
  return out;
}

function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso.slice(0, 10);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function renderCategoryPills() {
  const el = document.getElementById("catPills");
  el.innerHTML = CATEGORIES.map(([val, label]) => `
    <button class="cat-pill ${activeCat === val ? "active" : ""}" onclick="setCategory(${JSON.stringify(val).replace(/"/g, "&quot;")})">${escapeHtml(label)}</button>
  `).join("");
}

function setCategory(cat) {
  activeCat = cat;
  renderCategoryPills();
  renderThreads();
}

async function loadThreads(toastOnDone = false) {
  try {
    const res = await fetch(`${DB_BASE}/cosplaydad_support?pageSize=200`);
    const data = await res.json();
    THREADS = (data.documents || []).map(fromFsDoc);
    THREADS.sort((a, b) => {
      if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
      const ta = a.updated_at || a.created_at || "";
      const tb = b.updated_at || b.created_at || "";
      return tb.localeCompare(ta);
    });
    renderThreads();
    if (toastOnDone) showToast("Updated support feed!");
  } catch (err) {
    document.getElementById("threadList").innerHTML =
      `<div style="padding:28px;text-align:center;color:#fca5a5;">Could not load threads right now. Please refresh in a moment.</div>`;
  }
}

function statusPillHtml(t) {
  const st = t.status || "open";
  if (st === "solved") return `<span class="pill pill-solved">✅ Solved</span>`;
  if (st === "answered" || t.has_official_reply) return `<span class="pill pill-answered">🛡️ Official Reply</span>`;
  return `<span class="pill pill-open">⏳ Open Question</span>`;
}

function renderThreads() {
  const q = (document.getElementById("searchInput").value || "").toLowerCase().trim();
  const filtered = THREADS.filter((t) => {
    if (activeCat === "open_only" && (t.status === "solved" || t.has_official_reply)) return false;
    if (activeCat === "solved_only" && t.status !== "solved" && !t.has_official_reply) return false;
    if (!["all", "open_only", "solved_only"].includes(activeCat) && t.category !== activeCat) return false;
    if (q) {
      const hay = `${t.title} ${t.body} ${t.category} ${t.model_ref || ""} ${t.author_name}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const listEl = document.getElementById("threadList");
  if (!filtered.length) {
    listEl.innerHTML = `
      <div style="background:var(--card);border:1px solid var(--border);border-radius:14px;padding:34px;text-align:center;">
        <h3 style="margin:0 0 8px;">No matching threads yet</h3>
        <p style="color:var(--muted);margin:0 0 16px;">Have a question on this topic? Start a thread and @CosplayDad3D will reply with exact CAD/slicer specs.</p>
        <button class="btn btn-primary" onclick="openAskModal()">➕ Ask a Question</button>
      </div>`;
    return;
  }

  listEl.innerHTML = filtered.map((t) => `
    <article class="thread-card ${t.pinned ? "pinned" : ""}" onclick="openThread('${escapeHtml(t.id)}')">
      <div class="thread-meta-top">
        <div class="tag-group">
          ${t.pinned ? `<span class="pill pill-pin">📌 Pinned Guide</span>` : ""}
          <span class="pill pill-cat">${escapeHtml(t.category || "General")}</span>
          ${t.model_ref ? `<span class="pill" style="background:rgba(255,255,255,0.06);color:var(--muted);">${escapeHtml(t.model_ref)}</span>` : ""}
        </div>
        ${statusPillHtml(t)}
      </div>
      <h3 class="thread-title">${escapeHtml(t.title)}</h3>
      <p class="thread-excerpt">${escapeHtml(t.body)}</p>
      <div class="thread-footer">
        <span>Posted by <b>${escapeHtml(t.author_name || "Builder")}</b> • ${formatDate(t.created_at)}</span>
        <span>${t.image_data ? "📷 Photo • " : ""}💬 ${t.reply_count || 0} ${(t.reply_count === 1) ? "reply" : "replies"}</span>
      </div>
    </article>
  `).join("");
}

function openAskModal() {
  const savedName = localStorage.getItem("cd3d_author_name") || "";
  if (savedName) document.getElementById("qAuthor").value = savedName;
  document.getElementById("askModal").classList.add("open");
}

function closeAskModal() {
  document.getElementById("askModal").classList.remove("open");
}

function previewPhoto(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) {
    stagedImageData = "";
    document.getElementById("qPhotoPreviewWrap").style.display = "none";
    return;
  }
  const reader = new FileReader();
  reader.onload = (ev) => {
    const img = new Image();
    img.onload = () => {
      const maxDim = 960;
      let { width, height } = img;
      if (Math.max(width, height) > maxDim) {
        const sc = maxDim / Math.max(width, height);
        width = Math.round(width * sc);
        height = Math.round(height * sc);
      }
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0, width, height);
      stagedImageData = canvas.toDataURL("image/jpeg", 0.78);
      const prev = document.getElementById("qPhotoPreview");
      prev.src = stagedImageData;
      document.getElementById("qPhotoPreviewWrap").style.display = "block";
    };
    img.src = ev.target.result;
  };
  reader.readAsDataURL(file);
}

async function submitQuestion(event) {
  event.preventDefault();
  const btn = document.getElementById("qSubmitBtn");
  btn.disabled = true;
  btn.textContent = "Posting...";

  const author_name = document.getElementById("qAuthor").value.trim();
  const category = document.getElementById("qCategory").value;
  const model_ref = document.getElementById("qModelRef").value.trim();
  const title = document.getElementById("qTitle").value.trim();
  const body = document.getElementById("qBody").value.trim();
  localStorage.setItem("cd3d_author_name", author_name);

  const nowIso = new Date().toISOString();
  const fields = {
    title: toFsVal(title),
    body: toFsVal(body),
    category: toFsVal(category),
    model_ref: toFsVal(model_ref),
    author_name: toFsVal(author_name),
    status: toFsVal("open"),
    pinned: toFsVal(false),
    has_official_reply: toFsVal(false),
    reply_count: toFsVal(0),
    created_at: toFsVal(nowIso),
    updated_at: toFsVal(nowIso),
  };
  if (stagedImageData) {
    fields.image_data = toFsVal(stagedImageData);
  }

  try {
    const res = await fetch(`${DB_BASE}/cosplaydad_support`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fields }),
    });
    if (!res.ok) throw new Error(await res.text());
    const created = fromFsDoc(await res.json());
    document.getElementById("askForm").reset();
    stagedImageData = "";
    document.getElementById("qPhotoPreviewWrap").style.display = "none";
    closeAskModal();
    showToast("Question posted! @CosplayDad3D will reply here.");
    await loadThreads();
    openThread(created.id);
  } catch (err) {
    showToast("Could not post question — check fields and try again.");
  } finally {
    btn.disabled = false;
    btn.textContent = "🚀 Post Question";
  }
}

async function openThread(threadId) {
  const modal = document.getElementById("threadModal");
  const bodyEl = document.getElementById("threadModalBody");
  modal.classList.add("open");
  bodyEl.innerHTML = `<div style="padding:24px;text-align:center;color:var(--muted);">Loading thread...</div>`;

  let t = THREADS.find((x) => x.id === threadId);
  if (!t) {
    const r = await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}`);
    t = fromFsDoc(await r.json());
  }

  const repRes = await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}/replies?pageSize=100`);
  const repData = await repRes.json();
  const replies = (repData.documents || []).map(fromFsDoc);
  replies.sort((a, b) => (a.created_at || "").localeCompare(b.created_at || ""));

  const savedName = localStorage.getItem("cd3d_author_name") || "";

  bodyEl.innerHTML = `
    <div class="modal-header">
      <div>
        <div class="tag-group" style="margin-bottom:8px;">
          <span class="pill pill-cat">${escapeHtml(t.category || "General")}</span>
          ${t.model_ref ? `<span class="pill" style="background:rgba(255,255,255,0.06);color:var(--muted);">${escapeHtml(t.model_ref)}</span>` : ""}
          ${statusPillHtml(t)}
        </div>
        <h2 style="margin:0;font-size:1.28rem;">${escapeHtml(t.title)}</h2>
        <div style="font-size:0.8rem;color:var(--muted);margin-top:4px;">
          Asked by <b>${escapeHtml(t.author_name)}</b> • ${formatDate(t.created_at)}
        </div>
      </div>
      <button class="close-btn" onclick="closeThreadModal()">✕</button>
    </div>

    <div class="post-body">
      ${formatRichText(t.body)}
      ${t.image_data ? `<div><img src="${t.image_data}" class="attached-img" alt="Attached build photo" /></div>` : ""}
    </div>

    <h3 style="font-size:0.95rem;margin:20px 0 10px;color:var(--muted);">
      💬 Replies &amp; Solutions (${replies.length})
    </h3>

    <div class="replies-stack">
      ${replies.length ? replies.map((r) => `
        <div class="reply-card ${r.is_official ? "official" : ""}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
            <div style="display:flex;align-items:center;gap:8px;">
              <b>${escapeHtml(r.author_name)}</b>
              ${r.is_official ? `<span class="official-badge">🛡️ Official @CosplayDad3D</span>` : ""}
            </div>
            <span style="font-size:0.76rem;color:var(--muted);">${formatDate(r.created_at)}</span>
          </div>
          <div style="font-size:0.92rem;">${formatRichText(r.body)}</div>
        </div>
      `).join("") : `<div style="color:var(--muted);font-size:0.88rem;padding:8px 0;">No replies yet — @CosplayDad3D checks open threads regularly!</div>`}
    </div>

    <form onsubmit="submitFollowupReply(event, '${escapeHtml(t.id)}')" class="form-grid" style="border-top:1px solid var(--border);padding-top:16px;">
      <div class="form-row-2">
        <div>
          <label class="field-label">Your Name *</label>
          <input id="repAuthor" class="field" required maxlength="60" value="${escapeHtml(savedName)}" placeholder="Your name or handle" />
        </div>
      </div>
      <div>
        <label class="field-label">Add a Reply or Follow-Up Question *</label>
        <textarea id="repBody" class="field" style="min-height:85px;" required minlength="2" maxlength="8000" placeholder="Add a follow-up note, measurement, or tip for other builders..."></textarea>
      </div>
      <div style="display:flex;justify-content:flex-end;">
        <button type="submit" id="repSubmitBtn" class="btn btn-primary btn-sm">💬 Post Reply</button>
      </div>
    </form>
  `;
}

function closeThreadModal() {
  document.getElementById("threadModal").classList.remove("open");
}

async function submitFollowupReply(event, threadId) {
  event.preventDefault();
  const btn = document.getElementById("repSubmitBtn");
  btn.disabled = true;
  btn.textContent = "Posting...";

  const author_name = document.getElementById("repAuthor").value.trim();
  const body = document.getElementById("repBody").value.trim();
  localStorage.setItem("cd3d_author_name", author_name);
  const nowIso = new Date().toISOString();

  try {
    const r1 = await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}/replies`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fields: {
          author_name: toFsVal(author_name),
          body: toFsVal(body),
          is_official: toFsVal(false),
          created_at: toFsVal(nowIso),
        },
      }),
    });
    if (!r1.ok) throw new Error(await r1.text());

    // Bump thread reply_count & flag needs_followup so "check support" alerts @CosplayDad3D
    const t = THREADS.find((x) => x.id === threadId);
    if (t) {
      const nextCount = (parseInt(t.reply_count, 10) || 0) + 1;
      const patchFields = {
        title: toFsVal(t.title),
        body: toFsVal(t.body),
        category: toFsVal(t.category),
        model_ref: toFsVal(t.model_ref || ""),
        author_name: toFsVal(t.author_name),
        status: toFsVal(t.pinned ? t.status : "needs_followup"),
        pinned: toFsVal(Boolean(t.pinned)),
        has_official_reply: toFsVal(Boolean(t.pinned)),
        reply_count: toFsVal(nextCount),
        created_at: toFsVal(t.created_at || nowIso),
        updated_at: toFsVal(nowIso),
      };
      if (t.image_data) patchFields.image_data = toFsVal(t.image_data);
      await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fields: patchFields }),
      });
    }
    showToast("Reply posted!");
    await loadThreads();
    await openThread(threadId);
  } catch (err) {
    showToast("Could not post reply — please try again.");
  }
}

renderCategoryPills();
loadThreads();
