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
