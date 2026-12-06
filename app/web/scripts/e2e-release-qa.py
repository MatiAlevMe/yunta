"""QA independiente en navegador real (Playwright + Edge) contra FastAPI + app/web/dist real.

Verifica:
1. Flujo Contratista: login -> dashboard operacional real + F15 separado -> crear trabajador ->
   convocar a W03 -> Trabajador acepta en su sesión real (recibo + QR Proof) ->
   Plan Smart Recovery -> Inteligencia (F05 + What-If + Economía) -> Confianza/Proof + QR SVG.
2. Offline real B-134 (Terreno): desconexión real (`set_offline(True)`), captura CHECKIN y CHECKOUT en
   IndexedDB v2 aislado, `page.reload()` SIN RED (Service Worker), persistencia verificada, reconexión
   (`set_offline(False)`), sincronización idempotente y logout seguro con purga de caché.
3. Flujo Trabajador + Offline Worker Reload B-134 + Enlace compartido público `/passport/s/{token}` sin sesión.
"""

from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[3]
WEB_DIST = REPO_ROOT / "app" / "web" / "dist"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_health(base_url: str, timeout_s: float = 25.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/api/ready", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.4)
    raise RuntimeError(f"Backend no respondió /api/ready en {timeout_s}s")


def main() -> int:
    if not (WEB_DIST / "index.html").is_file():
        print("ERROR: falta app/web/dist/index.html; ejecuta VITE_API_MODE=http npm run build primero.")
        return 1

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    tmpdir = Path(tempfile.mkdtemp(prefix="yunta-qa-pw-"))
    db_path = tmpdir / "demo.sqlite"

    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": f"{REPO_ROOT / 'app' / 'backend'};{REPO_ROOT / 'optimization'};{REPO_ROOT}",
            "DATABASE_PATH": str(db_path),
            "WEB_DIST": str(WEB_DIST),
            "DEMO_MODE": "true",
            "DEMO_SEED_IF_EMPTY": "true",
            "DEMO_ACCESS_CODE": "YUNTA-PLAYWRIGHT-QA-SECRET-2026",
            "DEMO_PASSWORD_CONTRATISTA": "DemoContratista2026!",
            "DEMO_PASSWORD_TRABAJADOR": "DemoTrabajador2026!",
            "DEMO_PASSWORD_TRABAJADOR2": "DemoTrabajador2_2026!",
            "DEMO_PASSWORD_TRABAJADOR3": "DemoTrabajador3_2026!",
            "DEMO_PASSWORD_TRABAJADOR4": "DemoTrabajador4_2026!",
            "DEMO_PASSWORD_REVISOR": "DemoRevisor2026!",
            "SESSION_COOKIE_SECURE": "false",
            "VERIFY_EGRESS": "false",
            "OPTIMIZED_WAVES_ENABLED": "false",
            "WHAT_IF_APPLY_ENABLED": "false",
            "LLM_ENABLED": "false",
        }
    )

    log_file = open(tmpdir / "uvicorn.log", "w", encoding="utf-8")
    server = subprocess.Popen(
        [
            "uv",
            "run",
            "--no-project",
            "--with-requirements",
            str(REPO_ROOT / "app" / "backend" / "requirements.txt"),
            "--with",
            "python-dotenv",
            "--with",
            "python-multipart",
            "uvicorn",
            "yunta.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        _wait_health(base_url)
        print(f"[QA] Backend + SPA operativo en {base_url}")

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()

            page_errors: list[str] = []
            server_5xx: list[str] = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("console", lambda msg: print(f"[BROWSER {msg.type}] {msg.text}") if msg.type == "error" else None)
            page.on(
                "response",
                lambda resp: server_5xx.append(f"{resp.status} {resp.url}")
                if resp.status >= 500
                else None,
            )

            # ---- 1. LOGIN CONTRATISTA + DASHBOARD OPERACIONAL REAL ----
            page.goto(base_url, wait_until="networkidle")
            page.get_by_label("Usuario").fill("contratista")
            page.get_by_label("Contraseña").fill("DemoContratista2026!")
            page.get_by_role("button", name="Entrar").click()
            page.get_by_text("Dashboard operacional en vivo").wait_for(timeout=15000)
            page.get_by_text("Simulación sintética F15 · No operacional").wait_for(timeout=10000)
            print("[QA] PASS 1: Login contratista + Dashboard operacional real + F15 separado")

            # Registrar trabajador real (POST /api/workers)
            page.get_by_role("button", name="Registrar trabajador").click()
            page.get_by_label("Alias sintético / operacional").fill("Trabajador PW11")
            page.get_by_role("button", name="Crear trabajador en backend").click()
            page.get_by_text("Trabajador PW11) registrado en el tenant").wait_for(timeout=10000)
            print("[QA] PASS 2: Creación real de trabajador (POST /api/workers)")

            # Convocar a W03 en Faena A
            page.get_by_label("Trabajador sintético").select_option("W03")
            page.get_by_role("button", name="Enviar oferta").click()
            page.get_by_text("Oferta enviada a W03").wait_for(timeout=10000)
            print("[QA] PASS 3: Convocatoria real enviada a W03")

            # Trabajador W03 acepta en su propia sesión independiente + verifica QR Proof
            w_ctx = browser.new_context(viewport={"width": 1280, "height": 900})
            w_page = w_ctx.new_page()
            w_page.on("pageerror", lambda err: page_errors.append(str(err)))
            w_page.goto(base_url, wait_until="networkidle")
            w_page.get_by_label("Usuario").fill("trabajador")
            w_page.get_by_label("Contraseña").fill("DemoTrabajador2026!")
            w_page.get_by_role("button", name="Entrar").click()
            w_page.get_by_role("button", name="Aceptar cupo").first.click()
            w_page.get_by_role("button", name="Confirmar aceptación").click()
            w_page.get_by_text("Cupo CONFIRMADO por el servidor").wait_for(timeout=10000)
            assert w_page.locator("svg[role='img']").count() >= 1, "QR SVG Proof no renderizado en WorkerView"
            print("[QA] PASS 4: Trabajador W03 acepta cupo + recibe recibo y QR SVG Proof")

            # Refrescar contratista para ver W03 CONFIRMADA + Plan Smart Recovery
            page.get_by_role("button", name="Actualizar lectura").click()
            page.get_by_role("button", name="Cancelar cupo").first.wait_for(timeout=15000)
            page.get_by_role("button", name="Ver plan Smart Recovery").click()
            page.get_by_text("Plan F07").wait_for(timeout=15000)
            print("[QA] PASS 5: Plan Smart Recovery F07 conectado")

            # Inteligencia: F05 + What-If + Economía F14
            page.get_by_role("tab", name="Inteligencia").click()
            page.get_by_role("button", name="Ejecutar solver F05").click()
            page.get_by_text("Propuesta YOE calculada").wait_for(timeout=30000)
            page.get_by_role("button", name="Diagnosticar + Simular + Economía").click()
            try:
                page.get_by_text("Jornadas esperadas:").wait_for(timeout=15000)
            except Exception:
                alerts = page.locator("[role='alert']").all_inner_texts()
                print(f"[QA DEBUG ALERTS] {alerts}")
                raise
            print("[QA] PASS 6: Inteligencia F05 + What-If + Economía F14")

            # Confianza / Yunta Proof + QR SVG
            page.get_by_role("tab", name="Confianza").click()
            page.get_by_role("button", name="Consultar Tarjeta de Confianza y Evidencia").click()
            page.get_by_text("has_global_score: false").wait_for(timeout=10000)
            assert page.locator("svg[role='img']").count() >= 1, "QR SVG no renderizado en TrustProofView"
            print("[QA] PASS 7: Tarjeta de Confianza + Yunta Proof QR SVG")

            # ---- 2. OFFLINE REAL B-134 (TERRENO) ----
            page.get_by_role("tab", name="Terreno (Offline)").click()
            page.get_by_text("Confirmados habilitados para captura de entrada").wait_for(timeout=10000)
            page.get_by_role("button", name="Registrar entrada").first.wait_for(timeout=10000)
            page.evaluate("async () => { if ('serviceWorker' in navigator) await navigator.serviceWorker.ready; }")
            time.sleep(0.5)

            # DESCONEXIÓN REAL DE RED
            context.set_offline(True)
            page.get_by_role("button", name="Registrar entrada").first.click()
            page.get_by_text("Entrada guardada en este dispositivo").wait_for(timeout=10000)
            page.get_by_role("button", name="Registrar salida").first.click()
            page.get_by_text("Salida guardada en este dispositivo").wait_for(timeout=10000)
            page.get_by_text("2 pendiente(s)").wait_for(timeout=10000)

            # RECARGA REAL SIN RED (B-134)
            page.reload(wait_until="domcontentloaded")
            page.get_by_text("Terreno (/terreno)").wait_for(timeout=15000)
            page.get_by_text("2 pendiente(s)").wait_for(timeout=10000)
            print("[QA] PASS 8 (B-134): Captura CHECKIN+CHECKOUT offline + page.reload() REAL sin red")

            # RECONEXIÓN Y SINCRONIZACIÓN IDEMPOTENTE
            context.set_offline(False)
            page.get_by_role("button", name="Sincronizar pendientes (2)").click()
            page.get_by_text("Sincronización terminada: 2 sincronizado(s)").wait_for(timeout=15000)
            print("[QA] PASS 9 (B-134): Reconexión + Sync idempotente CHECKIN -> CHECKOUT")

            # Logout seguro
            page.get_by_role("button", name="Salir").click()
            page.get_by_text("Sesión cerrada y caché local del usuario purgada").wait_for(timeout=10000)
            print("[QA] PASS 10: Logout seguro con purga de caché")

            # ---- 3. OFFLINE RELOAD EN VISTA TRABAJADOR + ENLACE COMPARTIDO SIN SESIÓN ----
            w_page.evaluate("async () => { if ('serviceWorker' in navigator) await navigator.serviceWorker.ready; }")
            time.sleep(0.5)
            w_ctx.set_offline(True)
            w_page.reload(wait_until="domcontentloaded")
            w_page.get_by_text("Vista del trabajador de temporada").wait_for(timeout=15000)
            w_page.get_by_text("Sin conexión: puedes leer tu último estado cargado").wait_for(timeout=10000)
            w_ctx.set_offline(False)
            print("[QA] PASS 11 (B-134): Vista Trabajador sobrevive recarga offline en solo lectura")

            # Pasaporte Laboral: compartir enlace y abrirlo SIN sesión en contexto incógnito
            w_page.get_by_role("tab", name="Pasaporte").click()
            w_page.get_by_text("Mi Pasaporte Laboral").wait_for(timeout=10000)
            w_page.get_by_role("button", name="Compartir").click()
            w_page.get_by_role("button", name="Crear enlace compartido").click()
            share_link = w_page.locator("a[href^='/passport/s/']").first
            share_link.wait_for(timeout=10000)
            href = share_link.get_attribute("href")
            assert href and href.startswith("/passport/s/"), f"Enlace inesperado: {href}"

            # Contexto totalmente anónimo (sin cookies ni sesión)
            anon_ctx = browser.new_context(viewport={"width": 1280, "height": 900})
            anon_page = anon_ctx.new_page()
            anon_page.goto(f"{base_url}{href}", wait_until="networkidle")
            anon_page.get_by_text("Pasaporte Laboral · Solo lectura").wait_for(timeout=10000)
            anon_page.get_by_text("Secciones autorizadas:").wait_for(timeout=10000)
            print(f"[QA] PASS 12: Ruta pública SPA {href} funciona sin sesión")

            # Revocar enlace -> contexto anónimo recibe estado no encontrado (404)
            w_page.get_by_role("button", name="Revocar enlace").first.click()
            time.sleep(0.6)
            anon_page.reload(wait_until="networkidle")
            anon_page.get_by_text("Enlace no encontrado o revocado").wait_for(timeout=10000)
            anon_ctx.close()
            w_ctx.close()
            print("[QA] PASS 13: Revocación de enlace compartido devuelve 404 en vista pública")

            browser.close()

            assert not page_errors, f"Errores JS en página: {page_errors}"
            assert not server_5xx, f"Respuestas 5xx en servidor: {server_5xx}"
            print("[QA] ALL 13 PLAYWRIGHT GATES PASSED (0 pageerrors, 0 5xx)")
            return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    sys.exit(main())
