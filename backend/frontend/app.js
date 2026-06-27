/* LiteratureTracker - frontend application */
// ============================================================
//  API URL  Configuration
//  ============================================================
//  Same-origin (dev / Render same-domain) ..... uses origin
//  Separated (Vercel + Render) ................ set below
//     const API = "https://your-app.onrender.com";
// ============================================================
const API_CONFIG_URL = "";
const API = API_CONFIG_URL || window.location.origin;
function $(id) { return document.getElementById(id); }
async function api(url, opts = {}) {
  const r = await fetch(url, {
    headers: { "Content-Type": "application/json" }, ...opts,
  });
  if (!r.ok) throw new Error(await r.text());
  const ct = r.headers.get("content-type") || "";
  if (ct.includes("text/") || ct.includes("json")) return r.json();
  return r;
}
let previewPapers = [];
let previewFiltered = [];

async function updateSidebar() {
  try { const s = await api("/api/stats");
    $("sTotal").textContent = s.total; $("sAnalyzed").textContent = s.analyzed;
    $("sAvgIf").textContent = s.avg_if; $("sAvgScore").textContent = s.avg_score;
    if ($("pTotal")) {
      $("pTotal").textContent = s.total; $("pAnalyzed").textContent = s.analyzed;
      $("pAvgIf").textContent = s.avg_if; $("pAvgScore").textContent = s.avg_score;
    }
  } catch (e) {}
}

function switchTab(n) {
  document.querySelectorAll(".tab-content").forEach(e => e.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(e => e.classList.remove("active"));
  document.getElementById("tab" + n).classList.add("active");
  document.querySelectorAll(".tab-btn")[n - 1].classList.add("active");
  if (n === 2) loadWorkspaces();
  if (n === 3) { loadPapers(); updateSidebar(); }
  if (n === 4) loadJournals();
}

async function doSearch() {
  const q = $("searchQuery").value.trim();
  if (!q) { alert("Keywords required"); return; }
  const rows = parseInt($("rowsSelect").value) || 20;
  const yf = $("yearFrom").value; const yt = $("yearTo").value;
  const im = $("ifMin").value; const ix = $("ifMax").value;
  const srcs = []; document.querySelectorAll(".srcFilter:checked").forEach(c => srcs.push(c.value));
  $("previewArea").innerHTML = '<div class="loading"><div class="spinner"></div>Searching...</div>';
  try {
    const data = await api("/api/search", {
      method: "POST",
      body: JSON.stringify({
        query: q, rows: rows,
        year_from: yf ? parseInt(yf) : null, year_to: yt ? parseInt(yt) : null,
        if_min: im ? parseFloat(im) : null, if_max: ix ? parseFloat(ix) : null,
        sources: srcs.length ? srcs : null,
      }),
    });
    previewPapers = data.results || [];
    renderPreview(previewPapers);
    $("previewToolbar").style.display = "flex";
    await updateSidebar();
  } catch (e) { $("previewArea").innerHTML = "Search failed: " + e.message; }
}

async function fetchToday() {
  $("previewArea").innerHTML = '<div class="loading"><div class="spinner"></div>Loading...</div>';
  try {
    const data = await api("/api/today", { method: "POST", body: JSON.stringify({}) });
    previewPapers = data.results || [];
    renderPreview(previewPapers);
    $("previewToolbar").style.display = "flex";
    await updateSidebar();
  } catch (e) { $("previewArea").innerHTML = "Failed: " + e.message; }
}

function renderPreview(papers) {
  if (!papers || !papers.length) {
    $("previewArea").innerHTML = '<div class="card" style="text-align:center;padding:30px;color:#888">No results</div>';
    $("previewCount").textContent = "0"; return;
  }
  previewFiltered = papers.slice();
  $("previewCount").textContent = papers.length;
  let html = "";
  for (let i = 0; i < papers.length; i++) {
    const p = papers[i];
    const badge = `<span class="badge badge-${p.source}">${p.source}</span>`;
    const authors = p.authors ? p.authors.slice(0, 120) : "";
    const year = p.year || "";
    const journal = p.journal ? `<em>${p.journal}</em>` : "";
    const iv = p.if_value || 0;
    const ab = p.abstract || "";
    html += `<div class="preview-paper">
      <div class="pp-title">${p.title || ""}</div>
      <div class="pp-title-zh" id="tzt_${i}"></div>
      <div class="pp-meta">${authors} ${year} ${journal} ${badge} IF:${iv}</div>
      <div class="pp-meta" style="font-size:11px">${p.doi ? "DOI: " + p.doi : ""}</div>
      <div class="pp-abstract" id="abs_${i}" onclick="this.classList.toggle('expanded')">${ab.slice(0, 300) || "(no abstract)"}</div>
      <div class="pp-abstract-zh" id="azh_${i}"></div>
      <div class="pp-actions">
        <button class="btn btn-secondary btn-xs" onclick="translatePreview(${i})">Translate</button>
        <button class="btn btn-secondary btn-xs" onclick="analyzePreview(${i})">AI Analyze</button>
        <select onchange="if(this.value)acceptPaper(${i},this.value)"><option value="">Accept</option></select>
        <button class="btn btn-success btn-xs" onclick="acceptPaper(${i})">Accept</button>
        <button class="btn btn-danger btn-xs" onclick="deletePreviewPaper(${i})">Delete</button>
      </div></div>`;
  }
  $("previewArea").innerHTML = html;
  loadWSSelects();
}

async function loadWSSelects() {
  try {
    const ws = await api("/api/workspaces");
    if (!ws || !ws.length) return;
    const opts = ws.map(w => `<option value="${w.id}">${w.name}</option>`).join("");
    document.querySelectorAll(".pp-actions select").forEach(s => {
      if (s.options.length <= 1) s.insertAdjacentHTML("beforeend", opts);
    });
  } catch (e) {}
}

function sortBy(field) {
  previewPapers.sort((a, b) => {
    if (field === "year") return (b.year || 0) - (a.year || 0);
    if (field === "if") return (b.if_value || 0) - (a.if_value || 0);
    return 0;
  });
  renderPreview(previewPapers);
}

function deletePreviewPaper(idx) {
  if (idx >= 0 && idx < previewPapers.length) previewPapers.splice(idx, 1);
  renderPreview(previewPapers);
  if (!previewPapers.length) $("previewToolbar").style.display = "none";
}

async function translatePreview(idx) {
  const p = previewPapers[idx]; if (!p) return;
  const key = $("apiKey").value;
  if (!key) { alert("Set DeepSeek API Key in sidebar"); return; }
  $("tzt_" + idx).textContent = "Translating...";
  $("tzt_" + idx).style.display = "block";
  try {
    const r = await fetch("https://api.deepseek.com/v1/chat/completions", {
      method: "POST", headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "deepseek-chat",
        messages: [
          { role: "system", content: 'Translate paper title+abstract to Chinese. Return JSON: {"zh_title":"...","zh_abstract":"..."}' },
          { role: "user", content: "Title: " + p.title + "\nAbstract: " + (p.abstract || "").slice(0, 2000) },
        ], temperature: 0.3, max_tokens: 1000,
      }),
    });
    const d = await r.json();
    const c = d.choices ? d.choices[0].message.content : "";
    try { const j = JSON.parse(c); if (j.zh_title) $("tzt_" + idx).textContent = j.zh_title; if (j.zh_abstract) { $("azh_" + idx).textContent = j.zh_abstract; $("azh_" + idx).style.display = "block"; } } catch (e) {}
  } catch (e) { $("tzt_" + idx).textContent = "Failed: " + e.message; }
}

