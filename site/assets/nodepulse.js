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
let data = JSON.parse(document.getElementById("snapshot-data").textContent);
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
      row("采集延迟", `${n.delay_ms} ms（±${n.delay_jitter} ms · ${n.delay_ok}/${n.delay_tries} 次成功）`);
      row("国内估算", n.delay_est_cn_ms == null ? "—" : `≈ ${n.delay_est_cn_ms} ms（区间 ${(n.delay_est_cn_range || []).join("–")} ms）`);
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
  close.addEventListener("click", () => el("compare-dialog").close());
  actions.append(clear, close);
  body.appendChild(actions);
}
function openCompareDialog() {
  const dlg = el("compare-dialog");
  if (!dlg) return;
  renderCompareDialog();
  if (!dlg.open) dlg.showModal();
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
  return Math.max(0, Math.round((Date.now() / 1000 - Number(data.generated_unix)) / 60));
}
function agoText(min) {
  if (min == null) return "";
  if (min < 1) return "刚刚";
  if (min < 60) return `${min} 分钟前`;
  const h = Math.floor(min / 60), m = min % 60;
  return m ? `${h} 小时 ${m} 分钟前` : `${h} 小时前`;
}
function delayClass(ms) { return ms <= 500 ? "" : ms <= 1100 ? "mid" : "slow"; }
function cnEstMs(n) { return n.delay_est_cn_ms; }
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
  if (compareKeys.length) p.set("cmp", compareKeys.join(","));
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
    if (params.has("cmp")) {
      const cmpRaw = (params.get("cmp") || "").split(",").map(x => x.trim()).filter(x => x.includes("|"));
      const validCmp = [];
      cmpRaw.forEach(k => {
        if (!validCmp.includes(k) && data.nodes.some(n => nodeKey(n) === k)) validCmp.push(k);
      });
      compareKeys = validCmp.slice(0, 2);
      saveCompareKeys();
    }
    pageLimit = PAGE_SIZE;
    syncFilterControls();
    renderSceneBar(); renderRegionChips(); renderQuality(); renderFilterSummary(); renderNodes();
    const cdlg = el("compare-dialog");
    if (compareKeys.length === 2 && cdlg && !cdlg.open) openCompareDialog();
  } else if (view === "check") {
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
  window.scrollTo(0, 0);
}

/* ===== 总览 ===== */
function renderOverview() {
  const all = data.nodes;
  const total = Number(data.total_collected);
  const alive = Number(data.alive);
  const regions = regionStats().slice().sort((a, b) => b.count - a.count || (a.avg_est_cn == null ? 9999 : a.avg_est_cn) - (b.avg_est_cn == null ? 9999 : b.avg_est_cn) || a.region.localeCompare(b.region, "zh"));
  const q = data.quality;
  const stable = Number(data.stable);
  const maxStreak = all.reduce((m, n) => Math.max(m, Number(n.streak || 1)), 1);
  const delays = all.map(n => Number(n.delay_ms || 0)).filter(v => v > 0);
  const avgDelay = delays.length ? Math.round(delays.reduce((a, b) => a + b, 0) / delays.length) : null;
  const minDelay = delays.length ? Math.min(...delays) : null;
  const maxDelay = delays.length ? Math.max(...delays) : null;

  el("ov-title").innerHTML = alive ? `今天有 <em>${alive}</em> 个节点还在呼吸` : "节点总览";
  el("kpi-alive").innerHTML = `${alive}<small>个</small>`;
  const lastHist = data.history[data.history.length - 1];
  const churn = lastHist && lastHist.new != null ? ` · 本轮 +${lastHist.new} / -${lastHist.dropped}` : "";
  el("kpi-alive-foot").textContent = total ? `存活率 ${(alive * 100 / total).toFixed(1)}% · 累计收集 ${total.toLocaleString()}${churn}` : "通过延迟探测";
  el("kpi-stable").innerHTML = `${stable}<small>个</small>`;
  el("kpi-stable-foot").textContent = `最长连存 ${maxStreak} 轮`;
  el("kpi-purity").innerHTML = q.avg_purity == null ? "—" : `${q.avg_purity}<small>/100</small>`;
  el("kpi-purity-foot").textContent = q.graded ? `A ${q.grades.A || 0} · B ${q.grades.B || 0} · C ${q.grades.C || 0} · D ${q.grades.D || 0}` : "等下一轮体检";
  el("kpi-region").innerHTML = `${regions.length}<small>个</small>`;
  el("kpi-region-foot").textContent = regions.length ? `最热：${regions.slice(0, 2).map(r => `${r.flag} ${r.region} ${r.count}`).join(" · ")}` : "按节点归属统计";
  el("kpi-delay").innerHTML = avgDelay == null ? "—" : `${avgDelay}<small>ms</small>`;
  const ests = all.map(n => n.delay_est_cn_ms).filter(v => typeof v === "number");
  const avgEst = ests.length ? Math.round(ests.reduce((a, b) => a + b, 0) / ests.length) : null;
  el("kpi-delay-foot").textContent = delays.length
    ? `海外采集机 3 次中位 · 国内估算均 ≈ ${avgEst == null ? "—" : avgEst} ms`
    : "海外采集机到 generate_204";
  el("tab-count-nodes").textContent = alive ? String(alive) : "";
  renderCleanList(all);
  renderFacts(q, total, alive);
}
function renderCleanList(all) {
  const box = el("clean-list");
  box.innerHTML = "";
  const list = all.filter(n => typeof n.purity === "number")
    .sort((a, b) => b.purity - a.purity || (a.delay_ms || 99999) - (b.delay_ms || 99999))
    .slice(0, 6);
  if (!list.length) { box.innerHTML = '<div class="spark-empty">本轮还没有体检数据。</div>'; return; }
  list.forEach(n => {
    const row = document.createElement("button");
    row.type = "button"; row.className = "clean-row";
    const nm = document.createElement("span"); nm.className = "clean-name"; nm.textContent = `${n.flag || "🌐"} ${n.name}`;
    const ex = document.createElement("span"); ex.className = "clean-exit";
    ex.textContent = [n.exit_country_zh || n.exit_country || "", n.ip_kind || ""].filter(Boolean).join(" · ");
    const gr = document.createElement("span"); gr.className = `grade grade-${n.grade}`; gr.textContent = `纯净 ${n.purity} · ${n.grade}`;
    row.append(nm, ex, gr);
    row.addEventListener("click", () => openNodeDialog(n));
    box.appendChild(row);
  });
}
function renderFacts(q, total, alive) {
  const box = el("facts"); box.innerHTML = "";
  const rows = [
    ["快照生成", formatTime(data.generated_at) || "—"],
    ["累计收集", total ? `${total.toLocaleString()} 个节点` : "—"],
    ["存活率", total ? `${(alive * 100 / total).toFixed(1)}%` : "—"],
    ["历史采样", `${data.history.length} 次`],
    ["已测出口", q.checked ? `${q.checked} 个（${q.graded || 0} 个有分）` : "—"],
    ["源健康", `${data.sources.filter(s => s.ok).length} / ${data.sources.length} 正常${data.sources.some(s => !s.ok) ? `（${data.sources.filter(s => !s.ok).length} 个失败）` : ""}`],
    ["延迟口径", "海外采集机 · 3 次中位"],
    ["测速结果", q.speed_checked ? `下载 ${q.speed_checked} 个 · 均 ${fmtSpeed(q.avg_speed_kbps)} · 峰值 ${fmtSpeed(q.max_speed_kbps)}；上传 ${q.upload_checked || 0} 个${q.avg_upload_kbps != null ? ` · 均 ${fmtSpeed(q.avg_upload_kbps)}` : ""}` : "—"],
    ["SSH 22 / DNS", `SSH 22 可连 ${q.ssh22_ok || 0}/${q.ssh22_checked || 0} · DNS 已测 ${q.dns_checked || 0}（与出口不一致 ${q.dns_mismatch || 0}）`],
    ["历史召回 / 丢包", `历史召回 ${q.revived || 0} 个 · 平均丢包 ${q.avg_loss_pct == null ? "—" : q.avg_loss_pct + "%"}`],
    ["国内估算", "按出口地区经验值 + 波动修正"],
    ["快照版本", `NodePulse ${data.version || "—"}`],
  ];
  rows.forEach(([k, v]) => {
    const dt = document.createElement("dt"); dt.textContent = k;
    const dd = document.createElement("dd"); dd.textContent = v;
    box.append(dt, dd);
  });
}
function renderRegionChips() {
  const box = el("region-chips");
  box.innerHTML = "";
  const regions = regionStats().slice().sort((a, b) => b.count - a.count || (a.avg_est_cn == null ? 9999 : a.avg_est_cn) - (b.avg_est_cn == null ? 9999 : b.avg_est_cn) || a.region.localeCompare(b.region, "zh"));
  if (!regions.length) { box.innerHTML = '<span class="spark-empty">还没有分布数据。</span>'; return; }
  regions.forEach(r => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + (activeRegions.has(r.region) ? " active" : "");
    const label = document.createTextNode(`${r.flag || "🌐"} ${r.region} `);
    const count = document.createElement("b"); count.textContent = String(r.count);
    const avg = document.createElement("small"); avg.textContent = `均 ${r.avg_delay == null ? "—" : r.avg_delay + "ms"}`;
    b.append(label, count, document.createTextNode(" "), avg);
    b.addEventListener("click", () => {
      showNodes({ toggleRegion: r.region });
    });
    box.appendChild(b);
  });
}
function renderSpark() {
  const box = el("spark"), meta = el("trend-meta");
  const hist = data.history;
  box.innerHTML = "";
  if (hist.length < 2) {
    box.innerHTML = '<div class="spark-empty">下一轮刷新后开始记录趋势。</div>';
    meta.textContent = "最近 24 小时";
    return;
  }
  const vals = hist.map(h => Number(h.alive || 0));
  const max = Math.max(...vals, 1), min = Math.min(...vals);
  hist.forEach(h => {
    const bar = document.createElement("i");
    const v = Number(h.alive || 0);
    bar.style.height = `${Math.max(6, Math.round(v / max * 100))}%`;
    bar.title = `${formatShort(h.t)} · 存活 ${v} / 收集 ${h.total || "—"}` + (h.new != null ? ` · 新增 +${h.new} / 掉线 -${h.dropped}` : "");
    box.appendChild(bar);
  });
  const lastH = hist[hist.length - 1];
  const churn = lastH && lastH.new != null ? ` · 本轮 +${lastH.new} / -${lastH.dropped}` : "";
  meta.textContent = `${hist.length} 次采样 · 最高 ${max} · 最低 ${min} · 当前 ${vals[vals.length - 1]}${churn}`;
}
function renderQuality() {
  const q = data.quality;
  const box = el("grade-bars");
  box.innerHTML = "";
  const total = Number(data.alive);
  const counts = q.grades;
  const maxCount = Math.max(1, ...["A", "B", "C", "D"].map(g => Number(counts[g] || 0)));
  ["A", "B", "C", "D"].forEach(g => {
    const count = Number(counts[g] || 0);
    const row = document.createElement("button");
    row.type = "button";
    row.className = "grade-row" + (minGrade === g ? " is-active" : "");
    row.title = minGrade === g ? "再点一下取消筛选" : (g === "A" ? "只看 A 级" : `只看 ${g} 级及以上`);
    const tag = document.createElement("span"); tag.className = `grade grade-${g}`; tag.textContent = g;
    const track = document.createElement("span"); track.className = "grade-track";
    const fill = document.createElement("i"); fill.style.width = `${Math.round(count / maxCount * 100)}%`;
    track.appendChild(fill);
    const cnt = document.createElement("span"); cnt.className = "grade-count";
    const b = document.createElement("b"); b.textContent = count;
    cnt.appendChild(b); cnt.append(` / ${total}`);
    row.append(tag, track, cnt);
    row.addEventListener("click", () => {
      showNodes({ grade: minGrade === g ? "" : g });
    });
    box.appendChild(row);
  });
  el("grade-foot").textContent = q.graded
    ? `已测到 ${q.checked || 0} 个出口 · 平均纯净分 ${q.avg_purity == null ? "—" : q.avg_purity} · 出口与节点名不一致 ${q.mismatch || 0} 个`
    : "还没有体检数据，等下一轮采集刷新后再来看。";
  const svcBox = el("svc-chips");
  svcBox.innerHTML = "";
  q.services.forEach(s => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + (activeService === s.id ? " active" : "");
    b.title = `只看能连上 ${s.name} 的节点`;
    const nm = document.createElement("span"); nm.textContent = s.name;
    const cnt = document.createElement("b"); cnt.textContent = s.ok || 0;
    b.append(nm, cnt);
    b.addEventListener("click", () => {
      showNodes({ service: activeService === s.id ? "" : s.id });
    });
    svcBox.appendChild(b);
  });
  const unlockBox = el("unlock-bars");
  if (unlockBox) {
    unlockBox.innerHTML = "";
    if (Array.isArray(q.unlock) && q.unlock.length) {
      q.unlock.forEach(u => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "svc-bar" + (activeUnlock === u.id ? " is-active" : "");
        b.title = `${u.name}：${u.ok || 0}/${total} 可用` + (u.partial ? `（其中部分解锁 ${u.partial}）` : "") + `，全解锁 ${u.full || 0}`;
        const nm = document.createElement("span"); nm.className = "svc-name"; nm.textContent = u.name;
        const track = document.createElement("span"); track.className = "svc-track";
        const fill = document.createElement("i"); fill.style.width = `${Math.round((u.ok || 0) / Math.max(1, total) * 100)}%`; track.appendChild(fill);
        const num = document.createElement("span"); num.className = "svc-num";
        const bnum = document.createElement("b"); bnum.textContent = u.ok || 0;
        num.append(bnum, ` · 全解锁 ${u.full || 0}`);
        b.append(nm, track, num);
        b.addEventListener("click", () => showNodes({ unlock: activeUnlock === u.id ? "" : u.id }));
        unlockBox.appendChild(b);
      });
    } else {
      const empty = document.createElement("div"); empty.className = "empty";
      empty.textContent = "当前快照还没有平台解锁检测数据；下一轮采集完成后会自动出现（不阻塞当前页面）。";
      unlockBox.appendChild(empty);
    }
  }
}

