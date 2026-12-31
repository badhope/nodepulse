/* NodePulse page 总览模块：总览卡片、纯净度、地区统计与地区卡片。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
/* ===== 总览 ===== */
function renderOverview() {
  const all = Array.isArray(data.nodes) ? data.nodes : [];
  const history = Array.isArray(data.history) ? data.history : [];
  const sources = Array.isArray(data.sources) ? data.sources : [];
  const total = Number(data.total_collected);
  const alive = Number(data.alive ?? all.length);
  const regions = regionStats().slice().sort((a, b) => b.count - a.count || (a.avg_est_cn == null ? 9999 : a.avg_est_cn) - (b.avg_est_cn == null ? 9999 : b.avg_est_cn) || a.region.localeCompare(b.region, "zh"));
  const q = (data.quality && typeof data.quality === "object") ? data.quality : {};
  const grades = (q.grades && typeof q.grades === "object") ? q.grades : {};
  const stable = Number(data.stable);
  const maxStreak = all.reduce((m, n) => Math.max(m, Number(n.streak || 1)), 1);
  const delays = all.map(n => Number(n.delay_ms || 0)).filter(v => v > 0);
  const avgDelay = delays.length ? Math.round(delays.reduce((a, b) => a + b, 0) / delays.length) : null;
  const minDelay = delays.length ? Math.min(...delays) : null;
  const maxDelay = delays.length ? Math.max(...delays) : null;

  el("ov-title").innerHTML = alive ? `今天有 <em>${alive}</em> 个节点还在呼吸` : "节点总览";
  el("kpi-alive").innerHTML = `${alive}<small>个</small>`;
  const lastHist = history[history.length - 1];
  const churn = lastHist && lastHist.new != null ? ` · 本轮 +${lastHist.new} / -${lastHist.dropped}` : "";
  el("kpi-alive-foot").textContent = total ? `存活率 ${(alive * 100 / total).toFixed(1)}% · 累计收集 ${total.toLocaleString()}${churn}` : "通过延迟探测";
  el("kpi-stable").innerHTML = `${stable}<small>个</small>`;
  el("kpi-stable-foot").textContent = `最长连存 ${maxStreak} 轮`;
  el("kpi-purity").innerHTML = q.avg_purity == null ? "—" : `${q.avg_purity}<small>/100</small>`;
  el("kpi-purity-foot").textContent = q.graded ? `A ${grades.A || 0} · B ${grades.B || 0} · C ${grades.C || 0} · D ${grades.D || 0}` : "等下一轮体检";
  el("kpi-region").innerHTML = `${regions.length}<small>个</small>`;
  el("kpi-region-foot").textContent = regions.length ? `最热：${regions.slice(0, 2).map(r => `${r.flag} ${r.region} ${r.count}`).join(" · ")}` : "按节点归属统计";
  el("kpi-delay").innerHTML = avgDelay == null ? "—" : `${avgDelay}<small>ms</small>`;
  const ests = all.map(n => n.delay_est_cn_ms).filter(v => typeof v === "number" && Number.isFinite(v));
  const avgEst = ests.length ? Math.round(ests.reduce((a, b) => a + b, 0) / ests.length) : null;
  el("kpi-delay-foot").textContent = delays.length
    ? `海外采集机 3 次中位 · 国内估算均 ≈ ${avgEst == null ? "—" : avgEst} ms`
    : "海外采集机到 generate_204";
  el("tab-count-nodes").textContent = alive ? String(alive) : "";
  renderCleanList(all);
  renderFacts(q, total, alive, sources, history);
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
function renderFacts(q, total, alive, sources, history) {
  const box = el("facts"); box.innerHTML = "";
  sources = Array.isArray(sources) ? sources : (Array.isArray(data.sources) ? data.sources : []);
  history = Array.isArray(history) ? history : (Array.isArray(data.history) ? data.history : []);
  const rows = [
    ["快照生成", formatTime(data.generated_at) || "—"],
    ["累计收集", total ? `${total.toLocaleString()} 个节点` : "—"],
    ["存活率", total ? `${(alive * 100 / total).toFixed(1)}%` : "—"],
    ["历史采样", `${history.length} 次`],
    ["已测出口", q.checked ? `${q.checked} 个（${q.graded || 0} 个有分）` : "—"],
    ["源健康", (() => { const info = sourceHealthSummary(sources); let t = `${info.okN} / ${info.total} 正常`; if (info.failed.length) t += `（${info.failed.length} 个失败`; if (info.compared && info.newFailed.length) t += `，新增 ${info.newFailed.length}`; if (info.compared && info.recovered.length) t += `，恢复 ${info.recovered.length}`; if (info.failed.length) t += info.failed.length ? "）" : ""; if (info.compared && !info.failed.length && info.recovered.length) t += `，恢复 ${info.recovered.length}`; return t; })()],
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
  const hist = Array.isArray(data.history) ? data.history : [];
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
  const q = (data.quality && typeof data.quality === "object") ? data.quality : {};
  const box = el("grade-bars");
  box.innerHTML = "";
  const total = Number(data.alive ?? (Array.isArray(data.nodes) ? data.nodes.length : 0));
  const counts = (q.grades && typeof q.grades === "object") ? q.grades : {};
  const services = Array.isArray(q.services) ? q.services : [];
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
  services.forEach(s => {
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
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  nodes.forEach(n => {
    const key = n.region || "其他";
    let s = acc[key];
    if (!s) s = acc[key] = { region: key, code: n.region_code || "XX", flag: n.flag || "🌐", count: 0, delay_sum: 0, delay_n: 0, min_delay: null, est_sum: 0, est_n: 0, purity_sum: 0, purity_n: 0, a: 0, svc_sum: 0, svc_n: 0, mismatch: 0, new: 0 };
    s.count++;
    if (Number(n.streak || 1) === 1) s.new++;
    if (Number(n.delay_ms) > 0) {
      const d = Number(n.delay_ms);
      s.delay_sum += d;
      s.delay_n++;
      s.min_delay = s.min_delay == null ? d : Math.min(s.min_delay, d);
    }
    if (typeof n.delay_est_cn_ms === "number") { s.est_sum += n.delay_est_cn_ms; s.est_n++; }
    if (typeof n.purity === "number") { s.purity_sum += n.purity; s.purity_n++; }
    if (n.grade === "A") s.a++;
    if (Array.isArray(n.svc)) { s.svc_sum += n.svc.length; s.svc_n++; }
    if (n.mismatch) s.mismatch++;
  });
  return Object.values(acc).map(s => ({
    region: s.region, code: s.code, flag: s.flag, count: s.count,
    avg_delay: s.delay_n ? Math.round(s.delay_sum / s.delay_n) : null,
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
    { label: "国内估算最低", value: byEst[0] ? `${byEst[0].flag} ${byEst[0].region}` : "—", foot: byEst[0] ? `国内估算均 ≈ ${byEst[0].avg_est_cn} ms · 采集机均 ${byEst[0].avg_delay == null ? "—" : byEst[0].avg_delay + " ms"}` : "暂无估算数据", text: true },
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
  const list = stats.slice().sort(cmp[regionSort] || cmp.count);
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
