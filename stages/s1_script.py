from __future__ import annotations

import json
from pathlib import Path

import yaml

from core.cache import cache_path, stable_hash
from core.config import PRESETS_DIR, TEMPLATES_DIR
from core.cost import CostTracker
from core.errors import AdForgeError
from core.llm import assert_real_mode_ready, is_stub_mode
from core.manifest import write_manifest
from core.schema import Brand

# ---------------------------------------------------------------------------
# Stub copy banks
# ---------------------------------------------------------------------------

TONE_OPENERS: dict[str, dict[str, list[str]]] = {
    "luxury": {
        "en": [
            "Some things are not just bought.",
            "Crafted for those who notice details.",
            "This is not ordinary.",
            "Quality that speaks without words.",
            "For the ones who choose the best.",
        ],
        "si": [
            "සමහර දේවල් මිලදී ගන්නේ නෑ, ජීවත් වෙනවා.",
            "විස්තර දකින අයට විතරයි.",
            "මේක සාමාන්‍ය දෙයක් නෙවෙයි.",
            "වචන නැතිව කතා කරන තත්ත්වය.",
            "හොඳම දේ තෝරාගන්නවුන්ට.",
        ],
    },
    "energetic": {
        "en": [
            "Stop scrolling.",
            "You need to see this.",
            "This changes everything.",
            "Ready for something different?",
            "Don't look away.",
        ],
        "si": [
            "ස්ක්‍රෝල් කරන එක නවත්තන්න.",
            "මේක බලන්න ඕනේ.",
            "මේකෙන් හැමදේම වෙනස් වෙනවා.",
            "වෙනස් දෙයක් සඳහා සූදානම්ද?",
            "ඇස් හරවා ගන්න එපා.",
        ],
    },
    "friendly": {
        "en": [
            "Hey, this one's for you.",
            "Something good just arrived.",
            "You'll want to see this.",
            "We've been waiting to show you this.",
            "A little something that matters.",
        ],
        "si": [
            "මේක ඔයාටම.",
            "අලුත් දෙයක් ආවා.",
            "මේක බලන්නම ඕනේ.",
            "ඔයාට පෙන්නන්න බලාගෙන හිටියා.",
            "වැදගත් කුඩා දෙයක්.",
        ],
    },
    "urgent": {
        "en": [
            "This won't last.",
            "Offer ends soon.",
            "Don't miss this.",
            "Only a few left.",
            "Act now.",
        ],
        "si": [
            "මේක ඉක්මනින් ඉවරයි.",
            "දීමනාව ඉක්මනින් අවසන් වෙනවා.",
            "මේක මග හරින්න එපා.",
            "ටිකක් විතරයි ඉතිරිව තියෙන්නේ.",
            "දැන්ම කටයුතු කරන්න.",
        ],
    },
    "warm": {
        "en": [
            "Made with care, for you.",
            "Something worth sharing.",
            "A little joy, today.",
            "Because you deserve the best.",
            "Good things, made with love.",
        ],
        "si": [
            "ආදරයෙන් හදපු දෙයක්.",
            "බෙදාගන්න වටින දෙයක්.",
            "අද ටිකක් සතුටක්.",
            "හොඳම දේ ඔයාට ලැබෙන්නම ඕනේ.",
            "ආදරයෙන් හදපු හොඳ දේවල්.",
        ],
    },
    "trustworthy": {
        "en": [
            "Businesses trust this.",
            "Built to actually work.",
            "No guesswork, just results.",
            "Proven by thousands.",
            "The reliable choice.",
        ],
        "si": [
            "ව්‍යාපාර විශ්වාස කරන දෙයක්.",
            "වැඩ කරන විදියට හදපු එකක්.",
            "ප්‍රතිඵල විතරයි.",
            "දහස් ගණනකින් සනාථ කෙරුණු.",
            "විශ්වාසනීය තේරීම.",
        ],
    },
}

