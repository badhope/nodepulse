/* NodePulse page 核心模块：常量、全局状态、收藏/对比、格式化、hash 路由与视图切换。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
const BASE_URL = "https://nodepulse.badhope.top";
const ANDROID_SHELL_VERSION = "0.14.0";
const ANDROID_SIGNED_FROM = "0.11.0";
const ANDROID_APK_URL = "https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk";
const SUB_URL = BASE_URL + "/clash.yaml";
const LITE_URL = BASE_URL + "/clash-lite.yaml";
const STABLE_URL = BASE_URL + "/clash-stable.yaml";
const PURE_URL = BASE_URL + "/clash-pure.yaml";
const AI_URL = BASE_URL + "/clash-ai.yaml";
const MEDIA_URL = BASE_URL + "/clash-media.yaml";
const ASIA_URL = BASE_URL + "/clash-asia.yaml";
const FAST_URL = BASE_URL + "/clash-fast.yaml";
const ASIA_FAST_URL = BASE_URL + "/clash-asia-fast.yaml";
const AUTO_SUB_URL = BASE_URL + "/sub";
const V2RAY_URL = BASE_URL + "/v2ray.txt";
const SHADOWROCKET_URL = BASE_URL + "/shadowrocket.txt";
const SINGBOX_URL = BASE_URL + "/singbox.json";
const EXTRA_FORMATS = [
  { file: "surge.conf", name: "Surge", desc: "Surge / Surge Mac 配置（含支持的协议节点，不支持的自动跳过）。" },
  { file: "surfboard.conf", name: "Surfboard", desc: "Surfboard 配置，安卓 Surfboard 可直接导入。" },
  { file: "quantumultx.conf", name: "Quantumult X", desc: "Quantumult X 配置文件（支持协议自动转换）。" },
  { file: "loon.conf", name: "Loon", desc: "Loon 配置文件，支持常见协议节点。" },
  { file: "shadowrocket.conf", name: "Shadowrocket 配置", desc: "Shadowrocket 完整配置文件；纯 Base64 列表可用上面的 shadowrocket.txt。" },
  { file: "stash.yaml", name: "Stash", desc: "Stash YAML 配置，兼容 iOS Stash。" },
  { file: "egern.yaml", name: "Egern", desc: "Egern YAML 配置，适合 iOS Egern 用户。" },
  { file: "xray.json", name: "Xray JSON", desc: "Xray 配置（mixed 入站 127.0.0.1:7890），供支持 Xray JSON 的客户端导入。" },
  { file: "uri.txt", name: "URI 明文链接", desc: "逐行明文分享链接（vless / vmess / trojan / ss / hysteria2 / tuic），便于复制单个节点或脚本处理。" },
];
const PAGE_SIZE = 60;
const CHECK_PAGE_SIZE = 50;
const SERVICES = [
  { id: "google", name: "Google" }, { id: "youtube", name: "YouTube" }, { id: "github", name: "GitHub" },
  { id: "chatgpt", name: "ChatGPT" }, { id: "claude", name: "Claude" }, { id: "gemini", name: "Gemini" },
  { id: "netflix", name: "Netflix" }, { id: "disney", name: "Disney+" }, { id: "tiktok", name: "TikTok" },
  { id: "spotify", name: "Spotify" }, { id: "telegram", name: "Telegram" }, { id: "x", name: "X" },
];
const UNLOCK_PLATFORMS = [
  { id: "chatgpt", name: "ChatGPT", short: "GPT" },
  { id: "claude", name: "Claude", short: "CL" },
  { id: "gemini", name: "Gemini", short: "GM" },
  { id: "youtube", name: "YouTube", short: "YT" },
  { id: "netflix", name: "Netflix", short: "NF" },
  { id: "disney", name: "Disney+", short: "D+" },
  { id: "spotify", name: "Spotify", short: "SP" },
  { id: "tiktok", name: "TikTok", short: "TT" },
  { id: "wikipedia", name: "Wikipedia", short: "WK" },
  { id: "bilibili", name: "Bilibili", short: "BL" },
];
const SHARE_TYPES = new Set(["vless", "vmess", "trojan", "ss", "hysteria2", "tuic"]);
const SINGBOX_TYPES = new Set(["vless", "vmess", "trojan", "ss", "hysteria2", "tuic", "http", "socks5", "anytls", "wireguard", "snell"]);
const GRADE_RANK = { A: 4, B: 3, C: 2, D: 1 };
const GRADE_LABEL = { A: "A 级 · 纯净", B: "B 级 · 良好", C: "C 级 · 一般", D: "D 级 · 较差" };
const VIEWS = ["overview", "nodes", "regions", "check", "subscribe", "ipcheck", "download", "faq"];
const SORT_MODES = ["est", "delay", "delay-desc", "purity", "speed", "streak", "region", "type", "name"];
const SCENES = [
  {
    id: "ai", name: "AI 全通", need: "ChatGPT 全解锁 / Claude / Gemini 均可用",
    match: n => unlockDataReady()
      ? (unlockFull(n, "chatgpt") && unlockAny(n, "claude") && unlockAny(n, "gemini"))
      : ["chatgpt", "claude", "gemini"].every(id => Array.isArray(n.svc) && n.svc.includes(id)),
    cmp: (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || Number(b.speed_kbps || 0) - Number(a.speed_kbps || 0) || Number(b.streak || 1) - Number(a.streak || 1) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
  },
  {
    id: "media", name: "看流媒体", need: "Netflix 全解锁 / Disney+ 全解锁 / YouTube / TikTok 可用",
    match: n => unlockDataReady()
      ? (unlockFull(n, "netflix") && unlockFull(n, "disney") && unlockAny(n, "youtube") && unlockAny(n, "tiktok"))
      : ["youtube", "netflix", "disney", "tiktok"].every(id => Array.isArray(n.svc) && n.svc.includes(id)),
    cmp: (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || Number(b.speed_kbps || 0) - Number(a.speed_kbps || 0) || Number(b.streak || 1) - Number(a.streak || 1) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
  },
  {
    id: "social", name: "社交通", need: "Telegram / X 可通",
    match: n => ["telegram", "x"].every(id => Array.isArray(n.svc) && n.svc.includes(id)),
    cmp: (a, b) => (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  },
  {
    id: "pure", name: "高纯净", need: "纯净度 A 级（≥80）",
    match: n => n.grade === "A" || (typeof n.purity === "number" && n.purity >= 80),
    cmp: (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || Number(b.streak || 1) - Number(a.streak || 1) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
  },
  {
    id: "stable", name: "稳字优先", need: "连续存活 ≥ 2 轮",
    match: n => Number(n.streak || 1) >= 2,
    cmp: (a, b) => Number(b.streak || 1) - Number(a.streak || 1) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
  },
  {
    id: "lowdelay", name: "低延迟", need: "国内估算 ≤ 200ms",
    match: n => cnEstMs(n) <= 200,
    cmp: (a, b) => cnEstMs(a) - cnEstMs(b) || (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  },
  {
    id: "fast", name: "高速优先", need: "已测下载速度 ≥ 0.5 MB/s",
    match: n => Number(n.speed_kbps || 0) >= 500,
    cmp: (a, b) => Number(b.speed_kbps || 0) - Number(a.speed_kbps || 0) || (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  },
  {
    id: "fresh", name: "本轮新增", need: "连续存活第 1 轮（本轮新入选）",
    match: n => Number(n.streak || 1) === 1,
    cmp: (a, b) => cnEstMs(a) - cnEstMs(b) || (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  },
];
const REGION_ORDER_JS = ["HK","TW","JP","SG","US","GB","DE","FR","NL","CA","AU","KR","RU","IN","TR","BR","UA","ES","IT","PL","MX","SE","CH","FI","AR","VN","TH","MY","PH","ID","AE","CN","XX"];
const CHECK_SORTS = ["purity-desc", "purity-asc", "delay", "svc"];
const REGION_SORTS = ["count", "est", "delay", "purity", "name"];
function normalizeSnapshot(raw) {
  const d = (raw && typeof raw === "object" && !Array.isArray(raw)) ? raw : {};
  const objects = (list) => (Array.isArray(list) ? list.filter(x => x && typeof x === "object" && !Array.isArray(x)) : []);
  d.nodes = objects(d.nodes);
  d.history = objects(d.history);
  d.sources = objects(d.sources);
  if (!d.quality || typeof d.quality !== "object" || Array.isArray(d.quality)) d.quality = {};
  if (!d.quality.grades || typeof d.quality.grades !== "object" || Array.isArray(d.quality.grades)) d.quality.grades = {};
  d.quality.services = objects(d.quality.services);
  d.quality.unlock = objects(d.quality.unlock);
  if (!d.outputs || typeof d.outputs !== "object" || Array.isArray(d.outputs)) d.outputs = {};
  if (!d.outputs.formats || typeof d.outputs.formats !== "object" || Array.isArray(d.outputs.formats)) d.outputs.formats = {};
  d.alive = Number.isFinite(Number(d.alive)) ? Number(d.alive) : d.nodes.length;
  d.total_collected = Number.isFinite(Number(d.total_collected)) ? Number(d.total_collected) : 0;
  d.stable = Number.isFinite(Number(d.stable)) ? Number(d.stable) : 0;
  return d;
}
let data = normalizeSnapshot(JSON.parse(document.getElementById("snapshot-data").textContent));
let activeRegions = new Set(), activeTypes = new Set(), queryText = "", sortMode = "est", minStreak = 0, minGrade = "", activeService = "", activeScene = "";
let minEst = 0, maxDelay = 0, favOnly = false, activeUnlock = "", minSpeed = 0, minUpload = 0, maxLoss = -1, sshOnly = false, dnsOkOnly = false;
let pageLimit = PAGE_SIZE;
let checkGrade = "", checkService = "", checkMismatch = false, checkLimit = CHECK_PAGE_SIZE, checkSort = "purity-desc";
let regionSort = "count";

const el = (id) => document.getElementById(id);
const FAV_KEY = "nodepulse:favs:v1";
function nodeKey(n) { return `${n.type}|${n.server}|${n.port}`; }
function loadFavKeys() {
  try {
    const raw = JSON.parse(localStorage.getItem(FAV_KEY) || "[]");
    return new Set(Array.isArray(raw) ? raw.filter(x => typeof x === "string") : []);
  } catch (_) { return new Set(); }
}
let favKeys = loadFavKeys();
function updateFavCount() { const c = el("fav-count"); if (c) c.textContent = String(favKeys.size); }
function refreshFavButton(btn, n) {
  const on = favKeys.has(nodeKey(n));
  btn.classList.toggle("on", on);
  btn.textContent = on ? "★ 已收藏" : "☆ 收藏";
  btn.title = on ? "点击取消收藏（仅保存在本机浏览器）" : "收藏节点（仅保存在本机浏览器）";
  btn.setAttribute("aria-pressed", on ? "true" : "false");
}
function toggleFav(n, btn) {
  const k = nodeKey(n);
  if (favKeys.has(k)) favKeys.delete(k); else favKeys.add(k);
  try { localStorage.setItem(FAV_KEY, JSON.stringify([...favKeys])); } catch (_) {}
  updateFavCount();
  if (btn) refreshFavButton(btn, n);
  renderNodes();
  renderFilterSummary();
}
function favButton(n, extra) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "fav-btn" + (extra ? " " + extra : "");
  refreshFavButton(b, n);
  b.addEventListener("click", e => { e.stopPropagation(); toggleFav(n, b); });
  return b;
}
const COMPARE_KEY = "nodepulse:compare:v1";
let compareKeys = (() => {
  try {
    const raw = JSON.parse(localStorage.getItem(COMPARE_KEY) || "[]");
    return Array.isArray(raw) ? raw.filter(x => typeof x === "string" && x.includes("|")).slice(0, 2) : [];
  } catch (_) { return []; }
})();
function saveCompareKeys() { try { localStorage.setItem(COMPARE_KEY, JSON.stringify(compareKeys)); } catch (_) {} }
function pruneCompareKeys() {
  const valid = new Set((Array.isArray(data.nodes) ? data.nodes : []).map(nodeKey));
  const next = compareKeys.filter(k => valid.has(k)).slice(0, 2);
  const changed = next.length !== compareKeys.length || next.some((k, i) => k !== compareKeys[i]);
  if (changed) { compareKeys = next; saveCompareKeys(); }
  return changed;
}
function isCompared(n) { return compareKeys.includes(nodeKey(n)); }
function refreshCompareBtn(btn, n) {
  const on = isCompared(n);
  btn.classList.toggle("on", on);
  btn.textContent = on ? "⇄ 已在对比" : "⇄ 对比";
  btn.title = on ? "点击移出对比（最多同时对比 2 个节点）" : "加入对比（最多同时对比 2 个节点）";
  btn.setAttribute("aria-pressed", on ? "true" : "false");
}
function toggleCompareNode(n) {
  const k = nodeKey(n);
  const idx = compareKeys.indexOf(k);
  if (idx >= 0) compareKeys.splice(idx, 1);
  else { if (compareKeys.length >= 2) compareKeys.shift(); compareKeys.push(k); }
  saveCompareKeys();
  updateNodesHash();
  renderNodes();
  renderFilterSummary();
  if (isCompared(n) && compareKeys.length === 2) {
    if (el("node-dialog").open) el("node-dialog").close();
    openCompareDialog();
  } else {
    showToast(isCompared(n) ? "已加入对比，再选一个节点即可并排查看" : "已移出对比");
  }
}
function compareButton(n, extra) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "fav-btn" + (extra ? " " + extra : "");
  refreshCompareBtn(b, n);
  b.addEventListener("click", e => { e.stopPropagation(); toggleCompareNode(n); refreshCompareBtn(b, n); });
  return b;
}
function renderCompareDialog() {
  const body = el("compare-body");
  if (!body) return;
  body.innerHTML = "";
  const nodes = compareKeys.map(k => data.nodes.find(n => nodeKey(n) === k)).filter(Boolean);
  if (nodes.length < 2) {
    const empty = document.createElement("div"); empty.className = "empty";
    empty.textContent = compareKeys.length
      ? "当前只选中了 1 个节点，请再选择一个节点加入对比（最多同时对比 2 个）。"
      : "还没有选择对比节点：在节点卡片或体检详情里点「⇄ 对比」，选满 2 个即可并排比较。";
    body.appendChild(empty);
  } else {
    const grid = document.createElement("div"); grid.className = "compare-grid";
    nodes.forEach(n => {
      const col = document.createElement("div"); col.className = "compare-col";
      const head = document.createElement("div"); head.className = "compare-head";
      const title = document.createElement("span"); title.textContent = `${n.flag || "🌐"} ${n.name}`;
      head.appendChild(title);
      if (n.grade) {
        const g = document.createElement("span"); g.className = `grade grade-${n.grade}`;
        g.textContent = `纯净 ${n.purity} · ${n.grade}`; head.appendChild(g);
      }
      if (n.revived) {
        const rv = document.createElement("span"); rv.className = "streak"; rv.textContent = "历史召回"; head.appendChild(rv);
      }
      col.appendChild(head);
      const kv = document.createElement("dl"); kv.className = "kv";
      const row = (k, v) => {
        const dt = document.createElement("dt"); dt.textContent = k;
        const dd = document.createElement("dd"); dd.textContent = v == null || v === "" ? "—" : String(v);
        kv.append(dt, dd);
      };
      const uNames = n.unlock && typeof n.unlock === "object"
        ? UNLOCK_PLATFORMS.filter(p => n.unlock[p.id]).map(p => unlockName(p.id))
        : [];
      const dnsText = n.dns_ip
        ? `${n.dns_country_zh || n.dns_country || "未知"}${n.dns_asn ? " · " + n.dns_asn : ""}${n.dns_region_mismatch ? "（与出口不一致）" : "（与出口一致）"}`
        : "未测到";
      row("地区", `${n.region || "未知"}${n.region_code ? `（${n.region_code}）` : ""}`);
      row("协议 / 服务器", `${n.type || "proxy"} · ${n.server}:${n.port}`);
      const jitter = n.delay_jitter == null ? "—" : `${n.delay_jitter} ms`;
      const tries = n.delay_ok != null && n.delay_tries != null ? `${n.delay_ok}/${n.delay_tries} 次成功` : "未复测";
      row("采集延迟", n.delay_ms == null ? "—" : `${n.delay_ms} ms（±${jitter} · ${tries}）`);
      row("国内估算", n.delay_est_cn_ms == null ? "—" : `≈ ${n.delay_est_cn_ms} ms（区间 ${(Array.isArray(n.delay_est_cn_range) ? n.delay_est_cn_range : []).join("–") || "—"} ms）`);
      row("纯净度", n.purity == null ? "未测到" : `${n.purity} / 100 · ${GRADE_LABEL[n.grade] || n.grade}`);
      row("下载 / 上传", speedText(n) || "未测到");
      row("丢包率", typeof n.packet_loss_pct === "number" ? `${n.packet_loss_pct}%` : "未测到");
      row("SSH 22", n.ssh22 == null ? "未检测" : (n.ssh22 ? "可连接" : "不可连接"));
      row("DNS 解析区域", dnsText);
      row("平台解锁", uNames.length ? `${uNames.length}/10 · ${uNames.join("、")}` : "未解锁/未测到");
      row("可通服务", Array.isArray(n.svc) ? `${n.svc.length}/${SERVICES.length}` : "—");
      row("连存 / 召回", `${n.streak || 1} 轮${n.revived ? " · 历史召回" : ""}`);
      const hist = nodeHist(n);
      row("近 24h 存活", hist ? `${(hist.match(/1/g) || []).length}/48 轮` : "—");
      row("出口 IP", n.exit_ip || "未测到");
      row("出口 ISP / ASN", [n.exit_isp, n.exit_asn].filter(Boolean).join(" · ") || "—");
      col.appendChild(kv);
      grid.appendChild(col);
    });
    body.appendChild(grid);
  }
  const actions = document.createElement("div"); actions.className = "compare-actions";
  if (nodes.length === 2) {
    const share = document.createElement("button"); share.type = "button"; share.className = "btn btn-plain btn-sm"; share.textContent = "复制对比链接";
    share.addEventListener("click", () => {
      const p = new URLSearchParams(); p.set("cmp", compareKeys.join(","));
      const url = `${location.origin}${location.pathname}#nodes?${p.toString()}`;
      copyText(url, "已复制对比链接，打开后自动并排这两个节点", "复制失败，请手动复制地址栏链接");
    });
    actions.appendChild(share);
  }
  const clear = document.createElement("button"); clear.type = "button"; clear.className = "btn btn-plain btn-sm"; clear.textContent = "清空对比";
  clear.addEventListener("click", () => {
    compareKeys = []; saveCompareKeys(); updateNodesHash(); renderNodes(); renderCompareDialog(); showToast("已清空对比");
  });
  const close = document.createElement("button"); close.type = "button"; close.className = "btn btn-primary btn-sm"; close.textContent = "关闭";
  close.addEventListener("click", () => closeCompareDialog());
  actions.append(clear, close);
  body.appendChild(actions);
}
function openCompareDialog() {
  const dlg = el("compare-dialog");
  if (!dlg) return;
  renderCompareDialog();
  if (!dlg.open) dlg.showModal();
}
function stripCompareParamFromHash() {
  if (parseHash().view !== "nodes") return;
  const raw = (location.hash || "").replace(/^#/, "");
  const cut = raw.indexOf("?");
  if (cut < 0) return;
  const p = new URLSearchParams(raw.slice(cut + 1));
  if (!p.has("cmp")) return;
  p.delete("cmp");
  const qs = p.toString();
  history.replaceState(null, "", "#nodes" + (qs ? "?" + qs : ""));
}
function closeCompareDialog() {
  const dlg = el("compare-dialog");
  if (dlg && dlg.open) dlg.close();
  stripCompareParamFromHash();
}
function showToast(msg) {
  const t = el("toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
}
function formatTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
function formatShort(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const p = (n) => String(n).padStart(2, "0");
  return `${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
function minutesAgo() {
  const t = Number(data && data.generated_unix);
  if (!Number.isFinite(t)) return null;
  return Math.max(0, Math.round((Date.now() / 1000 - t) / 60));
}
function agoText(min) {
  if (min == null) return "";
  if (min < 1) return "刚刚";
  if (min < 60) return `${min} 分钟前`;
  const h = Math.floor(min / 60), m = min % 60;
  return m ? `${h} 小时 ${m} 分钟前` : `${h} 小时前`;
}
function delayClass(ms) { return ms <= 500 ? "" : ms <= 1100 ? "mid" : "slow"; }
function cnEstMs(n) {
  const v = Number(n && n.delay_est_cn_ms);
  return Number.isFinite(v) && v > 0 ? v : 99999;
}
function flagForCode(code) {
  code = (code || "").toUpperCase();
  if (!/^[A-Z]{2}$/.test(code)) return "🌐";
  return String.fromCodePoint(0x1F1E6 + code.charCodeAt(0) - 65, 0x1F1E6 + code.charCodeAt(1) - 65);
}
function serviceName(id) {
  const s = SERVICES.find(x => x.id === id);
  return s ? s.name : id;
}
function unlockName(id) {
  const s = UNLOCK_PLATFORMS.find(x => x.id === id);
  return s ? s.name : id;
}
function fmtSpeed(kbps) {
  if (kbps == null || !Number.isFinite(Number(kbps))) return "—";
  const n = Number(kbps);
  return n >= 1024 ? (n / 1024).toFixed(n >= 10240 ? 0 : 1) + " MB/s" : Math.round(kbps) + " KB/s";
}
function speedText(n) {
  if (!n) return "";
  const parts = [];
  if (typeof n.speed_kbps === "number") parts.push(`↓ ${fmtSpeed(n.speed_kbps)}`);
  if (typeof n.upload_kbps === "number") parts.push(`↑ ${fmtSpeed(n.upload_kbps)}`);
  return parts.join(" ");
}
function unlockDataReady() { return Array.isArray(data.nodes) && data.nodes.some(n => n && n.unlock && typeof n.unlock === "object"); }
function nodeUnlock(n, id) { return n && n.unlock && typeof n.unlock === "object" ? n.unlock[id] : null; }
function unlockAny(n, id) { return !!nodeUnlock(n, id); }
function unlockFull(n, id) {
  const r = nodeUnlock(n, id);
  if (!r) return false;
  if (id === "chatgpt" || id === "netflix") return r.level === "full";
  if (id === "wikipedia") return r.level === "edit";
  return true;
}
function unlockShort(id, r) {
  if (!r) return "";
  if (id === "chatgpt") return r.level === "full" ? "GPT⁺" : "GPT";
  if (id === "netflix") return r.level === "full" ? "NF" : "NF*";
  if (id === "wikipedia") return r.level === "edit" ? "WK" : "WK只读";
  if (id === "bilibili") return r.level === "taiwan" ? "BL·台湾" : "BL·港澳台";
  const p = UNLOCK_PLATFORMS.find(x => x.id === id);
  return p ? p.short : id;
}
function unlockDetail(id, r) {
  if (!r) return "不可用 / 未解锁";
  if (id === "chatgpt") return (r.level === "full" ? "全解锁" : "仅 Web") + (r.region ? " · " + r.region : "");
  if (id === "netflix") return (r.level === "full" ? "全解锁" : "仅自制剧") + (r.region ? " · " + r.region : "");
  if (id === "disney") return "已解锁" + (r.region ? " · " + r.region : "");
  if (id === "wikipedia") return r.level === "edit" ? "可编辑" : "只读";
  if (id === "bilibili") return r.level === "taiwan" ? "解锁 · 台湾" : "解锁 · 港澳台";
  return "可用" + (r.region ? " · " + r.region : "");
}
/* ===== 视图切换（hash 路由 + 可分享筛选） ===== */
function parseHash() {
  const raw = (location.hash || "").replace(/^#/, "");
  const cut = raw.indexOf("?");
  const viewPart = cut >= 0 ? raw.slice(0, cut) : raw;
  const query = cut >= 0 ? raw.slice(cut + 1) : "";
  return { view: VIEWS.includes(viewPart) ? viewPart : "overview", params: new URLSearchParams(query) };
}
function nodesHash() {
  const p = new URLSearchParams();
  if (activeScene) p.set("scene", activeScene);
  if (activeRegions.size) p.set("region", [...activeRegions].join(","));
  if (activeTypes.size) p.set("type", [...activeTypes].join(","));
  if (minGrade) p.set("grade", minGrade);
  if (minStreak) p.set("streak", String(minStreak));
  if (activeService) p.set("service", activeService);
  if (minEst) p.set("estmax", String(minEst));
  if (maxDelay) p.set("delaymax", String(maxDelay));
  if (activeUnlock) p.set("unlock", activeUnlock);
  if (minSpeed) p.set("speed", String(minSpeed));
  if (minUpload) p.set("upload", String(minUpload));
  if (maxLoss >= 0) p.set("loss", String(maxLoss));
  if (sshOnly) p.set("ssh", "1");
  if (dnsOkOnly) p.set("dnsok", "1");
  if (favOnly) p.set("fav", "1");
  if (sortMode && sortMode !== "est") p.set("sort", sortMode);
  if (queryText.trim()) p.set("q", queryText.trim());
  const qs = p.toString();
  return "#nodes" + (qs ? "?" + qs : "");
}
function checkHash() {
  const p = new URLSearchParams();
  if (checkGrade) p.set("grade", checkGrade);
  if (checkService) p.set("service", checkService);
  if (checkMismatch) p.set("mismatch", "1");
  if (checkSort && checkSort !== "purity-desc") p.set("sort", checkSort);
  const qs = p.toString();
  return "#check" + (qs ? "?" + qs : "");
}
function regionsHash() {
  return "#regions" + (regionSort && regionSort !== "count" ? "?sort=" + regionSort : "");
}
let __nodesHashTimer = null;
function updateNodesHash() {
  clearTimeout(__nodesHashTimer);
  __nodesHashTimer = setTimeout(() => {
    if (parseHash().view !== "nodes") return;
    const h = nodesHash();
    if (location.hash !== h) history.replaceState(null, "", h);
  }, 160);
}
function updateCheckHash() {
  if (parseHash().view !== "check") return;
  const h = checkHash();
  if (location.hash !== h) history.replaceState(null, "", h);
}
function applyHashState(view, params) {
  const cdlg = el("compare-dialog");
  if (view === "nodes") {
    activeScene = SCENES.some(x => x.id === params.get("scene")) ? params.get("scene") : "";
    activeRegions.clear();
    (params.get("region") || "").split(",").map(x => x.trim()).filter(Boolean).forEach(x => activeRegions.add(x));
    activeTypes.clear();
    (params.get("type") || "").split(",").map(x => x.trim()).filter(Boolean).forEach(x => activeTypes.add(x));
    minGrade = ["A", "B", "C"].includes(params.get("grade") || "") ? params.get("grade") : "";
    minStreak = Math.max(0, Math.min(9, Number(params.get("streak")) || 0));
    activeService = SERVICES.some(s => s.id === params.get("service")) ? params.get("service") : "";
    minEst = [100, 150, 200, 300].includes(Number(params.get("estmax"))) ? Number(params.get("estmax")) : 0;
    maxDelay = [100, 200, 300, 500].includes(Number(params.get("delaymax"))) ? Number(params.get("delaymax")) : 0;
    activeUnlock = UNLOCK_PLATFORMS.some(s => s.id === params.get("unlock")) ? params.get("unlock") : "";
    minSpeed = [300, 500, 1024, 2048, 5120].includes(Number(params.get("speed"))) ? Number(params.get("speed")) : 0;
    minUpload = [512, 1024, 2048].includes(Number(params.get("upload"))) ? Number(params.get("upload")) : 0;
    maxLoss = [0, 33].includes(Number(params.get("loss"))) && params.has("loss") ? Number(params.get("loss")) : -1;
    sshOnly = params.get("ssh") === "1";
    dnsOkOnly = params.get("dnsok") === "1";
    favOnly = params.get("fav") === "1";
    sortMode = SORT_MODES.includes(params.get("sort")) ? params.get("sort") : "est";
    queryText = params.get("q") || "";
    const hasCmpParam = params.has("cmp");
    if (hasCmpParam) {
      const cmpRaw = (params.get("cmp") || "").split(",").map(x => x.trim()).filter(x => x.includes("|"));
      const validCmp = [];
      cmpRaw.forEach(k => {
        const nodes = Array.isArray(data.nodes) ? data.nodes : [];
        if (!validCmp.includes(k) && nodes.some(n => nodeKey(n) === k)) validCmp.push(k);
      });
      compareKeys = validCmp.slice(0, 2);
      saveCompareKeys();
    } else {
      // 持久化的对比选择可能来自旧快照：只保留当前还存在的节点；只有 URL 带 cmp= 分享链接时才自动打开对比弹窗。
      pruneCompareKeys();
    }
    pageLimit = PAGE_SIZE;
    syncFilterControls();
    renderSceneBar(); renderRegionChips(); renderQuality(); renderFilterSummary(); renderNodes();
    if (hasCmpParam && compareKeys.length === 2) {
      if (cdlg && !cdlg.open) openCompareDialog();
    } else if (cdlg && cdlg.open) {
      cdlg.close();
    }
  } else {
    if (cdlg && cdlg.open) cdlg.close();
  }
  if (view === "check") {
    checkGrade = ["A", "B", "C"].includes(params.get("grade") || "") ? params.get("grade") : "";
    checkService = SERVICES.some(s => s.id === params.get("service")) ? params.get("service") : "";
    checkMismatch = params.get("mismatch") === "1";
    checkSort = CHECK_SORTS.includes(params.get("sort")) ? params.get("sort") : "purity-desc";
    checkLimit = CHECK_PAGE_SIZE;
    el("check-grade").value = checkGrade;
    el("check-service").value = checkService;
    el("check-mismatch").checked = checkMismatch;
    el("check-sort").value = checkSort;
    renderCheck();
  } else if (view === "regions") {
    regionSort = REGION_SORTS.includes(params.get("sort")) ? params.get("sort") : "count";
    el("region-sort").value = regionSort;
    renderRegions();
  }
}
function applyView() {
  const { view, params } = parseHash();
  document.querySelectorAll(".view").forEach(sec => { sec.hidden = sec.dataset.view !== view; });
  document.querySelectorAll(".tab").forEach(t => {
    const on = t.dataset.view === view;
    t.classList.toggle("active", on);
    if (on) t.setAttribute("aria-current", "page"); else t.removeAttribute("aria-current");
  });
  applyHashState(view, params);
  if (view !== "nodes") {
    const ndlg = el("node-dialog");
    if (ndlg && ndlg.open) ndlg.close();
  }
  window.scrollTo(0, 0);
}
