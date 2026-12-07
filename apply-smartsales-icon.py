"""Apply SmartSales branding only. Run from the repository root."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
frontend = root / "frontend"
paths = {k: frontend / v for k,v in {
    "app": "src/App.jsx",
    "css": "src/index.css",
    "html": "public/index.html",
    "manifest": "public/manifest.json",
    "vite": "index.html",
}.items()}
for key, path in paths.items():
    if not path.is_file():
        raise SystemExit(f"Missing {path}; run in the SmartSales project root.")
for name in ("favicon.ico", "logo192.png", "logo512.png"):
    if not (frontend / "public" / name).is_file():
        raise SystemExit(f"Missing icon asset: {name}. Extract the entire ZIP.")

original = {k:p.read_text(encoding="utf-8-sig") for k,p in paths.items()}
updated = original.copy()
def replace_once(text, old, new, label):
    if new in text and old not in text:
        return text
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected {label}; no source files changed.")
    return text.replace(old, new, 1)

updated["app"] = replace_once(updated["app"],
    '<span className="ss-brand-icon"><ChartBarSquareIcon/></span>',
    '<span className="ss-brand-icon ss-brand-image"><img src="/logo192.png?v=smartsales-1" alt="" width="42" height="42" /></span>',
    "sidebar logo")
# Remove only this now-unused import, preserving other navigation icons.
if "ChartBarSquareIcon" in updated["app"]:
    if updated["app"].count("ChartBarSquareIcon") != 1:
        raise SystemExit("Unexpected logo icon usage; no source files changed.")
    updated["app"] = replace_once(updated["app"], "ChartBarSquareIcon, ", "", "icon import") if "ChartBarSquareIcon, " in updated["app"] else updated["app"].replace("ChartBarSquareIcon,","",1)

marker = "/* SmartSales app icon */"
css = """/* SmartSales app icon */
.ss-brand-icon.ss-brand-image{background:transparent;border:0;overflow:hidden}
.ss-brand-image img{display:block;width:100%;height:100%;object-fit:contain}
"""
if marker not in updated["css"]:
    updated["css"] = updated["css"].rstrip() + "\n\n" + css

updated["html"] = replace_once(updated["html"],
    'href="%PUBLIC_URL%/favicon.ico"',
    'href="%PUBLIC_URL%/favicon.ico?v=smartsales-1"',
    "CRA favicon")
updated["html"] = replace_once(updated["html"],
    'href="%PUBLIC_URL%/logo192.png"',
    'href="%PUBLIC_URL%/logo192.png?v=smartsales-1"',
    "Apple touch icon")
updated["html"] = replace_once(updated["html"],
    'name="theme-color" content="#000000"',
    'name="theme-color" content="#0a111e"',
    "theme color")
manifest = json.loads(updated["manifest"])
manifest.update(short_name="SmartSales", name="SmartSales | Sales Intelligence",
                theme_color="#0a111e", background_color="#0a111e")
manifest["icons"] = [
    {"src":"favicon.ico","sizes":"64x64 48x48 32x32 24x24 16x16","type":"image/x-icon"},
    {"src":"logo192.png","type":"image/png","sizes":"192x192"},
    {"src":"logo512.png","type":"image/png","sizes":"512x512"}
]
updated["manifest"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
updated["vite"] = replace_once(updated["vite"],
    'href="/logo.png"',
    'href="/favicon.ico?v=smartsales-1"',
    "Vite preview favicon")
# Validate expected substitutions before writing. Do not touch backend or Vercel configs.
for key, path in paths.items():
    if updated[key] != original[key]:
        path.write_text(updated[key], encoding="utf-8", newline="\n")
        print("Updated", path.relative_to(root))
print("SmartSales icon update complete. Review git status before committing.")
