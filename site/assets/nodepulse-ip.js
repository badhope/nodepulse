/* NodePulse page 出口 IP 自检模块：直连第三方接口对比出口、WebRTC 检测。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
/* ===== 出口 IP 自检（纯浏览器直连第三方接口） ===== */
let ipState = null, lastWebrtc = null, __regionNames = null, ipRunSeq = 0;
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
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  sel.innerHTML = '<option value="">不和节点对比</option>';
  nodes.forEach(n => {
    const o = document.createElement("option");
    o.value = n.name;
    o.textContent = `${n.flag || "🌐"} ${n.name} · ${n.region || "其他"} · ${n.ip_kind || "未知"}${n.grade ? ` · 纯净 ${n.purity} ${n.grade}` : ""}`;
    sel.appendChild(o);
  });
  if (cur && nodes.some(n => n.name === cur)) sel.value = cur;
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
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  const node = nodes.find(n => n.name === (sel ? sel.value : ""));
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
        if (p2[0] === 100 && p2[1] >= 64 && p2[1] <= 127) return;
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
  if (!window.RTCPeerConnection) return { supported: false, ips: [] };
  const ips = new Set();
  try {
    const pc = new RTCPeerConnection({ iceServers: [{ urls: "stun:stun.cloudflare.com:3478" }] });
    await parseCandidateIps(pc, ips);
    return { supported: true, ips: [...ips] };
  } catch (_) { return { supported: false, ips: [] }; }
}
async function runIpCheck() {
  const btn = el("ip-run"), status = el("ip-status");
  if (btn.disabled) return;
  const seq = ++ipRunSeq;
  btn.disabled = true; btn.textContent = "正在检测…";
  status.textContent = "正在请求出口信息（ipwho.is → ipapi.is）…";
  lastWebrtc = null;
  try {
    const state = await lookupExitIp();
    if (seq !== ipRunSeq) return;
    ipState = state;
    status.textContent = `检测完成 · ${new Date().toLocaleTimeString("zh-CN", { hour12: false })} · 数据来自 ${ipState.provider}`;
    renderIpResult();
    el("ip-leak").textContent = "WebRTC：检测中…";
    const r = await runWebrtcCheck();
    if (seq !== ipRunSeq || !ipState) return;
    lastWebrtc = r;
    renderWebrtcSummary();
  } catch (e) {
    if (seq !== ipRunSeq) return;
    ipState = null; lastWebrtc = null;
    el("ip-result").hidden = true; el("ip-empty").hidden = false;
    el("ip-empty").textContent = "检测失败：第三方接口可能被你当前的网络或代理拦截了，或者被限流。可以关掉代理再试一次，或稍后重试。";
    status.textContent = "检测失败：" + (e.message || "请稍后重试");
  } finally { if (seq === ipRunSeq) { btn.disabled = false; btn.textContent = "重新检测出口 IP"; } }
}