async function analyzePreview(idx) {
  const p = previewPapers[idx]; if (!p) return;
  const key = $("apiKey").value;
  if (!key) { alert("Set DeepSeek API Key in sidebar"); return; }
  let div = document.getElementById("ana_" + idx);
  if (!div) {
    div = document.createElement("div");
    div.id = "ana_" + idx;
    div.style.cssText = "margin-top:8px;padding:10px;background:#f8f9ff;border-radius:6px;font-size:12px;line-height:1.5";
    document.querySelectorAll(".preview-paper")[idx].appendChild(div);
  }
  div.innerHTML = "Analyzing...";
  try {
    const r = await fetch("https://api.deepseek.com/v1/chat/completions", {
      method: "POST", headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "deepseek-chat",
        messages: [
          { role: "system", content: 'Analyze paper. Return JSON: {content:"study aim 50 chars",method:"method 50 chars",innovation:"innovation 50 chars"}. All Chinese.' },
          { role: "user", content: "Title: " + p.title + "\nAbstract: " + (p.abstract || "").slice(0, 2000) },
        ], temperature: 0.3, max_tokens: 1000,
      }),
    });
    const d = await r.json();
    const c = d.choices ? d.choices[0].message.content : "";
    try { const j = JSON.parse(c); div.innerHTML = "<b>Study:</b> " + j.content + "<br><b>Method:</b> " + j.method + "<br><b>Innovation:</b> " + j.innovation; } catch (e) { div.innerHTML = c.slice(0, 500); }
  } catch (e) { div.innerHTML = "Failed: " + e.message; }
}

