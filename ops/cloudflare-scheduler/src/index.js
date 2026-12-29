const API = 'https://api.github.com';
const DISCOVER_CRON = '23 2,10,18 * * *';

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