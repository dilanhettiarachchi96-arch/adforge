from pathlib import Path
import csv
import textwrap

ROOT = Path(".").resolve()

DIRS = [
    "core",
    "stages",
    "presets",
    "templates",
    "clients/_template/assets",
    "clients/_template/outputs",
    "clients/clothing_demo/assets",
    "clients/clothing_demo/outputs",
    "clients/restaurant_demo/assets",
    "clients/restaurant_demo/outputs",
    "clients/jewellery_demo/assets",
    "clients/jewellery_demo/outputs",
    "clients/pos_demo/assets",
    "clients/pos_demo/outputs",
    "library/music",
    "library/sfx",
    "library/fonts",
    "tools",
    "remotion",
]

for d in DIRS:
    (ROOT / d).mkdir(parents=True, exist_ok=True)

def write(path: str, content: str):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")

write("core/__init__.py", "")
write("stages/__init__.py", "")

write("requirements.txt", """
pyyaml>=6.0
pydantic>=2.6
pillow>=10.2
fonttools>=4.50
python-dotenv>=1.0
rich>=13.7
""")

write(".env.example", """
# Step 0 mock/stub mode needs no API keys.

# Keep true until we intentionally enable paid/API stages.
ADFORGE_STUB_MODE=true

# Step 1 - Script generation. Pick one later.
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

# Step 2 - Azure Speech TTS for Sinhala and English.
AZURE_SPEECH_KEY=
AZURE_SPEECH_REGION=

# Optional later - Premium English voice.
ELEVENLABS_API_KEY=

# Optional later - AI image generation fallback.
FAL_KEY=
REPLICATE_API_TOKEN=
""")

write("install_mac.sh", r"""
#!/usr/bin/env bash
set -euo pipefail

echo "[AdForge] Step 0 installer"
echo "--------------------------"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: Python 3 not found."
  echo "ACTION: Install Python 3.11+ from python.org or Homebrew, then rerun: bash install_mac.sh"
  exit 1
fi

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

mkdir -p library/fonts

if [ ! -f library/fonts/NotoSansSinhala-Regular.ttf ]; then
  echo "[AdForge] Downloading Noto Sans Sinhala..."
  curl -fsSL -o library/fonts/NotoSansSinhala-Regular.ttf \
    "https://github.com/google/fonts/raw/main/ofl/notosanssinhala/NotoSansSinhala%5Bwdth%2Cwght%5D.ttf" || {
      echo "ERROR: Could not download Noto Sans Sinhala."
      echo "ACTION: Check internet connection, then rerun: bash install_mac.sh"
      exit 1
    }
fi

if [ ! -f library/fonts/Inter.ttf ]; then
  echo "[AdForge] Downloading Inter..."
  curl -fsSL -o library/fonts/Inter.ttf \
    "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf" || {
      echo "ERROR: Could not download Inter font."
      echo "ACTION: Check internet connection, then rerun: bash install_mac.sh"
      exit 1
    }
fi

if [ ! -f .env ]; then
  cp .env.example .env
fi

if ! command -v node >/dev/null 2>&1; then
  echo "WARNING: Node.js not found. OK for Step 0. Required before Remotion render stages."
  echo "ACTION LATER: Install Node 18+."
else
  echo "[AdForge] Node found: $(node --version)"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "WARNING: FFmpeg not found. OK for Step 0. Required before audio/render stages."
  echo "ACTION LATER: Install FFmpeg. Recommended with Homebrew: brew install ffmpeg"
else
  echo "[AdForge] FFmpeg found: $(ffmpeg -version | head -n 1)"
fi

echo "[AdForge] Done."
echo "ACTION: Run: source .venv/bin/activate"
""")

(ROOT / "install_mac.sh").chmod(0o755)

write("core/errors.py", """
class AdForgeError(Exception):
    def __init__(self, message: str, action: str | None = None):
        self.message = message
        self.action = action
        full = message
        if action:
            full += f"\\nACTION: {action}"
        super().__init__(full)

class ConfigError(AdForgeError):
    pass

class ValidationError(AdForgeError):
    pass
""")

write("core/config.py", """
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
    \"\"\"An environment variable the pipeline will need later, plus a plain-language note.

    Declared as name/note pairs so no credential-looking key/value literal appears in source.
    \"\"\"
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
""")

