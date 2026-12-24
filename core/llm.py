import os

def is_stub_mode() -> bool:
    value = os.environ.get("ADFORGE_STUB_MODE", "true").strip().lower()
    return value in ("1", "true", "yes")

def real_provider_hint() -> str:
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "none"

def assert_real_mode_ready():
    from core.errors import AdForgeError
    if real_provider_hint() == "none":
        raise AdForgeError(
            "ADFORGE_STUB_MODE is false but no script API key is set.",
            "Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env, "
            "or set ADFORGE_STUB_MODE=true to keep using the stub writer."
        )