/* ===== 地区视图 ===== */
function regionStats() {
  const acc = {};
  data.nodes.forEach(n => {
    const key = n.region || "其他";
    let s = acc[key];
    if (!s) s = acc[key] = { region: key, code: n.region_code || "XX", flag: n.flag || "🌐", count: 0, delay_sum: 0, min_delay: null, est_sum: 0, est_n: 0, purity_sum: 0, purity_n: 0, a: 0, svc_sum: 0, svc_n: 0, mismatch: 0, new: 0 };
    s.count++;
    if (Number(n.streak || 1) === 1) s.new++;
    if (Number(n.delay_ms)) {
      s.delay_sum += Number(n.delay_ms);
      s.min_delay = s.min_delay == null ? Number(n.delay_ms) : Math.min(s.min_delay, Number(n.delay_ms));
    }
    if (typeof n.delay_est_cn_ms === "number") { s.est_sum += n.delay_est_cn_ms; s.est_n++; }
    if (typeof n.purity === "number") { s.purity_sum += n.purity; s.purity_n++; }
    if (n.grade === "A") s.a++;
    if (Array.isArray(n.svc)) { s.svc_sum += n.svc.length; s.svc_n++; }
    if (n.mismatch) s.mismatch++;
  });
  return Object.values(acc).map(s => ({
    region: s.region, code: s.code, flag: s.flag, count: s.count,
    avg_delay: s.delay_sum && s.count ? Math.round(s.delay_sum / s.count) : null,
    min_delay: s.min_delay,
    avg_est_cn: s.est_n ? Math.round(s.est_sum / s.est_n) : null,
    avg_purity: s.purity_n ? Math.round(s.purity_sum / s.purity_n) : null,
    a_count: s.a,
    avg_svc: s.svc_n ? s.svc_sum / s.svc_n : null,
    mismatch: s.mismatch,
    new_count: s.new,
  }));
}
function renderRegions() {
  const stats = regionStats();
  const sumBox = el("region-summary");
  sumBox.innerHTML = "";
  const grid = el("region-grid");
  grid.innerHTML = "";
  if (!stats.length) {
    el("region-head-meta").textContent = "每 30 分钟更新";
    el("region-meta").textContent = "还没有地区数据。";
    grid.innerHTML = '<div class="empty">还没有可展示的地区数据，等下一轮采集刷新。</div>';
    return;
  }
  const byCount = stats.slice().sort((a, b) => b.count - a.count || (a.avg_delay == null ? 9999 : a.avg_delay) - (b.avg_delay == null ? 9999 : b.avg_delay));
  const byDelay = stats.filter(r => r.avg_delay != null).sort((a, b) => a.avg_delay - b.avg_delay);
  const byEst = stats.filter(r => r.avg_est_cn != null).sort((a, b) => a.avg_est_cn - b.avg_est_cn);
  const byPurity = stats.filter(r => r.avg_purity != null).sort((a, b) => b.avg_purity - a.avg_purity || b.count - a.count);
  const totalNodes = stats.reduce((s, r) => s + r.count, 0);
  const cards = [
    { label: "覆盖地区", value: String(stats.length), unit: "个", foot: `共 ${totalNodes} 个存活节点` },
    { label: "节点最多", value: `${byCount[0].flag} ${byCount[0].region}`, foot: `${byCount[0].count} 个节点 · 采集均 ${byCount[0].avg_delay == null ? "—" : byCount[0].avg_delay + " ms"}${byCount[0].avg_est_cn == null ? "" : ` · 国内估≈${byCount[0].avg_est_cn} ms`}`, text: true },
    { label: "国内估算最低", value: byEst[0] ? `${byEst[0].flag} ${byEst[0].region}` : "—", foot: byEst[0] ? `国内估算均 ≈ ${byEst[0].avg_est_cn} ms · 采集机均 ${byEst[0].avg_delay} ms` : "暂无估算数据", text: true },
    { label: "纯净分最高", value: byPurity[0] ? `${byPurity[0].flag} ${byPurity[0].region}` : "—", foot: byPurity[0] ? `平均 ${byPurity[0].avg_purity} 分 · A 级 ${byPurity[0].a_count} 个` : "暂无体检数据", text: true },
  ];
  cards.forEach(c => {
    const k = document.createElement("div"); k.className = "kpi";
    const lb = document.createElement("div"); lb.className = "kpi-label"; lb.textContent = c.label;
    const val = document.createElement("div"); val.className = "kpi-value" + (c.text ? " text" : "");
    val.textContent = c.value;
    if (c.unit) { const u = document.createElement("small"); u.textContent = c.unit; val.appendChild(u); }
    const ft = document.createElement("div"); ft.className = "kpi-foot"; ft.textContent = c.foot;
    k.append(lb, val, ft);
    sumBox.appendChild(k);
  });
  const cmp = {
    count: (a, b) => b.count - a.count || (a.avg_est_cn == null ? 9999 : a.avg_est_cn) - (b.avg_est_cn == null ? 9999 : b.avg_est_cn),
    est: (a, b) => (a.avg_est_cn == null ? 9999 : a.avg_est_cn) - (b.avg_est_cn == null ? 9999 : b.avg_est_cn) || b.count - a.count,
    delay: (a, b) => (a.avg_delay == null ? 9999 : a.avg_delay) - (b.avg_delay == null ? 9999 : b.avg_delay),
    purity: (a, b) => (b.avg_purity == null ? -1 : b.avg_purity) - (a.avg_purity == null ? -1 : a.avg_purity),
    name: (a, b) => a.region.localeCompare(b.region, "zh"),
  };
  const list = stats.slice().sort(cmp[regionSort]);
  el("region-head-meta").textContent = `数据来自 ${formatTime(data.generated_at)}`;
  el("region-meta").textContent = `共 ${list.length} 个地区 · 点卡片查看该地区的节点`;
  list.forEach(st => {
    const card = document.createElement("button");
    card.type = "button"; card.className = "region-card";
    card.title = `只看 ${st.region} 的节点`;
    const top = document.createElement("span"); top.className = "rg-top";
    const nm = document.createElement("span"); nm.className = "rg-name";
    nm.textContent = `${st.flag} ${st.region}`;
    const code = document.createElement("em"); code.textContent = st.code; nm.appendChild(code);
    const cnt = document.createElement("span"); cnt.className = "rg-count"; cnt.textContent = `${st.count} 个节点`;
    top.append(nm, cnt);
    const metrics = document.createElement("span"); metrics.className = "rg-metrics";
    const metric = (v, unit, label) => {
      const d = document.createElement("span"); d.className = "rg-metric";
      const b = document.createElement("b"); b.textContent = v;
      if (unit) { const u = document.createElement("small"); u.textContent = unit; b.appendChild(u); }
      const s = document.createElement("span"); s.textContent = label;
      d.append(b, s); metrics.appendChild(d);
    };
    metric(st.avg_delay == null ? "—" : String(st.avg_delay), "ms", "采集均延迟");
    metric(st.avg_est_cn == null ? "—" : "≈" + st.avg_est_cn, "ms", "国内估算");
    metric(st.avg_purity == null ? "—" : String(st.avg_purity), "", "平均纯净分");
    metric(st.avg_svc == null ? "—" : st.avg_svc.toFixed(1), "/12", "平均可通");
    const foot = document.createElement("span"); foot.className = "rg-foot";
    const left = document.createElement("span");
    left.textContent = `A 级 ${st.a_count} 个` + (st.new_count ? ` · 本轮新增 ${st.new_count} 个` : "") + (st.mismatch ? ` · 地区不一致 ${st.mismatch} 个` : "");
    const right = document.createElement("b"); right.textContent = "查看节点 →";
    foot.append(left, right);
    card.append(top, metrics, foot);
    card.addEventListener("click", () => showNodes({ region: st.region }));
    grid.appendChild(card);
  });
}

/* ===== 场景推荐 ===== */
function renderSceneBar() {
  const box = el("scene-bar");
  if (!box) return;
  box.innerHTML = "";
  const all = data.nodes;
  const addBtn = (id, label, count) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "scene-btn" + (activeScene === id ? " active" : "");
    b.innerHTML = `${label}${count != null ? ` <b>${count}</b>` : ""}`;
    b.addEventListener("click", () => {
      const next = id === "" || activeScene === id ? "" : id;
      if (next) { activeRegions.clear(); activeTypes.clear(); minGrade = ""; minStreak = 0; activeService = ""; queryText = ""; minUpload = 0; maxLoss = -1; sshOnly = false; dnsOkOnly = false; maxDelay = 0; }
      showNodes({ scene: next });
    });
    box.appendChild(b);
  };
  addBtn("", "全部节点", all.length);
  SCENES.forEach(sc => {
    const n = all.filter(sc.match).length;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "scene-btn" + (activeScene === sc.id ? " active" : "");
    b.title = sc.need;
    b.innerHTML = `${sc.name} <b>${n}</b>`;
    b.addEventListener("click", () => {
      const next = activeScene === sc.id ? "" : sc.id;
      if (next) { activeRegions.clear(); activeTypes.clear(); minGrade = ""; minStreak = 0; activeService = ""; queryText = ""; minUpload = 0; maxLoss = -1; sshOnly = false; dnsOkOnly = false; maxDelay = 0; }
      showNodes({ scene: next });
    });
    box.appendChild(b);
  });
}
function renderSceneTop(list) {
  const box = el("scene-top");
  if (!box) return;
  box.innerHTML = "";
  const sc = SCENES.find(x => x.id === activeScene);
  if (!sc) { box.hidden = true; return; }
  box.hidden = false;
  const head = document.createElement("div"); head.className = "scene-top-head";
  const hb = document.createElement("b"); hb.textContent = `${sc.name} · Top 3`;
  const hs = document.createElement("span"); hs.textContent = `条件：${sc.need} · 当前筛选命中 ${list.length} 个`;
  head.append(hb, hs); box.appendChild(head);
  const top = list.slice().sort(sc.cmp).slice(0, 3);
  if (!top.length) {
    const empty = document.createElement("div"); empty.className = "empty";
    empty.textContent = `当前筛选下没有符合「${sc.name}」的节点，换个场景或清空其它筛选试试。`;
    box.appendChild(empty); return;
  }
  const cards = document.createElement("div"); cards.className = "scene-cards";
  top.forEach((n, i) => {
    const c = document.createElement("article"); c.className = "scene-card"; c.tabIndex = 0;
    c.addEventListener("click", () => openNodeDialog(n));
    c.addEventListener("keydown", e => { if (e.key === "Enter") openNodeDialog(n); });
    const rk = document.createElement("div"); rk.className = "sc-rank"; rk.textContent = `NO.${i + 1}`;
    const nm = document.createElement("div"); nm.className = "sc-name"; nm.textContent = `${n.flag || "🌐"} ${n.name}`;
    const meta = document.createElement("div"); meta.className = "sc-meta";
    meta.textContent = `${n.region} · ${n.type} · 采集 ${n.delay_ms} ms ±${n.delay_jitter} · 国内≈${n.delay_est_cn_ms} ms · 连存 ${n.streak} 轮`;
    const line = document.createElement("div"); line.className = "sc-line";
    if (n.grade) {
      const g = document.createElement("span"); g.className = `grade grade-${n.grade}`;
      g.textContent = `纯净 ${n.purity} · ${n.grade}`; line.appendChild(g);
    }
    if (Array.isArray(n.svc)) {
      const s = document.createElement("span"); s.className = "badge"; s.textContent = `可通 ${n.svc.length}/12`; line.appendChild(s);
    }
    if (n.unlock && typeof n.unlock === "object") {
      const nU = Object.keys(n.unlock).length;
      if (nU) { const u = document.createElement("span"); u.className = "badge"; u.textContent = `解锁 ${nU}/10`; line.appendChild(u); }
    }
    const spText = speedText(n);
    if (spText) {
      const sp = document.createElement("span"); sp.className = "badge speed-badge"; sp.textContent = spText;
      sp.title = `下载 ${n.speed_kbps == null ? "未测" : fmtSpeed(n.speed_kbps)} / 上传 ${n.upload_kbps == null ? "未测" : fmtSpeed(n.upload_kbps)}（单连接测速，仅作相对参考）`;
      line.appendChild(sp);
    }
    const cp = document.createElement("button"); cp.type = "button"; cp.className = "sc-copy"; cp.textContent = "复制节点名";
    cp.addEventListener("click", async (e) => {
      e.stopPropagation();
      try { await navigator.clipboard.writeText(n.name); showToast(`已复制节点名 ${n.name}`); }
      catch (_) { showToast(`节点名：${n.name}`); }
    });
    line.appendChild(cp);
    c.append(rk, nm, meta, line);
    cards.appendChild(c);
  });
  box.appendChild(cards);
}

