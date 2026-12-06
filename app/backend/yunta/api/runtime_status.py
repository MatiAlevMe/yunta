"""Capacidades del proceso sin invocar proveedores por cada lectura."""

from yunta.services import proof_challenges


def runtime_status(state) -> dict:
    settings = state.settings
    voice = getattr(state, "voice_capability_cached", None)
    channel = getattr(state, "channel_adapter", None)
    translator = getattr(state, "translator", None)
    llm = state.llm_client
    croma = state.croma_adapter
    return {
        "optimizer": "GOVERNED_DISPATCH" if settings.optimized_waves_enabled else "READ_ONLY",
        "recovery": "FIFO_COMPATIBLE",
        "what_if": "GOVERNED_APPLY" if settings.what_if_apply_enabled else "READ_ONLY",
        "llm": "CONFIGURED_UNVERIFIED" if llm.available() else "UNAVAILABLE",
        "croma": "CONFIGURED_UNVERIFIED" if croma and croma.available() else "UNAVAILABLE",
        "proof_challenges": {"available": proof_challenges.available(settings),
                             "required": settings.proof_challenge_required},
        "background_jobs": {
            "enabled": settings.background_jobs_enabled,
            "last_success_at": getattr(state, "jobs_last_success_at", None),
            "last_error_at": getattr(state, "jobs_last_error_at", None),
        },
        "voice": voice.model_dump(mode="json") if voice else None,
        "channel": channel.capability_report().model_dump(mode="json") if channel else None,
        "translation": translator.capability_report().model_dump(mode="json") if translator else None,
    }
