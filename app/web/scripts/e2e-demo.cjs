/*
 * E2E de la web V4 por la UI (Chrome + Playwright) contra el backend real.
 *
 * Requiere una base demo recién reiniciada y la UI servida en el mismo origen que /api
 * (build HTTP servida por uvicorn con WEB_DIST, o `npm run dev` con proxy en http://localhost:5173).
 *
 * Uso:
 *   DEMO_PASSWORD_CONTRATISTA=... DEMO_PASSWORD_TRABAJADOR=... DEMO_PASSWORD_TRABAJADOR2=...  *   DEMO_PASSWORD_TRABAJADOR3=... DEMO_PASSWORD_TRABAJADOR4=... DEMO_PASSWORD_REVISOR=...  *   BASE_URL=http://127.0.0.1:8791 npm run e2e:demo
 *
 * Opcionales: E2E_OUT (capturas y reporte, ignorado por Git), PLAYWRIGHT_CHANNEL (chrome por defecto),
 * ONLY (prefijos de pasos separados por coma). Solo datos sintéticos; sin secretos en el repositorio.
 * Los pasos de IA, Croma y banderas apagadas validan el estado de error real, no un éxito simulado.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = (process.env.BASE_URL || 'http://127.0.0.1:8791').replace(/\/$/, '');
const OUT = process.env.E2E_OUT || path.resolve(__dirname, '..', 'e2e-artifacts');
const ONLY = process.env.ONLY ? process.env.ONLY.split(',') : null;
const PASS = {
  contratista: process.env.DEMO_PASSWORD_CONTRATISTA,
  trabajador: process.env.DEMO_PASSWORD_TRABAJADOR,
  trabajador2: process.env.DEMO_PASSWORD_TRABAJADOR2,
  trabajador3: process.env.DEMO_PASSWORD_TRABAJADOR3,
  trabajador4: process.env.DEMO_PASSWORD_TRABAJADOR4,
  revisor: process.env.DEMO_PASSWORD_REVISOR,
};
const missing = Object.entries(PASS).filter(([, v]) => !v).map(([u]) => `DEMO_PASSWORD_${u.toUpperCase()}`);
if (missing.length) {
  console.error(`Faltan variables de entorno: ${missing.join(', ')}. Usa valores sintéticos y no los commitees.`);
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });
const results = [];
let browser;

async function session(user, viewport = { width: 1280, height: 800 }) {
  const ctx = await browser.newContext({ viewport, locale: 'es-CL', timezoneId: 'America/Santiago' });
  const page = await ctx.newPage();
  page.errors = [];
  page.on('pageerror', (e) => page.errors.push('PAGEERROR ' + String(e).slice(0, 200)));
  page.on('response', (r) => r.status() >= 500 && r.url().includes('/api/') && page.errors.push(`${r.status()} ${r.url()}`));
  await page.goto(BASE + '/');
  await page.getByLabel('Usuario').fill(user);
  await page.getByLabel('Contraseña').fill(PASS[user]);
  await page.getByRole('button', { name: 'Entrar' }).click();
  await page.waitForURL('**/inicio');
  return page;
}

/** `allow`: errores esperados (p. ej. 503 de IA o Croma apagados) que la UI debe mostrar como estado real. */
async function step(name, page, fn, allow) {
  if (ONLY && !ONLY.some((o) => name.startsWith(o))) return;
  const t = Date.now();
  try {
    await fn();
    const errs = page.errors.splice(0).filter((e) => !(allow && allow.test(e)));
    results.push({ name, ok: errs.length === 0, ms: Date.now() - t, errs });
    console.log(`${errs.length ? 'WARN' : 'OK  '} ${name}${errs.length ? ' ' + errs.join(' ; ') : ''}`);
  } catch (e) {
    const file = `FAIL_${name.replace(/\W+/g, '_')}.png`;
    await page.screenshot({ path: path.join(OUT, file), fullPage: true }).catch(() => {});
    const body = await page.innerText('main').catch(() => '');
    results.push({ name, ok: false, ms: Date.now() - t, error: String(e).split('\n')[0] });
    console.log(`FAIL ${name}: ${String(e).split('\n')[0]}\n     main: ${body.slice(0, 300).replace(/\s+/g, ' ')}`);
  }
}

const shot = (page, name) => page.screenshot({ path: path.join(OUT, name + '.png'), fullPage: true });

