/*
 * E2E de la demo P0 por la UI (Chrome + Playwright).
 *
 * Requiere un servidor con la build HTTP ya servida y una base demo recién reiniciada:
 *   python -m yunta.demo --db data/demo.sqlite reset --yes
 *
 * Uso:
 *   npm install
 *   DEMO_PASSWORD_CONTRATISTA=... DEMO_PASSWORD_TRABAJADOR=... \
 *   DEMO_PASSWORD_TRABAJADOR2=... DEMO_PASSWORD_TRABAJADOR3=... \
 *   DEMO_PASSWORD_TRABAJADOR4=... DEMO_PASSWORD_REVISOR=... \
 *   BASE_URL=http://127.0.0.1:8791 npm run e2e:demo
 *
 * Variables opcionales: E2E_OUT (artefactos), PLAYWRIGHT_CHANNEL (chrome por defecto).
 * No usa datos personales ni secretos reales. Las capturas y el reporte van a E2E_OUT y no se
 * commitean. El recorrido cubre: login, dos faenas, ofertas, confirmaciones, lista de espera,
 * cancelación, recuperación, aceptación del reemplazo, offline con IndexedDB, revisor y 429.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = (process.env.BASE_URL || 'http://127.0.0.1:8791').replace(/\/$/, '');
const OUT = process.env.E2E_OUT || path.resolve(__dirname, '..', 'e2e-artifacts');
const P = {
  contratista: process.env.DEMO_PASSWORD_CONTRATISTA,
  trabajador: process.env.DEMO_PASSWORD_TRABAJADOR,
  trabajador2: process.env.DEMO_PASSWORD_TRABAJADOR2,
  trabajador3: process.env.DEMO_PASSWORD_TRABAJADOR3,
  trabajador4: process.env.DEMO_PASSWORD_TRABAJADOR4,
  revisor: process.env.DEMO_PASSWORD_REVISOR,
};

const missing = Object.entries(P)
  .filter(([, value]) => !value)
  .map(([user]) => `DEMO_PASSWORD_${user.toUpperCase()}`);
if (missing.length) {
  console.error(`Faltan variables de entorno: ${missing.join(', ')}`);
  console.error('Usa valores sintéticos de demo y no los commitees.');
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });

const results = [];
const pageErrors = [];
const failedRequests = [];

async function record(name, fn) {
  const started = Date.now();
  try {
    await fn();
    results.push({ name, ok: true, ms: Date.now() - started });
    console.log(`OK  ${name} (${Date.now() - started} ms)`);
  } catch (error) {
    results.push({ name, ok: false, ms: Date.now() - started, error: String(error) });
    console.log(`FAIL ${name}: ${String(error).split('\n')[0]}`);
    throw error;
  }
}

function watch(page, label) {
  page.on('pageerror', (e) => pageErrors.push(`${label}: ${e.message}`));
  page.on('console', (msg) => {
    if (msg.type() !== 'error') return;
    const text = msg.text();
    // 401 de /api/auth/me en la pantalla de login y 429 del límite son esperados.
    if (text.includes('401 (Unauthorized)') || text.includes('429 (Too Many Requests)')) return;
    pageErrors.push(`${label} console: ${text}`);
  });
  page.on('response', (res) => {
    if (res.status() >= 500) failedRequests.push(`${label} ${res.status()} ${res.url()}`);
  });
}

async function newPage(browser) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  const page = await context.newPage();
  return { context, page };
}

async function login(page, user) {
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await page.locator('input[autocomplete="username"]').fill(user);
  await page.locator('input[autocomplete="current-password"]').fill(P[user]);
  await page.getByRole('button', { name: 'Entrar' }).click();
  await page.getByText('Prototipo P0').waitFor({ timeout: 10000 });
}

async function logout(page) {
  await page.getByRole('button', { name: 'Salir' }).click();
  await page.locator('input[autocomplete="username"]').waitFor({ timeout: 10000 });
}

async function acceptOffer(page, expectedState = 'CONFIRMADA') {
  await page.getByRole('button', { name: 'Aceptar cupo' }).first().click();
  await page.getByRole('button', { name: 'Confirmar aceptación' }).click();
  if (expectedState === 'CONFIRMADA') {
    await page.getByText('Cupo CONFIRMADO por el servidor').waitFor({ timeout: 10000 });
  } else {
    await page.getByText('EN_ESPERA').first().waitFor({ timeout: 10000 });
  }
}

async function main() {
  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome',
    headless: true,
  });
  const summary = {
    started_at: new Date().toISOString(),
    base: BASE,
    results,
    pageErrors,
    failedRequests,
  };

  try {
    // 1. Contratista convoca a cuatro trabajadores PODA.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'contratista');
      await record('login contratista y panel con dos faenas', async () => {
        await login(page, 'contratista');
        await page.getByText('Panel operacional del contratista').waitFor();
        await page.getByText('Poda A', { exact: true }).first().waitFor();
        await page.getByText('Cosecha B', { exact: true }).first().waitFor();
        await page.screenshot({ path: path.join(OUT, '01-panel-contratista.png') });
      });
      await record('convocar W01, W02, W03 y W04 en Faena A', async () => {
        await page.getByText('Asignaciones y ofertas — Poda A').waitFor();
        for (const worker of ['W01', 'W02', 'W03', 'W04']) {
          await page.getByLabel('Trabajador sintético').selectOption(worker);
          await page.getByRole('button', { name: 'Enviar oferta' }).click();
          await page.getByText(`Oferta enviada a ${worker}`).waitFor({ timeout: 10000 });
        }
        await page.screenshot({ path: path.join(OUT, '02-ofertas-faena-a.png') });
      });
      await logout(page);
      await context.close();
    }

    // 2. Tres trabajadores confirman; W04 queda en lista de espera.
    for (const [user, label, expected] of [
      ['trabajador', 'W03', 'CONFIRMADA'],
      ['trabajador2', 'W01', 'CONFIRMADA'],
      ['trabajador3', 'W02', 'CONFIRMADA'],
      ['trabajador4', 'W04', 'EN_ESPERA'],
    ]) {
      const { context, page } = await newPage(browser);
      watch(page, `${user} (${label})`);
      await record(`login ${user}, aceptar oferta de ${label} -> ${expected}`, async () => {
        await login(page, user);
        await page.getByText('Vista del trabajador de temporada').waitFor();
        await acceptOffer(page, expected);
        if (expected === 'EN_ESPERA') {
          await page.getByText('NO VIAJES — Sin cupo confirmado').waitFor();
        }
      });
      await logout(page);
      await context.close();
    }

    // 3. Contratista verifica confirmados, cancela W02, recupera y W04 recibe oferta.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'contratista-recuperacion');
      await record('panel muestra 3 confirmados y W04 en espera', async () => {
        await login(page, 'contratista');
        await page.getByText('Asignaciones y ofertas — Poda A').waitFor();
        const faenaA = page.locator('section[aria-label="Faenas activas"] article').first();
        await faenaA.getByText('Personas en espera').count();
        await page.getByText('EN ESPERA (NO VIAJES)').first().waitFor();
        await page.screenshot({ path: path.join(OUT, '03-confirmados-y-espera.png') });
      });
      await record('cancelar W02 con motivo obligatorio', async () => {
        const row = page.locator('tr', { hasText: 'W02' }).first();
        await row.getByRole('button', { name: 'Cancelar cupo' }).click();
        await page.getByLabel('Motivo obligatorio de cancelación').fill('Baja operativa demo E2E');
        await page.getByRole('button', { name: 'Confirmar cancelación' }).click();
        await page
          .getByText('Cancelación confirmada por servidor para Trabajador W02')
          .waitFor({ timeout: 10000 });
      });
      await record('recuperar vacante y ofrecer a W04', async () => {
        await page.getByRole('button', { name: 'Reintentar recuperación' }).click();
        await page.getByText('Recuperación ejecutada en servidor').waitFor({ timeout: 10000 });
        await page.getByText('OFERTA ENVIADA (sin reserva)').first().waitFor({ timeout: 10000 });
        await page.screenshot({ path: path.join(OUT, '04-recuperacion-ofertada.png') });
      });
      await logout(page);
      await context.close();
    }

    // 4. W04 acepta la oferta de recuperación.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'trabajador4 (W04)');
      await record('W04 acepta la vacante recuperada', async () => {
        await login(page, 'trabajador4');
        await page.getByText('Vista del trabajador de temporada').waitFor();
        await acceptOffer(page, 'CONFIRMADA');
      });
      await logout(page);
      await context.close();
    }

    // 5. Llegada offline con IndexedDB, recarga y sincronización única.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'terreno-offline');
      await record('captura local de llegada en modo avión', async () => {
        await login(page, 'contratista');
        await page.getByRole('tab', { name: /Terreno \(Offline\)/ }).click();
        await page.getByRole('button', { name: 'Activar modo avión simulado' }).click();
        await page.getByText('Sin conexión: puedes registrar llegadas locales').waitFor();
        await page.getByRole('button', { name: 'Registrar llegada local' }).first().click();
        await page.getByText('Guardado en este dispositivo').first().waitFor({ timeout: 10000 });
      });
      await record('recarga conserva la cola pendiente en IndexedDB', async () => {
        await page.reload({ waitUntil: 'networkidle' });
        await page.getByRole('tab', { name: /Terreno \(Offline\)/ }).click();
        await page.getByText('Estado cola: PENDING').waitFor({ timeout: 10000 });
      });
      await record('sincronización idempotente y estado ASISTIO', async () => {
        await page.getByRole('button', { name: /Sincronizar pendientes \(1\)/ }).click();
        await page.getByText('Sincronización procesada para 1 captura(s).').waitFor({ timeout: 10000 });
        await page.getByText('Estado cola: SYNCED').waitFor({ timeout: 10000 });
        await page.screenshot({ path: path.join(OUT, '05-offline-sincronizado.png') });
        await page.getByRole('tab', { name: 'Contratista' }).click();
        await page.getByText('ASISTIÓ (llegada)').first().waitFor({ timeout: 10000 });
      });
      await logout(page);
      await context.close();
    }

    // 6. Revisor entra en solo lectura.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'revisor');
      await record('revisor ve panel sin acciones de escritura', async () => {
        await login(page, 'revisor');
        await page.getByText('Modo solo lectura: el rol REVIEWER').waitFor();
        if ((await page.getByRole('button', { name: 'Enviar oferta' }).count()) !== 0) {
          throw new Error('El revisor ve el botón Enviar oferta');
        }
        await page.screenshot({ path: path.join(OUT, '06-revisor-solo-lectura.png') });
      });
      await logout(page);
      await context.close();
    }

    // 7. El login devuelve 429 tras varios fallos (B-127) y la UI muestra el mensaje.
    // Se usa un usuario inexistente para no dejar bloqueado a un usuario real del recorrido.
    {
      const { context, page } = await newPage(browser);
      watch(page, 'rate-limit');
      await record('fuerza bruta en login devuelve 429 en la UI', async () => {
        await page.goto(BASE + '/', { waitUntil: 'networkidle' });
        const username = page.locator('input[autocomplete="username"]');
        const password = page.locator('input[autocomplete="current-password"]');
        const entrar = page.getByRole('button', { name: 'Entrar' });
        for (let i = 0; i < 5; i += 1) {
          await username.fill('intruso-e2e');
          await password.fill('incorrecta');
          await entrar.click();
          await page.getByRole('alert').waitFor({ timeout: 10000 });
        }
        await username.fill('intruso-e2e');
        await password.fill('incorrecta');
        await entrar.click();
        await page.getByText('Demasiados intentos fallidos').waitFor({ timeout: 10000 });
      });
      await context.close();
    }

    summary.finished_at = new Date().toISOString();
    summary.ok = results.every((r) => r.ok) && pageErrors.length === 0 && failedRequests.length === 0;
    fs.writeFileSync(path.join(OUT, 'e2e-report.json'), JSON.stringify(summary, null, 2));
    console.log(`\nRESULTADO: ${summary.ok ? 'OK' : 'FALLA'}`);
    if (pageErrors.length) console.log('Errores de página:', pageErrors);
    if (failedRequests.length) console.log('Respuestas 5xx:', failedRequests);
    process.exitCode = summary.ok ? 0 : 1;
  } catch (error) {
    summary.finished_at = new Date().toISOString();
    summary.ok = false;
    summary.error = String(error);
    fs.writeFileSync(path.join(OUT, 'e2e-report.json'), JSON.stringify(summary, null, 2));
    console.error(error);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

main();
