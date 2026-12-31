const API = 'https://api.github.com';
const DISCOVER_CRON = '23 2,10,18 * * *';
const SUB_HOST = 'nodepulse.badhope.top';
const SUB_ORIGIN = 'https://nodepulse.pages.dev';

export const FORMAT_FILES = {
  clash: 'clash.yaml',
  mihomo: 'clash.yaml',
  meta: 'clash.yaml',
  lite: 'clash-lite.yaml',
  stable: 'clash-stable.yaml',
  pure: 'clash-pure.yaml',
  ai: 'clash-ai.yaml',
  media: 'clash-media.yaml',
  asia: 'clash-asia.yaml',
  fast: 'clash-fast.yaml',
  'asia-fast': 'clash-asia-fast.yaml',
  asiafast: 'clash-asia-fast.yaml',
  singbox: 'singbox.json',
  'sing-box': 'singbox.json',
  v2ray: 'v2ray.txt',
  v2rayn: 'v2ray.txt',
  shadowrocket: 'shadowrocket.conf',
  'shadowrocket-txt': 'shadowrocket.txt',
  surge: 'surge.conf',
  surfboard: 'surfboard.conf',
  quantumultx: 'quantumultx.conf',
  loon: 'loon.conf',
  stash: 'stash.yaml',
  egern: 'egern.yaml',
  xray: 'xray.json',
  uri: 'uri.txt',
};

export function pickFormat(userAgent) {
  const ua = String(userAgent || '').toLowerCase();
  if (!ua) return null;
  if (ua.includes('surfboard')) return { name: 'surfboard', file: 'surfboard.conf' };
  if (ua.includes('shadowrocket')) return { name: 'shadowrocket', file: 'shadowrocket.conf' };
  if (ua.includes('stash')) return { name: 'stash', file: 'stash.yaml' };
  if (ua.includes('egern')) return { name: 'egern', file: 'egern.yaml' };
  if (ua.includes('quantumult')) return { name: 'quantumultx', file: 'quantumultx.conf' };
  if (ua.includes('loon')) return { name: 'loon', file: 'loon.conf' };
  if (ua.includes('surge')) return { name: 'surge', file: 'surge.conf' };
  if (ua.includes('sing-box') || ua.includes('singbox') || ua.includes('karing') || ua.includes('nekobox')) {
    return { name: 'singbox', file: 'singbox.json' };
  }
  if (ua.includes('xray')) return { name: 'xray', file: 'xray.json' };
  if (ua.includes('v2rayn') || ua.includes('v2rayng') || ua.includes('v2ray') || ua.includes('nekoray') || ua.includes('matsuri')) {
    return { name: 'v2ray', file: 'v2ray.txt' };
  }
  if (ua.includes('mihomo') || ua.includes('clash') || ua.includes('flclash') || ua.includes('verge')) {
    return { name: 'clash', file: 'clash.yaml' };
  }
  return null;
}

export function resolveSubFormat(url, userAgent) {
  const raw = (url.searchParams.get('format') || url.searchParams.get('target') || '').trim().toLowerCase();
  if (raw && raw !== 'auto') {
    const file = FORMAT_FILES[raw] || (Object.values(FORMAT_FILES).includes(raw) ? raw : null);
    if (!file) return { error: 'unknown format', status: 400 };
    return { name: raw.replace(/[^a-z0-9-]/g, '') || 'custom', file };
  }
  const picked = pickFormat(userAgent);
  if (picked) return picked;
  const ua = String(userAgent || '').toLowerCase();
  if (ua.includes('mozilla') || ua.includes('applewebkit') || ua.includes('chrome/')) {
    return { redirect: `https://${SUB_HOST}/#subscribe` };
  }
  return { name: 'clash', file: 'clash.yaml' };
}