/* ===== 本机网络复测（浏览器直连 Cloudflare 公开测速端点，与采集机同口径） ===== */
let speedState = null, speedRunSeq = 0;
const SPEED_DOWN_URL = "https://speed.cloudflare.com/__down?bytes=";
const SPEED_UP_URL = "https://speed.cloudflare.com/__up";
const SPEED_DOWN_BYTES = 1572864; // 1.5 MB，与采集机 measure_download 同口径
const SPEED_UP_BYTES = 524288;     // 512 KB，与采集机 measure_upload 同口径
function speedMbps(kbps) { return Number(kbps || 0) * 8 / 1024; }
function fmtMbps(kbps) {
  const m = speedMbps(kbps);
  return (m >= 100 ? m.toFixed(0) : m.toFixed(1)) + " Mbps";
}
async function measureSpeedLatency(samples = 3) {
  const out = [];
  let lastErr = null;
  for (let i = 0; i < samples; i++) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 5000);
    const url = `${SPEED_DOWN_URL}0&t=${Date.now()}-${i}-${Math.random().toString(36).slice(2)}`;
    try {
      const t0 = performance.now();
      const r = await fetch(url, { cache: "no-store", signal: ctrl.signal, headers: { "Accept": "*/*" } });
      const ms = performance.now() - t0;
      if (!r.ok) throw new Error("HTTP " + r.status);
      try { await r.arrayBuffer(); } catch (_) {}
      out.push(ms);
    } catch (e) { lastErr = e; } finally { clearTimeout(timer); }
    if (i < samples - 1) await new Promise(resolve => setTimeout(resolve, 120));
  }
  if (!out.length) throw new Error("延迟测试失败：" + ((lastErr && lastErr.message) || "网络不可达"));
  out.sort((a, b) => a - b);
  return {
    latencyMs: Math.round(out[Math.floor(out.length / 2)]),
    jitterMs: Math.round(Math.max(...out) - Math.min(...out)),
    samples: out.map(x => Math.round(x)),
  };
}
async function measureSpeedDownload() {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 12000);
  const url = `${SPEED_DOWN_URL}${SPEED_DOWN_BYTES}&t=${Date.now()}-${Math.random().toString(36).slice(2)}`;
  let total = 0, colo = "", err = null;
  const t0 = performance.now();
  try {
    const r = await fetch(url, { cache: "no-store", signal: ctrl.signal, headers: { "Accept": "*/*" } });
    if (!r.ok) throw new Error("HTTP " + r.status);
    colo = r.headers.get("cf-meta-colo") || "";
    if (!r.body || typeof r.body.getReader !== "function") {
      total = (await r.arrayBuffer()).byteLength;
    } else {
      const reader = r.body.getReader();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        total += value ? value.byteLength : 0;
      }
    }
  } catch (e) { err = e; } finally { clearTimeout(timer); }
  const secs = Math.max((performance.now() - t0) / 1000, 0.05);
  if (total < 65536) throw new Error("下载测速失败：" + ((err && err.message) || "收到的数据不足 64 KB"));
  return { downloadKbps: Math.round(total / secs / 1024), downloadBytes: total, downloadMs: Math.round(secs * 1000), colo };
}
async function measureSpeedUpload() {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 12000);
  const payload = new Uint8Array(SPEED_UP_BYTES);
  const t0 = performance.now();
  try {
    const r = await fetch(SPEED_UP_URL, {
      method: "POST", body: payload, cache: "no-store", signal: ctrl.signal,
      headers: { "Content-Type": "application/octet-stream", "Accept": "*/*" },
    });
    if (!r.ok) throw new Error("HTTP " + r.status);
    try { await r.arrayBuffer(); } catch (_) {}
  } catch (e) {
    throw new Error("上传测速失败：" + (e.name === "AbortError" ? "超时" : (e.message || "网络不可达")));
  } finally { clearTimeout(timer); }
  const secs = Math.max((performance.now() - t0) / 1000, 0.05);
  return { uploadKbps: Math.round(SPEED_UP_BYTES / secs / 1024), uploadBytes: SPEED_UP_BYTES, uploadMs: Math.round(secs * 1000) };
}
function speedVerdictInfo() {
  if (!speedState) return { cls: "", text: "" };
  const q = (data.quality && typeof data.quality === "object") ? data.quality : {};
  const avgDown = Number(q.avg_speed_kbps), avgUp = Number(q.avg_upload_kbps);
  if (!(avgDown > 0)) return { cls: "", text: "当前快照没有节点平均测速基线，仅展示本机复测结果；可到节点页查看各节点实测速度。" };
  const ratio = speedState.downloadKbps / avgDown;
  const cls = ratio >= 1.25 ? "ok" : (ratio <= 0.8 ? "warn" : "");
  const cmp = ratio >= 1.25 ? "高于" : (ratio <= 0.8 ? "低于" : "接近");
  let text = `本机下载 ${fmtMbps(speedState.downloadKbps)}（${fmtSpeed(speedState.downloadKbps)}），是本站采集机节点单连接均速 ${fmtSpeed(avgDown)}（${Number(q.speed_checked) || 0} 个节点）的 ${ratio.toFixed(1)} 倍，${cmp}采集机基线。`;
  if (avgUp > 0 && speedState.uploadKbps > 0) {
    const r2 = speedState.uploadKbps / avgUp;
    const c2 = r2 >= 1.25 ? "高于" : (r2 <= 0.8 ? "低于" : "接近");
    text += ` 本机上传 ${fmtMbps(speedState.uploadKbps)}（${fmtSpeed(speedState.uploadKbps)}），${c2}采集机均值 ${fmtSpeed(avgUp)}。`;
  }
  text += " 两边测速点和路由不同，只作量级参考；开启代理时测到的是代理链路速度。";
  return { cls, text };
}
function speedShareText() {
  if (!speedState) return "";
  const r = speedState;
  const v = speedVerdictInfo();
  return [
    "NodePulse 本机网络复测",
    `下载：${fmtMbps(r.downloadKbps)}（${fmtSpeed(r.downloadKbps)}，1.5MB 单连接）`,
    `上传：${fmtMbps(r.uploadKbps)}（${fmtSpeed(r.uploadKbps)}，512KB POST）`,
    `延迟：${r.latencyMs} ms · 抖动 ${r.jitterMs} ms（3 次小请求）`,
    `测速点：Cloudflare${r.colo ? " " + r.colo : ""}（speed.cloudflare.com）`,
    `对比：${v.text}`,
    `时间：${r.when instanceof Date ? r.when.toLocaleString("zh-CN", { hour12: false }) : "—"}`,
  ].join("\n");
}
function renderSpeedResult() {
  const r = speedState;
  const result = el("ip-speed-result"), empty = el("ip-speed-empty"), verdict = el("ip-speed-verdict"), cardsBox = el("ip-speed-cards");
  if (!result || !empty || !verdict || !cardsBox) return;
  if (!r) { result.hidden = true; empty.hidden = false; verdict.hidden = true; return; }
  result.hidden = false; empty.hidden = true;
  const cards = [
    ["下载速度", fmtMbps(r.downloadKbps), `${fmtSpeed(r.downloadKbps)} · 1.5MB 单连接`],
    ["上传速度", fmtMbps(r.uploadKbps), `${fmtSpeed(r.uploadKbps)} · 512KB POST`],
    ["延迟 / 抖动", `${r.latencyMs} ms`, `抖动 ${r.jitterMs} ms · 3 次小请求`],
    ["测速节点", r.colo ? `Cloudflare ${r.colo}` : "Cloudflare", "speed.cloudflare.com 直连"],
  ];
  cardsBox.innerHTML = "";
  cards.forEach(([k, v, sub]) => {
    const c = document.createElement("div"); c.className = "ip-card";
    const kk = document.createElement("div"); kk.className = "ip-k"; kk.textContent = k;
    const vv = document.createElement("div"); vv.className = "ip-v"; vv.textContent = v || "—";
    const ss = document.createElement("div"); ss.className = "ip-sub"; ss.textContent = sub || "";
    c.append(kk, vv, ss); cardsBox.appendChild(c);
  });
  const v = speedVerdictInfo();
  verdict.hidden = false;
  verdict.className = "ip-verdict" + (v.cls ? " " + v.cls : "");
  verdict.textContent = v.text;
}
async function runNetworkSpeedTest() {
  const btn = el("ip-speed-run"), status = el("ip-speed-status"), copyBtn = el("ip-speed-copy");
  if (!btn || btn.disabled) return;
  const seq = ++speedRunSeq;
  btn.disabled = true; btn.textContent = "正在复测…";
  if (copyBtn) copyBtn.hidden = true;
  if (status) status.textContent = "正在测延迟（3 次小请求）…";
  try {
    const lat = await measureSpeedLatency(3);
    if (seq !== speedRunSeq) return;
    if (status) status.textContent = "正在测下载（1.5MB，单连接）…";
    const down = await measureSpeedDownload();
    if (seq !== speedRunSeq) return;
    if (status) status.textContent = "正在测上传（512KB，单连接）…";
    const up = await measureSpeedUpload();
    if (seq !== speedRunSeq) return;
    speedState = { ...lat, ...down, uploadKbps: up.uploadKbps, uploadBytes: up.uploadBytes, uploadMs: up.uploadMs, when: new Date() };
    renderSpeedResult();
    if (status) status.textContent = `复测完成 · ${new Date().toLocaleTimeString("zh-CN", { hour12: false })} · 下方已和本站采集机均值对照`;
    if (copyBtn) copyBtn.hidden = false;
  } catch (e) {
    if (seq !== speedRunSeq) return;
    speedState = null;
    renderSpeedResult();
    const empty = el("ip-speed-empty");
    if (empty) {
      empty.hidden = false;
      empty.textContent = "复测失败：可能被浏览器扩展、当前网络或代理拦截，或者网络太慢。可以关闭代理后再试一次。";
    }
    if (status) status.textContent = "复测失败：" + (e.message || "请稍后重试");
  } finally {
    if (seq === speedRunSeq) { btn.disabled = false; btn.textContent = "重新测本机网络"; }
  }
}