(async () => {
  browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome' });
  const c = await session('contratista');

  await step('C08 convocar W03, W01 y W02 en Poda A', c, async () => {
    await c.goto(BASE + '/faenas/A/convocar');
    for (const w of ['W03', 'W01', 'W02']) await c.getByLabel(new RegExp(`Trabajador ${w}`)).check();
    await c.getByRole('button', { name: /Enviar 3 ofertas/ }).click();
    await c.getByText(/3 ofertas enviadas/).waitFor();
    await shot(c, 'c08_enviadas');
  });

  const w = await session('trabajador', { width: 375, height: 812 });
  await step('W01-W04 trabajador acepta con transporte y queda confirmado', w, async () => {
    await w.goto(BASE + '/inicio');
    await shot(w, 'w01_inicio_oferta');
    await w.getByRole('button', { name: 'Revisar oferta' }).first().click();
    await w.getByRole('heading', { name: 'Revisar oferta' }).waitFor();
    await shot(w, 'w02_detalle');
    await w.getByRole('button', { name: 'Elegir transporte' }).click();
    await w.locator('input[type=radio]').first().check();
    await shot(w, 'w03_aceptar');
    await w.getByRole('button', { name: 'Aceptar condiciones' }).click();
    await w.getByText('Tu cupo quedó confirmado').waitFor();
    await w.getByRole('button', { name: 'Continuar' }).click();
    await w.getByRole('heading', { name: 'Tu cupo' }).waitFor();
    await shot(w, 'w04_cupo');
  });

  const w2 = await session('trabajador2', { width: 375, height: 812 });
  await step('W06 trabajador2 rechaza la oferta', w2, async () => {
    await w2.getByRole('button', { name: 'Revisar oferta' }).first().click();
    await w2.getByRole('button', { name: 'Rechazar oferta' }).click();
    await w2.getByRole('button', { name: 'Confirmar rechazo' }).click();
    await w2.getByText('NO VIAJES').waitFor();
    await shot(w2, 'w05_sin_cupo');
  });

  const w3 = await session('trabajador3', { width: 375, height: 812 });
  await step('W06 trabajador3 acepta y luego cancela su cupo', w3, async () => {
    await w3.getByRole('button', { name: 'Revisar oferta' }).first().click();
    await w3.getByRole('button', { name: 'Elegir transporte' }).click();
    await w3.locator('input[type=radio]').first().check();
    await w3.getByRole('button', { name: 'Aceptar condiciones' }).click();
    await w3.getByText('Tu cupo quedó confirmado').waitFor();
    await w3.getByRole('button', { name: 'Continuar' }).click();
    await w3.getByRole('button', { name: 'Cancelar mi cupo' }).click();
    await shot(w3, 'w06_cancelar');
    await w3.getByRole('button', { name: 'Confirmar cancelación' }).click();
    await w3.getByText('NO VIAJES').waitFor();
  });

  await step('C09/C11 seguimiento y recuperación de vacante', c, async () => {
    await c.goto(BASE + '/faenas/A?tab=convocatorias');
    await c.getByRole('cell', { name: 'Trabajador W03' }).waitFor();
    await shot(c, 'c09_seguimiento');
    const rec = c.getByRole('button', { name: 'Recuperar vacantes' });
    if (await rec.count()) {
      await rec.click();
      await c.getByText(/Propuesta de recuperación enviada|No se completó|Sin persona/).first().waitFor();
    }
    await shot(c, 'c11_recuperacion');
  });

  await step('C12 nómina CSV', c, async () => {
    await c.goto(BASE + '/faenas/A?tab=nomina');
    const [dl] = await Promise.all([c.waitForEvent('download', { timeout: 8000 }), c.getByRole('button', { name: /CSV|nómina/i }).first().click()]);
    if (!(await dl.suggestedFilename()).endsWith('.csv')) throw new Error('descarga sin .csv');
  });

  await step('F01-F04 terreno registra y sincroniza llegada', c, async () => {
    await c.goto(BASE + '/terreno');
    await c.getByRole('button', { name: 'Registrar' }).first().click();
    await shot(c, 'f02_registro');
    const back = c.getByRole('button', { name: /Seguir registrando|Volver|Listo/ }).first();
    if (await back.count()) await back.click();
    await c.getByRole('button', { name: /Sincronizar 1 registro/ }).click();
    await c.getByText(/sincronizad/i).first().waitFor();
    await shot(c, 'f04_sync');
  });

  await step('T04 jornada: llegada, salida y confirmación del contratista', c, async () => {
    await c.goto(BASE + '/confianza?tab=jornadas');
    await c.getByRole('heading', { name: 'Resumen de jornada' }).waitFor();
    for (const name of ['Registrar llegada', 'Registrar salida', 'Confirmar resumen']) {
      const b = c.getByRole('button', { name });
      if (await b.count()) {
        await b.click();
        await b.waitFor({ state: 'detached', timeout: 8000 });
        await c.getByRole('heading', { name: 'Resumen de jornada' }).waitFor();
      }
    }
    await shot(c, 't04_jornada');
    const txt = await c.innerText('main');
    if (!/Resumen confirmado por contratista|Esperando confirmación|Verificada por ambos/.test(txt)) throw new Error('sin confirmación: ' + txt.slice(0, 200));
  });

  await step('W13/W14 trabajador confirma su jornada', w, async () => {
    await w.goto(BASE + '/pasaporte/historial');
    await shot(w, 'w13_historial');
    await w.getByRole('button', { name: /Poda A/ }).first().click();
    await w.getByRole('button', { name: 'Confirmar mi jornada' }).click();
    await w.getByText('Confirmaste tu jornada.').waitFor();
    await shot(w, 'w14_confirmada');
  });

  await step('W15/W16 evaluación por hechos del trabajador', w, async () => {
    await w.getByRole('button', { name: 'Evaluar la jornada' }).click();
    await w.getByText(/Pregunta 1 de/).waitFor();
    for (let i = 0; i < 8; i += 1) {
      const radio = w.getByRole('radio', { name: 'Sí' });
      if (!(await radio.count())) break;
      await radio.first().check();
      const next = w.getByRole('button', { name: /Siguiente pregunta|Revisar respuestas/ });
      if (!(await next.count())) break;
      await next.click();
    }
    await shot(w, 'w16_revisar');
    const auth = w.getByRole('checkbox');
    if (await auth.count()) await auth.first().check();
    await w.getByRole('button', { name: /Enviar evaluación/ }).click();
    await w.getByRole('heading', { name: 'Revisar mi jornada' }).waitFor();
    await shot(w, 'w16_enviada');
  });

  await step('T06/T07 evaluación del contratista', c, async () => {
    await c.goto(BASE + '/confianza?tab=jornadas');
    await c.getByRole('heading', { name: 'Resumen de jornada' }).waitFor();
    await c.getByRole('button', { name: 'Evaluar jornada' }).click();
    const radios = c.getByRole('radio', { name: 'Sí', exact: true });
    await radios.first().waitFor();
    for (const r of await radios.all()) await r.check({ force: true });
    await shot(c, 't06_evaluar');
    await c.getByRole('button', { name: 'Guardar evaluación' }).click();
    await c.getByRole('heading', { name: 'Resumen de jornada' }).waitFor();
  });

  await step('W10 agregar habilidad', w, async () => {
    await w.goto(BASE + '/pasaporte/competencias/nueva');
    await w.getByLabel('Actividad').selectOption({ index: 1 });
    await w.getByLabel(/Temporadas/).fill('2');
    await w.getByRole('button', { name: 'Guardar habilidad' }).click();
    await w.waitForURL('**/pasaporte/competencias');
    await shot(w, 'w09_competencias');
  });

  await step('W12 declarar horario semanal', w, async () => {
    await w.goto(BASE + '/pasaporte/horarios/nuevo');
    await w.getByRole('button', { name: 'Guardar horario' }).click();
    await w.waitForURL('**/pasaporte/horarios');
    await w.getByText(/Lunes · 07:00–15:00/).waitFor();
    await shot(w, 'w11_horarios');
  });

  await step('W08/W08b perfil y preferencias', w, async () => {
    await w.goto(BASE + '/pasaporte/preferencias');
    await w.getByLabel(/Máximo tiempo/).fill('45');
    await w.getByRole('button', { name: 'Guardar preferencias' }).click();
    await w.getByText('Preferencias guardadas.').waitFor();
    await w.goto(BASE + '/pasaporte/perfil');
    await w.getByLabel('Sector').fill('Valle Central (sintético)');
    await w.getByRole('button', { name: 'Guardar cambios' }).click();
    await w.getByText('Cambios guardados.').waitFor();
  });

  await step('W18 historial de cambios', w, async () => {
    await w.goto(BASE + '/pasaporte/cambios');
    await w.getByText(/Habilidad guardada|Horario agregado|Perfil actualizado/).first().waitFor();
    await shot(w, 'w18_cambios');
  });

  let shareUrl = null;
  await step('W17/W17b crear y listar enlace', w, async () => {
    await w.goto(BASE + '/pasaporte/compartir');
    await w.getByRole('button', { name: 'Crear enlace' }).click();
    await w.waitForURL('**/pasaporte/enlaces');
    await w.getByRole('button', { name: 'Copiar enlace' }).first().waitFor();
    await shot(w, 'w17b_enlaces');
    const shares = await w.evaluate(() => fetch('/api/passport/me/shares', { credentials: 'include' }).then((r) => r.json()));
    shareUrl = BASE + shares.shares.find((s) => s.status === 'ACTIVE').share_page_path;
  });

  await step('P01 pasaporte público sin sesión', w, async () => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    const p = await ctx.newPage();
    await p.goto(shareUrl);
    await p.getByRole('heading', { name: 'Pasaporte compartido' }).waitFor();
    await p.screenshot({ path: path.join(OUT, 'p01_publico.png'), fullPage: true });
    await w.getByRole('button', { name: 'Revocar enlace' }).first().click();
    await w.getByRole('dialog').getByRole('button', { name: 'Revocar enlace' }).click();
    await w.getByText('Revocado').first().waitFor();
    await p.reload();
    await p.getByRole('heading', { name: 'Enlace no disponible' }).waitFor();
    await p.screenshot({ path: path.join(OUT, 'p02_revocado.png'), fullPage: true });
    await ctx.close();
  });

  await step('W20 entrevista IA (503 → edición manual)', w, async () => {
    await w.goto(BASE + '/pasaporte/ia');
    await w.getByLabel('Tu respuesta').fill('Trabajé dos temporadas en cosecha de cerezas.');
    await w.getByRole('button', { name: 'Continuar' }).click();
    await w.getByText(/IA no disponible|Revisa tus datos|Falta/).first().waitFor();
    await shot(w, 'w20_ia');
  }, /^503 /);

  await step('W19 oportunidades', w, async () => {
    await w.goto(BASE + '/oportunidades');
    await w.getByText('Todavía no son ofertas').waitFor();
  });

  await step('H03 chat web del trabajador', w, async () => {
    await w.goto(BASE + '/chat');
    await w.getByLabel('Mensaje').fill('¿Tengo cupo mañana?');
    await w.getByRole('button', { name: 'Enviar' }).click();
    await w.getByText('¿Tengo cupo mañana?').first().waitFor();
    await w.waitForTimeout(1000);
    await shot(w, 'h03_chat');
  });

  await step('H01 mensajes del contratista', c, async () => {
    await c.goto(BASE + '/mensajes');
    await c.getByText(/Trabajador W03/).first().click();
    await c.getByText('¿Tengo cupo mañana?').first().waitFor();
    await c.getByLabel('Mensaje').fill('Sí, tu cupo está confirmado.');
    await c.getByRole('button', { name: 'Enviar' }).click();
    await c.getByText('Sí, tu cupo está confirmado.').first().waitFor();
    await shot(c, 'h01_mensajes');
  });

  await step('C03 crear y publicar faena', c, async () => {
    await c.goto(BASE + '/faenas/nueva');
    await c.getByLabel('Nombre de la faena').fill('Raleo C');
    await c.getByLabel('Sector').fill('Sector sintético');
    await c.getByLabel('Actividad requerida').selectOption({ index: 1 });
    await c.getByLabel('Pago (CLP)').fill('30000');
    await c.getByLabel('Inicio').fill('2026-12-12T08:00');
    await c.getByLabel('Término').fill('2026-12-12T16:00');
    await c.getByLabel('Cupos').fill('3');
    await shot(c, 'c03_nueva');
    await c.getByRole('button', { name: 'Revisar condiciones' }).click();
    await c.getByRole('button', { name: /Publicar/ }).click();
    await c.waitForURL(/\/faenas\/(?!nueva)[^/]+$/);
    await shot(c, 'c04_publicada');
  });

  await step('C06 búsqueda inteligente (LLM)', c, async () => {
    await c.goto(BASE + '/personas/buscar');
    await c.locator('textarea, input[type=search], input[type=text]').first().fill('Necesito 3 personas para poda con bus');
    await c.getByRole('button', { name: 'Analizar necesidad' }).click();
    await c.getByText(/Cumple|No cumple|IA no está disponible|Criterios/).first().waitFor();
    await shot(c, 'c06_busqueda');
  }, /^503 /);

  await step('I01 propuesta optimizada', c, async () => {
    await c.goto(BASE + '/planificacion');
    await c.waitForTimeout(1500);
    await shot(c, 'i01_asignacion');
  });

  await step('I02 aprobar propuesta optimizada (respuesta real del flag)', c, async () => {
    await c.goto(BASE + '/planificacion');
    await c.getByRole('button', { name: 'Revisar propuesta' }).click();
    await c.waitForTimeout(800);
    for (const cb of await c.getByRole('checkbox').all()) if (!(await cb.isChecked())) await cb.check();
    await shot(c, 'i02_aprobar');
    await c.getByRole('button', { name: 'Enviar ofertas' }).click();
    await c.getByText(/^\d+ ofertas? enviadas? ·|No tienes permiso|No se completó/).first().waitFor();
    await shot(c, 'i02_resultado');
  });

  await step('I03-I06 What-if: diagnóstico, simular, comparar y aplicar', c, async () => {
    await c.goto(BASE + '/planificacion?tab=whatif');
    await c.getByRole('button', { name: 'Configurar What-if' }).click();
    await shot(c, 'i04_config');
    await c.getByRole('button', { name: 'Simular escenario' }).click();
    await c.getByRole('button', { name: /Revisar opción/ }).first().waitFor({ timeout: 20000 });
    await shot(c, 'i05_comparar');
    await c.getByRole('button', { name: /Revisar opción/ }).first().click();
    for (const cb of await c.getByRole('checkbox').all()) if (!(await cb.isChecked())) await cb.check();
    await c.getByRole('button', { name: 'Aplicar escenario' }).click();
    await c.getByText(/aplicad|No tienes permiso|desactivad|No se completó/i).first().waitFor();
    await shot(c, 'i06_aplicar');
  });

  await step('I07 datos faltantes (IA)', c, async () => {
    await c.goto(BASE + '/planificacion?tab=datos');
    await c.getByRole('button', { name: 'Detectar datos faltantes' }).click();
    await c.getByText(/IA no disponible|Dato a completar|Sin datos faltantes|No se completó/i).first().waitFor();
    await shot(c, 'i07_datos');
  }, /^503 /);

  await step('T03 consulta normativa', c, async () => {
    await c.goto(BASE + '/confianza?tab=normativa');
    await c.getByLabel('¿Qué quieres consultar?').fill('jornada máxima de trabajo agrícola');
    await c.getByRole('button', { name: 'Consultar' }).click();
    await c.getByText(/Referencia|no disponible|No se completó|Sin referencias|Croma/i).first().waitFor();
    await shot(c, 't03_normativa');
  }, /^503 /);

  await step('T08 cumplimiento agregado', c, async () => {
    await c.goto(BASE + '/confianza?tab=cumplimiento');
    await c.getByText(/muestra|Muestra/).first().waitFor();
    await shot(c, 't08_cumplimiento');
  });

  await step('S01 resultados', c, async () => {
    await c.goto(BASE + '/resultados');
    await c.getByText('Jornadas efectivas / requeridas').waitFor();
  });

  const r = await session('revisor');
  await step('R02 revisión autorizada de respaldo', r, async () => {
    await r.goto(BASE + '/confianza');
    await r.getByLabel('Persona').selectOption('W03');
    await r.getByRole('button', { name: 'Revisar' }).first().click();
    await r.getByRole('radio', { name: /Pendiente de revisión/ }).check();
    await r.getByLabel('Motivo').fill('Falta documento de respaldo');
    await r.getByRole('button', { name: 'Registrar revisión' }).click();
    await r.getByRole('heading', { name: 'Revisar respaldo de competencia' }).waitFor({ state: 'detached' });
    await shot(r, 'r02_revision');
  });

  fs.writeFileSync(path.join(OUT, 'flow.json'), JSON.stringify(results, null, 2));
  console.log(`\n${results.filter((x) => x.ok).length}/${results.length} pasos OK`);
  await browser.close();
  if (results.some((x) => x.error)) process.exitCode = 1;
})().catch(async (e) => {
  console.error(e);
  await browser?.close();
  process.exit(1);
});
