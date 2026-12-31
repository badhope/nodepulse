/* NodePulse page 单节点模块：按需加载 vendored submorph，生成 Clash/sing-box 单节点配置与分享弹窗。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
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
  const sampleText = Array.isArray(n.delay_samples) && n.delay_samples.length ? n.delay_samples.join(" / ") : "无";
  row(
    "延迟（3 次中位）",
    n.delay_ms == null ? "未测到" : `${n.delay_ms} ms`,
    `样本 ${sampleText} ms · 波动 ${n.delay_jitter == null ? "—" : n.delay_jitter} ms · ${n.delay_ok == null ? "—" : n.delay_ok}/${n.delay_tries == null ? "—" : n.delay_tries} 次成功${lossText}`,
  );
  row("SSH 22", n.ssh22 == null ? "未检测" : (n.ssh22 ? "可连接" : "不可连接 / 被拦截"), n.ssh22 == null ? "" : "经节点 SOCKS5 连接出口 IP 的 22 端口，收到 SSH banner 才算可连");
  if (n.dns_ip) {
    const dnsLabel = [n.dns_country_zh ? `${n.dns_country_zh}（${n.dns_country || "?"}）` : (n.dns_country || ""), n.dns_asn || n.dns_geo || ""].filter(Boolean).join(" · ");
    row("DNS 解析区域", `${n.dns_ip}${dnsLabel ? " · " + dnsLabel : ""}`, `DNS 解析器出口与节点出口${n.dns_region_mismatch ? "不一致（可能是广播 IP 或 DNS 分流）" : "一致"}`);
  } else {
    row("DNS 解析区域", "未测到", "通过 EDNS 回显接口探测节点实际使用的 DNS 解析器");
  }
  const estRange = Array.isArray(n.delay_est_cn_range) && n.delay_est_cn_range.length >= 2
    ? `${n.delay_est_cn_range[0]}–${n.delay_est_cn_range[1]} ms`
    : "—";
  row("国内估算延迟", n.delay_est_cn_ms == null ? "未测到" : `≈ ${n.delay_est_cn_ms} ms`, `区间 ${estRange} · 按出口地区经验值 + 复测波动/失败次数修正，非本地实测`);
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
    const dd = row("近 24h 延迟趋势", `${latVals.length} / 48 个采样点`, `当前 ${n.delay_ms == null ? "—" : n.delay_ms} ms · 最低 ${lmin} · 平均 ${lavg} · 最高 ${lmax} ms`);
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
        const ok = await copyText(text, okMsg, "复制失败，请手动复制");
        btn.textContent = ok ? "已复制" : (label + "（未复制）");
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
  if (dlg.open) dlg.close();
  dlg.showModal();
}
