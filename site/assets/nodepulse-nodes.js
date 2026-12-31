/* NodePulse page 节点模块：场景推荐、筛选器、节点列表、体检页、排行与历史条。
 * 由 site/index.html 按顺序加载；共享 classic script 全局作用域，构建/版本由注入阶段统一打 ?v= 查询串。 */
/* ===== 场景推荐 ===== */
function renderSceneBar() {
  const box = el("scene-bar");
  if (!box) return;
  box.innerHTML = "";
  const all = Array.isArray(data.nodes) ? data.nodes : [];
  const clearOtherFilters = () => {
    activeRegions.clear(); activeTypes.clear(); minGrade = ""; minStreak = 0; activeService = "";
    queryText = ""; minEst = 0; maxDelay = 0; favOnly = false; activeUnlock = "";
    minSpeed = 0; minUpload = 0; maxLoss = -1; sshOnly = false; dnsOkOnly = false;
  };
  const addSceneBtn = (id, label, count, title) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "scene-btn" + (activeScene === id ? " active" : "");
    b.innerHTML = `${label}${count != null ? ` <b>${count}</b>` : ""}`;
    if (title) b.title = title;
    b.addEventListener("click", () => {
      const next = id === "" || activeScene === id ? "" : id;
      if (next) clearOtherFilters();
      showNodes({ scene: next });
    });
    box.appendChild(b);
  };
  addSceneBtn("", "全部节点", all.length);
  SCENES.forEach(sc => {
    addSceneBtn(sc.id, sc.name, all.filter(sc.match).length, sc.need);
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
    const est = n.delay_est_cn_ms == null ? "—" : `${n.delay_est_cn_ms} ms`;
    meta.textContent = `${n.region || "未知"} · ${n.type || "proxy"} · 采集 ${n.delay_ms == null ? "—" : n.delay_ms + " ms"} ±${n.delay_jitter == null ? "—" : n.delay_jitter} · 国内≈${est} · 连存 ${n.streak || 1} 轮`;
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
      await copyText(n.name, `已复制节点名 ${n.name}`, `节点名：${n.name}`);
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
  filtered.sort(cmp || (() => 0));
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
      await copyText(n.name, `已复制节点名 ${n.name}`, `节点名：${n.name}`);
    });
    const region = document.createElement("div"); region.className = "node-region";
    region.textContent = `${n.region || "未知"} · ${n.type || "proxy"} · 3 次中位 ±${n.delay_jitter == null ? "—" : n.delay_jitter}ms`;
    left.appendChild(name); left.appendChild(region);
    const delay = document.createElement("span"); delay.className = "delay " + delayClass(n.delay_ms || 9999);
    delay.textContent = n.delay_ms == null ? "未测到" : `${n.delay_ms} ms`;
    const sm = document.createElement("small"); sm.textContent = n.delay_est_cn_ms == null ? "国内≈—" : `国内≈${n.delay_est_cn_ms}ms`;
    delay.appendChild(sm);
    const samplesText = Array.isArray(n.delay_samples) && n.delay_samples.length ? n.delay_samples.join(" / ") : "无";
    const rangeText = Array.isArray(n.delay_est_cn_range) && n.delay_est_cn_range.length ? n.delay_est_cn_range.join("–") : "—";
    delay.title = `海外采集机 3 次探测：${samplesText} ms；中位 ${n.delay_ms == null ? "—" : n.delay_ms} ms，波动 ${n.delay_jitter == null ? "—" : n.delay_jitter} ms（${n.delay_ok == null ? "—" : n.delay_ok}/${n.delay_tries == null ? "—" : n.delay_tries} 次成功）；国内估算约 ${n.delay_est_cn_ms == null ? "—" : n.delay_est_cn_ms} ms（区间 ${rangeText} ms，按出口地区经验值 + 波动修正，非本地实测）`;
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
  const all = Array.isArray(data.nodes) ? data.nodes : [];
  const q = (data.quality && typeof data.quality === "object") ? data.quality : {};
  const grades = (q.grades && typeof q.grades === "object") ? q.grades : {};
  const services = Array.isArray(q.services) ? q.services : [];
  const total = Number(data.alive || all.length || 0);
  const checked = Number(q.checked || 0);
  const graded = Number(q.graded || 0);
  const gradeA = Number(grades.A || 0);
  const mismatch = Number(q.mismatch || 0);
  el("ck-exit").innerHTML = `${checked}<small>个</small>`;
  el("ck-avg").innerHTML = q.avg_purity == null ? "—" : `${q.avg_purity}<small>/100</small>`;
  el("ck-a").innerHTML = `${gradeA}<small>个</small>`;
  el("ck-a-foot").textContent = graded ? `占已测 ${Math.round(gradeA * 100 / graded)}% · 共 ${graded} 个有分` : "分数 ≥ 80";
  el("ck-mismatch").innerHTML = `${mismatch}<small>个</small>`;

  const bars = el("svc-bars");
  bars.innerHTML = "";
  services.forEach(s => {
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
  list.sort(checkCmp[checkSort] || checkCmp["purity-desc"]);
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
    const fill = document.createElement("i"); fill.style.width = `${Math.min(100, Math.max(2, Number(n.purity) || 0))}%`; bar.appendChild(fill);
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
