/* NodePulse page 壳层模块：二维码、复制/导入、安卓壳更新、主题与启动。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
/* ===== 二维码（qrcode-generator，MIT，按需懒加载） ===== */
let qrLibPromise = null;
let qrReqSeq = 0;
function loadQrLib() {
  if (typeof window.qrcode === "function") return Promise.resolve(window.qrcode);
  if (qrLibPromise) return qrLibPromise;
  qrLibPromise = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "./vendor/qrcode.js";
    s.async = true;
    s.onload = () => {
      if (typeof window.qrcode === "function") resolve(window.qrcode);
      else { qrLibPromise = null; reject(new Error("QR 组件不可用")); }
    };
    s.onerror = () => { qrLibPromise = null; reject(new Error("QR 组件加载失败，请检查网络后重试")); };
    document.head.appendChild(s);
  });
  return qrLibPromise;
}
async function openQr(title, url) {
  const dlg = el("qr-dialog");
  if (!dlg) return;
  const seq = ++qrReqSeq;
  el("qr-title").textContent = title + " · 二维码";
  el("qr-url").textContent = url;
  el("qr-box").textContent = "正在生成二维码…";
  if (!dlg.open) dlg.showModal();
  try {
    const qrCode = await loadQrLib();
    if (seq !== qrReqSeq) return;
    const qr = qrCode(0, "M");
    qr.addData(url);
    qr.make();
    el("qr-box").innerHTML = qr.createSvgTag({ cellSize: 5, margin: 4, scalable: false });
  } catch (e) {
    if (seq === qrReqSeq) el("qr-box").textContent = "二维码组件加载失败，请直接复制下方地址";
  }
}
function makeQrBtn(url, title) {
  const btn = document.createElement("button");
  btn.type = "button"; btn.className = "btn btn-plain btn-sm"; btn.textContent = "二维码";
  btn.addEventListener("click", () => openQr(title, url));
  return btn;
}
function decorateQrButtons() {
  const items = [
    ["copy-sub", SUB_URL, "Clash 主订阅"],
    ["fmt-copy-auto", AUTO_SUB_URL, "智能订阅入口"],
    ["copy-lite", LITE_URL, "轻量订阅"],
    ["fmt-copy-stable", STABLE_URL, "稳定优先"],
    ["fmt-copy-pure", PURE_URL, "纯净优先"],
    ["fmt-copy-ai", AI_URL, "AI 全通"],
    ["fmt-copy-media", MEDIA_URL, "流媒体全通"],
    ["fmt-copy-asia", ASIA_URL, "亚洲专线"],
    ["fmt-copy-fast", FAST_URL, "高速优先"],
    ["fmt-copy-asia-fast", ASIA_FAST_URL, "亚洲高速"],
    ["fmt-copy-v2ray", V2RAY_URL, "v2ray 分享链接"],
    ["fmt-copy-shadowrocket", SHADOWROCKET_URL, "Shadowrocket 专用"],
    ["fmt-copy-singbox", SINGBOX_URL, "sing-box 配置"],
  ];
  items.forEach(([id, url, title]) => {
    const btn = el(id);
    if (!btn || !btn.parentElement) return;
    if (btn.parentElement.querySelector(`[data-qr-for="${id}"]`)) return;
    const q = makeQrBtn(url, title);
    q.dataset.qrFor = id;
    btn.parentElement.insertBefore(q, btn.nextSibling);
  });
}

function renderExtraFormats() {
  const box = el("extra-formats");
  if (!box) return;
  box.innerHTML = "";
  EXTRA_FORMATS.forEach(f => {
    const row = document.createElement("div"); row.className = "fmt-row";
    const info = document.createElement("div"); info.className = "fmt-info";
    const b = document.createElement("b"); b.textContent = `${f.name} · ${f.file}`;
    const sp = document.createElement("span");
    const fmtInfo = outputInfo(f.file);
    const countNote = fmtInfo
      ? `当前 ${fmtInfo.count} 个节点${Number(fmtInfo.skipped || 0) > 0 ? `（${fmtInfo.skipped} 个不兼容节点已跳过）` : ""}。`
      : "";
    sp.textContent = `${f.desc} ${countNote}地址：${BASE_URL}/${f.file}`;
    info.append(b, sp);
    const actions = document.createElement("div"); actions.className = "fmt-actions";
    const copy = document.createElement("button"); copy.type = "button"; copy.className = "btn btn-plain btn-sm"; copy.textContent = "复制地址";
    copy.addEventListener("click", () => copyText(`${BASE_URL}/${f.file}`, `${f.name} 订阅地址已复制`, `${f.name}：${BASE_URL}/${f.file}`));
    const qr = makeQrBtn(`${BASE_URL}/${f.file}`, f.name);
    const dl = document.createElement("a"); dl.className = "btn btn-plain btn-sm"; dl.href = f.file; dl.download = f.file; dl.textContent = "下载";
    actions.append(copy, qr, dl); row.append(info, actions); box.appendChild(row);
  });
}

