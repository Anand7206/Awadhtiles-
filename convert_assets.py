import os
from io import BytesIO
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "assets", "images")
LOGO_DIR = os.path.join(ROOT, "assets", "logo")
ORIG_DIR = os.path.join(ROOT, "originals")


def save_under_limit(im, path, fmt, max_bytes, qualities=(82, 78, 72, 66, 60, 54, 48, 40, 34, 28)):
    for q in qualities:
        buf = BytesIO()
        if fmt == "WEBP":
            im.save(buf, format="WEBP", quality=q, method=6)
        else:
            im.save(buf, format="JPEG", quality=q, optimize=True, progressive=True)
        data = buf.getvalue()
        if len(data) <= max_bytes or q == qualities[-1]:
            with open(path, "wb") as f:
                f.write(data)
            return len(data), q


def process_logo():
    raw_jpg = os.path.join(ORIG_DIR, "uploaded-logo-original.jpg")
    src = raw_jpg if os.path.exists(raw_jpg) else os.path.join(ORIG_DIR, "assets", "logo", "logo.png")
    im = Image.open(src).convert("RGBA")

    if src.endswith(".jpg"):
        w, h = im.size
        px = im.load()
        for y in range(h):
            for x in range(w):
                r, g, b, _ = px[x, y]
                lum = (r + g + b) / 3.0
                sat = max(r, g, b) - min(r, g, b)
                if lum > 225 and sat < 18:
                    alpha = max(0, min(255, int((242 - lum) / 17.0 * 255)))
                    px[x, y] = (r, g, b, alpha)
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)

    # Keep transparent PNG at 2x (~480px wide)
    target_w = 480
    target_h = round(im.height * (target_w / im.width))
    logo_2x = im.resize((target_w, target_h), Image.Resampling.LANCZOS)

    logo_2x.save(os.path.join(LOGO_DIR, "logo.webp"), "WEBP", quality=85, alpha_quality=95, method=6)
    q = logo_2x.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    q.save(os.path.join(LOGO_DIR, "logo.png"), "PNG", optimize=True)

    # Favicon set: 32, 180, 512, 16, and .ico
    icon_size = 512
    bg = Image.new("RGBA", (icon_size, icon_size), (255, 255, 255, 255))
    scale = min((icon_size - 48) / logo_2x.width, (icon_size - 48) / logo_2x.height)
    emb = logo_2x.resize((int(logo_2x.width * scale), int(logo_2x.height * scale)), Image.Resampling.LANCZOS)
    bg.paste(emb, ((icon_size - emb.width) // 2, (icon_size - emb.height) // 2), emb)

    bg.save(os.path.join(LOGO_DIR, "favicon-512x512.png"), "PNG", optimize=True)
    bg.resize((180, 180), Image.Resampling.LANCZOS).save(os.path.join(LOGO_DIR, "apple-touch-icon.png"), "PNG", optimize=True)
    bg.resize((32, 32), Image.Resampling.LANCZOS).save(os.path.join(LOGO_DIR, "favicon-32x32.png"), "PNG", optimize=True)
    bg.resize((16, 16), Image.Resampling.LANCZOS).save(os.path.join(LOGO_DIR, "favicon-16x16.png"), "PNG", optimize=True)
    bg.save(os.path.join(ROOT, "favicon.ico"), format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print(f"Logo 2x: {target_w}x{target_h} | PNG {os.path.getsize(os.path.join(LOGO_DIR, 'logo.png'))//1024}KB | WebP {os.path.getsize(os.path.join(LOGO_DIR, 'logo.webp'))//1024}KB")


def process_images():
    orig_imgs = os.path.join(ORIG_DIR, "assets", "images")
    # Hero + responsive 1280 & 768 variants + OG image 1200x630
    hero_src = os.path.join(orig_imgs, "hero-showroom.jpg")
    hero_im = Image.open(hero_src).convert("RGB")

    for suffix, size, limit in [
        ("", (1920, 1080), 290 * 1024),
        ("-1280", (1280, 720), 220 * 1024),
        ("-768", (768, 432), 140 * 1024),
    ]:
        fitted = ImageOps.fit(hero_im, size, method=Image.Resampling.LANCZOS)
        wsz, _ = save_under_limit(fitted, os.path.join(IMG_DIR, f"hero-showroom{suffix}.webp"), "WEBP", limit)
        jsz, _ = save_under_limit(fitted, os.path.join(IMG_DIR, f"hero-showroom{suffix}.jpg"), "JPEG", limit)
        print(f"hero-showroom{suffix:5s} ({size[0]}x{size[1]}): webp={wsz//1024}KB jpg={jsz//1024}KB")

    og = ImageOps.fit(hero_im, (1200, 630), method=Image.Resampling.LANCZOS)
    og_sz, _ = save_under_limit(og, os.path.join(IMG_DIR, "og-image.jpg"), "JPEG", 145 * 1024)
    print(f"og-image.jpg (1200x630): {og_sz//1024}KB")

    # All non-hero images strictly under 150 KB each
    limit_other = 145 * 1024
    for fn in sorted(os.listdir(orig_imgs)):
        if not fn.endswith(".jpg") or fn.startswith("hero-"):
            continue
        stem = fn[:-4]
        im = Image.open(os.path.join(orig_imgs, fn)).convert("RGB")
        wsz, _ = save_under_limit(im, os.path.join(IMG_DIR, f"{stem}.webp"), "WEBP", limit_other)
        jsz, _ = save_under_limit(im, os.path.join(IMG_DIR, f"{stem}.jpg"), "JPEG", limit_other)
        print(f"{stem:18s} ({im.size[0]}x{im.size[1]}): webp={wsz//1024}KB jpg={jsz//1024}KB")


if __name__ == "__main__":
    process_logo()
    process_images()
