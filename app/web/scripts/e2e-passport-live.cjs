/*
 * Validación Playwright/Chromium del Pasaporte Inteligente desplegado.
 *
 * No crea un chat web ni modifica WhatsApp: usa la UI existente del Pasaporte y el contexto
 * Chromium para llamar a la API real de entrevista, confirmar y comprobar que la UI refleja el cambio.
 *
 * Requiere:
 *   BASE_URL=https://... DEMO_ACCESS_CODE=... DEMO_PASSWORD_TRABAJADOR2=... \
 *     npm run e2e:passport:live
 *
 * Opcional: E2E_OUT (artefactos), PLAYWRIGHT_CHANNEL (chrome por defecto).
 * No imprime secretos ni guarda transcripciones; solo resultados y una captura.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = (process.env.BASE_URL || 'https://yunta-production.up.railway.app').replace(/\/$/, '');
const OUT = process.env.E2E_OUT || path.resolve(__dirname, '..', 'e2e-artifacts');
const CODE = process.env.DEMO_ACCESS_CODE || '';
const USE_W2 = Boolean(process.env.DEMO_PASSWORD_TRABAJADOR2);
const PASSWORD = process.env.DEMO_PASSWORD_TRABAJADOR2 || process.env.DEMO_PASSWORD_TRABAJADOR || '';
const USER = process.env.E2E_WORKER_USER || (USE_W2 ? 'trabajador2' : 'trabajador');
const WORKER = process.env.E2E_WORKER_ID || (USE_W2 ? 'W02' : 'W01');

if (CODE.length < 16) {
  console.error('Falta DEMO_ACCESS_CODE (>=16); no se imprime su valor.');
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });

const results = [];
const pageErrors = [];
const failedRequests = [];

function ok(name, detail = '') {
  results.push({ name, ok: true, detail });
  console.log(`OK  ${name}${detail ? ` (${detail})` : ''}`);
}

function fail(name, detail = '') {
  results.push({ name, ok: false, detail: String(detail) });
  console.log(`FAIL ${name}: ${String(detail).split('\n')[0]}`);
  throw new Error(`${name}: ${detail}`);
}

async function main() {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  if (!PASSWORD) {
    // Fallback demo documentado: inyecta X-Demo-Access en las llamadas de la UI para no necesitar password.
    await context.addInitScript(({ code, worker }) => {
      const original = window.fetch;
      window.fetch = (input, init = {}) => {
        const url = typeof input === 'string' ? input : input.url;
        if (url.startsWith('/api/') || url.startsWith(location.origin + '/api/')) {
          init.headers = { ...(init.headers || {}), 'X-Demo-Access': `${code}-${worker}` };
        }
        return original(input, init);
      };
    }, { code: CODE, worker: WORKER });
  }
  const page = await context.newPage();
  const api = page.request;
  const headers = { 'X-Demo-Access': `${CODE}-${WORKER}`, 'Content-Type': 'application/json' };

  page.on('pageerror', (e) => pageErrors.push(e.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error' && !/\b401\b/.test(msg.text())) pageErrors.push(msg.text());
  });
  page.on('response', (res) => {
    if (res.status() >= 500) failedRequests.push(`${res.status()} ${res.url()}`);
  });

  const summary = { started_at: new Date().toISOString(), base: BASE, worker: WORKER, results, pageErrors, failedRequests };
  try {
    await page.goto(BASE + '/', { waitUntil: 'networkidle' });
    ok('despliegue_responde', String((await page.title()) || 'sin título'));

    if (PASSWORD) {
      await page.locator('input[autocomplete="username"]').fill(USER);
      await page.locator('input[autocomplete="current-password"]').fill(PASSWORD);
      await page.getByRole('button', { name: 'Entrar' }).click();
    }
    await page.getByRole('tab', { name: /Pasaporte/i }).waitFor({ timeout: 20000 });
    ok(PASSWORD ? 'login_trabajador' : 'sesion_demo_por_header');

    await page.getByRole('tab', { name: /Pasaporte/i }).click();
    await page.getByText('Mi Pasaporte Laboral').waitFor({ timeout: 15000 });
    await page.getByRole('button', { name: 'Competencias' }).click();
    ok('pasaporte_visible');

    const before = await api.get(`${BASE}/api/passport/me`, { headers });
    if (before.status() !== 200) fail('api_pasaporte', before.status());
    const beforeBody = await before.json();
    const beforeVersion = beforeBody?.basic_info?.profile_version ?? 0;
    ok('api_pasaporte', `version ${beforeVersion}`);

    const turn = await api.post(`${BASE}/api/agents/profile/interview`, {
      headers,
      data: { message: 'Sé hacer riego por goteo.', language: 'es' },
    });
    if (turn.status() !== 200) fail('entrevista_mistral', `${turn.status()} ${await turn.text()}`);
    const turnBody = await turn.json();
    if (!turnBody?.session_id || !turnBody?.proposed_patch) fail('entrevista_estructurada', 'sin session_id o patch');
    const activities = (turnBody.proposed_patch.competencies || []).map((c) => c.activity_code);
    if (!activities.includes('riego')) fail('extraccion_riego', JSON.stringify(activities));
    ok('entrevista_mistral', `riego; model=${turnBody.llm_metrics?.model || 'n/d'}`);

    const confirm = await api.post(`${BASE}/api/agents/profile/interview/${turnBody.session_id}/confirm`, {
      headers,
      data: { confirm: true },
    });
    if (confirm.status() !== 200) fail('confirmacion', `${confirm.status()} ${await confirm.text()}`);
    const confirmed = await confirm.json();
    if (confirmed.status !== 'CONFIRMED') fail('confirmacion_persistente', JSON.stringify(confirmed));
    ok('confirmacion_persistente', `version ${confirmed.profile_version} · changed=${confirmed.changed}`);

    const after = await api.get(`${BASE}/api/passport/me`, { headers });
    const afterBody = await after.json();
    const codes = (afterBody.competencies || []).map((c) => c.activity_code);
    if (!codes.includes('riego')) fail('persistencia_riego', JSON.stringify(codes));
    if (confirmed.changed !== false && !(afterBody.basic_info.profile_version > beforeVersion)) {
      fail('version_incrementada', afterBody.basic_info.profile_version);
    }
    ok('persistencia_riego', `version ${afterBody.basic_info.profile_version}`);

    await page.reload({ waitUntil: 'networkidle' });
    await page.getByRole('tab', { name: /Pasaporte/i }).click();
    await page.getByRole('button', { name: 'Competencias' }).click();
    await page.getByText(/Riego/i).first().waitFor({ timeout: 15000 });
    ok('ui_refleja_persistencia');

    const screenshot = path.join(OUT, 'passport-live.png');
    await page.screenshot({ path: screenshot, fullPage: true });
    summary.screenshot = screenshot;
    ok('captura', screenshot);
  } catch (error) {
    summary.error = String(error);
  } finally {
    summary.finished_at = new Date().toISOString();
    fs.writeFileSync(path.join(OUT, 'passport-live.json'), JSON.stringify(summary, null, 2));
    await browser.close();
  }

  const passed = results.filter((r) => r.ok).length;
  console.log(JSON.stringify({ passed, total: results.length, pageErrors, failedRequests }));
  process.exit(summary.error || pageErrors.length || failedRequests.length ? 1 : 0);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
