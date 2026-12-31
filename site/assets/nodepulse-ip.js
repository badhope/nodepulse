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
