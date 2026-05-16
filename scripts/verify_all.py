#!/usr/bin/env python3
"""Run live API verification for Module A, B, and LMS/nudge."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8010"

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{BASE}{path}", timeout=10) as r:
        return json.loads(r.read().decode())


def post(path: str, body: dict) -> tuple[int, dict]:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode()) if e.fp else {"error": str(e)}


def main() -> int:
    print(f"Verifying Dhwani API at {BASE}\n")

    # Identify app
    try:
        health = get("/health")
    except Exception as e:
        check("Server reachable", False, str(e))
        return 1

    is_dhwani = health.get("status") == "ok" and "version" in health
    check("Correct app (TAP Voice Agent)", is_dhwani, json.dumps(health)[:120])
    if not is_dhwani:
        return 1

    check("Module A — voice_provider in health", "voice_provider" in health.get("checks", {}))
    check(
        "Module A — lms_adapter in health",
        health["checks"].get("lms_adapter") in ("mock", "live"),
    )

    # Module B — language
    _, hi = post("/api/v1/language/detect", {"text": "नमस्ते मुझे मदद चाहिए"})
    check("Module B — Hindi detect", hi.get("language") == "hi", hi.get("language", ""))

    _, mr = post("/api/v1/language/detect", {"text": "मला शाळेत जायचे आहे"})
    check("Module B — Marathi detect", mr.get("language") == "mr", mr.get("language", ""))

    _, pa = post("/api/v1/language/detect", {"text": "ਮੈਨੂੰ ਸਕੂਲ ਜਾਣਾ ਹੈ"})
    check("Module B — Punjabi detect", pa.get("language") == "pa", pa.get("language", ""))

    # Module C / PR10 — nudge + LMS
    ctx = get("/api/v1/nudge/learner_003/context")
    check("LMS — learner context", ctx.get("learner_id") == "learner_003")

    plan = get("/api/v1/nudge/learner_003/plan")
    check("Nudge — should_nudge inactive learner", plan.get("should_nudge") is True)

    voice = get("/api/v1/nudge/learner_003/voice-plan")
    script = voice.get("voice_script", {})
    check(
        "Module B — multilingual voice script",
        all(script.get(k) for k in ("hi", "mr", "pa")),
    )

    # Module A — webhooks
    code, wh = post(
        "/api/v1/webhooks/voice",
        {
            "provider": "vapi",
            "event_type": "transcript",
            "call_id": "verify-001",
            "learner_id": "learner_001",
            "transcript": "नमस्ते",
            "language_hint": "hi-IN",
        },
    )
    check("Module A — voice webhook 202", code == 202, str(code))
    check("Module A — voice webhook accepted", wh.get("status") == "accepted")

    code2, wa = post(
        "/api/v1/webhooks/whatsapp",
        {"object": "whatsapp_business_account", "entry": []},
    )
    check("Module A — WhatsApp webhook", code2 == 200 and wa.get("status") == "accepted")

    # Dashboard
    dash = get("/api/v1/dashboard/overview")
    check("Dashboard overview", len(dash.get("live_calls", [])) >= 3)
    check("Dashboard KPIs", dash.get("kpis", {}).get("calls_today", 0) > 0)

    learners = get("/api/v1/dashboard/learners")
    check("Dashboard learners", len(learners) == 3)

    failed = [r for r in results if not r[1]]
    print(f"\n{'=' * 50}")
    print(f"Total: {len(results)} | Passed: {len(results) - len(failed)} | Failed: {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