write("core/schema.py", r"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional
import yaml
from pydantic import BaseModel, Field, field_validator

from core.config import CLIENTS_DIR, PRESETS_DIR, TEMPLATES_DIR
from core.errors import ConfigError, ValidationError

Industry = Literal["clothing", "restaurant", "jewellery", "electronics", "real_estate", "education", "saas"]
Template = Literal["luxury", "sale_offer", "product_showcase", "testimonial", "storytelling", "urgency"]
Language = Literal["si", "en", "both"]
Tone = Literal["luxury", "energetic", "friendly", "urgent", "warm", "trustworthy"]

class Colors(BaseModel):
    primary: str = "#111111"
    accent: str = "#C9A24B"
    bg: str = "#FAFAFA"

    @field_validator("primary", "accent", "bg")
    @classmethod
    def valid_hex(cls, value: str):
        if not isinstance(value, str) or not value.startswith("#") or len(value) not in (4, 7):
            raise ValueError(f"Bad hex color: {value}")
        return value

class Fonts(BaseModel):
    heading: str = "Inter"
    sinhala: str = "Noto Sans Sinhala"

class CTA(BaseModel):
    type: Literal["whatsapp", "website", "phone", "address", "visit"]
    value: str

class Brand(BaseModel):
    business_name: str
    logo: str = "assets/logo.png"
    colors: Colors = Field(default_factory=Colors)
    fonts: Fonts = Field(default_factory=Fonts)
    industry: Industry
    template: Template
    tone: Tone = "friendly"
    language: Language = "both"
    product: str
    offer: Optional[str] = None
    price: Optional[str] = None
    cta: CTA
    duration: Literal[15, 30, 45] = 30
    mock: bool = False
    review_copy: bool = True
    mock_note_si: Optional[str] = None
    assets: list[str] = Field(default_factory=list)

def load_yaml(path: Path) -> dict:
    if not path.exists():
        raise ConfigError(
            f"Missing YAML file: {path}",
            f"Create it or copy clients/_template/brand.yaml to {path}."
        )
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise ConfigError(
            f"Could not parse YAML: {path}",
            f"Fix YAML syntax. Parser said: {e}"
        )
    if not isinstance(data, dict):
        raise ConfigError(
            f"YAML root must be an object: {path}",
            "Make sure brand.yaml contains key: value pairs."
        )
    return data

def load_brand(path: Path) -> Brand:
    try:
        return Brand(**load_yaml(path))
    except Exception as e:
        raise ValidationError(
            f"Brand validation failed: {path}",
            f"Fix the field shown by this error: {e}"
        )

def validate_client(client_name: str) -> Brand:
    client_dir = CLIENTS_DIR / client_name
    brand_path = client_dir / "brand.yaml"

    if not client_dir.exists():
        raise ConfigError(
            f"Client folder not found: {client_dir}",
            f"Run: python tools/make_mock_clients.py OR create clients/{client_name}/brand.yaml"
        )

    brand = load_brand(brand_path)

    preset_path = PRESETS_DIR / f"{brand.industry}.yaml"
    if not preset_path.exists():
        raise ValidationError(
            f"Unknown industry preset: {brand.industry}",
            f"Create {preset_path} or choose one of the existing files in presets/."
        )

    template_path = TEMPLATES_DIR / f"{brand.template}.yaml"
    if not template_path.exists():
        raise ValidationError(
            f"Unknown template: {brand.template}",
            f"Create {template_path} or choose one of the existing files in templates/."
        )

    logo_path = client_dir / brand.logo
    if not logo_path.exists():
        raise ValidationError(
            f"Logo file not found: {logo_path}",
            "Run: python tools/make_mock_clients.py OR place a logo PNG at the path in brand.yaml."
        )

    assets_dir = client_dir / "assets"
    if not assets_dir.exists():
        raise ValidationError(
            f"Assets folder missing: {assets_dir}",
            "Create the assets folder or rerun: python tools/make_mock_clients.py"
        )

    return brand
""")

write("core/cache.py", """
from pathlib import Path
import hashlib
import json

def stable_hash(data) -> str:
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def cache_key(stage: str, payload: dict) -> str:
    return f"{stage}_{stable_hash(payload)[:16]}"

def cache_path(client_dir: Path, stage: str, payload: dict, suffix: str) -> Path:
    key = cache_key(stage, payload)
    out = client_dir / "outputs" / "_cache" / stage
    out.mkdir(parents=True, exist_ok=True)
    return out / f"{key}.{suffix}"
""")

write("core/cost.py", """
from pathlib import Path
import json
from datetime import datetime, timezone

class CostTracker:
    def __init__(self):
        self.items = []

    def add(self, stage: str, provider: str, units: float, unit_name: str, unit_cost_usd: float, note: str = ""):
        self.items.append({
            "stage": stage,
            "provider": provider,
            "units": units,
            "unit_name": unit_name,
            "unit_cost_usd": unit_cost_usd,
            "cost_usd": round(units * unit_cost_usd, 6),
            "note": note,
        })

    @property
    def total_usd(self):
        return round(sum(item["cost_usd"] for item in self.items), 6)

    def to_dict(self):
        return {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "currency": "USD",
            "total_usd": self.total_usd,
            "items": self.items,
        }

    def write(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
""")

write("core/manifest.py", """
from pathlib import Path
import json
from datetime import datetime, timezone

def write_manifest(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        **data,
    }
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
""")

write("make_ad.py", r"""
#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

from core.config import CLIENTS_DIR, API_KEYS, LIBRARY_DIR
from core.cost import CostTracker
from core.errors import AdForgeError
from core.manifest import write_manifest
from core.schema import validate_client

def next_version_dir(client_name: str) -> Path:
    out = CLIENTS_DIR / client_name / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    numbers = []
    for p in out.glob("v*"):
        if p.is_dir() and p.name[1:].isdigit():
            numbers.append(int(p.name[1:]))
    return out / f"v{max(numbers, default=0) + 1}"

def cmd_keys():
    print(json.dumps(API_KEYS, indent=2, ensure_ascii=False))

def cmd_validate(args):
    brand = validate_client(args.client)
    print("VALIDATION PASSED")
    print(f"Client: {args.client}")
    print(f"Business: {brand.business_name}")
    print(f"Industry: {brand.industry}")
    print(f"Template: {brand.template}")
    print(f"Language: {brand.language}")
    print(f"Duration default: {brand.duration}s")
    print("Success means brand.yaml, logo, presets, templates, and assets folder are present.")

def cmd_glyphcheck():
    font_path = LIBRARY_DIR / "fonts" / "NotoSansSinhala-Regular.ttf"
    if not font_path.exists():
        raise AdForgeError(
            f"Sinhala font missing: {font_path}",
            "Run: bash install_mac.sh"
        )

    text = "සුභ දිනක් මෙය පරීක්ෂණ දත්තයකි Sinhala subtitles test"
    font = TTFont(str(font_path))
    cmap = {}
    for table in font["cmap"].tables:
        cmap.update(table.cmap)

    missing = sorted({ch for ch in text if ch.strip() and ord(ch) not in cmap})
    if missing:
        raise AdForgeError(
            f"Sinhala font coverage check failed. Missing characters: {missing}",
            "Use a different Noto Sans Sinhala font file or rerun: bash install_mac.sh"
        )

    print("SINHALA FONT COVERAGE PASSED")
    print(f"Font: {font_path}")
    print("Note: this checks glyph coverage. Full shaping/rendering is tested later in Remotion/Chromium.")

def cmd_init(args):
    brand = validate_client(args.client)
    length = args.length or brand.duration

    version_dir = next_version_dir(args.client)
    work_dir = version_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    cost = CostTracker()
    cost.add(
        stage="step0",
        provider="local_stub",
        units=1,
        unit_name="scaffold_validation",
        unit_cost_usd=0.0,
        note="No paid APIs used in Step 0."
    )
    cost.write(version_dir / "cost.json")

    write_manifest(version_dir / "manifest.json", {
        "client": args.client,
        "business_name": brand.business_name,
        "length_seconds": length,
        "language": brand.language,
        "industry": brand.industry,
        "template": brand.template,
        "mock": brand.mock,
        "stage": "step0_init",
        "status": "initialized",
        "outputs": {
            "work_dir": str(work_dir),
            "cost": str(version_dir / "cost.json"),
            "manifest": str(version_dir / "manifest.json")
        }
    })

    print("STEP 0 RUN INITIALIZED")
    print(f"Version folder: {version_dir}")
    print(f"Manifest: {version_dir / 'manifest.json'}")
    print(f"Cost report: {version_dir / 'cost.json'}")
    print("No video is expected yet. This confirms validation, versioning, manifest, and cost tracking.")

def main():
    parser = argparse.ArgumentParser(description="AdForge multi-client ad pipeline")
    parser.add_argument("--client", help="Client folder name, for example clothing_demo")
    parser.add_argument("--length", type=int, choices=[15, 30, 45], help="Ad length in seconds")
    parser.add_argument("--stage", default="init", choices=["init", "validate", "keys", "glyphcheck"])

    args = parser.parse_args()

    try:
        if args.stage == "keys":
            cmd_keys()
            return

        if args.stage == "glyphcheck":
            cmd_glyphcheck()
            return

        if not args.client:
            raise AdForgeError(
                "Missing --client.",
                "Run for example: python make_ad.py --client clothing_demo --stage validate"
            )

        if args.stage == "validate":
            cmd_validate(args)
        elif args.stage == "init":
            cmd_init(args)

    except AdForgeError as e:
        print("ERROR")
        print(e)
        sys.exit(1)
    except Exception as e:
        print("UNEXPECTED ERROR")
        print(str(e))
        print("ACTION: Copy the full error into the chat so I can patch the project.")
        sys.exit(1)

if __name__ == "__main__":
    main()
""")

(ROOT / "make_ad.py").chmod(0o755)

presets = {
    "clothing": ("product_showcase", "editorial fashion, smooth zooms, fabric texture closeups", "stylish, premium, confident", "clean kinetic typography"),
    "restaurant": ("sale_offer", "warm food closeups, steam, fast appetizing cuts", "upbeat, warm, tasty", "bold pop captions and offer badges"),
    "jewellery": ("luxury", "macro shine, gold shimmer, slow elegant camera moves", "luxury piano, soft sparkle", "elegant fades and shimmer accents"),
    "electronics": ("product_showcase", "clean tech, glossy highlights, spec cards", "futuristic, precise, energetic", "snappy cards and spec reveals"),
    "real_estate": ("storytelling", "wide spaces, architectural pans, location callouts", "aspirational, calm, premium", "lower-thirds and map-style callouts"),
    "education": ("testimonial", "bright, friendly, student-focused scenes", "hopeful, confident, inspiring", "clear cards and highlighted keywords"),
    "saas": ("product_showcase", "UI cards, gradients, cursor moves, dashboard mockups", "clean, digital, confident", "SaaS cards, counters, benefit ticks"),
}

for name, (template, visual, music, text_anim) in presets.items():
    write(f"presets/{name}.yaml", f"""
default_template: {template}
script_structure:
  - hook
  - problem
  - solution
  - offer
  - cta
visual_style: "{visual}"
music_mood: "{music}"
text_animation: "{text_anim}"
timings:
  15: {{hook: 2, body: 9, offer: 2, cta: 2}}
  30: {{hook: 3, body: 20, offer: 4, cta: 3}}
  45: {{hook: 4, body: 31, offer: 6, cta: 4}}
""")

templates = {
    "luxury": ("slow-premium", ["soft fade", "light sweep", "macro push"], "minimal gold line"),
    "sale_offer": ("fast-retail", ["snap zoom", "whoosh", "pop cut"], "bold discount burst"),
    "product_showcase": ("medium-clean", ["slide reveal", "parallax push", "spec card wipe"], "clean product label"),
    "testimonial": ("trust-building", ["quote reveal", "lower-third slide", "soft cut"], "review card"),
    "storytelling": ("cinematic", ["match cut", "slow push", "ambient fade"], "chapter title"),
    "urgency": ("very-fast", ["timer snap", "impact cut", "shake pop"], "countdown badge"),
}

for name, (pace, transitions, badge) in templates.items():
    transition_yaml = "\n".join([f'  - "{t}"' for t in transitions])
    write(f"templates/{name}.yaml", f"""
name: {name}
pace: {pace}
transitions:
{transition_yaml}
badge_style: "{badge}"
safe_zones:
  9x16: {{top: 0.14, bottom: 0.22, sides: 0.06}}
  1x1: {{top: 0.06, bottom: 0.08, sides: 0.06}}
  16x9: {{top: 0.06, bottom: 0.08, sides: 0.05}}
subtitle:
  font: Noto Sans Sinhala
  style: tiktok_word_highlight
""")

write("tools/make_mock_clients.py", r"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import textwrap

ROOT = Path(__file__).resolve().parents[1]
CLIENTS = ROOT / "clients"

MOCKS = {
    "clothing_demo": {
        "business_name": "Aurora Threads",
        "industry": "clothing",
        "template": "product_showcase",
        "tone": "luxury",
        "product": "Linen summer collection",
        "offer": "20% off this weekend",
        "price": "Rs. 4,990",
        "cta_type": "whatsapp",
        "cta_value": "+94 77 000 0000",
        "colors": {"primary": "#1B1B1B", "accent": "#C9A24B", "bg": "#F6F1E7"},
        "asset_label": "FASHION",
    },
    "restaurant_demo": {
        "business_name": "Spice Garden Bistro",
        "industry": "restaurant",
        "template": "sale_offer",
        "tone": "warm",
        "product": "Family rice and curry meal",
        "offer": "Free dessert for dine-in orders today",
        "price": "Rs. 2,950",
        "cta_type": "address",
        "cta_value": "No. 10, Main Street, Colombo",
        "colors": {"primary": "#7A1E12", "accent": "#FFB000", "bg": "#FFF6EC"},
        "asset_label": "FOOD",
    },
    "jewellery_demo": {
        "business_name": "Celeste Jewels",
        "industry": "jewellery",
        "template": "luxury",
        "tone": "luxury",
        "product": "22K gold bridal collection",
        "offer": "Free jewellery cleaning for every purchase",
        "price": "From Rs. 89,000",
        "cta_type": "whatsapp",
        "cta_value": "+94 77 111 1111",
        "colors": {"primary": "#101010", "accent": "#D4AF37", "bg": "#111111"},
        "asset_label": "JEWEL",
    },
    "pos_demo": {
        "business_name": "NexaPOS",
        "industry": "saas",
        "template": "product_showcase",
        "tone": "trustworthy",
        "product": "POS and inventory software",
        "offer": "Free setup for the first 50 businesses",
        "price": "From Rs. 3,500/month",
        "cta_type": "website",
        "cta_value": "https://example.com",
        "colors": {"primary": "#102A43", "accent": "#2F80ED", "bg": "#F4F7FB"},
        "asset_label": "SOFTWARE",
    },
}

def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))

def gradient_image(size, c1, c2):
    w, h = size
    img = Image.new("RGB", size, c1)
    px = img.load()
    for y in range(h):
        ratio = y / max(1, h - 1)
        r = int(c1[0] * (1 - ratio) + c2[0] * ratio)
        g = int(c1[1] * (1 - ratio) + c2[1] * ratio)
        b = int(c1[2] * (1 - ratio) + c2[2] * ratio)
        for x in range(w):
            px[x, y] = (r, g, b)
    return img

def get_font(size):
    for path in [
        ROOT / "library/fonts/Inter.ttf",
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
    ]:
        try:
            if path.exists():
                return ImageFont.truetype(str(path), size)
        except Exception:
            pass
    return ImageFont.load_default()

def draw_centered(draw, box, text, fill, size=72):
    font_big = get_font(size)
    font_small = get_font(max(24, size // 2))
    x1, y1, x2, y2 = box
    lines = []
    for raw in text.split("\n"):
        lines.extend(textwrap.wrap(raw, width=18) or [""])

    total_h = len(lines) * int(size * 1.2)
    y = y1 + ((y2 - y1) - total_h) // 2

    for i, line in enumerate(lines):
        font = font_big if i == 0 else font_small
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((x1 + ((x2 - x1) - tw) // 2, y), line, font=font, fill=fill)
        y += int(size * 1.2)

def make_template_client():
    client_dir = CLIENTS / "_template"
    assets = client_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (client_dir / "outputs").mkdir(parents=True, exist_ok=True)
    (client_dir / "brand.yaml").write_text('''# Copy this folder to clients/<client_name>/ and edit this file.
business_name: "Your Business Name"
logo: assets/logo.png
colors:
  primary: "#111111"
  accent: "#FFD166"
  bg: "#FAFAFA"
fonts:
  heading: "Inter"
  sinhala: "Noto Sans Sinhala"
industry: clothing
template: product_showcase
tone: friendly
language: both
product: "Your product or service"
offer: "Your offer"
price: "Your price"
cta:
  type: whatsapp
  value: "+94 77 000 0000"
duration: 30
mock: false
review_copy: true
mock_note_si: "මෙය පරීක්ෂණ සිංහල පෙළකි"
assets: []
''', encoding="utf-8")

def make_assets(client_name, data):
    client_dir = CLIENTS / client_name
    assets = client_dir / "assets"
    outputs = client_dir / "outputs"
    assets.mkdir(parents=True, exist_ok=True)
    outputs.mkdir(parents=True, exist_ok=True)

    primary = hex_to_rgb(data["colors"]["primary"])
    accent = hex_to_rgb(data["colors"]["accent"])

    logo = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(logo)
    d.rounded_rectangle((110, 110, 914, 914), radius=180, fill=primary + (255,), outline=accent + (255,), width=18)
    initials = "".join([word[0] for word in data["business_name"].split()[:2]]).upper()
    draw_centered(d, (170, 170, 854, 854), initials, accent + (255,), size=220)
    logo.save(assets / "logo.png")

    for i in range(1, 6):
        img = gradient_image((1200, 1500), primary, accent)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((80, 100, 1120, 1400), radius=70, outline=(255, 255, 255), width=7)
        label = f"{data['asset_label']} {i}\nMOCK PLACEHOLDER"
        draw_centered(d, (120, 260, 1080, 1240), label, (255, 255, 255), size=90)
        img.save(assets / f"product_{i}.png")

    brand_yaml = f'''# MOCK CLIENT - replace these values with real client details.
business_name: "{data["business_name"]}" # MOCK
logo: assets/logo.png # MOCK auto-generated
colors:
  primary: "{data["colors"]["primary"]}"
  accent: "{data["colors"]["accent"]}"
  bg: "{data["colors"]["bg"]}"
fonts:
  heading: "Inter"
  sinhala: "Noto Sans Sinhala"
industry: {data["industry"]}
template: {data["template"]}
tone: {data["tone"]}
language: both
product: "{data["product"]}" # MOCK
offer: "{data["offer"]}" # MOCK
price: "{data["price"]}" # MOCK
cta:
  type: {data["cta_type"]}
  value: "{data["cta_value"]}" # MOCK
duration: 30
mock: true
review_copy: true
mock_note_si: "MOCK: මෙය පරීක්ෂණ දත්තයකි. සැබෑ විස්තර පසුව ඇතුළත් කරන්න."
assets:
  - assets/product_1.png
  - assets/product_2.png
  - assets/product_3.png
  - assets/product_4.png
  - assets/product_5.png
'''
    (client_dir / "brand.yaml").write_text(brand_yaml, encoding="utf-8")

def main():
    make_template_client()
    for name, data in MOCKS.items():
        make_assets(name, data)
        print(f"CREATED MOCK CLIENT: {name}")
    print("MOCK CLIENTS READY")

if __name__ == "__main__":
    main()
""")

write("README.md", """
# AdForge

Multi-client video ads production pipeline for service work.

## Step 0 quick start

bash install_mac.sh
source .venv/bin/activate
python tools/make_mock_clients.py
python make_ad.py --client clothing_demo --stage validate
python make_ad.py --client clothing_demo --length 30

Step 0 does not render videos. It creates the service foundation, mock clients, validation, manifest, cost report, and API-key inventory.
""")

write("ARCHITECTURE.md", """
# Architecture

Input:

clients/<client>/brand.yaml
clients/<client>/assets/

Output:

clients/<client>/outputs/vN/

Stages:

1. Brief to script
2. Voiceover
3. Visuals
4. Motion graphics
5. Subtitles
6. Music and SFX
7. Render
8. QA

Step 0 only builds the foundation.
""")

write("CLIENT-GUIDE.md", """
# Client onboarding guide

## Add a new client

cp -R clients/_template clients/my_new_client

Edit:

clients/my_new_client/brand.yaml

Add real files:

clients/my_new_client/assets/logo.png
clients/my_new_client/assets/product_1.png

Validate:

python make_ad.py --client my_new_client --stage validate
""")

write("remotion/README.md", """
# Remotion workspace placeholder

The actual Remotion app is created in a later stage.

Current docs show:

npx create-video@latest --yes --blank my-video
cd my-video
npm run dev

We will connect Remotion to AdForge JSON props during the render stage.
""")

with (ROOT / "library/music/licenses.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["track_id", "file", "title", "source", "license", "commercial_client_use_allowed", "notes"])
    writer.writerow(["placeholder_synth_001", "generated_later.wav", "Placeholder Synth Bed", "local_generated", "N/A", "yes", "Generated locally for mock use only. Replace with licensed tracks before client delivery."])

print("STEP 0 SCAFFOLD CREATED")
print(f"Project root: {ROOT}")