/* ===== 节点列表 ===== */
function populateFilters() {
  const regionCounts = new Map(), typeCounts = new Map();
  data.nodes.forEach(n => {
    if (n.region) regionCounts.set(n.region, (regionCounts.get(n.region) || 0) + 1);
    if (n.type) typeCounts.set(n.type, (typeCounts.get(n.type) || 0) + 1);
  });
  for (const r of [...activeRegions]) if (!regionCounts.has(r)) activeRegions.delete(r);
  for (const t of [...activeTypes]) if (!typeCounts.has(t)) activeTypes.delete(t);
  const buildMenu = (box, entries, selected, onChange, clearLabel) => {
    box.innerHTML = "";
    entries.forEach(([value, count]) => {
      const label = document.createElement("label");
      const cb = document.createElement("input"); cb.type = "checkbox"; cb.value = value; cb.checked = selected.has(value);
      cb.addEventListener("change", () => { if (cb.checked) selected.add(value); else selected.delete(value); syncFilterControls(); onChange(); });
      const nm = document.createElement("span"); nm.textContent = value;
      const cnt = document.createElement("b"); cnt.textContent = String(count);
      label.append(cb, nm, cnt); box.appendChild(label);
    });
    const actions = document.createElement("div"); actions.className = "multi-actions";
    const clear = document.createElement("button"); clear.type = "button"; clear.textContent = clearLabel;
    clear.addEventListener("click", () => { selected.clear(); syncFilterControls(); onChange(); });
    actions.appendChild(clear); box.appendChild(actions);
  };
  buildMenu(el("filter-region"), [...regionCounts.entries()].sort((a, b) => a[0].localeCompare(b[0], "zh")), activeRegions, () => {
    pageLimit = PAGE_SIZE; renderRegionChips(); renderFilterSummary(); renderNodes(); updateNodesHash();
  }, "清空地区");
  buildMenu(el("filter-type"), [...typeCounts.entries()].sort((a, b) => a[0].localeCompare(b[0])), activeTypes, () => {
    pageLimit = PAGE_SIZE; renderFilterSummary(); renderNodes(); updateNodesHash();
  }, "清空协议");
  const cs = el("check-service");
  cs.innerHTML = '<option value="">全部服务</option>';
  SERVICES.forEach(s => { const o = document.createElement("option"); o.value = s.id; o.textContent = s.name; cs.appendChild(o); });
  cs.value = checkService;
  const fu = el("filter-unlock");
  if (fu) {
    fu.innerHTML = '<option value="">全部解锁</option>';
    UNLOCK_PLATFORMS.forEach(s => { const o = document.createElement("option"); o.value = s.id; o.textContent = "解锁 · " + s.name; fu.appendChild(o); });
  }
  syncFilterControls();
}
function syncFilterControls() {
  el("search").value = queryText;
  el("filter-region").querySelectorAll("input[type=checkbox]").forEach(cb => { cb.checked = activeRegions.has(cb.value); });
  el("filter-type").querySelectorAll("input[type=checkbox]").forEach(cb => { cb.checked = activeTypes.has(cb.value); });
  el("filter-region-label").textContent = activeRegions.size ? `地区 · 已选 ${activeRegions.size}` : "全部地区";
  el("filter-type-label").textContent = activeTypes.size ? `协议 · 已选 ${activeTypes.size}` : "全部协议";
  el("filter-region-box").classList.toggle("active", activeRegions.size > 0);
  el("filter-type-box").classList.toggle("active", activeTypes.size > 0);
  el("filter-grade").value = minGrade;
  el("filter-streak").value = String(minStreak);
  el("filter-estmax").value = String(minEst);
  if (el("filter-delaymax")) el("filter-delaymax").value = String(maxDelay);
  if (el("filter-unlock")) el("filter-unlock").value = activeUnlock;
  if (el("filter-speed")) el("filter-speed").value = String(minSpeed);
  if (el("filter-upload")) el("filter-upload").value = String(minUpload);
  if (el("filter-loss")) el("filter-loss").value = maxLoss < 0 ? "" : String(maxLoss);
  if (el("filter-ssh")) el("filter-ssh").checked = sshOnly;
  if (el("filter-dnsok")) el("filter-dnsok").checked = dnsOkOnly;
  el("filter-fav").checked = favOnly;
  el("sort").value = sortMode;
}
function resetNodeFilters() {
  activeScene = ""; activeRegions.clear(); activeTypes.clear(); minGrade = ""; minStreak = 0; activeService = ""; queryText = "";
  minEst = 0; maxDelay = 0; activeUnlock = ""; minSpeed = 0; minUpload = 0; maxLoss = -1; sshOnly = false; dnsOkOnly = false; favOnly = false;
  pageLimit = PAGE_SIZE;
  syncFilterControls();
  renderSceneBar(); renderRegionChips(); renderQuality(); renderFilterSummary(); renderNodes();
  updateNodesHash();
}
function showNodes(patch) {
  if (patch && "scene" in patch) activeScene = patch.scene;
  if (patch && "toggleRegion" in patch) {
    const r = patch.toggleRegion;
    if (activeRegions.has(r)) activeRegions.delete(r); else activeRegions.add(r);
  }
  if (patch && "region" in patch) { activeRegions.clear(); if (patch.region) activeRegions.add(patch.region); }
  if (patch && "type" in patch) { activeTypes.clear(); if (patch.type) activeTypes.add(patch.type); }
  if (patch && "grade" in patch) minGrade = patch.grade;
  if (patch && "service" in patch) activeService = patch.service;
  if (patch && "unlock" in patch) activeUnlock = patch.unlock;
  if (patch && "speed" in patch) minSpeed = patch.speed;
  if (patch && "upload" in patch) minUpload = patch.upload;
  if (patch && "loss" in patch) maxLoss = patch.loss;
  if (patch && "ssh" in patch) sshOnly = patch.ssh;
  if (patch && "dnsok" in patch) dnsOkOnly = patch.dnsok;
  if (patch && "delaymax" in patch) maxDelay = patch.delaymax;
  pageLimit = PAGE_SIZE;
  syncFilterControls();
  renderSceneBar();
  renderRegionChips();
  renderQuality();
  renderFilterSummary();
  renderNodes();
  const h = nodesHash();
  if (location.hash !== h) location.hash = h;
}
function renderFilterSummary() {
  const box = el("filter-summary");
  box.innerHTML = "";
  const parts = [];
  if (activeScene) { const sc = SCENES.find(x => x.id === activeScene); if (sc) parts.push(`场景 ${sc.name}`); }
  if (activeRegions.size) parts.push(`地区 ${[...activeRegions].join(" / ")}`);
  if (activeTypes.size) parts.push(`协议 ${[...activeTypes].join(" / ")}`);
  if (minGrade) parts.push(`纯净度 ${minGrade} 级${minGrade === "A" ? "" : "及以上"}`);
  if (minStreak) parts.push(`连存 ≥ ${minStreak} 轮`);
  if (minEst) parts.push(`国内估算 ≤ ${minEst} ms`);
  if (maxDelay) parts.push(`采集延迟 ≤ ${maxDelay} ms`);
  if (favOnly) parts.push(`只看收藏（${favKeys.size}）`);
  if (activeService) parts.push(`可通 ${serviceName(activeService)}`);
  if (activeUnlock) parts.push(`已解锁 ${unlockName(activeUnlock)}`);
  if (minSpeed) parts.push(`下载速度 ≥ ${fmtSpeed(minSpeed)}`);
  if (minUpload) parts.push(`上传速度 ≥ ${fmtSpeed(minUpload)}`);
  if (maxLoss >= 0) parts.push(`丢包 ≤ ${maxLoss}%`);
  if (sshOnly) parts.push("SSH 22 可连");
  if (dnsOkOnly) parts.push("DNS 区域一致");
  if (queryText.trim()) parts.push(`搜索「${queryText.trim()}」`);
  if (!parts.length) { box.hidden = true; return; }
  box.hidden = false;
  const txt = document.createElement("span");
  txt.textContent = "当前筛选：" + parts.join(" · ");
  const btn = document.createElement("button");
  btn.type = "button"; btn.textContent = "清空筛选";
  btn.addEventListener("click", resetNodeFilters);
  box.append(txt, btn);
}
function renderNodes() {
  const box = el("nodes");
  box.innerHTML = "";
  const all = data.nodes;
  const q = queryText.trim().toLowerCase();
  const scene = SCENES.find(x => x.id === activeScene);
  const filtered = all.filter(n => {
    if (scene && !scene.match(n)) return false;
    if (activeRegions.size && !activeRegions.has(n.region)) return false;
    if (activeTypes.size && !activeTypes.has(n.type)) return false;
    if (minStreak && Number(n.streak || 1) < minStreak) return false;
    if (minGrade && (GRADE_RANK[n.grade] || 0) < GRADE_RANK[minGrade]) return false;
    if (minEst && cnEstMs(n) > minEst) return false;
    if (maxDelay && !(Number(n.delay_ms || 99999) <= maxDelay)) return false;
    if (favOnly && !favKeys.has(nodeKey(n))) return false;
    if (activeService && !(Array.isArray(n.svc) && n.svc.includes(activeService))) return false;
    if (activeUnlock && !unlockAny(n, activeUnlock)) return false;
    if (minSpeed && !(Number(n.speed_kbps || 0) >= minSpeed)) return false;
    if (minUpload && !(Number(n.upload_kbps || 0) >= minUpload)) return false;
    if (maxLoss >= 0 && !(typeof n.packet_loss_pct === "number" && n.packet_loss_pct <= maxLoss)) return false;
    if (sshOnly && n.ssh22 !== true) return false;
    if (dnsOkOnly && !(n.dns_ip && n.dns_region_mismatch === false)) return false;
    if (!q) return true;
    const unlockText = n.unlock && typeof n.unlock === "object" ? UNLOCK_PLATFORMS.filter(p => n.unlock[p.id]).map(p => p.name + " " + unlockShort(p.id, n.unlock[p.id])).join(" ") : "";
    return [n.name, n.region, n.region_code, n.type, n.server, n.port, n.delay_ms,
      n.exit_ip, n.exit_isp, n.exit_asn, n.exit_country, n.exit_country_zh, n.ip_kind,
      ...(n.svc || []), unlockText, speedText(n)].join(" ").toLowerCase().includes(q);
  });
  const cmp = {
    "est": (a, b) => cnEstMs(a) - cnEstMs(b) || (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
    "delay": (a, b) => (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "delay-desc": (a, b) => (b.delay_ms || 0) - (a.delay_ms || 0),
    "region": (a, b) => (a.region || "").localeCompare(b.region || "", "zh") || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "type": (a, b) => (a.type || "").localeCompare(b.type || "") || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "name": (a, b) => (a.name || "").localeCompare(b.name || ""),
    "streak": (a, b) => (Number(b.streak || 1) - Number(a.streak || 1)) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "purity": (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "speed": (a, b) => Number(b.speed_kbps || 0) - Number(a.speed_kbps || 0) || (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  }[sortMode];
  filtered.sort(cmp);
  renderSceneTop(filtered);
  const shown = Math.min(filtered.length, pageLimit);
  el("visible-count").textContent = `${filtered.length} / ${all.length} 个节点` + (filtered.length > shown ? ` · 已显示前 ${shown} 个` : "");
  if (!filtered.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = favOnly && !favKeys.size ? "还没有收藏节点：点节点卡片上的「☆ 收藏」或打开体检详情收藏，仅保存在本机浏览器。" : (all.length ? "这个筛选条件下没有节点，换个关键词或者清空筛选试试。" : "还没有存活节点。等下一轮采集刷新后再来看看。");
    box.appendChild(empty);
    return;
  }
  for (const n of filtered.slice(0, shown)) {
    const card = document.createElement("article");
    card.className = "node";
    const top = document.createElement("div"); top.className = "node-top";
    const left = document.createElement("div");
    const name = document.createElement("div"); name.className = "node-name";
    name.textContent = `${n.flag || "🌐"} ${n.name}`;
    if (Number(n.streak || 1) >= 2) {
      const st = document.createElement("span"); st.className = "streak";
      st.textContent = `连存 ${n.streak} 轮`;
      st.title = "连续被探测存活的采集轮数";
      name.appendChild(st);
    } else {
      const st = document.createElement("span"); st.className = "streak new";
      st.textContent = "本轮新增";
      st.title = "连续存活第 1 轮，本轮新进入存活名单";
      name.appendChild(st);
    }
    if (n.revived) {
      const rv = document.createElement("span"); rv.className = "streak"; rv.textContent = "历史召回";
      rv.title = "上一轮存活但本轮源未提供，由历史回收池重新探测通过";
      name.appendChild(rv);
    }
    name.title = "点击复制节点名";
    name.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(n.name); showToast(`已复制节点名 ${n.name}`); }
      catch (_) { showToast(`节点名：${n.name}`); }
    });
    const region = document.createElement("div"); region.className = "node-region";
    region.textContent = `${n.region} · ${n.type} · 3 次中位 ±${n.delay_jitter}ms`;
    left.appendChild(name); left.appendChild(region);
    const delay = document.createElement("span"); delay.className = "delay " + delayClass(n.delay_ms || 9999);
    delay.textContent = `${n.delay_ms} ms`;
    const sm = document.createElement("small"); sm.textContent = `国内≈${n.delay_est_cn_ms}ms`;
    delay.appendChild(sm);
    delay.title = `海外采集机 3 次探测：${n.delay_samples.join(" / ")} ms；中位 ${n.delay_ms} ms，波动 ${n.delay_jitter} ms（${n.delay_ok}/${n.delay_tries} 次成功）；国内估算约 ${n.delay_est_cn_ms} ms（区间 ${n.delay_est_cn_range.join("–")} ms，按出口地区经验值 + 波动修正，非本地实测）`;
    top.appendChild(left); top.appendChild(delay);
    const bottom = document.createElement("div"); bottom.className = "node-bottom";
    const tags = document.createElement("div"); tags.className = "node-tags";
    const badge = document.createElement("span"); badge.className = "badge";
    badge.textContent = n.type || "proxy";
    tags.appendChild(badge);
    if (n.grade) {
      const grade = document.createElement("span");
      grade.className = `grade grade-${n.grade}`;
      grade.textContent = `纯净 ${n.purity} · ${n.grade}`;
      grade.title = `纯净度 ${n.purity}/100 · ${GRADE_LABEL[n.grade] || n.grade}`;
      tags.appendChild(grade);
    } else {
      const grade = document.createElement("span");
      grade.className = "grade grade-none";
      grade.textContent = "未测到";
      grade.title = "本轮没有测到这个节点的出口信息（可能已失效或只允许部分站点）";
      tags.appendChild(grade);
    }
    const spText = speedText(n);
    if (spText) {
      const sp = document.createElement("span"); sp.className = "badge speed-badge";
      sp.textContent = spText;
      sp.title = `下载 ${n.speed_kbps == null ? "未测" : fmtSpeed(n.speed_kbps)}（1.5MB 截断）/ 上传 ${n.upload_kbps == null ? "未测" : fmtSpeed(n.upload_kbps)}（512KB POST）；单连接测速，仅作相对参考，不代表本地实测带宽`;
      tags.appendChild(sp);
    }
    tags.appendChild(favButton(n));
    tags.appendChild(compareButton(n));
    const server = document.createElement("span"); server.className = "server";
    server.textContent = `${n.server}:${n.port}`;
    bottom.appendChild(tags); bottom.appendChild(server);
    card.appendChild(top); card.appendChild(bottom);
    const h = nodeHist(n);
    if (h) {
      const cnt = (h.match(/1/g) || []).length;
      const histLine = document.createElement("div"); histLine.className = "node-hist";
      const lab = document.createElement("span"); lab.textContent = "近 24h";
      const val = document.createElement("b"); val.textContent = `${cnt}/48 轮存活`;
      histLine.append(lab, histBar(n), val);
      card.appendChild(histLine);
    }
    if (Array.isArray(n.svc)) {
      const line = document.createElement("div"); line.className = "svc-line";
      const okList = SERVICES.filter(s => n.svc.includes(s.id));
      const count = document.createElement("b"); count.textContent = `可通 ${okList.length}/${SERVICES.length}`;
      line.appendChild(count);
      if (okList.length) {
        const names = document.createElement("span");
        names.textContent = "· " + okList.slice(0, 4).map(s => s.name).join(" / ") + (okList.length > 4 ? ` +${okList.length - 4}` : "");
        line.appendChild(names);
      }
      const link = document.createElement("button"); link.type = "button"; link.className = "check-link";
      link.textContent = "体检详情";
      link.addEventListener("click", (e) => { e.stopPropagation(); openNodeDialog(n); });
      line.appendChild(link);
      card.appendChild(line);
    }
    if (n.unlock && typeof n.unlock === "object") {
      const positive = UNLOCK_PLATFORMS.filter(p => n.unlock[p.id]);
      if (positive.length) {
        const uline = document.createElement("div"); uline.className = "unlock-line";
        positive.slice(0, 7).forEach(p => {
          const t = document.createElement("span");
          t.className = "unlock-tag" + (p.id === "wikipedia" ? " wiki" : "");
          t.textContent = unlockShort(p.id, n.unlock[p.id]);
          t.title = `${p.name}：${unlockDetail(p.id, n.unlock[p.id])}`;
          uline.appendChild(t);
        });
        if (positive.length > 7) { const more = document.createElement("span"); more.className = "unlock-tag wiki"; more.textContent = `+${positive.length - 7}`; uline.appendChild(more); }
        card.appendChild(uline);
      }
    }
    card.addEventListener("click", (e) => {
      if (e.target.closest(".node-name")) return;
      openNodeDialog(n);
    });
    box.appendChild(card);
  }
  if (filtered.length > shown) {
    const wrap = document.createElement("div"); wrap.className = "more-wrap";
    const more = document.createElement("button"); more.type = "button"; more.className = "btn btn-ghost";
    more.textContent = `显示更多（还有 ${filtered.length - shown} 个）`;
    more.addEventListener("click", () => { pageLimit += PAGE_SIZE; renderNodes(); });
    wrap.appendChild(more); box.appendChild(wrap);
  }
}

/* ===== 体检视图 ===== */
function renderCheck() {
  const all = data.nodes;
  const q = data.quality;
  const total = Number(data.alive);
  el("ck-exit").innerHTML = `${q.checked}<small>个</small>`;
  el("ck-avg").innerHTML = q.avg_purity == null ? "—" : `${q.avg_purity}<small>/100</small>`;
  el("ck-a").innerHTML = `${q.grades.A}<small>个</small>`;
  el("ck-a-foot").textContent = q.graded ? `占已测 ${Math.round(q.grades.A * 100 / q.graded)}% · 共 ${q.graded} 个有分` : "分数 ≥ 80";
  el("ck-mismatch").innerHTML = `${q.mismatch}<small>个</small>`;

  const bars = el("svc-bars");
  bars.innerHTML = "";
  q.services.forEach(s => {
    const ok = Number(s.ok || 0);
    const pct = total ? Math.round(ok * 100 / total) : 0;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "svc-bar" + (checkService === s.id ? " is-active" : "");
    b.title = `只看能连上 ${s.name} 的节点`;
    const nm = document.createElement("span"); nm.className = "svc-name"; nm.textContent = s.name;
    const track = document.createElement("span"); track.className = "svc-track";
    const fill = document.createElement("i"); fill.style.width = `${pct}%`; track.appendChild(fill);
    const num = document.createElement("span"); num.className = "svc-num";
    const nb = document.createElement("b"); nb.textContent = ok;
    num.append(nb, ` / ${total}`);
    b.append(nm, track, num);
    b.addEventListener("click", () => {
      checkService = checkService === s.id ? "" : s.id;
      el("check-service").value = checkService;
      checkLimit = CHECK_PAGE_SIZE;
      renderCheck();
      updateCheckHash();
    });
    bars.appendChild(b);
  });

  let list = all.slice();
  if (checkGrade) list = list.filter(n => (GRADE_RANK[n.grade] || 0) >= GRADE_RANK[checkGrade]);
  if (checkService) list = list.filter(n => Array.isArray(n.svc) && n.svc.includes(checkService));
  if (checkMismatch) list = list.filter(n => n.mismatch);
  const checkCmp = {
    "purity-desc": (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "purity-asc": (a, b) => (a.purity == null ? 999 : a.purity) - (b.purity == null ? 999 : b.purity) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    "delay": (a, b) => (a.delay_ms || 99999) - (b.delay_ms || 99999) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
    "svc": (a, b) => (Array.isArray(b.svc) ? b.svc.length : -1) - (Array.isArray(a.svc) ? a.svc.length : -1) || (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity),
  };
  list.sort(checkCmp[checkSort]);
  const shown = Math.min(list.length, checkLimit);
  el("check-count").textContent = `${list.length} / ${total} 个节点` + (list.length > shown ? ` · 已显示前 ${shown} 个` : "");
  const box = el("check-list");
  box.innerHTML = "";
  if (!list.length) {
    box.innerHTML = '<div class="spark-empty">这个筛选条件下没有节点。</div>';
  } else {
    const head = document.createElement("div"); head.className = "rank-row head";
    ["#", "节点", "纯净度", "出口", "可通", "延迟"].forEach(t => { const s = document.createElement("span"); s.textContent = t; head.appendChild(s); });
    box.appendChild(head);
    list.slice(0, shown).forEach((n, i) => box.appendChild(buildRankRow(n, i)));
  }
  el("check-more-wrap").hidden = list.length <= checkLimit;
  el("check-more").textContent = `显示更多（还有 ${list.length - shown} 个）`;

  const mm = all.filter(n => n.mismatch).sort((a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity));
  el("mismatch-meta").textContent = `共 ${mm.length} 个 · 点一下看体检`;
  const chips = el("mismatch-chips");
  chips.innerHTML = "";
  if (!mm.length) chips.innerHTML = '<span class="spark-empty">没有发现地区不一致的节点。</span>';
  mm.forEach(n => {
    const c = document.createElement("button"); c.type = "button"; c.className = "mismatch-chip";
    c.textContent = `${n.name} ${n.region} → ${n.exit_country_zh || n.exit_country || "?"}`;
    c.title = `${n.region}（${n.region_code}）→ 出口 ${n.exit_country} · 点击查看体检`;
    c.addEventListener("click", () => openNodeDialog(n));
    chips.appendChild(c);
  });
}
function buildRankRow(n, i) {
  const row = document.createElement("button");
  row.type = "button";
  row.className = "rank-row";
  const no = document.createElement("span"); no.className = "rank-no"; no.textContent = String(i + 1).padStart(2, "0");
  const node = document.createElement("span"); node.className = "rank-node";
  const nb = document.createElement("b"); nb.textContent = `${n.flag || "🌐"} ${n.name}`;
  const ns = document.createElement("small"); ns.textContent = `${n.region} · ${n.type || "proxy"} · 连存 ${n.streak || 1} 轮`;
  node.append(nb, ns);
  const purity = document.createElement("span"); purity.className = "rank-purity";
  if (n.purity == null) {
    const none = document.createElement("span"); none.className = "grade grade-none"; none.textContent = "未测到";
    purity.appendChild(none);
  } else {
    const g = document.createElement("span"); g.className = `grade grade-${n.grade}`; g.textContent = n.grade;
    const bar = document.createElement("span"); bar.className = "bar";
    const fill = document.createElement("i"); fill.style.width = `${Math.max(2, n.purity)}%`; bar.appendChild(fill);
    const val = document.createElement("b"); val.textContent = String(n.purity);
    purity.append(g, bar, val);
  }
  const exit = document.createElement("span"); exit.className = "rank-exit";
  const eb = document.createElement("b");
  eb.textContent = n.exit_ip ? `${flagForCode(n.exit_country)} ${n.exit_country_zh || n.exit_country}` : "—";
  const es = document.createElement("small");
  es.textContent = n.exit_ip ? `${n.ip_kind || "未知"} · ${n.exit_ip}` : "本轮没测到出口";
  exit.append(eb, es);
  const svc = document.createElement("span"); svc.className = "rank-svc";
  const sb = document.createElement("b"); sb.textContent = Array.isArray(n.svc) ? `${n.svc.length}/${SERVICES.length}` : "—";
  const ss = document.createElement("small"); ss.textContent = "可通";
  svc.append(sb, ss);
  const delay = document.createElement("span"); delay.className = "rank-delay";
  delay.textContent = `${n.delay_ms} ms`;
  const sm = document.createElement("small"); sm.textContent = `国内≈${n.delay_est_cn_ms}ms`; delay.appendChild(sm);
  delay.title = `海外采集机 3 次中位；波动 ${n.delay_jitter} ms；国内估算约 ${n.delay_est_cn_ms} ms`;
  row.append(no, node, purity, exit, svc, delay);
  row.addEventListener("click", () => openNodeDialog(n));
  return row;
}

/* ===== 节点 24h 历史 & 单节点分享 ===== */
function nodeHist(n) {
  const h = n && typeof n.hist === "string" && /^[01]{1,48}$/.test(n.hist) ? n.hist : "";
  return h ? h.padStart(48, "0") : "";
}
function histBar(n) {
  const h = nodeHist(n);
  const wrap = document.createElement("span"); wrap.className = "hist";
  if (!h) return wrap;
  for (const ch of h) { const i = document.createElement("i"); if (ch === "1") i.className = "on"; wrap.appendChild(i); }
  const cnt = (h.match(/1/g) || []).length;
  wrap.title = `近 24 小时（48 轮）：存活 ${cnt}/48 轮 · ${Math.round(cnt * 100 / 48)}%`;
  return wrap;
}
function nodeLat(n) {
  const arr = n && Array.isArray(n.lat) ? n.lat.slice(-48) : [];
  const vals = arr.map(v => Number.isFinite(Number(v)) && Number(v) > 0 ? Math.round(Number(v)) : 0);
  while (vals.length < 48) vals.unshift(0);
  return vals;
}
function latBar(n) {
  const lat = nodeLat(n);
  const wrap = document.createElement("span"); wrap.className = "lat-trend";
  const vals = lat.filter(v => v > 0);
  if (!vals.length) return wrap;
  const max = Math.max(...vals);
  const hist = Array.isArray(data.history) ? data.history : [];
  for (let i = 0; i < 48; i++) {
    const v = lat[i];
    const b = document.createElement("i");
    if (v > 0) {
      b.className = "on " + (v < 120 ? "fast" : v < 250 ? "mid" : "slow");
      b.style.height = Math.max(14, Math.round(Math.sqrt(v / max) * 92)) + "%";
      let ts = "";
      if (hist.length >= 48) {
        const h = hist[hist.length - 48 + i];
        if (h && h.t) ts = String(h.t).slice(11, 16) + " · ";
      }
      b.title = `${ts}${v} ms`;
    } else {
      b.className = "off";
      b.title = "无延迟采样 / 当轮未存活";
    }
    wrap.appendChild(b);
  }
  return wrap;
}
/* ===== 单节点分享 / 配置导出（vendored submorph WASM 引擎，按需加载） ===== */
const SUBMORPH_VENDOR = {
  js: "vendor/submorph/submorph.browser.js",
  wasm: "vendor/submorph/wasm/submorph_wasm_bg.wasm",
};
let submorphPromise = null;
function loadSubmorph() {
  if (window.Submorph && window.__submorphReady) return Promise.resolve(window.Submorph);
  if (submorphPromise) return submorphPromise;
  submorphPromise = new Promise((resolve, reject) => {
    const fail = (err) => {
      submorphPromise = null;
      try { delete window.Submorph; delete window.__submorphReady; } catch (_) {}
      reject(err);
    };
    const boot = async () => {
      try {
        if (!window.Submorph) {
          await new Promise((res, rej) => {
            const s = document.createElement("script");
            s.src = new URL(SUBMORPH_VENDOR.js, document.baseURI).href;
            s.async = true;
            s.onload = res;
            s.onerror = () => rej(new Error("submorph 引擎加载失败"));
            document.head.appendChild(s);
          });
        }
        if (!window.Submorph || typeof window.Submorph.init !== "function") throw new Error("submorph 引擎不可用");
        await window.Submorph.init(new URL(SUBMORPH_VENDOR.wasm, document.baseURI).href);
        window.__submorphReady = true;
        resolve(window.Submorph);
      } catch (err) { fail(err); }
    };
    boot();
  });
  return submorphPromise;
}
async function submorphConvert(input, target, options) {
  const mod = await loadSubmorph();
  return mod.convert(typeof input === "string" ? input : JSON.stringify(input), target, options || {});
}
async function proxyToShareLink(p) {
  const typ = String(p.type || "").toLowerCase();
  if (!SHARE_TYPES.has(typ)) return "";
  const res = await submorphConvert({ proxies: [p] }, "uri", { addDefaults: false });
  return String(res.output || "").trim().split("\n")[0] || "";
}

/* ===== 体检详情弹窗 ===== */
async function nodeClashConfig(p) {
  const name = String(p.name || "node");
  const cfg = {
    "mixed-port": 7890, "allow-lan": false, "bind-address": "127.0.0.1", "mode": "rule",
    "log-level": "warning", "ipv6": false, "proxies": [p],
    "proxy-groups": [{ "name": "PROXY", "type": "select", "proxies": [name] }],
    "rules": ["MATCH,PROXY"],
  };
  const stamp = new Date().toLocaleString("zh-CN", { hour12: false });
  return `# NodePulse 单节点 Clash 配置 · ${name}\n# 生成时间: ${stamp}\n# 来源: ${BASE_URL}/ · 公共节点仅供临时使用，不要登录敏感账号\n` + await yamlDump(cfg) + "\n";
}
function normalizeSingboxConfig(cfg) {
  if (!cfg || typeof cfg !== "object") return cfg;
  for (const ib of (Array.isArray(cfg.inbounds) ? cfg.inbounds : [])) {
    if (ib && ib.type === "mixed") { ib.listen = "127.0.0.1"; ib.listen_port = 2080; }
  }
  if (!cfg.route || typeof cfg.route !== "object") cfg.route = {};
  cfg.route.auto_detect_interface = true;
  return cfg;
}
async function nodeSingboxConfig(p) {
  if (!SINGBOX_TYPES.has(String(p.type || "").toLowerCase())) return "";
  try {
    const res = await submorphConvert({ proxies: [p] }, "sing-box", { singBoxVersion: "1.14" });
    return JSON.stringify(normalizeSingboxConfig(JSON.parse(res.output)), null, 2) + "\n";
  } catch (_) {
    return "";
  }
}
function openNodeDialog(n) {
  const dlg = el("node-dialog");
  const title = el("dlg-title");
  title.textContent = "";
  const ns = document.createElement("span"); ns.textContent = `${n.flag || "🌐"} ${n.name}`;
  title.appendChild(ns);
  if (n.grade) {
    const g = document.createElement("span");
    g.className = `grade grade-${n.grade}`;
    g.textContent = `纯净 ${n.purity} · ${n.grade} 级`;
    title.appendChild(g);
  }
  title.appendChild(favButton(n, "dlg-fav"));
  const body = el("dlg-body");
  body.innerHTML = "";
  if (n.mismatch) {
    const warn = document.createElement("div"); warn.className = "dlg-warn";
    warn.textContent = `⚠ 节点名标的是「${n.claimed_region || "未知"}（${n.claimed_region_code || "?"}）」，实测出口在「${n.exit_country_zh || n.exit_country || "未知"}（${n.exit_country || "?"}）」，本页地区一律按出口归属。`;
    body.appendChild(warn);
  }
  const kv = document.createElement("dl"); kv.className = "kv";
  const row = (k, v, small) => {
    const dt = document.createElement("dt"); dt.textContent = k;
    const dd = document.createElement("dd"); dd.textContent = v == null || v === "" ? "—" : String(v);
    if (small) { const sm = document.createElement("small"); sm.textContent = " " + small; dd.appendChild(sm); }
    kv.append(dt, dd);
    return dd;
  };
  const exitName = n.exit_country ? `${n.exit_country_zh || ""}（${n.exit_country}）`.trim() : "未知";
  row("出口 IP", n.exit_ip || "未测到");
  row("出口地区", exitName);
  row("IP 类型", n.ip_kind || "未知");
  row("ISP", n.exit_isp || "—");
  row("ASN", [n.exit_asn, n.exit_asname ? `（${n.exit_asname}）` : ""].filter(Boolean).join(" ") || "—");
  row("欺诈分", n.fraud == null ? "未取到（纯净分按机房 / 代理标记估算）" : `${n.fraud} / 100`, n.fraud == null ? "" : "Scamalytics · 越低越干净");
  row("纯净度", n.purity == null ? "—" : `${n.purity} / 100`, n.grade ? GRADE_LABEL[n.grade] || n.grade : "");
  row("下载速度", n.speed_kbps == null ? "未测到" : fmtSpeed(n.speed_kbps), n.speed_kbps == null ? "" : "单连接 · 1.5MB 截断测速，仅作相对参考");
  row("上传速度", n.upload_kbps == null ? "未测到" : fmtSpeed(n.upload_kbps), n.upload_kbps == null ? "" : "单连接 · 512KB POST 测速，仅作相对参考");
  const lossText = typeof n.packet_loss_pct === "number" ? ` · 丢包 ${n.packet_loss_pct}%` : "";
  row("延迟（3 次中位）", `${n.delay_ms} ms`, `样本 ${n.delay_samples.join(" / ")} ms · 波动 ${n.delay_jitter} ms · ${n.delay_ok}/${n.delay_tries} 次成功${lossText}`);
  row("SSH 22", n.ssh22 == null ? "未检测" : (n.ssh22 ? "可连接" : "不可连接 / 被拦截"), n.ssh22 == null ? "" : "经节点 SOCKS5 连接出口 IP 的 22 端口，收到 SSH banner 才算可连");
  if (n.dns_ip) {
    const dnsLabel = [n.dns_country_zh ? `${n.dns_country_zh}（${n.dns_country || "?"}）` : (n.dns_country || ""), n.dns_asn || n.dns_geo || ""].filter(Boolean).join(" · ");
    row("DNS 解析区域", `${n.dns_ip}${dnsLabel ? " · " + dnsLabel : ""}`, `DNS 解析器出口与节点出口${n.dns_region_mismatch ? "不一致（可能是广播 IP 或 DNS 分流）" : "一致"}`);
  } else {
    row("DNS 解析区域", "未测到", "通过 EDNS 回显接口探测节点实际使用的 DNS 解析器");
  }
  row("国内估算延迟", `≈ ${n.delay_est_cn_ms} ms`, `区间 ${n.delay_est_cn_range[0]}–${n.delay_est_cn_range[1]} ms · 按出口地区经验值 + 复测波动/失败次数修正，非本地实测`);
  row("连续存活", `${n.streak || 1} 轮`, n.revived ? "上一轮存活，本轮通过历史回收池复测保留" : "");
  const hist = nodeHist(n);
  if (hist) {
    const cnt = (hist.match(/1/g) || []).length;
    const dd = row("近 24 小时存活", `${cnt} / 48 轮（${Math.round(cnt * 100 / 48)}%）`);
    dd.appendChild(document.createElement("br")); dd.appendChild(histBar(n));
  }
  const latArr = nodeLat(n), latVals = latArr.filter(v => v > 0);
  if (latVals.length) {
    const lmin = Math.min(...latVals), lmax = Math.max(...latVals);
    const lavg = Math.round(latVals.reduce((a, b) => a + b, 0) / latVals.length);
    const dd = row("近 24h 延迟趋势", `${latVals.length} / 48 个采样点`, `当前 ${n.delay_ms} ms · 最低 ${lmin} · 平均 ${lavg} · 最高 ${lmax} ms`);
    dd.appendChild(document.createElement("br")); dd.appendChild(latBar(n));
    if (latVals.length < 8) {
      const hint = document.createElement("small");
      hint.textContent = "延迟历史自 v0.9.0 起逐轮记录，随刷新补齐 48 轮";
      dd.appendChild(document.createElement("br")); dd.appendChild(hint);
    }
  }
  row("协议 / 服务器", `${n.type || "proxy"} · ${n.server}:${n.port}`);
  body.appendChild(kv);
  const actions = document.createElement("div"); actions.className = "dlg-actions";
  const cmpBtn = compareButton(n);
  actions.appendChild(cmpBtn);
  const addCopyBtn = (label, build, okMsg, failPrefix) => {
    const btn = document.createElement("button"); btn.type = "button"; btn.className = "btn btn-ghost dlg-share"; btn.textContent = label;
    btn.addEventListener("click", async () => {
      btn.disabled = true; btn.textContent = "正在生成…";
      try {
        const proxies = await loadProxies();
        const p = proxies.find(x => x.name === n.name);
        if (!p) throw new Error("缺少节点配置");
        const text = await build(p);
        if (!text) throw new Error("当前协议无法生成");
        await copyText(text, okMsg, "复制失败，请手动复制");
        btn.textContent = "已复制";
        setTimeout(() => { btn.textContent = label; btn.disabled = false; }, 1200);
      } catch (e) {
        showToast(`${failPrefix}：` + (e.message || "请稍后重试"));
        btn.textContent = label; btn.disabled = false;
      }
    });
    actions.appendChild(btn);
  };
  if (SHARE_TYPES.has(String(n.type || "").toLowerCase())) {
    addCopyBtn("复制分享链接", p => proxyToShareLink(p), "分享链接已复制", "生成分享链接失败");
    const qbtn = document.createElement("button");
    qbtn.type = "button"; qbtn.className = "btn btn-ghost dlg-share"; qbtn.textContent = "分享链接二维码";
    qbtn.addEventListener("click", async () => {
      qbtn.disabled = true; qbtn.textContent = "正在生成…";
      try {
        const proxies = await loadProxies();
        const p = proxies.find(x => x.name === n.name);
        if (!p) throw new Error("缺少节点配置");
        const link = await proxyToShareLink(p);
        if (!link) throw new Error("当前协议无法生成分享链接");
        await openQr(`${n.flag || "🌐"} ${n.name}`, link);
        qbtn.textContent = "分享链接二维码";
      } catch (e) {
        showToast("生成二维码失败：" + (e.message || "请稍后重试"));
        qbtn.textContent = "分享链接二维码";
      } finally { qbtn.disabled = false; }
    });
    actions.appendChild(qbtn);
  }
  addCopyBtn("复制 Clash 单节点配置", p => nodeClashConfig(p), "单节点 Clash 配置已复制", "生成 Clash 配置失败");
  if (SINGBOX_TYPES.has(String(n.type || "").toLowerCase())) {
    addCopyBtn("复制 sing-box 单节点配置", p => nodeSingboxConfig(p), "单节点 sing-box 配置已复制", "生成 sing-box 配置失败");
  }
  if (actions.children.length) body.appendChild(actions);
  const sub = document.createElement("div"); sub.className = "dlg-sub";
  sub.textContent = `服务连通 ${Array.isArray(n.svc) ? n.svc.length : 0} / ${SERVICES.length}`;
  body.appendChild(sub);
  const grid = document.createElement("div"); grid.className = "svc-grid";
  SERVICES.forEach(s => {
    const ok = Array.isArray(n.svc) && n.svc.includes(s.id);
    const item = document.createElement("div"); item.className = "svc-item " + (ok ? "ok" : "no");
    const ic = document.createElement("i"); ic.textContent = ok ? "✓" : "×";
    const nm = document.createElement("span"); nm.textContent = s.name;
    item.append(ic, nm);
    grid.appendChild(item);
  });
  body.appendChild(grid);
  if (n.unlock && typeof n.unlock === "object") {
    const usub = document.createElement("div"); usub.className = "dlg-sub";
    usub.textContent = `平台解锁 ${Object.keys(n.unlock).length} / ${UNLOCK_PLATFORMS.length}（实际访问判定）`;
    body.appendChild(usub);
    const ugrid = document.createElement("div"); ugrid.className = "svc-grid";
    UNLOCK_PLATFORMS.forEach(p => {
      const res = n.unlock[p.id];
      const item = document.createElement("div"); item.className = "svc-item " + (res ? "ok" : "no");
      item.title = `${p.name}：${unlockDetail(p.id, res)}`;
      const ic = document.createElement("i"); ic.textContent = res ? "✓" : "×";
      const wrap = document.createElement("div");
      const nm = document.createElement("span"); nm.textContent = p.name;
      const small = document.createElement("small"); small.textContent = res ? unlockDetail(p.id, res) : "未解锁";
      wrap.append(nm, small); item.append(ic, wrap);
      ugrid.appendChild(item);
    });
    body.appendChild(ugrid);
  }
  const note = document.createElement("p"); note.className = "dlg-note";
  note.textContent = "体检在每轮采集时通过该节点实际请求完成，只代表当轮结果；服务「可通」仅说明这个站能打开；平台解锁是实际访问对应站点判断的可用状态，但平台政策、账号与地区限制会变化，不保证会员权益。下载速度是单连接 1.5MB 截断测速、上传速度是 512KB POST 测速，只作相对参考。SSH 22 是经节点回连出口 IP 的 22 端口是否返回 SSH banner；DNS 解析区域通过 EDNS 回显探测节点实际使用的 DNS 解析器，仅作广播 IP / DNS 分流参考。延迟由 GitHub Actions 海外采集机连续测 3 次取中位数，只用于横向比较，不等于你本地的连接延迟。";
  body.appendChild(note);
  dlg.showModal();
}

/* ===== 出口 IP 自检（纯浏览器直连第三方接口） ===== */
let ipState = null, lastWebrtc = null, __regionNames = null;
function intlRegionName(code) {
  code = String(code || "").toUpperCase();
  if (!/^[A-Z]{2}$/.test(code)) return "";
  try {
    if (!__regionNames) __regionNames = new Intl.DisplayNames(["zh-CN"], { type: "region" });
    const n = __regionNames.of(code);
    return n && n !== code ? n : "";
  } catch (_) { return ""; }
}
let __nameToCode = null;
function regionCodeFromName(name) {
  const key = String(name || "").trim().toLowerCase();
  if (!key) return "";
  try {
    if (!__nameToCode) {
      __nameToCode = {};
      const dn = new Intl.DisplayNames(["en"], { type: "region" });
      for (let a = 65; a <= 90; a++) for (let b = 65; b <= 90; b++) {
        const code = String.fromCharCode(a) + String.fromCharCode(b);
        try { const n = dn.of(code); if (n && n !== code) __nameToCode[n.toLowerCase()] = code; } catch (_) {}
      }
    }
    return __nameToCode[key] || "";
  } catch (_) { return ""; }
}
function populateIpCompare() {
  const sel = el("ip-compare");
  if (!sel) return;
  const cur = sel.value;
  sel.innerHTML = '<option value="">不和节点对比</option>';
  data.nodes.forEach(n => {
    const o = document.createElement("option");
    o.value = n.name;
    o.textContent = `${n.flag || "🌐"} ${n.name} · ${n.region || "其他"} · ${n.ip_kind || "未知"}${n.grade ? ` · 纯净 ${n.purity} ${n.grade}` : ""}`;
    sel.appendChild(o);
  });
  if (cur && data.nodes.some(n => n.name === cur)) sel.value = cur;
}
async function fetchJsonTimeout(url, ms = 10000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    const r = await fetch(url, { signal: ctrl.signal, cache: "no-store", headers: { "Accept": "application/json" } });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
async function lookupExitIp() {
  let firstErr = null;
  try {
    const d = await fetchJsonTimeout("https://ipwho.is/");
    if (!d || d.success === false || !d.ip) throw new Error((d && d.message) || "ipwho.is 返回异常");
    const c = d.connection || {};
    const code = String(d.country_code || "").toUpperCase();
    return {
      ip: String(d.ip), countryCode: code, countryZh: intlRegionName(code) || d.country || "未知",
      countryEn: d.country || "", city: [d.city, d.region].filter(Boolean).join(" / ") || "—",
      isp: c.isp || c.org || "—", asn: c.asn ? `AS${c.asn}` : "—", org: c.org || "",
      netType: String(c.type || "").toLowerCase(), provider: "ipwho.is",
    };
  } catch (e) { firstErr = e; }
  try {
    const d = await fetchJsonTimeout("https://api.ipapi.is/");
    if (!d || !d.ip) throw new Error("ipapi.is 返回异常");
    const code = String(d.country_code || d.countryCode || "").toUpperCase() || regionCodeFromName(d.country || "");
    const asnRaw = String(d.asn || "");
    const asn = /^AS\d+/.test(asnRaw) ? asnRaw.split(/\s+/)[0] : "—";
    return {
      ip: String(d.ip), countryCode: code, countryZh: intlRegionName(code) || d.country || "未知",
      countryEn: d.country || "", city: [d.city, d.region].filter(Boolean).join(" / ") || "—",
      isp: String(d.isp || d.company || d.org || "—"), asn,
      org: String(d.company || d.org || ""),
      netType: d.is_datacenter ? "hosting" : (d.is_mobile ? "mobile" : ""), provider: "ipapi.is",
    };
  } catch (e) { throw new Error(`${firstErr ? firstErr.message : "ipwho.is"}; ipapi.is: ${e.message}`); }
}
function ipTypeText(t) {
  if (t === "hosting" || t === "datacenter") return "机房 / 云厂商 IP";
  if (t === "residential" || t === "isp") return "住宅 / 普通宽带";
  if (t === "mobile" || t === "cellular") return "移动网络";
  if (t === "business") return "商业网络";
  return t ? t : "接口未提供";
}
function ipVerdictHtml() {
  const r = ipState;
  if (!r) return "";
  const sel = el("ip-compare");
  const node = data.nodes.find(n => n.name === (sel ? sel.value : ""));
  if (!node) {
    return { cls: "", text: "如果这里显示的地区 / ISP 和你本地不同，说明流量已经走了代理。选一个节点对照，可以进一步确认是不是从它出去的。" };
  }
  if (node.exit_ip && r.ip === node.exit_ip) {
    return { cls: "ok", text: `和节点 ${node.name}（${node.region}）的出口 IP 完全一致，代理已生效。` };
  }
  if (node.region_code && r.countryCode && node.region_code === r.countryCode) {
    return { cls: "ok", text: `出口地区「${r.countryZh}」和所选节点 ${node.name}（${node.region}）一致；IP 不同说明节点当前出口可能轮换了。` };
  }
  const nodeRegion = node.region || "未知";
  const now = r.countryZh || r.countryEn || r.countryCode || "未知";
  return { cls: "warn", text: `当前出口在「${now}」，和所选节点 ${node.name} 的预期地区「${nodeRegion}」不一致：可能没走这个节点、节点换了出口，或者规则把部分流量直连了。` };
}
function renderWebrtcSummary() {
  const box = el("ip-leak");
  if (!box) return;
  box.textContent = "";
  if (!lastWebrtc) { box.textContent = "WebRTC：检测中…"; return; }
  if (!lastWebrtc.supported) { box.textContent = "WebRTC：当前浏览器不支持，跳过。"; return; }
  const ips = lastWebrtc.ips || [];
  const publicIps = ips.filter(ip => !ipState || ip !== ipState.ip);
  if (!publicIps.length) {
    box.textContent = ips.length
      ? "WebRTC：只收集到与当前出口相同的公网候选地址，没有发现额外泄露。"
      : "WebRTC：没有收集到公网候选地址（可能被浏览器或当前网络屏蔽 STUN，属常见情况）。";
    return;
  }
  const code = (value) => { const c = document.createElement("code"); c.textContent = String(value); return c; };
  box.append("WebRTC：⚠ 可能绕过代理暴露了额外公网 IP：");
  publicIps.forEach((ip, i) => {
    if (i) box.append("、");
    box.appendChild(code(ip));
  });
  box.append("（当前出口 IP 是 ");
  box.appendChild(code(ipState ? ipState.ip : "—"));
  box.append("），建议检查客户端 TUN / 浏览器设置。");
}
function renderIpResult() {
  const r = ipState;
  if (!r) return;
  el("ip-empty").hidden = true;
  el("ip-result").hidden = false;
  el("ip-flag").textContent = flagForCode(r.countryCode);
  el("ip-addr").textContent = r.ip;
  el("ip-meta-line").textContent = [
    `${r.countryZh}${r.countryCode ? `（${r.countryCode}）` : ""}`,
    r.city && r.city !== "—" ? r.city : "",
    r.asn && r.asn !== "—" ? r.asn : "",
    `来源 ${r.provider}`,
  ].filter(Boolean).join(" · ");
  const cards = [
    ["国家 / 地区", `${flagForCode(r.countryCode)} ${r.countryZh}${r.countryCode ? `（${r.countryCode}）` : ""}`],
    ["城市 / 区域", r.city || "—"],
    ["ISP / 运营商", r.isp || "—"],
    ["ASN / 网络", [r.asn, r.org && r.org !== r.isp ? r.org : ""].filter(Boolean).join(" · ") || "—"],
    ["IP 类型", ipTypeText(r.netType)],
    ["出口 IP", r.ip],
    ["检测来源", r.provider],
    ["检测时间", new Date().toLocaleTimeString("zh-CN", { hour12: false })],
  ];
  const box = el("ip-cards"); box.innerHTML = "";
  cards.forEach(([k, v]) => {
    const c = document.createElement("div"); c.className = "ip-card";
    const kk = document.createElement("div"); kk.className = "ip-k"; kk.textContent = k;
    const vv = document.createElement("div"); vv.className = "ip-v"; vv.textContent = v || "—";
    c.append(kk, vv); box.appendChild(c);
  });
  const v = ipVerdictHtml(), verdict = el("ip-verdict");
  verdict.hidden = false; verdict.className = "ip-verdict" + (v.cls ? " " + v.cls : "");
  verdict.textContent = v.text;
  renderWebrtcSummary();
}
function parseCandidateIps(pc, set) {
  const reV4 = /\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b/g;
  return new Promise(resolve => {
    let done = false;
    const finish = () => { if (done) return; done = true; try { pc.close(); } catch (_) {} resolve(); };
    const timer = setTimeout(finish, 4500);
    const parse = (cand) => {
      const s = String(cand.candidate || cand || "");
      const m4 = s.match(reV4);
      if (m4) m4.forEach(ip => {
        if (/^(10\.|192\.168\.|127\.|169\.254\.|0\.)/.test(ip)) return;
        const p2 = ip.split(".").map(Number);
        if (p2[0] === 172 && p2[1] >= 16 && p2[1] <= 31) return;
        set.add(ip);
      });
      const parts = s.trim().split(/\s+/);
      const addr = parts.length >= 5 ? parts[4] : "";
      if (addr && addr.includes(":") && /^[0-9a-f:]+$/i.test(addr)) {
        const low = addr.toLowerCase();
        const priv = low === "::1" || low === "::" || low.startsWith("fe80:") || low.startsWith("fc") || low.startsWith("fd") || /^f[89ab]/.test(low);
        if (!priv) set.add(addr);
      }
    };
    try {
      pc.onicecandidate = e => {
        if (!e.candidate) { clearTimeout(timer); finish(); return; }
        parse(e.candidate);
      };
      const dc = pc.createDataChannel("nodepulse");
      pc.createOffer().then(o => pc.setLocalDescription(o)).catch(() => { clearTimeout(timer); finish(); });
    } catch (_) { clearTimeout(timer); finish(); }
  });
}
async function runWebrtcCheck() {
  if (!window.RTCPeerConnection) { lastWebrtc = { supported: false, ips: [] }; return; }
  const ips = new Set();
  try {
    const pc = new RTCPeerConnection({ iceServers: [{ urls: "stun:stun.cloudflare.com:3478" }] });
    await parseCandidateIps(pc, ips);
    lastWebrtc = { supported: true, ips: [...ips] };
  } catch (_) { lastWebrtc = { supported: false, ips: [] }; }
}
async function runIpCheck() {
  const btn = el("ip-run"), status = el("ip-status");
  if (btn.disabled) return;
  btn.disabled = true; btn.textContent = "正在检测…";
  status.textContent = "正在请求出口信息（ipwho.is → ipapi.is）…";
  lastWebrtc = null;
  try {
    ipState = await lookupExitIp();
    status.textContent = `检测完成 · ${new Date().toLocaleTimeString("zh-CN", { hour12: false })} · 数据来自 ${ipState.provider}`;
    renderIpResult();
    el("ip-leak").textContent = "WebRTC：检测中…";
    runWebrtcCheck().then(() => { if (ipState) renderWebrtcSummary(); });
  } catch (e) {
    ipState = null;
    el("ip-result").hidden = true; el("ip-empty").hidden = false;
    el("ip-empty").textContent = "检测失败：第三方接口可能被你当前的网络或代理拦截了，或者被限流。可以关掉代理再试一次，或稍后重试。";
    status.textContent = "检测失败：" + (e.message || "请稍后重试");
  } finally { btn.disabled = false; btn.textContent = "重新检测出口 IP"; }
}

/* ===== 新鲜度 / 来源 / 读取 ===== */
function updateFreshness() {
  const min = minutesAgo();
  const status = el("fresh-status"), sub = el("fresh-sub"), ov = el("ov-fresh");
  if (min == null) { if (ov) ov.textContent = "每 30 分钟一轮"; return; }
  sub.textContent = `上次 ${agoText(min)} · 每 30 分钟刷新`;
  if (ov) ov.textContent = `上次刷新 ${agoText(min)} · 每 30 分钟一轮`;
  if (min > 120) {
    status.textContent = "刷新可能延迟";
    status.classList.add("stale");
    sub.textContent = `数据已 ${agoText(min)}未更新，可稍后再来`;
  } else {
    status.textContent = "自动采集运行中";
    status.classList.remove("stale");
  }
}
function renderSources() {
  const s = el("sources");
  s.innerHTML = "";
  const srcN = data.sources.length;
  if (srcN) document.querySelectorAll(".src-count").forEach(x => { x.textContent = srcN; });
  data.sources.forEach(it => {
    const i = document.createElement("span");
    i.className = "source" + (it.ok === false ? " bad" : "");
    i.textContent = `${it.name || "source"} · ${it.ok === false ? "失败" : (it.count || 0)}`;
    i.title = [it.error, it.article ? `最新文章 ${it.article}${it.article_date ? "（" + it.article_date + "）" : ""}` : "", it.resolved ? `解析 ${it.resolved.length} 个订阅` : "", it.url].filter(Boolean).join("\n");
    s.appendChild(i);
  });
}
function outputInfo(file) {
  const formats = (data.outputs && data.outputs.formats) || {};
  const info = formats[file];
  return info && Number.isFinite(Number(info.count)) ? info : null;
}
function outputCount(file, fallback) {
  const info = outputInfo(file);
  return info && Number.isFinite(Number(info.count)) ? Number(info.count) : fallback();
}
function renderPresetCounts() {
  const nodes = data.nodes || [];
  const asiaCodes = new Set(["HK", "TW", "JP", "KR", "SG", "MO"]);
  const fallbacks = {
    "clash.yaml": () => nodes.length,
    "clash-lite.yaml": () => Math.min(30, nodes.length),
    "clash-stable.yaml": () => nodes.filter(n => Number(n.streak || 1) >= 2).length,
    "clash-pure.yaml": () => nodes.filter(n => typeof n.purity === "number" && n.purity >= 60).length,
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
    data = await r.json();
    proxyCache = null;
    render();
    if (manual) showToast("已读取最新采集结果");
  } catch (e) {
    if (manual) showToast("读取失败，当前仍是内置快照");
    else el("hint").textContent = "当前展示内置快照，稍后会自动重试读取最新 data.json。";
  }
}

/* ===== 定制订阅（浏览器端生成 Clash YAML） ===== */
let proxyCache = null, customOutput = "", customFilename = "nodepulse-custom.yaml", customLabel = "YAML", customExt = "yaml", customMime = "text/yaml;charset=utf-8";
const cfRegionSel = new Set(), cfTypeSel = new Set();
const YAML_LIB_URLS = [
  "./vendor/js-yaml.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/js-yaml/4.1.0/js-yaml.min.js",
];
const YAML_DUMP_OPTS = { lineWidth: -1, noRefs: true, sortKeys: false, forceQuotes: true, quotingType: '"' };
let yamlLibPromise = null;
function loadYamlLib() {
  if (window.jsyaml && typeof window.jsyaml.dump === "function") return Promise.resolve(window.jsyaml);
  if (yamlLibPromise) return yamlLibPromise;
  yamlLibPromise = new Promise((resolve, reject) => {
    const urls = YAML_LIB_URLS.slice();
    const tryNext = () => {
      const src = urls.shift();
      if (!src) { yamlLibPromise = null; reject(new Error("YAML 组件加载失败，请检查网络后重试")); return; }
      const s = document.createElement("script");
      s.src = src; s.async = true;
      s.onload = () => {
        if (window.jsyaml && typeof window.jsyaml.dump === "function") resolve(window.jsyaml);
        else tryNext();
      };
      s.onerror = tryNext;
      document.head.appendChild(s);
    };
    tryNext();
  });
  return yamlLibPromise;
}
async function yamlDump(value) {
  const yamlLib = await loadYamlLib();
  return yamlLib.dump(value, YAML_DUMP_OPTS);
}
function populateCustomizer() {
  const nodes = data.nodes || [];
  const rgBox = el("cf-regions"), tyBox = el("cf-types");
  if (!rgBox || !tyBox) return;
  const rCount = {}, tCount = {};
  nodes.forEach(n => {
    if (n.region) rCount[n.region] = (rCount[n.region] || 0) + 1;
    if (n.type) tCount[n.type] = (tCount[n.type] || 0) + 1;
  });
  for (const r of [...cfRegionSel]) if (!rCount[r]) cfRegionSel.delete(r);
  for (const t of [...cfTypeSel]) if (!tCount[t]) cfTypeSel.delete(t);
  rgBox.innerHTML = "";
  Object.keys(rCount).sort((a, b) => rCount[b] - rCount[a] || a.localeCompare(b, "zh")).forEach(r => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "check-chip" + (cfRegionSel.has(r) ? " active" : "");
    b.textContent = `${r} ${rCount[r]}`;
    b.addEventListener("click", () => {
      if (cfRegionSel.has(r)) cfRegionSel.delete(r); else cfRegionSel.add(r);
      b.classList.toggle("active", cfRegionSel.has(r));
    });
    rgBox.appendChild(b);
  });
  tyBox.innerHTML = "";
  Object.keys(tCount).sort((a, b) => tCount[b] - tCount[a] || a.localeCompare(b)).forEach(t => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "check-chip" + (cfTypeSel.has(t) ? " active" : "");
    b.textContent = `${t} ${tCount[t]}`;
    b.addEventListener("click", () => {
      if (cfTypeSel.has(t)) cfTypeSel.delete(t); else cfTypeSel.add(t);
      b.classList.toggle("active", cfTypeSel.has(t));
    });
    tyBox.appendChild(b);
  });
  const cfUnlock = el("cf-unlock");
  if (cfUnlock) {
    const cur = cfUnlock.value;
    cfUnlock.innerHTML = '<option value="">平台解锁不限</option>';
    UNLOCK_PLATFORMS.forEach(p => {
      const cnt = nodes.filter(n => unlockAny(n, p.id)).length;
      const o = document.createElement("option"); o.value = p.id; o.textContent = `${p.name} 可用（${cnt}）`;
      cfUnlock.appendChild(o);
    });
    cfUnlock.value = cur;
  }
}
async function loadProxies() {
  if (proxyCache) return proxyCache;
  const r = await fetch(`./proxies.json?ts=${Date.now()}`, { cache: "no-store" });
  if (!r.ok) throw new Error("proxies.json HTTP " + r.status);
  const d = await r.json();
  if (!d || !Array.isArray(d.proxies)) throw new Error("proxies.json 格式异常");
  proxyCache = d.proxies;
  return proxyCache;
}
function applyRenameTemplate(tpl, m, idx) {
  const map = {
    name: m.name || "",
    region: m.region || "",
    code: m.region_code || "",
    flag: m.flag || "",
    index: String(idx),
    delay: m.delay_ms == null ? "" : String(m.delay_ms),
    est: m.delay_est_cn_ms == null ? "" : String(m.delay_est_cn_ms),
    speed: typeof m.speed_kbps === "number" ? fmtSpeed(m.speed_kbps) : "",
    upload: typeof m.upload_kbps === "number" ? fmtSpeed(m.upload_kbps) : "",
    type: m.type || "",
    purity: m.purity == null ? "" : String(m.purity),
    grade: m.grade || "",
    unlock: m.unlock && typeof m.unlock === "object"
      ? UNLOCK_PLATFORMS.filter(p => m.unlock[p.id]).map(p => unlockShort(p.id, m.unlock[p.id])).join("-")
      : "",
    ssh22: m.ssh22 === true ? "SSH" : "",
    dns: m.dns_ip ? (m.dns_region_mismatch ? "DNS≠" : "DNS=") : "",
  };
  let out = String(tpl).replace(/\{(name|region|code|flag|index|delay|est|speed|upload|type|purity|grade|unlock|ssh22|dns)\}/g, (_, k) => map[k] == null ? "" : map[k]);
  out = out.replace(/\s+/g, " ").trim().slice(0, 90);
  return out || m.name || "";
}
const AI_MEDIA_RULES = [
  "DOMAIN-SUFFIX,openai.com,PROXY",
  "DOMAIN-SUFFIX,chatgpt.com,PROXY",
  "DOMAIN-SUFFIX,anthropic.com,PROXY",
  "DOMAIN-SUFFIX,claude.ai,PROXY",
  "DOMAIN-SUFFIX,gemini.google.com,PROXY",
  "DOMAIN-SUFFIX,generativelanguage.googleapis.com,PROXY",
  "DOMAIN-SUFFIX,netflix.com,PROXY",
  "DOMAIN-SUFFIX,disneyplus.com,PROXY",
  "DOMAIN-SUFFIX,youtube.com,PROXY",
  "DOMAIN-SUFFIX,tiktok.com,PROXY",
  "DOMAIN-SUFFIX,spotify.com,PROXY",
  "DOMAIN-SUFFIX,telegram.org,PROXY",
];
function buildCustomBase(proxies, metas, withGeoip, opts) {
  const renameTpl = opts && opts.renameTemplate ? String(opts.renameTemplate).trim() : "";
  const rulePreset = opts && opts.rulePreset ? String(opts.rulePreset) : "china";
  const byName = {};
  proxies.forEach(p => { if (p && p.name) byName[p.name] = p; });
  const chosenMetaRaw = metas.filter(m => byName[m.name]);
  const usedNames = new Set();
  const chosenMeta = [], chosenProxies = [];
  chosenMetaRaw.forEach((m, i) => {
    let nm = renameTpl ? applyRenameTemplate(renameTpl, m, i + 1) : m.name;
    if (usedNames.has(nm)) {
      const base = nm;
      let k = 2;
      while (usedNames.has(`${base}-${k}`)) k++;
      nm = `${base}-${k}`;
    }
    usedNames.add(nm);
    chosenMeta.push(Object.assign({}, m, { name: nm }));
    chosenProxies.push(Object.assign({}, byName[m.name], { name: nm }));
  });
  const names = chosenProxies.map(p => p.name);
  if (!names.length) throw new Error("符合筛选条件的节点没有配置数据");
  const byRegion = {};
  chosenMeta.forEach(m => {
    const code = m.region_code || "XX";
    const slot = byRegion[code] || (byRegion[code] = { zh: m.region || "其他", flag: m.flag || "🌐", names: [] });
    slot.names.push(m.name);
  });
  const codes = Object.keys(byRegion).sort((a, b) => {
    const ia = REGION_ORDER_JS.indexOf(a), ib = REGION_ORDER_JS.indexOf(b);
    if (ia >= 0 && ib >= 0) return ia - ib;
    if (ia >= 0) return -1;
    if (ib >= 0) return 1;
    return byRegion[b].names.length - byRegion[a].names.length || a.localeCompare(b);
  });
  const regionGroups = codes.map(c => `${byRegion[c].flag} ${byRegion[c].zh}`);
  const probeUrl = "https://www.gstatic.com/generate_204";
  const groups = [
    { name: "PROXY", type: "select", proxies: ["AUTO", ...regionGroups, "DIRECT"] },
    { name: "AUTO", type: "url-test", url: probeUrl, interval: 300, timeout: 5000, tolerance: 80, proxies: names },
  ];
  codes.forEach(c => {
    groups.push({
      name: `${byRegion[c].flag} ${byRegion[c].zh}`, type: "url-test", url: probeUrl,
      interval: 300, timeout: 5000, tolerance: 80, proxies: byRegion[c].names,
    });
  });
  let rules;
  if (rulePreset === "global") {
    rules = ["MATCH,PROXY"];
  } else if (rulePreset === "ai-only") {
    rules = [...AI_MEDIA_RULES, "MATCH,DIRECT"];
  } else if (rulePreset === "ai-media") {
    rules = [...AI_MEDIA_RULES, "DOMAIN-SUFFIX,cn,DIRECT"];
    if (withGeoip) rules.push("GEOIP,CN,DIRECT");
    rules.push("MATCH,PROXY");
  } else {
    rules = ["DOMAIN-SUFFIX,cn,DIRECT"];
    if (withGeoip) rules.push("GEOIP,CN,DIRECT");
    rules.push("MATCH,PROXY");
  }
  const cfg = {
    "mixed-port": withGeoip ? 7890 : 2080, "allow-lan": false, "bind-address": "127.0.0.1", "mode": "rule",
    "log-level": "warning", "ipv6": false, "unified-delay": true, "tcp-concurrent": true,
    "proxies": chosenProxies, "proxy-groups": groups, "rules": rules,
  };
  return { cfg, names, codes, chosenMeta };
}
async function buildCustomClash(proxies, metas, opts) {
  const { cfg, names, codes } = buildCustomBase(proxies, metas, true, opts);
  const stamp = new Date().toLocaleString("zh-CN", { hour12: false });
  const header = `# NodePulse 定制订阅\n# 生成时间: ${stamp}\n# 节点: ${names.length} 个，覆盖 ${codes.length} 个地区\n# 策略组: PROXY(手动) / AUTO(自动测速) / 各地区分组\n# 来源: ${BASE_URL}/ · 公共节点仅供临时使用，不要登录敏感账号\n`;
  const body = await yamlDump(cfg);
  return {
    text: header + body + "\n", count: names.length, regions: codes.length, skipped: 0,
    filename: "nodepulse-custom.yaml", label: "Clash YAML", ext: "yaml", mime: "text/yaml;charset=utf-8",
  };
}
const SINGBOX_TYPES = new Set(["vless", "vmess", "trojan", "ss", "hysteria2", "tuic", "http", "socks5", "anytls", "wireguard", "snell"]);
async function buildCustomSingbox(proxies, metas, opts) {
  const { cfg, names, chosenMeta } = buildCustomBase(proxies, metas, false, opts);
  const res = await submorphConvert(cfg, "sing-box", { singBoxVersion: "1.14" });
  const out = normalizeSingboxConfig(JSON.parse(res.output));
  const kept = new Set((res.nodes || []).filter(n => n.keptByTarget).map(n => n.name));
  if (!kept.size) throw new Error("符合筛选条件的节点没有可导出的 sing-box 配置");
  const regions = new Set(chosenMeta.filter(m => kept.has(m.name)).map(m => m.region_code || "XX")).size;
  return {
    text: JSON.stringify(out, null, 2) + "\n", count: kept.size, regions,
    skipped: names.length - kept.size, filename: "nodepulse-custom-singbox.json",
    label: "sing-box JSON", ext: "json", mime: "application/json;charset=utf-8",
  };
}
const CUSTOM_FORMATS = {
  surge: { target: "surge", label: "Surge", ext: "conf", filename: "nodepulse-custom-surge.conf", mime: "text/plain;charset=utf-8" },
  surfboard: { target: "surfboard", label: "Surfboard", ext: "conf", filename: "nodepulse-custom-surfboard.conf", mime: "text/plain;charset=utf-8" },
  quantumultx: { target: "quantumultx", label: "Quantumult X", ext: "conf", filename: "nodepulse-custom-quantumultx.conf", mime: "text/plain;charset=utf-8" },
  loon: { target: "loon", label: "Loon", ext: "conf", filename: "nodepulse-custom-loon.conf", mime: "text/plain;charset=utf-8" },
  shadowrocket: { target: "shadowrocket", label: "Shadowrocket", ext: "conf", filename: "nodepulse-custom-shadowrocket.conf", mime: "text/plain;charset=utf-8" },
  stash: { target: "stash", label: "Stash", ext: "yaml", filename: "nodepulse-custom-stash.yaml", mime: "text/yaml;charset=utf-8" },
  egern: { target: "egern", label: "Egern", ext: "yaml", filename: "nodepulse-custom-egern.yaml", mime: "text/yaml;charset=utf-8" },
  xray: { target: "xray", label: "Xray", ext: "json", filename: "nodepulse-custom-xray.json", mime: "application/json;charset=utf-8" },
  uri: { target: "uri", label: "URI 链接", ext: "txt", filename: "nodepulse-custom-uri.txt", mime: "text/plain;charset=utf-8" },
};
async function buildCustomExtra(proxies, metas, opts, key) {
  const fmt = CUSTOM_FORMATS[key];
  if (!fmt) throw new Error("不支持的导出格式");
  const { cfg, names, chosenMeta } = buildCustomBase(proxies, metas, false, opts);
  const res = await submorphConvert(cfg, fmt.target, {});
  const kept = (res.nodes || []).filter(n => n.keptByTarget).map(n => n.name);
  const keptSet = new Set(kept);
  const keptMeta = chosenMeta.filter(m => keptSet.has(m.name));
  const count = kept.length;
  if (!count) throw new Error("符合筛选条件的节点没有办法转换成 " + fmt.label);
  const regions = new Set(keptMeta.map(m => m.region_code || "XX")).size;
  let text = String(res.output || "");
  if (!text.trim()) throw new Error(fmt.label + " 输出为空");
  if (fmt.ext !== "json") {
    const stamp = new Date().toLocaleString("zh-CN", { hour12: false });
    text = `# NodePulse 定制订阅（${fmt.label}）\n# 生成时间: ${stamp}\n# 节点: ${count} 个，覆盖 ${regions} 个地区\n# 来源: ${BASE_URL}/ · 公共节点仅供临时使用，不要登录敏感账号\n` + text;
  }
  if (!text.endsWith("\n")) text += "\n";
  return {
    text, count, regions, skipped: names.length - count,
    filename: fmt.filename, label: fmt.label, ext: fmt.ext, mime: fmt.mime,
  };
}

async function generateCustomSubscription() {
  const btn = el("cf-generate"), status = el("cf-status");
  const streak = Number(el("cf-streak").value || 0);
  const grade = el("cf-grade").value || "";
  const limit = Number(el("cf-limit").value || 60);
  const format = el("cf-format").value || "clash";
  const unlockId = el("cf-unlock") ? el("cf-unlock").value : "";
  const regexMode = !!(el("cf-regex") && el("cf-regex").checked);
  const renameTpl = el("cf-rename") ? el("cf-rename").value.trim() : "";
  const sortMode = el("cf-sort") ? el("cf-sort").value : "delay";
  const rulePreset = el("cf-rules") ? el("cf-rules").value : "china";
  const minUploadKbps = Number(el("cf-upload") ? el("cf-upload").value : 0) || 0;
  const maxLossPct = el("cf-loss") && el("cf-loss").value !== "" ? Number(el("cf-loss").value) : -1;
  const maxDelayMs = Number(el("cf-delaymax") ? el("cf-delaymax").value : 0) || 0;
  const needSsh = !!(el("cf-ssh") && el("cf-ssh").checked);
  const needDnsOk = !!(el("cf-dns") && el("cf-dns").checked);
  const splitTerms = (v, regex) => regex
    ? String(v || "").split(/[,，\n]+/).map(x => x.trim()).filter(Boolean)
    : String(v || "").split(/[,，\s]+/).map(x => x.trim().toLowerCase()).filter(Boolean);
  const rawInclude = el("cf-include") ? el("cf-include").value : "";
  const rawExclude = el("cf-exclude") ? el("cf-exclude").value : "";
  const scriptSrc = el("cf-script") ? el("cf-script").value.trim() : "";
  let scriptFn = null;
  if (scriptSrc) {
    try {
      scriptFn = new Function("n", '"use strict"; return (' + scriptSrc + ");");
    } catch (e) {
      el("cf-out").hidden = true; customOutput = "";
      status.textContent = "自定义过滤脚本语法错误（只支持返回真值的 JS 表达式）：" + (e.message || "请检查语法");
      return;
    }
  }
  let includeRes = [], excludeRes = [];
  if (regexMode) {
    try {
      includeRes = splitTerms(rawInclude, true).map(t => new RegExp(t, "i"));
      excludeRes = splitTerms(rawExclude, true).map(t => new RegExp(t, "i"));
    } catch (e) {
      el("cf-out").hidden = true; customOutput = "";
      status.textContent = "正则表达式无效：" + (e.message || "请检查语法");
      return;
    }
  }
  const includeTerms = regexMode ? [] : splitTerms(rawInclude, false);
  const excludeTerms = regexMode ? [] : splitTerms(rawExclude, false);
  const customSorts = {
    delay: (a, b) => (a.delay_ms || 99999) - (b.delay_ms || 99999),
    est: (a, b) => (a.delay_est_cn_ms == null ? 99999 : a.delay_est_cn_ms) - (b.delay_est_cn_ms == null ? 99999 : b.delay_est_cn_ms) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    purity: (a, b) => (b.purity == null ? -1 : b.purity) - (a.purity == null ? -1 : a.purity) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    speed: (a, b) => Number(b.speed_kbps || 0) - Number(a.speed_kbps || 0) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    upload: (a, b) => Number(b.upload_kbps || 0) - Number(a.upload_kbps || 0) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    streak: (a, b) => Number(b.streak || 1) - Number(a.streak || 1) || (a.delay_ms || 99999) - (b.delay_ms || 99999),
    name: (a, b) => String(a.name || "").localeCompare(String(b.name || ""), "zh"),
  };
  let scriptErr = "";
  const nodes = data.nodes.filter(n => {
    if (scriptErr) return false;
    if (cfRegionSel.size && !cfRegionSel.has(n.region)) return false;
    if (cfTypeSel.size && !cfTypeSel.has(n.type)) return false;
    if (streak && Number(n.streak || 1) < streak) return false;
    if (grade && (GRADE_RANK[n.grade] || 0) < GRADE_RANK[grade]) return false;
    if (unlockId && !unlockAny(n, unlockId)) return false;
    if (minUploadKbps && !(Number(n.upload_kbps || 0) >= minUploadKbps)) return false;
    if (maxLossPct >= 0 && !(typeof n.packet_loss_pct === "number" && n.packet_loss_pct <= maxLossPct)) return false;
    if (maxDelayMs && !(Number(n.delay_ms || 99999) <= maxDelayMs)) return false;
    if (needSsh && n.ssh22 !== true) return false;
    if (needDnsOk && !(n.dns_ip && n.dns_region_mismatch === false)) return false;
    if (scriptFn) {
      let keep = false;
      try { keep = !!scriptFn(n); } catch (e) { scriptErr = `节点 ${n.name}：${e.message || e}`; return false; }
      if (!keep) return false;
    }
    const lname = String(n.name || ""), lnameLower = lname.toLowerCase();
    if (regexMode) {
      if (includeRes.length && !includeRes.some(re => re.test(lname))) return false;
      if (excludeRes.some(re => re.test(lname))) return false;
    } else {
      if (includeTerms.length && !includeTerms.some(t => lnameLower.includes(t))) return false;
      if (excludeTerms.some(t => lnameLower.includes(t))) return false;
    }
    return true;
  }).sort(customSorts[sortMode] || customSorts.delay).slice(0, limit);
  if (scriptErr) {
    el("cf-out").hidden = true; customOutput = "";
    status.textContent = "自定义过滤脚本执行错误：" + scriptErr;
    return;
  }
  if (!nodes.length) {
    el("cf-out").hidden = true; customOutput = "";
    status.textContent = "没有符合当前条件的节点，放宽门槛或减少勾选再试。";
    return;
  }
  const formatLabel = format === "singbox" ? "sing-box JSON"
    : (format === "clash" ? "Clash YAML" : (CUSTOM_FORMATS[format] ? CUSTOM_FORMATS[format].label : format));
  btn.disabled = true; status.textContent = "正在读取节点配置并拼接 " + formatLabel + "…";
  try {
    const proxies = await loadProxies();
    const opts = { renameTemplate: renameTpl, rulePreset };
    const out = format === "singbox" ? await buildCustomSingbox(proxies, nodes, opts)
      : (format === "clash" ? await buildCustomClash(proxies, nodes, opts)
        : await buildCustomExtra(proxies, nodes, opts, format));
    customOutput = out.text; customFilename = out.filename; customLabel = out.label; customExt = out.ext; customMime = out.mime;
    el("cf-preview").value = out.text;
    const skipped = out.skipped ? ` · 跳过 ${out.skipped} 个不支持协议` : "";
    el("cf-summary").textContent = `已生成 ${out.count} 个节点 · 覆盖 ${out.regions} 个地区${skipped} · ${(new Blob([out.text]).size / 1024).toFixed(1)} KB`;
    el("cf-download").textContent = `下载 .${out.ext}`;
    el("cf-copy").textContent = `复制 ${out.label || out.ext.toUpperCase()}`;
    el("cf-out").hidden = false;
    status.textContent = `生成完成（${out.label}），可下载 .${out.ext} 或复制全文。`;
  } catch (e) {
    el("cf-out").hidden = true; customOutput = "";
    status.textContent = "生成失败：" + (e.message || "请稍后重试");
  } finally { btn.disabled = false; }
}
function downloadCustomSubscription() {
  if (!customOutput) { showToast("请先生成定制配置"); return; }
  if (window.NodePulseAndroid && typeof window.NodePulseAndroid.saveFile === "function") {
    try {
      window.NodePulseAndroid.saveFile(customFilename, customOutput);
      return;
    } catch (_) {}
  }
  try {
    const blob = new Blob([customOutput], { type: customMime || (customExt === "json" ? "application/json;charset=utf-8" : "text/yaml;charset=utf-8") });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = customFilename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
    showToast("已开始下载 " + customFilename);
  } catch (_) { showToast("下载失败，请用「复制」"); }
}

/* ===== 二维码（qrcode-generator，MIT，按需懒加载） ===== */
let qrLibPromise = null;
function loadQrLib() {
  if (typeof window.qrcode === "function") return Promise.resolve(window.qrcode);
  if (qrLibPromise) return qrLibPromise;
  qrLibPromise = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "./vendor/qrcode.js";
    s.async = true;
    s.onload = () => typeof window.qrcode === "function" ? resolve(window.qrcode) : reject(new Error("QR 组件不可用"));
    s.onerror = () => { qrLibPromise = null; reject(new Error("QR 组件加载失败，请检查网络后重试")); };
    document.head.appendChild(s);
  });
  return qrLibPromise;
}
async function openQr(title, url) {
  const dlg = el("qr-dialog");
  if (!dlg) return;
  el("qr-title").textContent = title + " · 二维码";
  el("qr-url").textContent = url;
  el("qr-box").textContent = "正在生成二维码…";
  if (!dlg.open) dlg.showModal();
  try {
    const qrCode = await loadQrLib();
    const qr = qrCode(0, "M");
    qr.addData(url);
    qr.make();
    el("qr-box").innerHTML = qr.createSvgTag({ cellSize: 5, margin: 4, scalable: false });
  } catch (e) {
    el("qr-box").textContent = "二维码组件加载失败，请直接复制下方地址";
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

/* ===== 复制 ===== */
async function copyText(text, okMsg, fallback) {
  if (window.NodePulseAndroid && typeof window.NodePulseAndroid.copyText === "function") {
    try { window.NodePulseAndroid.copyText(text); showToast(okMsg); return; } catch (_) {}
  }
  try { await navigator.clipboard.writeText(text); showToast(okMsg); return; } catch (_) {}
  showToast(fallback);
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
el("compare-close").addEventListener("click", () => el("compare-dialog").close());
el("compare-dialog").addEventListener("click", e => { if (e.target === el("compare-dialog")) el("compare-dialog").close(); });
el("qr-close").addEventListener("click", () => el("qr-dialog").close());
el("qr-dialog").addEventListener("click", e => { if (e.target === el("qr-dialog")) el("qr-dialog").close(); });
el("ip-run").addEventListener("click", runIpCheck);
el("ip-compare").addEventListener("change", () => { if (ipState) renderIpResult(); });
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