CTA_PHRASES: dict[str, dict[str, str]] = {
    "whatsapp": {"en": "Message us on WhatsApp", "si": "WhatsApp එකෙන් අමතන්න"},
    "website":  {"en": "Visit our website",       "si": "අපේ වෙබ් අඩවියට පිවිසෙන්න"},
    "phone":    {"en": "Call us now",             "si": "දැන්ම අමතන්න"},
    "address":  {"en": "Visit us today",          "si": "අදම අපව බලන්න එන්න"},
    "visit":    {"en": "Come see us",             "si": "අපව බලන්න එන්න"},
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_yaml(path: Path) -> dict:
    if not path.exists():
        raise AdForgeError(f"File not found: {path}", f"Check the path and rerun.")
    return yaml.safe_load(path.read_text(encoding="utf-8"))

def _split_body(total_body_seconds: int) -> tuple[int, int]:
    problem = max(1, round(total_body_seconds * 0.45))
    solution = max(1, total_body_seconds - problem)
    return problem, solution

# ---------------------------------------------------------------------------
# Stub script builder
# ---------------------------------------------------------------------------

def _build_hook_variants(brand: Brand, count: int = 5) -> list[dict]:
    bank = TONE_OPENERS.get(brand.tone, TONE_OPENERS["friendly"])
    en_pool = bank["en"]
    si_pool = bank["si"]
    variants = []
    for i in range(count):
        en = en_pool[i % len(en_pool)]
        si = si_pool[i % len(si_pool)]
        variants.append({
            "variant_id": i + 1,
            "text": {"en": en, "si": si},
        })
    return variants

def _build_scenes(brand: Brand, preset: dict, length: int, hook: dict) -> list[dict]:
    budgets = preset["timings"][length]
    problem_s, solution_s = _split_body(budgets["body"])

    offer_en = brand.offer or f"Special pricing on {brand.product}"
    offer_si = (
        brand.mock_note_si
        or f"{brand.product} සඳහා විශේෂ දීමනාවක්"
    )
    price_en = f" {brand.price}." if brand.price else "."
    price_si = f" මිල: {brand.price}." if brand.price else ""

    cta = CTA_PHRASES.get(brand.cta.type, CTA_PHRASES["whatsapp"])

    return [
        {
            "scene": "hook",
            "duration_s": budgets["hook"],
            "text": hook["text"],
        },
        {
            "scene": "problem",
            "duration_s": problem_s,
            "text": {
                "en": f"Finding the right {brand.product} shouldn't be hard.",
                "si": f"හරියට {brand.product} එකක් හොයාගන්න අමාරු වෙන්නේ නෑ.",
            },
        },
        {
            "scene": "solution",
            "duration_s": solution_s,
            "text": {
                "en": f"{brand.business_name} brings you {brand.product}, made simple.",
                "si": f"{brand.business_name} ඔයාට ගෙනෙනවා {brand.product} ලේසියෙන්.",
            },
        },
        {
            "scene": "offer",
            "duration_s": budgets["offer"],
            "text": {
                "en": f"{offer_en}{price_en}",
                "si": f"{offer_si}{price_si}",
            },
        },
        {
            "scene": "cta",
            "duration_s": budgets["cta"],
            "text": {
                "en": f"{cta['en']}: {brand.cta.value}",
                "si": f"{cta['si']}: {brand.cta.value}",
            },
        },
    ]

# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run_script_stage(
    brand: Brand,
    client_name: str,
    length: int,
    version_dir: Path,
) -> tuple[Path, bool]:
    if not is_stub_mode():
        assert_real_mode_ready()
        raise AdForgeError(
            "Real LLM script generation is not implemented yet.",
            "Set ADFORGE_STUB_MODE=true in .env to use the stub writer, "
            "or wait for Step 1b which wires the real API call."
        )

    preset_path = PRESETS_DIR / f"{brand.industry}.yaml"
    template_path = TEMPLATES_DIR / f"{brand.template}.yaml"

    preset = _load_yaml(preset_path)
    # Template is validated here; its content drives later stages.
    _load_yaml(template_path)

    # File contents, not just file names, are part of the cache identity: edited
    # preset timings or template transitions must invalidate a cached storyboard.
    preset_hash = stable_hash(preset_path.read_text(encoding="utf-8"))
    template_hash = stable_hash(template_path.read_text(encoding="utf-8"))

    cache_payload = {
        "stage": "script",
        "version": "1",
        "business_name": brand.business_name,
        "industry": brand.industry,
        "template": brand.template,
        "tone": brand.tone,
        "product": brand.product,
        "offer": brand.offer,
        "price": brand.price,
        "cta_type": brand.cta.type,
        "cta_value": brand.cta.value,
        "language": brand.language,
        "length": length,
        "mock_note_si": brand.mock_note_si,
        "preset_hash": preset_hash,
        "template_hash": template_hash,
        "stub_mode": True,
    }

    work_dir = version_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    storyboard_path = work_dir / "storyboard.json"
    cached_path = cache_path(
        version_dir.parent.parent, "script", cache_payload, "json"
    )

    cache_hit = cached_path.exists()
    if cache_hit:
        storyboard = json.loads(cached_path.read_text(encoding="utf-8"))
    else:
        hooks = _build_hook_variants(brand, count=5)
        selected = hooks[0]
        scenes = _build_scenes(brand, preset, length, selected)

        storyboard = {
            "client": client_name,
            "length_seconds": length,
            "language": brand.language,
            "industry": brand.industry,
            "template": brand.template,
            "tone": brand.tone,
            "hooks": hooks,
            "selected_hook_variant": selected["variant_id"],
            "scenes": scenes,
            "cache_key_hash": stable_hash(cache_payload),
            "generated_by": "stub_writer",
        }
        cached_path.write_text(
            json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    storyboard_path.write_text(
        json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    cost = CostTracker()
    cost.add(
        stage="script",
        provider="local_stub",
        units=1,
        unit_name="script_generation",
        unit_cost_usd=0.0,
        note="cache_hit" if cache_hit else "generated",
    )
    cost.write(version_dir / "cost.json")

    write_manifest(version_dir / "manifest.json", {
        "client": client_name,
        "business_name": brand.business_name,
        "length_seconds": length,
        "language": brand.language,
        "industry": brand.industry,
        "template": brand.template,
        "mock": brand.mock,
        "stage": "step1_script",
        "status": "script_ready",
        "cache_hit": cache_hit,
        "hook_variants": len(storyboard["hooks"]),
        "outputs": {
            "storyboard": str(storyboard_path),
            "cost": str(version_dir / "cost.json"),
            "manifest": str(version_dir / "manifest.json"),
        },
    })

    return storyboard_path, cache_hit