async function acceptPaper(idx, wsId) {
  const p = previewPapers[idx]; if (!p) return;
  try {
    const body = { paper: p }; if (wsId) body.workspace_id = parseInt(wsId);
    await api("/api/papers/add", { method: "POST", body: JSON.stringify(body) });
    document.querySelectorAll(".preview-paper")[idx].style.borderLeft = "3px solid #4caf50";
    deletePreviewPaper(idx);
    await updateSidebar();
  } catch (e) { alert("Failed: " + e.message); }
}

async function acceptAllResults() {
  const p = previewFiltered.length ? previewFiltered : previewPapers;
  if (!p.length) return; let c = 0;
  for (const x of p) {
    try { await api("/api/papers/add", { method: "POST", body: JSON.stringify({ paper: x }) }); c++; } catch (e) {}
  }
  alert("Accepted " + c + "/" + p.length);
  previewPapers = []; previewFiltered = []; renderPreview([]);
  $("previewToolbar").style.display = "none"; await updateSidebar();
}

function clearPreview() {
  if (!confirm("Clear preview?")) return;
  previewPapers = []; previewFiltered = []; renderPreview([]);
  $("previewToolbar").style.display = "none";
}

async function loadWorkspaces() {
  try {
    const ws = await api("/api/workspaces"); let h = "<div style=margin-top:8px>";
    for (const w of ws) {
      h += `<div class="workspace-item"><span class="ws-name" onclick="browseWorkspace(${w.id})">${w.name}</span>
        <div><span class="ws-count">${w.paper_count || 0}</span>
        <button class="btn btn-danger btn-xs" onclick="deleteWorkspace(${w.id})" style=margin-left:6px>X</button></div></div>`;
    }
    $("workspaceList").innerHTML = h;
  } catch (e) {}
}

async function createWorkspace() {
  const n = $("wsName").value.trim(); if (!n) return;
  try { await api("/api/workspaces", { method: "POST", body: JSON.stringify({ name: n }) }); $("wsName").value = ""; loadWorkspaces(); } catch (e) { alert(e.message); }
}

async function deleteWorkspace(w) {
  if (!confirm("Delete?")) return; await api("/api/workspaces/" + w, { method: "DELETE" }); loadWorkspaces();
}

async function browseWorkspace(w) {
  $("wsPapers").innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try {
    const ps = await api("/api/workspaces/" + w + "/papers");
    let h = '<div class="card"><h3>Workspace (' + ps.length + " papers)</h3></div>";
    for (const p of ps) h += renderPaperCard(p);
    $("wsPapers").innerHTML = h;
  } catch (e) {}
}

async function loadPapers() {
  $("paperList").innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try {
    const wsVal = $("wsFilter") ? $("wsFilter").value : "";
    const url = wsVal ? "/api/papers?ws=" + wsVal : "/api/papers";
    const papers = await api(url);
    let h = '<div style="font-size:13px;color:#888;margin-bottom:8px">Total: ' + papers.length + "</div>";
    for (const p of papers) h += renderPaperCard(p);
    $("paperList").innerHTML = h;
  } catch (e) {}
}

function renderPaperCard(p) {
  const s = p.is_selected ? "checked" : ""; const iv = p.if_value || 0; const sc = p.ai_score || 0; const cmp = iv * 0.4 + sc * 0.6;
  return `<div class="preview-paper">
    <div class="row"><input type="checkbox" ${s} onchange=toggleSelect(${p.id},this.checked)><div class="pp-title" style="flex:1">${p.title || ""}</div></div>
    <div class="pp-meta">${p.authors || ""} ${p.year || ""} <em>${p.journal || ""}</em></div>
    <div class="pp-meta">IF: ${iv} | Rel: ${sc.toFixed(1)} | Score: ${cmp.toFixed(1)}${p.doi ? " | DOI: " + p.doi : ""}</div>
    ${p.ai_summary ? '<div style="font-size:12px;color:#4a6cf7;margin:4px 0">' + p.ai_summary + "</div>" : ""}
    ${p.abstract_text ? '<div class="pp-abstract">' + p.abstract_text.slice(0, 200) + "</div>" : ""}
    <div class="pp-actions">
      ${p.doi ? '<a href="https://doi.org/' + p.doi + '" target="_blank" class="btn btn-secondary btn-xs">DOI</a>' : ""}
      <button class="btn btn-secondary btn-xs" onclick="translateLibraryPaper(${p.id})">Translate</button>
      <select onchange="movePaper(${p.id},this.value)"><option value="">Move...</option></select>
    </div></div>`;
}

