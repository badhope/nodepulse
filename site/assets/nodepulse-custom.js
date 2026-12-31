/* NodePulse page 定制订阅模块：筛选、重命名、规则模板、Clash/sing-box/extra 导出与本地下载。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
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
const AI_RULES = [
  "DOMAIN-SUFFIX,openai.com,PROXY",
  "DOMAIN-SUFFIX,chatgpt.com,PROXY",
  "DOMAIN-SUFFIX,anthropic.com,PROXY",
  "DOMAIN-SUFFIX,claude.ai,PROXY",
  "DOMAIN-SUFFIX,gemini.google.com,PROXY",
  "DOMAIN-SUFFIX,generativelanguage.googleapis.com,PROXY",
];
const MEDIA_RULES = [
  "DOMAIN-SUFFIX,netflix.com,PROXY",
  "DOMAIN-SUFFIX,disneyplus.com,PROXY",
  "DOMAIN-SUFFIX,youtube.com,PROXY",
  "DOMAIN-SUFFIX,tiktok.com,PROXY",
  "DOMAIN-SUFFIX,spotify.com,PROXY",
];
const SOCIAL_RULES = [
  "DOMAIN-SUFFIX,telegram.org,PROXY",
  "DOMAIN-SUFFIX,t.me,PROXY",
  "DOMAIN-SUFFIX,whatsapp.com,PROXY",
  "DOMAIN-SUFFIX,x.com,PROXY",
  "DOMAIN-SUFFIX,twitter.com,PROXY",
  "DOMAIN-SUFFIX,facebook.com,PROXY",
  "DOMAIN-SUFFIX,instagram.com,PROXY",
  "DOMAIN-SUFFIX,discord.com,PROXY",
];
const AI_MEDIA_RULES = [...AI_RULES, ...MEDIA_RULES, ...SOCIAL_RULES];
const CUSTOM_RULE_PRESETS = {
  china: (withGeoip) => ["DOMAIN-SUFFIX,cn,DIRECT", ...(withGeoip ? ["GEOIP,CN,DIRECT"] : []), "MATCH,PROXY"],
  "ai-media": (withGeoip) => [
    ...AI_MEDIA_RULES, "DOMAIN-SUFFIX,cn,DIRECT",
    ...(withGeoip ? ["GEOIP,CN,DIRECT"] : []), "MATCH,PROXY",
  ],
  "ai-only": () => [...AI_MEDIA_RULES, "MATCH,DIRECT"],
  "media-only": () => [...MEDIA_RULES, "MATCH,DIRECT"],
  "social-only": () => [...SOCIAL_RULES, "MATCH,DIRECT"],
  global: () => ["MATCH,PROXY"],
};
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
  const preset = CUSTOM_RULE_PRESETS[rulePreset] || CUSTOM_RULE_PRESETS.china;
  const rules = preset(withGeoip).slice();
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
  uri: { target: "uri", label: "URI 链接", ext: "txt", filename: "nodepulse-custom-uri.txt", mime: "text/plain;charset=utf-8", raw: true },
  v2ray: { target: "v2ray", label: "v2ray / Shadowrocket 分享链接", ext: "txt", filename: "nodepulse-custom-v2ray.txt", mime: "text/plain;charset=utf-8", raw: true },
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
  if (fmt.ext !== "json" && !fmt.raw) {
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
