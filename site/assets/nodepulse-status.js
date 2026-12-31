/* NodePulse page 状态模块：新鲜度、来源列表、产物计数、总渲染与 data.json 增量刷新。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
/* ===== 新鲜度 / 来源 / 读取 ===== */
function updateFreshness() {
  const min = minutesAgo();
  const status = el("fresh-status"), sub = el("fresh-sub"), ov = el("ov-fresh");
  if (!status || !sub) return;
  if (min == null) { if (ov) ov.textContent = "每 30 分钟一轮"; return; }
  sub.textContent = `上次 ${agoText(min)} · 每 30 分钟刷新`;
  if (ov) ov.textContent = `上次刷新 ${agoText(min)} · 每 30 分钟一轮`;
  if (min > 120) {
    status.textContent = "刷新可能延迟";
    status.classList.add("stale");
    sub.textContent = `数据 ${agoText(min)}更新，可稍后再来`;
  } else {
    status.textContent = "自动采集运行中";
    status.classList.remove("stale");
  }
}
function sourceHealthSummary(sources) {
  const sh = (data.source_health && typeof data.source_health === "object" && !Array.isArray(data.source_health)) ? data.source_health : null;
  const okN = sources.filter(x => x.ok !== false).length;
  const failed = sources.filter(x => x.ok === false);
  const web = sources.filter(x => x.via === "web");
  const webOk = web.filter(x => x.ok !== false).length;
  const newFailed = sh && Array.isArray(sh.new_failed) ? sh.new_failed.slice() : [];
  const recovered = sh && Array.isArray(sh.recovered) ? sh.recovered.slice() : [];
  const persistent = sh && Array.isArray(sh.persistent_failed) ? sh.persistent_failed.slice() : [];
  const compared = !!(sh && sh.compared);
  return { sh, okN, failed, web, webOk, newFailed, recovered, persistent, compared, total: sources.length };
}
function renderSourceHealth(sources) {
  const box = el("source-health");
  if (!box) return;
  const info = sourceHealthSummary(sources);
  box.innerHTML = "";
  if (!info.total) { box.hidden = true; return; }
  box.hidden = false;
  const addPill = (cls, text) => {
    const pill = document.createElement("span");
    pill.className = "sh-pill" + (cls ? " " + cls : "");
    pill.textContent = text;
    box.appendChild(pill);
    return pill;
  };
  addPill(info.failed.length ? "warn" : "ok", `源健康 ${info.okN}/${info.total} 正常`);
  if (info.web.length) addPill(info.webOk === info.web.length ? "ok" : "warn", `网页源 ${info.webOk}/${info.web.length}`);
  if (info.compared) {
    if (info.newFailed.length) addPill("warn", `新增失败 ${info.newFailed.length}`);
    if (info.recovered.length) addPill("ok", `恢复 ${info.recovered.length}`);
    if (info.persistent.length) addPill("muted", `持续失败 ${info.persistent.length}`);
    if (!info.newFailed.length && !info.recovered.length && !info.persistent.length) addPill("muted", "与上一轮一致");
  }
  if (info.failed.length) {
    const names = info.failed.slice(0, 4).map(x => x.name || "source").join("、");
    const extra = info.failed.length > 4 ? ` 等 ${info.failed.length} 个` : "";
    const txt = document.createElement("span");
    txt.className = "sh-failed-names";
    txt.textContent = `${names}${extra}${info.newFailed.length ? "（含新增失败）" : ""}`;
    box.appendChild(txt);
  }
}
function renderSources() {
  const s = el("sources");
  if (!s) return;
  s.innerHTML = "";
  const sources = Array.isArray(data.sources) ? data.sources : [];
  const srcN = sources.length;
  if (srcN) document.querySelectorAll(".src-count").forEach(x => { x.textContent = srcN; });
  const info = sourceHealthSummary(sources);
  const newSet = new Set(info.newFailed);
  const recoveredSet = new Set(info.recovered);
  const persistentSet = new Set(info.persistent);
  sources.forEach(it => {
    const key = String(it.url || it.name || "").trim();
    const failed = it.ok === false;
    let cls = "source";
    let suffix = failed ? "失败" : String(it.count || 0);
    if (failed && newSet.has(key)) { cls += " bad new-bad"; suffix = "新增失败"; }
    else if (failed && persistentSet.has(key)) { cls += " bad persistent-bad"; suffix = "持续失败"; }
    else if (failed) cls += " bad";
    if (!failed && recoveredSet.has(key)) { cls += " recovered"; suffix += " · 恢复"; }
    const i = document.createElement("span");
    i.className = cls;
    i.textContent = `${it.name || "source"} · ${suffix}`;
    i.title = [it.error, it.article ? `最新文章 ${it.article}${it.article_date ? "（" + it.article_date + "）" : ""}` : "", it.resolved ? `解析 ${it.resolved.length} 个订阅` : "", it.url].filter(Boolean).join("\n");
    s.appendChild(i);
  });
  renderSourceHealth(sources);
}
function outputInfo(file) {
  const formats = (data.outputs && data.outputs.formats) || {};
  const info = formats[file];
  return info && Number.isFinite(Number(info.count)) ? info : null;
}
function outputCount(file, fallback) {
  const info = outputInfo(file);
  if (info && Number.isFinite(Number(info.count))) return Number(info.count);
  return typeof fallback === "function" ? fallback() : 0;
}
function renderPresetCounts() {
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  const asiaCodes = new Set(["HK", "TW", "JP", "KR", "SG", "MO"]);
  const aiOk = n => unlockDataReady()
    ? (unlockFull(n, "chatgpt") && unlockAny(n, "claude") && unlockAny(n, "gemini"))
    : ["chatgpt", "claude", "gemini"].every(id => Array.isArray(n.svc) && n.svc.includes(id));
  const mediaOk = n => unlockDataReady()
    ? (unlockFull(n, "netflix") && unlockFull(n, "disney") && unlockAny(n, "youtube") && unlockAny(n, "tiktok"))
    : ["youtube", "netflix", "disney", "tiktok"].every(id => Array.isArray(n.svc) && n.svc.includes(id));
  const fallbacks = {
    "clash.yaml": () => nodes.length,
    "clash-lite.yaml": () => Math.min(30, nodes.length),
    "clash-stable.yaml": () => nodes.filter(n => Number(n.streak || 1) >= 2).length,
    "clash-pure.yaml": () => nodes.filter(n => typeof n.purity === "number" && n.purity >= 60).length,
    "clash-ai.yaml": () => nodes.filter(aiOk).length,
    "clash-media.yaml": () => nodes.filter(mediaOk).length,
    "clash-asia.yaml": () => nodes.filter(n => asiaCodes.has(String(n.region_code || "").toUpperCase())).length,
    "clash-fast.yaml": () => nodes.filter(n => typeof n.speed_kbps === "number" && n.speed_kbps >= 1500).length,
    "clash-asia-fast.yaml": () => nodes.filter(n => asiaCodes.has(String(n.region_code || "").toUpperCase()) && typeof n.speed_kbps === "number" && n.speed_kbps >= 1500).length,
    "singbox.json": () => nodes.filter(n => SINGBOX_TYPES.has(String(n.type || "").toLowerCase())).length,
    "v2ray.txt": () => nodes.filter(n => ["vless", "vmess", "trojan", "ss", "hysteria2", "tuic"].includes(String(n.type || "").toLowerCase())).length,
  };
  fallbacks["shadowrocket.txt"] = fallbacks["v2ray.txt"];
  const mapping = {
    "fmt-clash-count": "clash.yaml", "fmt-stable-count": "clash-stable.yaml", "fmt-pure-count": "clash-pure.yaml",
    "fmt-lite-count": "clash-lite.yaml", "fmt-singbox-count": "singbox.json", "fmt-asia-count": "clash-asia.yaml",
    "fmt-fast-count": "clash-fast.yaml", "fmt-asia-fast-count": "clash-asia-fast.yaml", "fmt-ai-count": "clash-ai.yaml",
    "fmt-media-count": "clash-media.yaml", "fmt-v2ray-count": "v2ray.txt", "fmt-shadowrocket-txt-count": "shadowrocket.txt",
  };
  for (const [id, file] of Object.entries(mapping)) {
    const node = el(id);
    if (node) node.textContent = String(outputCount(file, fallbacks[file]));
  }
}
function render() {
  const fv = el("footer-version");
  if (fv) fv.textContent = data.version || "—";
  updateFavCount();
  populateFilters();
  syncFilterControls();
  renderSceneBar();
  populateCustomizer();
  populateIpCompare();
  renderPresetCounts();
  renderExtraFormats();
  el("check-grade").value = checkGrade;
  el("check-service").value = checkService;
  el("check-mismatch").checked = checkMismatch;
  el("check-sort").value = checkSort;
  el("region-sort").value = regionSort;
  renderOverview();
  renderRegionChips();
  renderSpark();
  renderQuality();
  renderRegions();
  renderFilterSummary();
  renderNodes();
  renderCheck();
  updateFreshness();
  renderSources();
  if (speedState) renderSpeedResult();
  const alive = Number(data.alive);
  el("hint").textContent = alive
    ? `最近一次采集在 ${formatTime(data.generated_at)} 完成。延迟为海外采集机 3 次中位值、纯净度与服务连通均为当轮探测的参考值；公共节点随时可能失效。`
    : "还没有可展示的数据，等采集脚本跑完第一轮。";
}
async function reloadData(manual = false) {
  try {
    const r = manual
      ? await fetch(`./data.json?ts=${Date.now()}`, { cache: "no-store" })
      : await fetch("./data.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(String(r.status));
    const next = await r.json();
    if (!next || typeof next !== "object" || !Array.isArray(next.nodes) || !Array.isArray(next.sources)) {
      throw new Error("invalid data.json shape");
    }
    data = normalizeSnapshot(next);
    proxyCache = null;
    pruneCompareKeys();
    render();
    const cdlg = el("compare-dialog");
    if (cdlg && cdlg.open) renderCompareDialog();
    if (manual) showToast("已读取最新采集结果");
  } catch (e) {
    if (manual) showToast("读取失败，当前仍是内置快照");
    else el("hint").textContent = "当前展示内置快照，稍后会自动重试读取最新 data.json。";
  }
}