async function toggleSelect(p, v) {
  await api("/api/papers/" + p + "/select", { method: "POST", body: JSON.stringify({ selected: v }) });
}

async function movePaper(p, w) {
  if (!w) return; await api("/api/papers/" + p + "/workspace", { method: "POST", body: JSON.stringify({ workspace_id: parseInt(w) }) }); loadPapers();
}

async function translateLibraryPaper(p) {
  const r = await api("/api/papers/" + p + "/translate", { method: "POST" });
  alert("Title: " + (r.zh_title || "-") + "\nAbstract: " + ((r.zh_abstract || "").slice(0, 200)));
}

async function exportPapers(f) {
  const r = await fetch("/api/papers/export", { method: "POST", body: JSON.stringify({ format: f }) });
  const b = await r.blob(); const u = URL.createObjectURL(b); const a = document.createElement("a");
  a.href = u; a.download = "papers." + f; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(u);
}

async function batchAnalyze() {
  $("paperList").innerHTML = '<div class="loading"><div class="spinner"></div>Analyzing...</div>';
  try {
    const r = await api("/api/papers/batch-analyze", { method: "POST", body: "{}" });
    alert("Analyzed " + r.analyzed + " papers");
    loadPapers();
  } catch (e) { alert("Failed: " + e.message); }
}

async function loadJournals() {
  try {
    const d = await api("/api/journals"); const js = d.journals || []; const tm = d.tag_map || {}; let h = "";
    for (const j of js) {
      const tg = j.tags ? j.tags.split(",").map(t => tm[t] || t).join(", ") : "";
      h += `<tr onclick="filterByJournal('${j.name.replace(/'/g, "")}')"><td>${j.name}</td><td>${j.abbreviation || ""}</td><td>${j.if}</td><td>${tg}</td><td>${j.category === "english" ? "EN" : "CN"}</td></tr>`;
    }
    $("journalBody").innerHTML = h; updateJournalDist();
  } catch (e) { $("journalBody").innerHTML = '<tr><td colspan="5">' + e.message + "</td></tr>"; }
}

async function filterByJournal(n) {
  switchTab(3); const ps = await api("/api/journals/papers/" + encodeURIComponent(n));
  let h = '<div class="card">Journal: ' + n + " (" + ps.length + " papers)</div>";
  for (const p of ps) h += renderPaperCard(p);
  $("paperList").innerHTML = h;
}

async function updateJournalDist() {
  const dist = await api("/api/journals/distribution");
  if (!dist.length) return; const mx = Math.max(...dist.map(d => d.count));
  let h = "<div style=font-size:12px;color:#888>Distribution (top 15)</div>";
  for (const d of dist.slice(0, 15)) {
    h += `<div style="display:flex;align-items:center;margin:2px 0;font-size:11px">
      <span style="width:160px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${d.journal}</span>
      <div style="flex:1;height:12px;background:#eee;border-radius:4px;margin:0 6px">
        <div style="height:100%;width:${(d.count / mx * 100).toFixed(0)}%;background:#4a6cf7;border-radius:4px"></div></div>
      <span style="width:30px;text-align:right">${d.count}</span></div>`;
  }
  $("journalDist").innerHTML = h;
}

$("graphThreshold").addEventListener("input", () => $("thresholdVal").textContent = parseFloat($("graphThreshold").value).toFixed(2));
$("graphMinScore").addEventListener("input", () => $("minScoreVal").textContent = parseFloat($("graphMinScore").value).toFixed(1));

async function generateGraph() {
  const th = parseFloat($("graphThreshold").value); const ms = parseFloat($("graphMinScore").value);
  $("graphArea").innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try { const r = await api("/api/network/graph", { method: "POST", body: JSON.stringify({ threshold: th, min_score: ms }) }); $("graphArea").innerHTML = r.html + (r.node_count ? '<br><span style="font-size:11px;color:#888">Nodes: ' + r.node_count + "</span>" : ""); } catch (e) {}
}

function clearJournalFilter() { document.querySelectorAll(".journal-checklist input").forEach(c => c.checked = false); }

async function init() {
  try {
    const d = await api("/api/journals"); const tj = (d.journals || []).filter(j => j.category === "english" && j.if >= 5).slice(0, 25); let h = "";
    for (const j of tj) h += `<label><input type="checkbox" class="jfilter" value="${j.name.replace(/'/g, "")}"> ${j.name.slice(0, 30)}</label>`;
    $("journalChecklist").innerHTML = h;
  } catch (e) {}
  updateSidebar();
  setInterval(() => { loadWSSelects(); }, 3000);
}
document.addEventListener("DOMContentLoaded", init);

