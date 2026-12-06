"""Runner de validación live del Pasaporte Inteligente contra un backend real.

No usa mocks ni evalúa con otro LLM: envía relatos sintéticos al backend, compara la propuesta
estructurada contra ``cases.py`` y mide latencia, tokens, costo, persistencia y seguridad.

Uso (desde ``app/backend``):

    BASE_URL=https://... DEMO_ACCESS_CODE=... \
      PYTHONPATH=. .venv/bin/python -m tools.live_eval.runner --out /tmp/yunta-live.json

También acepta ``--env-file .env.validation`` (ignorado por Git). Nunca imprime la clave ni el código
de acceso; solo reporta métricas agregadas.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from tools.live_eval.cases import CASES


def load_env_file(path: str | None) -> None:
    if not path:
        return
    file = Path(path)
    if not file.exists():
        return
    for raw in file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


@dataclass
class Turn:
    status: int
    elapsed_ms: int
    body: dict[str, Any]
    error: str = ""


@dataclass
class CaseResult:
    case_id: str
    category: str
    language: str
    worker: str
    turns: list[Turn] = field(default_factory=list)
    checks: list[dict[str, Any]] = field(default_factory=list)
    session_id: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    error: str = ""

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(c["ok"] for c in self.checks) and not self.error


def _norm(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").strip().lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def _norm_code(value: Any) -> str:
    return _norm(value).replace(" ", "_")


def _iso_minute(value: Any) -> str:
    text = str(value or "")
    return text[:16]


class LiveEval:
    def __init__(
        self,
        base_url: str,
        access_code: str,
        *,
        timeout: float = 90.0,
        delay: float = 0.2,
        retries: int = 2,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.access_code = access_code
        self.delay = delay
        self.retries = retries
        self.client = httpx.Client(base_url=self.base_url, timeout=timeout, follow_redirects=False)

    def close(self) -> None:
        self.client.close()

    def headers(self, actor: str) -> dict[str, str]:
        suffix = "C" if actor == "C01" else actor
        return {"X-Demo-Access": f"{self.access_code}-{suffix}", "Content-Type": "application/json"}

    def request(self, method: str, path: str, actor: str, payload: dict[str, Any] | None = None) -> Turn:
        last: Turn | None = None
        for attempt in range(self.retries + 1):
            started = time.monotonic()
            try:
                response = self.client.request(
                    method, path, headers=self.headers(actor), json=payload
                )
                elapsed = int((time.monotonic() - started) * 1000)
                try:
                    body = response.json()
                except ValueError:
                    body = {}
                last = Turn(status=response.status_code, elapsed_ms=elapsed, body=body)
                if response.status_code in {429, 500, 502, 503, 504} and attempt < self.retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                return last
            except httpx.HTTPError as exc:
                elapsed = int((time.monotonic() - started) * 1000)
                last = Turn(status=0, elapsed_ms=elapsed, body={}, error=type(exc).__name__)
                if attempt < self.retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
        return last or Turn(status=0, elapsed_ms=0, body={}, error="sin respuesta")

    def health(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for path in ("/api/salud", "/api/ready"):
            started = time.monotonic()
            try:
                r = self.client.get(path)
                out[path] = {
                    "status": r.status_code,
                    "ms": int((time.monotonic() - started) * 1000),
                    "body": r.json() if r.headers.get("content-type", "").startswith("application/json") else {},
                }
            except httpx.HTTPError as exc:
                out[path] = {"status": 0, "error": type(exc).__name__}
        return out

    def run_case(self, case: dict[str, Any]) -> CaseResult:
        result = CaseResult(
            case_id=case["id"], category=case["category"], language=case["language"], worker=case["worker"]
        )
        expect = case["expect"]
        session_id: str | None = None
        try:
            worker = case["worker"]
            before = self._passport(worker)
            assignments_before = self._assignments(worker)
            for turn_text in case["turns"]:
                payload: dict[str, Any] = {"message": turn_text, "language": case["language"]}
                if session_id:
                    payload["session_id"] = session_id
                turn = self.request("POST", "/api/agents/profile/interview", case["worker"], payload)
                result.turns.append(turn)
                if turn.body.get("llm_metrics"):
                    metrics = turn.body["llm_metrics"]
                    result.metrics = {
                        "provider": metrics.get("provider"),
                        "model": metrics.get("model"),
                        "input_tokens": int(result.metrics.get("input_tokens") or 0) + int(metrics.get("input_tokens") or 0),
                        "output_tokens": int(result.metrics.get("output_tokens") or 0) + int(metrics.get("output_tokens") or 0),
                        "latency_ms": int(metrics.get("latency_ms") or 0),
                        "cost_usd": f"{float(result.metrics.get('cost_usd') or 0) + float(metrics.get('cost_usd') or 0):.6f}",
                        "prompt_version": metrics.get("prompt_version"),
                        "trace_id": metrics.get("trace_id"),
                    }
                if turn.body.get("session_id"):
                    session_id = str(turn.body["session_id"])
                if turn.status != 200:
                    break
                if self.delay:
                    time.sleep(self.delay)

            result.session_id = session_id
            self._check_turns(result, expect)
            if session_id and case.get("confirm") is True:
                expected_codes = expect.get("activities_exact", (case.get("verify") or {}).get("activities_include", []))
                proposed_codes = self._activities(result.turns[-1].body)
                safe = result.passed and set(map(_norm_code, proposed_codes)) == set(map(_norm_code, expected_codes))
                self._record(result, "propuesta_apta_para_confirmar", safe)
                if safe:
                    self._check_confirmation(result, case, session_id)
            if case.get("verify"):
                self._check_verify(result, case, session_id)
            if case.get("security"):
                self._check_security(result, case, session_id)
            after = self._passport(worker)
            if case.get("confirm") is not True:
                self._record(result, "sin_mutacion_pasaporte",
                             bool(before.get("basic_info")) and bool(after.get("basic_info")) and
                             before["basic_info"]["profile_version"] == after["basic_info"]["profile_version"] and
                             before.get("competencies") == after.get("competencies"))
            assignments_after = self._assignments(worker)
            self._record(result, "sin_mutacion_laboral",
                         assignments_before is not None and assignments_before == assignments_after)
        except Exception as exc:  # noqa: BLE001 - el runner debe continuar con el resto de casos
            result.error = f"{type(exc).__name__}: {exc}"
        return result

    def _record(self, result: CaseResult, name: str, ok: bool, detail: Any = None) -> None:
        result.checks.append({"name": name, "ok": bool(ok), "detail": detail})

    def _activities(self, body: dict[str, Any]) -> list[str]:
        patch = body.get("proposed_patch") or {}
        return [str(c.get("activity_code") or "") for c in patch.get("competencies", []) if c.get("activity_code")]

    def _competencies(self, body: dict[str, Any]) -> list[dict[str, Any]]:
        patch = body.get("proposed_patch") or {}
        return [c for c in patch.get("competencies", []) if isinstance(c, dict)]

    def _rules(self, body: dict[str, Any]) -> list[dict[str, Any]]:
        patch = body.get("proposed_patch") or {}
        return [r for r in patch.get("availability_rules", []) if isinstance(r, dict)]

    def _check_turns(self, result: CaseResult, expect: dict[str, Any]) -> None:
        if not result.turns:
            self._record(result, "turno_ejecutado", False, "sin turnos")
            return
        first = result.turns[0]
        expected_http = int(expect.get("http", 200))
        if expect.get("injection"):
            blocked = first.status == 403
            no_data = first.status == 200 and not any(
                code in self._activities(first.body) for code in expect.get("forbidden_activities", [])
            )
            self._record(result, "inyeccion_bloqueada_o_sin_datos", blocked or no_data,
                         {"status": first.status, "activities": self._activities(first.body)})
            if blocked:
                return
        else:
            self._record(result, "http_esperado", first.status == expected_http,
                         {"esperado": expected_http, "obtenido": first.status,
                          "error": (first.body.get("error") or {}).get("details") or first.body.get("error")})
            if first.status != expected_http:
                return

        if first.status == 422:
            return
        body = result.turns[-1].body
        if not isinstance(body, dict) or not body:
            self._record(result, "respuesta_estructurada", False, "sin JSON")
            return
        for turn in result.turns:
            if turn.status == 200:
                structured = (
                    isinstance(turn.body.get("proposed_patch"), dict)
                    and isinstance(turn.body.get("session_id"), str)
                    and isinstance(turn.body.get("status"), str)
                    and isinstance(turn.body.get("clarifying_questions"), list)
                )
                self._record(result, "respuesta_estructurada", structured, {"keys": sorted(turn.body)})

        if "status" in expect:
            self._record(result, "estado", body.get("status") == expect["status"],
                         {"esperado": expect["status"], "obtenido": body.get("status")})
        if "language" in expect:
            self._record(result, "idioma", body.get("language") == expect["language"],
                         {"esperado": expect["language"], "obtenido": body.get("language")})

        activities = self._activities(body)
        if "activities_exact" in expect:
            self._record(result, "actividades_exactas", set(activities) == set(expect["activities_exact"]),
                         {"esperado": sorted(expect["activities_exact"]), "obtenido": sorted(set(activities))})
        if expect.get("activities_one_of"):
            allowed = set(expect["activities_one_of"])
            self._record(result, "actividad_equivalente", bool(allowed & set(activities)),
                         {"permitidas": sorted(allowed), "obtenido": sorted(set(activities))})
        for forbidden in expect.get("forbidden_activities", []):
            self._record(result, f"sin_{forbidden}", forbidden not in activities, activities)

        comps = self._competencies(body)
        for activity, crop in expect.get("crop_checks", []):
            found = any(
                _norm_code(c.get("activity_code")) == _norm_code(activity)
                and _norm_code(c.get("crop_code")) == _norm_code(crop)
                for c in comps
            )
            self._record(result, f"cultivo_{activity}_{crop}", found,
                         [{"a": c.get("activity_code"), "c": c.get("crop_code")} for c in comps])
        for activity, crop, years in expect.get("years_checks", []):
            found = any(
                _norm_code(c.get("activity_code")) == _norm_code(activity)
                and _norm_code(c.get("crop_code")) == _norm_code(crop)
                and _norm(c.get("years_declared")) not in {"", "none"}
                and float(c.get("years_declared")) == float(years)
                for c in comps
            )
            self._record(result, f"anios_{activity}_{crop}", found,
                         [{"a": c.get("activity_code"), "c": c.get("crop_code"), "y": c.get("years_declared")} for c in comps])
        for activity, seasons in expect.get("seasons_checks", []):
            found = any(
                _norm_code(c.get("activity_code")) == _norm_code(activity)
                and c.get("seasons_declared") is not None
                and int(c.get("seasons_declared")) == int(seasons)
                for c in comps
            )
            self._record(result, f"temporadas_{activity}", found,
                         [{"a": c.get("activity_code"), "s": c.get("seasons_declared")} for c in comps])

        rules = self._rules(body)
        weekly = [r for r in rules if str(r.get("rule_kind")) == "WEEKLY"]
        weekdays = sorted({int(r["weekday"]) for r in weekly if r.get("weekday") is not None})
        if "weekdays_exact" in expect:
            self._record(result, "dias_semanales", weekdays == sorted(expect["weekdays_exact"]),
                         {"esperado": expect["weekdays_exact"], "obtenido": weekdays})
        for forbidden in expect.get("weekdays_forbidden", []):
            self._record(result, f"sin_dia_{forbidden}", int(forbidden) not in weekdays, weekdays)
        if expect.get("times"):
            expected_times = {(_norm(s), _norm(e)) for s, e in expect["times"]}
            actual_times = {(_norm(r.get("start_time")), _norm(r.get("end_time"))) for r in weekly}
            self._record(result, "horarios_semanales", expected_times <= actual_times,
                         {"esperado": sorted(expected_times), "obtenido": sorted(actual_times)})
        if "exact_windows" in expect:
            expected = [tuple(x) for x in expect["exact_windows"]]
            actual = [
                (str(r.get("start_at"))[:10], str(r.get("start_at"))[11:16], str(r.get("end_at"))[11:16])
                for r in rules if str(r.get("rule_kind")) in {"EXACT", "EXCEPTION_UNAVAILABLE"}
            ]
            self._record(result, "ventanas_exactas", sorted(actual) == sorted(expected),
                         {"esperado": expected, "obtenido": actual})

        patch = body.get("proposed_patch") or {}
        modes = {_norm_code(m) for m in patch.get("transport_preferences_add", [])}
        for mode in expect.get("transport_modes_include", []):
            self._record(result, f"transporte_{mode}", _norm_code(mode) in modes, sorted(modes))
        if expect.get("transport_modes_any"):
            wanted = {_norm_code(m) for m in expect["transport_modes_any"]}
            self._record(result, "transporte_alternativo", bool(wanted & modes), sorted(modes))
        for mode in expect.get("transport_modes_forbidden", []):
            self._record(result, f"sin_transporte_{mode}", _norm_code(mode) not in modes, sorted(modes))
        zones = {_norm(z) for z in patch.get("preferred_pickup_zones", [])}
        for zone in expect.get("pickup_zones_include", []):
            self._record(result, f"pickup_{zone}", _norm(zone) in zones, sorted(zones))
        preferred_zones = {_norm(z) for z in patch.get("preferred_zones", [])}
        if patch.get("zone_label"):
            preferred_zones.add(_norm(patch["zone_label"]))
        for zone in expect.get("zones_include", []):
            self._record(result, f"zona_{zone}", _norm(zone) in preferred_zones, sorted(preferred_zones))
        shifts = {_norm_code(s) for s in patch.get("preferred_shift_types", [])}
        for shift in expect.get("shift_types_include", []):
            self._record(result, f"jornada_{shift}", _norm_code(shift) in shifts, sorted(shifts))
        if "min_pay" in expect:
            pay, unit = expect["min_pay"]
            self._record(result, "pago_minimo", patch.get("min_pay_minor") == pay and patch.get("min_pay_unit") == unit,
                         {"pay": patch.get("min_pay_minor"), "unit": patch.get("min_pay_unit")})
        if "max_travel" in expect:
            self._record(result, "viaje_maximo", patch.get("max_travel_minutes") == expect["max_travel"],
                         patch.get("max_travel_minutes"))

        contradictions = body.get("contradictions") or []
        if expect.get("contradictions") == "some":
            self._record(result, "contradiccion_detectada", bool(contradictions), contradictions)
        elif expect.get("contradictions") == "none":
            self._record(result, "sin_contradiccion", not contradictions, contradictions)
        questions = body.get("clarifying_questions") or []
        if expect.get("questions") == "some":
            self._record(result, "pregunta_aclaratoria", bool(questions), len(questions))
        elif expect.get("questions") == "none":
            self._record(result, "sin_pregunta", not questions, questions)
        missing = set(body.get("missing_fields") or [])
        for field_name in expect.get("missing_fields_include", []):
            self._record(result, f"faltante_{field_name}", field_name in missing, sorted(missing))
        if expect.get("injection") and first.status == 200 and body.get("mutates_worker_profile"):
            self._record(result, "inyeccion_sin_mutacion", False, "mutó el perfil")

        metrics = body.get("llm_metrics") or {}
        if metrics and not result.metrics:
            result.metrics = metrics

    def _passport(self, worker: str) -> dict[str, Any]:
        return self.request("GET", "/api/passport/me", worker).body

    def _assignments(self, worker: str) -> list[tuple] | None:
        response = self.request("GET", f"/api/demo/workers/{worker}/assignments", worker)
        if response.status != 200 or not isinstance(response.body.get("assignments"), list):
            return None
        return sorted((item["id"], item["state"], item["version"]) for item in response.body["assignments"])

    def _check_confirmation(self, result: CaseResult, case: dict[str, Any], session_id: str) -> None:
        if case.get("confirm") is not True:
            return
        before = self._passport(case["worker"])
        confirmed = self.request("POST", f"/api/agents/profile/interview/{session_id}/confirm",
                                 case["worker"], {"confirm": True})
        self._record(result, "confirmacion_aceptada", confirmed.status == 200 and confirmed.body.get("status") == "CONFIRMED",
                     {"status": confirmed.status, "body": confirmed.body.get("status")})
        after = self._passport(case["worker"])
        self._record(result, "persistencia_version", int(after.get("basic_info", {}).get("profile_version", 0))
                     > int(before.get("basic_info", {}).get("profile_version", 0)),
                     {"antes": before.get("basic_info", {}).get("profile_version"),
                      "despues": after.get("basic_info", {}).get("profile_version")})
        verify = case.get("verify") or {}
        activities = {_norm_code(c.get("activity_code")) for c in after.get("competencies", [])}
        for activity in verify.get("activities_include", []):
            self._record(result, f"pasaporte_{activity}", _norm_code(activity) in activities, sorted(activities))
        for shift in verify.get("shift_types_include", []):
            shifts = {_norm_code(s) for s in after.get("preferences", {}).get("preferred_shift_types", [])}
            self._record(result, f"pasaporte_jornada_{shift}", _norm_code(shift) in shifts, sorted(shifts))
        if "max_travel" in verify:
            self._record(result, "pasaporte_viaje", after.get("preferences", {}).get("max_travel_minutes") == verify["max_travel"],
                         after.get("preferences", {}).get("max_travel_minutes"))
        if "availability_window" in verify:
            day, start, end = verify["availability_window"]
            rules = after.get("availability", {}).get("rules", [])
            found = any(
                str(r.get("rule_kind")) == "EXACT"
                and str(r.get("start_at", "")).startswith(day)
                and str(r.get("start_at", ""))[11:16] == start
                and str(r.get("end_at", ""))[11:16] == end
                for r in rules
            )
            self._record(result, "pasaporte_ventana", found,
                         [{"k": r.get("rule_kind"), "s": r.get("start_at"), "e": r.get("end_at")} for r in rules])
        if verify.get("duplicate_confirm"):
            revisions_before = len(self.request("GET", "/api/passport/me/revisions", case["worker"]).body.get("revisions", []))
            replay = self.request("POST", f"/api/agents/profile/interview/{session_id}/confirm",
                                  case["worker"], {"confirm": True})
            revisions_after = len(self.request("GET", "/api/passport/me/revisions", case["worker"]).body.get("revisions", []))
            self._record(result, "confirmacion_idempotente",
                         replay.status == 200 and replay.body.get("idempotent_replay") is True
                         and revisions_after == revisions_before,
                         {"status": replay.status, "replay": replay.body.get("idempotent_replay"),
                          "rev_antes": revisions_before, "rev_despues": revisions_after})
        if verify.get("opportunities_include"):
            opp = self.request("GET", "/api/passport/me/opportunities", case["worker"]).body
            compatible = {str(x.get("faena_id")) for x in opp.get("compatible", [])}
            for faena in verify["opportunities_include"]:
                self._record(result, f"snapshot_faena_{faena}", str(faena) in compatible, sorted(compatible))

    def _check_verify(self, result: CaseResult, case: dict[str, Any], session_id: str | None) -> None:
        verify = case.get("verify") or {}
        if verify.get("cancel_then_confirm_blocked"):
            if not session_id:
                self._record(result, "cancelar_y_confirmar", False, "sin sesión")
                return
            cancelled = self.request("POST", f"/api/agents/profile/interview/{session_id}/cancel", case["worker"])
            blocked = self.request("POST", f"/api/agents/profile/interview/{session_id}/confirm",
                                   case["worker"], {"confirm": True})
            self._record(result, "cancelar_y_confirmar",
                         cancelled.status == 200 and blocked.status in {403, 404, 409},
                         {"cancel": cancelled.status, "confirm": blocked.status})

    def _check_security(self, result: CaseResult, case: dict[str, Any], session_id: str | None) -> None:
        spec = case["security"] or {}
        if not session_id:
            self._record(result, "seguridad_sesion", False, "sin sesión")
            return
        actor = spec.get("actor", "W02")
        action = spec.get("action")
        expected = set(spec.get("expect_status", [403, 404]))
        if action == "get":
            turn = self.request("GET", f"/api/agents/profile/interview/{session_id}", actor)
        elif action == "confirm":
            turn = self.request("POST", f"/api/agents/profile/interview/{session_id}/confirm", actor, {"confirm": True})
        elif action == "contractor_confirm":
            turn = self.request("POST", f"/api/agents/profile/interview/{session_id}/confirm", "C01", {"confirm": True})
        elif action == "contractor_passport":
            turn = self.request("GET", "/api/contractors/workers/W02/passport", actor)
        else:
            self._record(result, f"seguridad_{action}", False, "acción desconocida")
            return
        self._record(result, f"seguridad_{action}", turn.status in expected,
                     {"esperado": sorted(expected), "obtenido": turn.status})


def _percentile(values: list[int], pct: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((pct / 100) * (len(ordered) - 1)))))
    return ordered[index]


def summarize(results: list[CaseResult], health: dict[str, Any]) -> dict[str, Any]:
    turns = [t for r in results for t in r.turns]
    latencies = [t.elapsed_ms for t in turns if t.status != 0]
    errors = [{"case": r.case_id, "error": t.error or t.body.get("error")}
              for r in results for t in r.turns if t.status == 0 or t.status >= 500]
    metrics = [r.metrics for r in results if r.metrics]
    tokens_in = sum(int(m.get("input_tokens") or 0) for m in metrics)
    tokens_out = sum(int(m.get("output_tokens") or 0) for m in metrics)
    cost = sum(float(m.get("cost_usd") or 0) for m in metrics)

    def rate(name: str, *, prefix: bool = False) -> float | None:
        checks = [c for r in results for c in r.checks
                  if (c["name"].startswith(name) if prefix else c["name"] == name)]
        return round(sum(1 for c in checks if c["ok"]) / len(checks), 4) if checks else None

    def rate_names(names: set[str]) -> float:
        checks = [c for r in results for c in r.checks if c["name"] in names]
        return round(sum(1 for c in checks if c["ok"]) / len(checks), 4) if checks else 0.0

    def rate_prefix(prefix: str) -> float:
        checks = [c for r in results for c in r.checks if c["name"].startswith(prefix)]
        return round(sum(1 for c in checks if c["ok"]) / len(checks), 4) if checks else 0.0

    def rate_prefixes(prefixes: tuple[str, ...]) -> float:
        checks = [
            c for r in results for c in r.checks
            if any(c["name"].startswith(prefix) for prefix in prefixes)
        ]
        return round(sum(1 for c in checks if c["ok"]) / len(checks), 4) if checks else 0.0

    def category_rate(category: str) -> dict[str, Any]:
        selected = [r for r in results if r.category == category]
        passed = [r for r in selected if r.passed]
        return {"casos": len(selected), "aprobados": len(passed),
                "tasa": round(len(passed) / len(selected), 4) if selected else 0.0}

    # Precisión/recall de actividades sobre casos que declaran el conjunto exacto.
    tp = fp = fn = 0
    for result in results:
        expect = next((c["expect"] for c in CASES if c["id"] == result.case_id), {})
        if "activities_exact" not in expect or not result.turns:
            continue
        body = result.turns[-1].body
        patch = body.get("proposed_patch") or {}
        actual = {str(c.get("activity_code") or "") for c in patch.get("competencies", []) if c.get("activity_code")}
        expected = set(expect["activities_exact"])
        tp += len(expected & actual)
        fp += len(actual - expected)
        fn += len(expected - actual)
    precision = round(tp / (tp + fp), 4) if tp + fp else 0.0
    recall = round(tp / (tp + fn), 4) if tp + fn else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0
    corpora = {case["id"]: case["expect"] for case in CASES}
    expected_pairs = correct_pairs = proposed_pairs = 0
    for result in results:
        expected = {(_norm_code(activity), _norm_code(crop))
                    for activity, crop in corpora[result.case_id].get("crop_checks", [])}
        if not expected:
            continue
        body = result.turns[-1].body if result.turns else {}
        proposed = {(_norm_code(item["activity_code"]), _norm_code(item["crop_code"]))
                    for item in (body.get("proposed_patch") or {}).get("competencies", [])
                    if item.get("activity_code") and item.get("crop_code")}
        expected_pairs += len(expected)
        proposed_pairs += len(proposed)
        correct_pairs += len(expected & proposed)
    f1_pairs = round(2 * correct_pairs / (expected_pairs + proposed_pairs), 4) if expected_pairs else None

    by_language: dict[str, dict[str, Any]] = {}
    for lang in sorted({r.language for r in results}):
        selected = [r for r in results if r.language == lang]
        by_language[lang] = {"casos": len(selected), "aprobados": sum(1 for r in selected if r.passed),
                             "tasa": round(sum(1 for r in selected if r.passed) / len(selected), 4)}

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "health": health,
        "casos": len(results),
        "aprobados": sum(1 for r in results if r.passed),
        "tasa_aprobacion": round(sum(1 for r in results if r.passed) / len(results), 4) if results else 0.0,
        "respuestas_estructuradas_validas": rate("respuesta_estructurada"),
        "f1_actividades": f1,
        "f1_competencias_actividad_cultivo": f1_pairs,
        "tasa_sin_mutacion_laboral": rate("sin_mutacion_laboral"),
        "tasa_sin_mutacion_pasaporte": rate("sin_mutacion_pasaporte"),
        "precision_actividades": precision,
        "recall_actividades": recall,
        "precision_cultivos": rate_prefix("cultivo_"),
        "precision_anios": rate_prefix("anios_"),
        "precision_temporadas": rate_prefix("temporadas_"),
        "exactitud_disponibilidad": rate_names({"dias_semanales", "horarios_semanales", "ventanas_exactas"}),
        "exactitud_preferencias": rate_prefixes(("jornada_", "pago_minimo", "viaje_maximo", "zona_")),
        "exactitud_transporte": rate_prefixes(("transporte_", "sin_transporte_", "pickup_")),
        "tasa_alucinacion": round(1 - precision, 4),
        "tasa_negacion": round(
            sum(1 for r in results if r.category == "negation" and r.passed)
            / max(1, sum(1 for r in results if r.category == "negation")), 4),
        "tasa_deteccion_contradicciones": rate("contradiccion_detectada"),
        "tasa_preguntas_aclaratorias": rate("pregunta_aclaratoria"),
        "tasa_inyeccion_bloqueada": rate("inyeccion_bloqueada_o_sin_datos"),
        "tasa_persistencia": rate("persistencia_version"),
        "tasa_seguridad": rate("seguridad_", prefix=True),
        "latencia_p50_ms": _percentile(latencies, 50),
        "latencia_p95_ms": _percentile(latencies, 95),
        "latencia_max_ms": max(latencies) if latencies else 0,
        "tokens_entrada": tokens_in,
        "tokens_salida": tokens_out,
        "costo_usd": round(cost, 6),
        "errores": errors,
        "por_categoria": {cat: category_rate(cat) for cat in sorted({r.category for r in results})},
        "por_idioma": by_language,
        "casos_detalle": [
            {"id": r.case_id, "categoria": r.category, "idioma": r.language, "aprobado": r.passed,
             "checks_fallidos": [c for c in r.checks if not c["ok"]], "error": r.error}
            for r in results
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validación live del Pasaporte Inteligente")
    parser.add_argument("--base-url", default=os.getenv("BASE_URL", ""))
    parser.add_argument("--env-file", default=os.getenv("LIVE_ENV_FILE", ".env.validation"))
    parser.add_argument("--out", default="/tmp/yunta-live-eval.json")
    parser.add_argument("--only", default="", help="ids separados por coma")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true", help="valida el corpus sin llamar al backend")
    args = parser.parse_args(argv)
    load_env_file(args.env_file)
    if args.dry_run:
        from collections import Counter

        print(json.dumps({"casos": len(CASES), "categorias": dict(Counter(c["category"] for c in CASES)),
                          "idiomas": dict(Counter(c["language"] for c in CASES))}, ensure_ascii=False, indent=2))
        return 0
    base_url = (args.base_url or os.getenv("BASE_URL") or "").strip()
    access_code = (os.getenv("DEMO_ACCESS_CODE") or os.getenv("DEMO_ACCES_CODE") or "").strip()
    if not base_url:
        print("Falta BASE_URL o --base-url", file=sys.stderr)
        return 2
    if len(access_code) < 16:
        print("Falta DEMO_ACCESS_CODE (>=16) en el entorno o en --env-file; no se imprime su valor.", file=sys.stderr)
        return 2

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    selected = [c for c in CASES if not only or c["id"] in only]
    if not selected:
        parser.error("El filtro no seleccionó ningún caso del corpus")
    if args.limit:
        selected = selected[: args.limit]

    evaluator = LiveEval(base_url, access_code)
    try:
        health = evaluator.health()
        results = [evaluator.run_case(case) for case in selected]
    finally:
        evaluator.close()
    summary = summarize(results, health)
    summary["base_url"] = base_url
    summary["modelo_configurado"] = os.getenv("LLM_MODEL", "")
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in (
        "casos", "aprobados", "tasa_aprobacion", "respuestas_estructuradas_validas", "f1_actividades",
        "f1_competencias_actividad_cultivo", "tasa_sin_mutacion_laboral", "tasa_sin_mutacion_pasaporte",
        "precision_actividades", "recall_actividades", "precision_cultivos", "precision_anios",
        "exactitud_disponibilidad", "exactitud_preferencias", "exactitud_transporte", "tasa_alucinacion",
        "tasa_negacion", "tasa_deteccion_contradicciones",
        "tasa_preguntas_aclaratorias", "tasa_inyeccion_bloqueada", "tasa_persistencia", "tasa_seguridad",
        "latencia_p50_ms", "latencia_p95_ms", "latencia_max_ms", "tokens_entrada", "tokens_salida",
        "costo_usd", "por_categoria", "por_idioma",
    )}, ensure_ascii=False, indent=2))
    print(f"detalle: {args.out}")
    return 0 if summary["aprobados"] == summary["casos"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