async function handleSub(request, env, url) {
  if (url.pathname === '/sub/formats') {
    return json({
      ok: true,
      endpoint: `https://${SUB_HOST}/sub`,
      hint: '自动按 User-Agent 返回对应格式；也可用 ?format=clash|lite|stable|pure|ai|media|asia|fast|asia-fast|singbox|v2ray|surge|surfboard|quantumultx|loon|shadowrocket|shadowrocket-txt|stash|egern|xray|uri 指定',
      formats: [...new Set(Object.values(FORMAT_FILES))],
    });
  }
  if (url.pathname !== '/sub' && url.pathname !== '/sub/') {
    return json({ ok: false, error: 'not found', endpoints: ['/sub', '/sub/formats'] }, 404);
  }
  const chosen = resolveSubFormat(url, request.headers.get('user-agent') || '');
  if (chosen.error) {
    return json({ ok: false, error: chosen.error, formats: [...new Set(Object.values(FORMAT_FILES))] }, chosen.status || 400);
  }
  if (chosen.redirect) return Response.redirect(chosen.redirect, 302);
  const origin = (env.SUB_ORIGIN || SUB_ORIGIN).replace(/\/$/, '');
  const upstream = `${origin}/${chosen.file}`;
  let res;
  try {
    res = await fetch(upstream, {
      headers: { 'user-agent': 'nodepulse-sub-dispatcher/1.0', accept: '*/*' },
      cf: { cacheEverything: true, cacheTtl: 60 },
    });
  } catch (err) {
    return json({ ok: false, error: 'upstream fetch failed', detail: String(err) }, 502);
  }
  if (!res.ok) {
    return json({ ok: false, error: 'upstream HTTP ' + res.status, format: chosen.name, file: chosen.file }, 502);
  }
  const out = new Response(res.body, { status: res.status, headers: res.headers });
  out.headers.set('X-NodePulse-Format', chosen.name);
  out.headers.set('X-NodePulse-File', chosen.file);
  out.headers.set('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
  out.headers.set('Access-Control-Allow-Origin', '*');
  return out;
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8' },
  });
}

async function github(env, path, init = {}) {
  const headers = {
    Authorization: `Bearer ${env.GITHUB_TOKEN}`,
    Accept: 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28',
    'User-Agent': 'nodepulse-scheduler/1.0',
    ...(init.headers || {}),
  };
  if (init.body) headers['Content-Type'] = 'application/json';
  const res = await fetch(`${API}${path}`, { ...init, headers });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  return { ok: res.ok, status: res.status, data, text };
}

async function listRuns(env, workflow) {
  const res = await github(env, `/repos/${env.REPO}/actions/workflows/${workflow}/runs?per_page=5`);
  if (!res.ok) {
    return { ok: false, status: res.status, detail: res.text.slice(0, 300), runs: [] };
  }
  const runs = (res.data && res.data.workflow_runs) || [];
  return {
    ok: true,
    runs: runs.map((r) => ({
      status: r.status,
      conclusion: r.conclusion,
      event: r.event,
      created_at: r.created_at,
      updated_at: r.updated_at,
      html_url: r.html_url,
    })),
  };
}

async function dispatchWorkflow(env, workflow) {
  const listed = await listRuns(env, workflow);
  if (!listed.ok) {
    return { workflow, ok: false, error: `list runs HTTP ${listed.status}`, detail: listed.detail };
  }
  const active = listed.runs.find((r) =>
    ['in_progress', 'queued', 'waiting', 'requested', 'pending'].includes(r.status),
  );
  if (active) {
    return { workflow, ok: true, skipped: 'active', active };
  }
  const res = await github(env, `/repos/${env.REPO}/actions/workflows/${workflow}/dispatches`, {
    method: 'POST',
    body: JSON.stringify({ ref: env.REF || 'main' }),
  });
  if (!res.ok) {
    return { workflow, ok: false, error: `dispatch HTTP ${res.status}`, detail: res.text.slice(0, 300) };
  }
  return { workflow, ok: true, dispatched: true, ref: env.REF || 'main' };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === SUB_HOST && (url.pathname === '/sub' || url.pathname === '/sub/' || url.pathname.startsWith('/sub/'))) {
      return handleSub(request, env, url);
    }
    if (url.pathname === '/health') {
      return json({ ok: true, service: 'nodepulse-scheduler', repo: env.REPO, time: new Date().toISOString() });
    }
    if (url.pathname === '/status') {
      const refresh = await listRuns(env, env.REFRESH_WORKFLOW || 'refresh.yml');
      const discover = await listRuns(env, env.DISCOVER_WORKFLOW || 'discover.yml');
      return json({
        ok: refresh.ok && discover.ok,
        service: 'nodepulse-scheduler',
        time: new Date().toISOString(),
        refresh: refresh.runs.slice(0, 2),
        discover: discover.runs.slice(0, 2),
      });
    }
    return json({
      ok: true,
      service: 'nodepulse-scheduler',
      endpoints: ['/health', '/status'],
      note: 'Scheduled triggers dispatch GitHub Actions workflows; see README for details.',
    });
  },

  async scheduled(controller, env, ctx) {
    const workflow = controller.cron === DISCOVER_CRON
      ? (env.DISCOVER_WORKFLOW || 'discover.yml')
      : (env.REFRESH_WORKFLOW || 'refresh.yml');
    const task = dispatchWorkflow(env, workflow)
      .then((result) => {
        console.log(JSON.stringify({ event: 'scheduled', cron: controller.cron, ...result }));
        return result;
      })
      .catch((err) => {
        console.error('scheduled error:', err && err.stack ? err.stack : String(err));
      });
    ctx.waitUntil(task);
  },
};