/* ===== 复制（Android 桥 → Clipboard API → execCommand 兜底） ===== */
async function copyText(text, okMsg, fallback) {
  if (window.NodePulseAndroid && typeof window.NodePulseAndroid.copyText === "function") {
    try { window.NodePulseAndroid.copyText(text); showToast(okMsg); return true; } catch (_) {}
  }
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      await navigator.clipboard.writeText(text);
      showToast(okMsg);
      return true;
    }
  } catch (_) {}
  try {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    ta.setSelectionRange(0, ta.value.length);
    const ok = document.execCommand("copy");
    ta.remove();
    if (ok) { showToast(okMsg); return true; }
  } catch (_) {}
  showToast(fallback || "复制失败，请手动复制");
  return false;
}

/* ===== 事件绑定 ===== */
el("search").addEventListener("input", e => { queryText = e.target.value; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
document.addEventListener("click", e => {
  document.querySelectorAll("details.multi-select[open]").forEach(d => { if (!d.contains(e.target)) d.removeAttribute("open"); });
});
el("filter-grade").addEventListener("change", e => { minGrade = e.target.value || ""; pageLimit = PAGE_SIZE; renderQuality(); renderFilterSummary(); renderNodes(); updateNodesHash(); });
el("filter-streak").addEventListener("change", e => { minStreak = Number(e.target.value) || 0; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
el("filter-estmax").addEventListener("change", e => { minEst = Number(e.target.value) || 0; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-delaymax")) el("filter-delaymax").addEventListener("change", e => { maxDelay = Number(e.target.value) || 0; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-unlock")) el("filter-unlock").addEventListener("change", e => { activeUnlock = e.target.value || ""; pageLimit = PAGE_SIZE; renderQuality(); renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-speed")) el("filter-speed").addEventListener("change", e => { minSpeed = Number(e.target.value) || 0; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-upload")) el("filter-upload").addEventListener("change", e => { minUpload = Number(e.target.value) || 0; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-loss")) el("filter-loss").addEventListener("change", e => { maxLoss = e.target.value === "" ? -1 : Number(e.target.value); pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-ssh")) el("filter-ssh").addEventListener("change", e => { sshOnly = e.target.checked; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
if (el("filter-dnsok")) el("filter-dnsok").addEventListener("change", e => { dnsOkOnly = e.target.checked; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
el("filter-fav").addEventListener("change", e => { favOnly = e.target.checked; pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash(); });
el("sort").addEventListener("change", e => { sortMode = e.target.value; pageLimit = PAGE_SIZE; renderNodes(); updateNodesHash(); });
el("check-grade").addEventListener("change", e => { checkGrade = e.target.value || ""; checkLimit = CHECK_PAGE_SIZE; renderCheck(); updateCheckHash(); });
el("check-service").addEventListener("change", e => { checkService = e.target.value || ""; checkLimit = CHECK_PAGE_SIZE; renderCheck(); updateCheckHash(); });
el("check-sort").addEventListener("change", e => { checkSort = e.target.value || "purity-desc"; checkLimit = CHECK_PAGE_SIZE; renderCheck(); updateCheckHash(); });
el("check-mismatch").addEventListener("change", e => { checkMismatch = e.target.checked; checkLimit = CHECK_PAGE_SIZE; renderCheck(); updateCheckHash(); });
el("check-more").addEventListener("click", () => { checkLimit += CHECK_PAGE_SIZE; renderCheck(); });
el("region-sort").addEventListener("change", e => {
  regionSort = e.target.value || "count";
  renderRegions();
  if (parseHash().view === "regions") {
    const h = regionsHash();
    if (location.hash !== h) history.replaceState(null, "", h);
  }
});
el("reload").addEventListener("click", () => reloadData(true));
function bindImport(id) {
  const a = el(id);
  if (!a) return;
  a.addEventListener("click", () => {
    showToast("正在唤起 Clash…没反应请先安装 Clash Verge / Clash Meta / FlClash，或复制订阅链接手动导入");
  });
}
["import-sub", "import-lite", "qv-import"].forEach(bindImport);
el("copy-sub").addEventListener("click", () => copyText(SUB_URL, "订阅链接已复制", "复制失败，请手动复制"));
el("share-sub").addEventListener("click", async () => {
  const title = "NodePulse · 公开节点订阅";
  const text = `NodePulse 每 30 分钟自动探测的公开节点订阅：${SUB_URL}`;
  const bridge = window.NodePulseAndroid;
  if (bridge && typeof bridge.shareText === "function") {
    try { bridge.shareText(text); return; } catch (_) {}
  }
  if (navigator.share) {
    try { await navigator.share({ title, text, url: SUB_URL }); return; } catch (_) {}
  }
  copyText(SUB_URL, "当前浏览器不支持分享，已复制订阅链接", "请手动复制订阅链接：" + SUB_URL);
});
el("copy-lite").addEventListener("click", () => copyText(LITE_URL, "轻量订阅链接已复制", "轻量订阅：" + LITE_URL));
el("qv-copy").addEventListener("click", () => copyText(SUB_URL, "订阅链接已复制", "复制失败，请手动复制"));
el("qv-copy-lite").addEventListener("click", () => copyText(LITE_URL, "轻量订阅链接已复制", "轻量订阅：" + LITE_URL));
el("dlg-close").addEventListener("click", () => el("node-dialog").close());
el("node-dialog").addEventListener("click", e => { if (e.target === el("node-dialog")) el("node-dialog").close(); });
el("compare-close").addEventListener("click", () => closeCompareDialog());
el("compare-dialog").addEventListener("close", () => stripCompareParamFromHash());
el("compare-dialog").addEventListener("click", e => { if (e.target === el("compare-dialog")) closeCompareDialog(); });
el("qr-close").addEventListener("click", () => el("qr-dialog").close());
el("qr-dialog").addEventListener("click", e => { if (e.target === el("qr-dialog")) el("qr-dialog").close(); });
el("ip-run").addEventListener("click", runIpCheck);
el("ip-compare").addEventListener("change", () => { if (ipState) renderIpResult(); });
el("ip-speed-run").addEventListener("click", runNetworkSpeedTest);
el("ip-speed-copy").addEventListener("click", () => {
  if (!speedState) { showToast("先测一次本机网络"); return; }
  copyText(speedShareText(), "复测结果已复制", "复制失败，请手动复制");
});
el("fmt-copy-stable").addEventListener("click", () => copyText(STABLE_URL, "稳定优先订阅地址已复制", "稳定优先：" + STABLE_URL));
el("fmt-copy-pure").addEventListener("click", () => copyText(PURE_URL, "纯净优先订阅地址已复制", "纯净优先：" + PURE_URL));
el("fmt-copy-ai").addEventListener("click", () => copyText(AI_URL, "AI 全通订阅地址已复制", "AI 全通：" + AI_URL));
el("fmt-copy-media").addEventListener("click", () => copyText(MEDIA_URL, "流媒体全通订阅地址已复制", "流媒体全通：" + MEDIA_URL));
el("fmt-copy-auto").addEventListener("click", () => copyText(AUTO_SUB_URL, "智能订阅地址已复制", "智能订阅：" + AUTO_SUB_URL));
el("fmt-copy-asia").addEventListener("click", () => copyText(ASIA_URL, "亚洲专线订阅地址已复制", "亚洲专线：" + ASIA_URL));
el("fmt-copy-fast").addEventListener("click", () => copyText(FAST_URL, "高速优先订阅地址已复制", "高速优先：" + FAST_URL));
el("fmt-copy-asia-fast").addEventListener("click", () => copyText(ASIA_FAST_URL, "亚洲高速订阅地址已复制", "亚洲高速：" + ASIA_FAST_URL));
el("fmt-copy-shadowrocket").addEventListener("click", () => copyText(SHADOWROCKET_URL, "Shadowrocket 订阅地址已复制", "Shadowrocket：" + SHADOWROCKET_URL));
el("fmt-copy-lite").addEventListener("click", () => copyText(LITE_URL, "轻量订阅地址已复制", "轻量订阅：" + LITE_URL));
el("fmt-copy-v2ray").addEventListener("click", () => copyText(V2RAY_URL, "通用订阅地址已复制", "通用订阅：" + V2RAY_URL));
el("fmt-copy-singbox").addEventListener("click", () => copyText(SINGBOX_URL, "sing-box 配置地址已复制", "sing-box 配置：" + SINGBOX_URL));
el("cf-generate").addEventListener("click", generateCustomSubscription);
el("cf-download").addEventListener("click", downloadCustomSubscription);
el("cf-copy").addEventListener("click", () => { if (!customOutput) { showToast("请先生成定制配置"); return; } copyText(customOutput, `定制 ${customLabel} 已复制`, "复制失败，请在预览框里手动全选复制"); });
function cmpSemver(a, b) {
  const pa = String(a || "").replace(/^v/, "").split(".").map(x => parseInt(x, 10) || 0);
  const pb = String(b || "").replace(/^v/, "").split(".").map(x => parseInt(x, 10) || 0);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
    const d = (pa[i] || 0) - (pb[i] || 0);
    if (d) return d;
  }
  return 0;
}
function checkShellUpdate() {
  const box = el("shell-update");
  if (!box) return;
  const bridge = window.NodePulseAndroid;
  const m = (navigator.userAgent || "").match(/NodePulseAndroid\/(\d+(?:\.\d+)*)/);
  let cur = m ? m[1] : "";
  if (!cur && bridge && typeof bridge.appVersion === "function") {
    try { cur = String(bridge.appVersion() || ""); } catch (_) { cur = ""; }
  }
  if (!cur || cmpSemver(cur, ANDROID_SHELL_VERSION) >= 0) return;
  const skipKey = "nodepulse:update-skip:" + cur + ":" + ANDROID_SHELL_VERSION;
  try { if (localStorage.getItem(skipKey) === "1") return; } catch (_) {}
  const needsReinstall = cmpSemver(cur, ANDROID_SIGNED_FROM) < 0;
  el("shell-update-text").textContent = needsReinstall
    ? `安卓客户端有新版本 v${ANDROID_SHELL_VERSION}（当前 v${cur}）。v${ANDROID_SIGNED_FROM} 起改用固定发布签名，首次升级请先卸载旧版，再安装新版 APK（App 内本地收藏会清空）。`
    : `安卓客户端有新版本 v${ANDROID_SHELL_VERSION}（当前 v${cur}），下载新版 APK 覆盖安装即可。`;
  box.hidden = false;
  el("shell-update-dismiss").addEventListener("click", () => {
    box.hidden = true;
    try { localStorage.setItem(skipKey, "1"); } catch (_) {}
  });
  el("shell-update-link").addEventListener("click", e => {
    if (bridge && typeof bridge.openExternal === "function") {
      e.preventDefault();
      try { bridge.openExternal(ANDROID_APK_URL); return; } catch (_) {}
    }
    location.href = ANDROID_APK_URL;
  });
}
(function initPlatformUi() {
  const ua = navigator.userAgent || "";
  const isAndroid = /Android/i.test(ua), inApp = /NodePulseAndroid/i.test(ua);
  if (isAndroid && !inApp) { const tip = el("android-tip"); if (tip) tip.hidden = false; }
  if (inApp) {
    const hint = el("dl-hint");
    const m = ua.match(/NodePulseAndroid\/(\d+(?:\.\d+)*)/);
    const cur = m ? m[1] : "";
    if (hint) {
      hint.textContent = (!cur || cmpSemver(cur, ANDROID_SIGNED_FROM) < 0)
        ? `你正在 NodePulse 安卓客户端内（当前 v${cur || "旧版"}）：网页内容会随站点自动更新。v${ANDROID_SIGNED_FROM} 起改用固定发布签名，首次升级请先卸载旧版，再安装新版 APK（App 内本地收藏会清空）；之后可直接覆盖安装。`
        : "你正在 NodePulse 安卓客户端内：网页内容会随站点自动更新，不需要重复安装；只有客户端壳发布新版本时才需要下载新的 APK 覆盖安装，节点订阅和本地设置不会丢。";
    }
    const btn = el("android-download");
    if (btn) { btn.textContent = "下载 / 更新安卓客户端 APK"; }
  }
  checkShellUpdate();
})();
const THEME_KEY = "nodepulse:theme";
function applyTheme(theme) {
  const dark = theme === "dark";
  if (dark) document.documentElement.dataset.theme = "dark";
  else delete document.documentElement.dataset.theme;
  const btn = el("theme-toggle");
  if (btn) btn.textContent = dark ? "☀ 亮色" : "◐ 暗色";
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", dark ? "#0f1714" : "#17352d");
}
(function initTheme() {
  let saved = "light";
  try { saved = localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light"; } catch (_) {}
  applyTheme(saved);
  el("theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem(THEME_KEY, next); } catch (_) {}
    applyTheme(next);
  });
})();
window.addEventListener("hashchange", applyView);

applyView();
render();
decorateQrButtons();
setInterval(updateFreshness, 30000);
setInterval(() => { if (!document.hidden) reloadData(false); }, 300000);
