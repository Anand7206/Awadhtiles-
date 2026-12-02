import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED_EXTS = {".svg", ".png", ".jpg", ".webp"}


def main():
    disk_files = {
        os.path.relpath(os.path.join(r, fn), ROOT).replace(os.sep, "/")
        for r, ds, fs in os.walk(ROOT)
        for fn in fs
        if not os.path.relpath(os.path.join(r, fn), ROOT).startswith(("originals", "scripts"))
    }

    # 1. Verify all files under assets/ use allowed extensions and respect size targets
    for rel in sorted(disk_files):
        if rel.startswith("assets/"):
            ext = os.path.splitext(rel)[1]
            assert ext == ext.lower(), f"Uppercase extension not allowed: {rel}"
            assert ext in ALLOWED_EXTS, f"Disallowed asset format: {rel}"
            assert " " not in rel, f"Space in asset filename: {rel}"
            sz = os.path.getsize(os.path.join(ROOT, rel))
            if rel.startswith("assets/images/hero-showroom"):
                assert sz <= 300 * 1024, f"Hero image exceeds 300 KB: {rel} ({sz} bytes)"
            elif rel.startswith("assets/images/"):
                assert sz <= 150 * 1024, f"Image exceeds 150 KB: {rel} ({sz} bytes)"

    # 2. Scan HTML, CSS, JS for every local asset URL and confirm case-exact match
    targets = ["index.html", "css/style.css", "css/style.min.css", "js/config.js", "js/main.js", "js/main.min.js"]
    checked = 0
    for rel_file in targets:
        with open(os.path.join(ROOT, rel_file), "r", encoding="utf-8") as f:
            txt = f.read()
        assert "C:\\" not in txt and "file://" not in txt, f"OS/file path found in {rel_file}"
        assert "localhost" not in txt, f"localhost URL found in {rel_file}"

        expanded = []
        for attr, u in re.findall(r'(href|src|srcset|imagesrcset|data-full-src|data-fallback-src)="([^"]+)"', txt):
            if attr in ("srcset", "imagesrcset"):
                for part in u.split(","):
                    tok = part.strip().split(" ")[0]
                    if tok:
                        expanded.append(tok)
            else:
                expanded.append(u.strip())
        # Check CSS url()
        expanded.extend(re.findall(r'url\(["\']?([^"\')]+)["\']?\)', txt))

        for u in expanded:
            if u.startswith(("http://", "https://", "data:", "tel:", "mailto:", "#")):
                continue
            clean = u.lstrip("/").split("?")[0]
            if not clean:
                continue
            assert clean in disk_files, f"Missing or case-mismatched asset in {rel_file}: {u}"
            checked += 1

    # 3. Validate vercel.json
    with open(os.path.join(ROOT, "vercel.json"), "r", encoding="utf-8") as f:
        vj = json.load(f)
    assert vj.get("outputDirectory") == "."

    print(f"Asset verification PASSED: {checked} references checked, 0 case/missing/size/format errors.")


if __name__ == "__main__":
    main()
