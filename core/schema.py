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
