"""A clean marketing design from the product photo, made without AI. Used when the picture AI has no free quota left."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

SIZES = {"Instagram Post": (1080, 1080), "Instagram Story": (1080, 1920), "Website Banner": (1920, 1080), "Ad Creative": (1200, 1200), "Testimonial Graphic": (1080, 1080)}
# style: top colour, bottom colour, text, accent
STYLES = {
    "Luxury": ("#1b1a22", "#4a3b2a", "#f7f1e6", "#d9b36c"),
    "Minimalist": ("#ffffff", "#e6e6e3", "#1d1d1f", "#8a8a86"),
    "Natural": ("#f3ecdf", "#b9c7a5", "#2f3b28", "#6f8a55"),
    "Tech": ("#07142b", "#0f4c75", "#eaf6ff", "#38d3ff"),
    "Vibrant": ("#ff7a59", "#ffce54", "#2b1230", "#c2185b"),
    "Custom": ("#f7e3dc", "#8fc9c3", "#12332e", "#e2725b"),
}


def _background(size, top, bottom):
    ramp = Image.linear_gradient("L").resize(size)
    return Image.composite(Image.new("RGB", size, bottom), Image.new("RGB", size, top), ramp).convert("RGBA")


def _card(photo):
    """The photo with round corners. A plain light background becomes clean white first."""
    photo = photo.convert("RGB")
    w, h = photo.size
    red, green, blue = photo.split()
    high, low = ImageChops.lighter(ImageChops.lighter(red, green), blue), ImageChops.darker(ImageChops.darker(red, green), blue)
    # light and without colour: white, light grey, or the grey squares of a "transparent" preview
    plain = ImageChops.multiply(low.point(lambda v: 255 if v > 222 else 0), ImageChops.subtract(high, low).point(lambda v: 255 if v < 12 else 0))
    plain = ImageOps.expand(plain, 1, 255)
    ImageDraw.floodfill(plain, (0, 0), 128)
    outside = plain.crop((1, 1, w + 1, h + 1)).point(lambda v: 255 if v == 128 else 0)
    share = outside.histogram()[255] / (w * h)
    if .2 < share < .95:
        soft = outside.filter(ImageFilter.GaussianBlur(1))
        photo = Image.composite(Image.new("RGB", photo.size, "white"), photo, soft)
    mask = Image.new("L", photo.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=min(w, h) // 18, fill=255)
    photo.putalpha(mask)
    return photo


def _fit(draw, text, width, size, lines=2):
    """The largest font and line breaks that fit the width."""
    while True:
        font, rows, row = ImageFont.load_default(size), [], ""
        for word in text.split():
            trial = f"{row} {word}".strip()
            if row and draw.textlength(trial, font=font) > width:
                rows.append(row)
                row = word
            else:
                row = trial
        rows.append(row)
        if (len(rows) <= lines and all(draw.textlength(r, font=font) <= width for r in rows)) or size <= 18:
            return font, rows
        size -= 4


def simple_design(asset_type, brand, photo, style="Luxury"):
    size = w, h = SIZES.get(asset_type, (1080, 1080))
    top, bottom, ink, accent = STYLES.get(style, STYLES["Luxury"])
    page = _background(size, top, bottom)
    wide = w > h
    box = (int(w * .42), int(h * .74)) if wide else (int(w * .72), int(h * (.46 if h == w else .44)))
    middle = (int(w * .73), h // 2) if wide else (w // 2, int(h * (.36 if h == w else .37)))

    product = _card(photo)
    scale = min(box[0] / product.width, box[1] / product.height)
    product = product.resize((max(1, round(product.width * scale)), max(1, round(product.height * scale))), Image.LANCZOS)
    x, y = middle[0] - product.width // 2, middle[1] - product.height // 2

    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    r = int(max(product.size) * .62)
    ImageDraw.Draw(glow).ellipse((middle[0] - r, middle[1] - r, middle[0] + r, middle[1] + r), fill=accent + "55")
    page.alpha_composite(glow.filter(ImageFilter.GaussianBlur(r // 4)))
    shadow = Image.new("RGBA", size, (0, 0, 0, 0))
    base = y + product.height
    ImageDraw.Draw(shadow).ellipse((x + product.width * .08, base - h * .012, x + product.width * .92, base + h * .022), fill=(0, 0, 0, 120))
    page.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    page.alpha_composite(product, (x, y))

    draw = ImageDraw.Draw(page)
    left, room, line = (int(w * .07), int(w * .40), int(h * .30)) if wide else (w // 2, int(w * .84), int(h * (.655 if h == w else .66)))
    anchor = "la" if wide else "ma"
    quote = asset_type == "Testimonial Graphic" and brand.get("quote")
    parts = [((brand.get("brandName") or "").upper(), 34, accent, 1)]
    parts += [(f"“{brand['quote']}”", 58, ink, 3), (brand.get("customerName") or "", 32, ink, 1)] if quote else [(brand.get("productName") or "", 92, ink, 2), (brand.get("tagline") or "", 42, ink, 2)]
    for text, start, colour, lines in parts:
        if not text.strip():
            continue
        font, rows = _fit(draw, text.replace("—", " - "), room, start, lines)
        for row in rows:
            draw.text((left, line), row, font=font, fill=colour, anchor=anchor)
            line += int(font.size * 1.22)
        line += int(font.size * .35) + 8
    return page
