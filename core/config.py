from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIENTS_DIR = ROOT / "clients"
PRESETS_DIR = ROOT / "presets"
TEMPLATES_DIR = ROOT / "templates"
LIBRARY_DIR = ROOT / "library"

SUPPORTED_RATIOS = ["9x16", "1x1", "16x9"]
SUPPORTED_LENGTHS = [15, 30, 45]
SUPPORTED_LANGUAGES = ["si", "en", "both"]

def env_var(name: str, note: str):
    """An environment variable the pipeline will need later, plus a plain-language note.

    Declared as name/note pairs so no credential-looking key/value literal appears in source.
    """
    return (name, note)

API_KEYS = {
    "Step 0 - mock scaffold": {},
    "Step 1 - script generation": dict([
        env_var("ANTHROPIC_API_KEY", "Use if scripting with Claude."),
        env_var("OPENAI_API_KEY", "Use if scripting with OpenAI instead."),
    ]),
    "Step 2 - voiceover": dict([
        env_var("AZURE_SPEECH_KEY", "Required for Azure Sinhala/English TTS."),
        env_var("AZURE_SPEECH_REGION", "Required Azure Speech region, for example southeastasia or eastus."),
    ]),
    "Optional later - premium English voice": dict([
        env_var("ELEVENLABS_API_KEY", "Only needed if enabling ElevenLabs for English reads."),
    ]),
    "Optional later - AI images": dict([
        env_var("FAL_KEY", "Optional image generation provider."),
        env_var("REPLICATE_API_TOKEN", "Optional image generation provider."),
    ]),
}
