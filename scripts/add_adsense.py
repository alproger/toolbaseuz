#!/usr/bin/env python3
"""
add_adsense.py — Toolbase.uz sahifalariga AdSense loader va ad slotlarini joylashtirish.

Ishlash tartibi:
  1. Barcha HTML sahifalarning <head> qismiga AdSense loader scriptni qo'shadi.
  2. Tool va hujjat sahifalarida ikkita ad slot yaratadi:
     - Slot 1: tool-workspace ↔ tool-info oralig'ida (fold ostida, birinchi ko'rinuv)
     - Slot 2: tool-info tugagach, </main> oldida (o'qib bo'lgan foydalanuvchi uchun)
  3. assets/css/styles.css ga ad-slot uslublarini qo'shadi.
  4. Sayt ildiziga ads.txt yaratadi (AdSense verification uchun).

Idempotent — HTML marker'lar (`<!-- adsense:loader -->` va h.k.) orqali ikki marta
ishlatilsa ham qayta qo'shmaydi. Sahifani qayta ishlash uchun avval marker'ni olib
tashla, keyin skriptni qayta ishga tushir.

Slot ID'lar:
  AdSense dashboard'da 2 ta "In-article" ad unit yarat, keyin:
    - SLOT_TOP    → birinchi (tool ustidagi)  ad unit ID'sini kirit
    - SLOT_BOTTOM → ikkinchi (tool ostidagi)  ad unit ID'sini kirit
  Placeholder qoldirsang ham reklama chiqmaydi lekin sahifa buzilmaydi.

Ishga tushirish:
    python3 scripts/add_adsense.py           # barchasini qo'shadi
    python3 scripts/add_adsense.py --dry-run # o'zgarishlarni ko'rsatadi, faylni tegmaydi
    python3 scripts/add_adsense.py --remove  # barcha AdSense qo'shimchalarini olib tashlaydi
"""

import argparse
import os
import re
import sys
from pathlib import Path

# ---------- CONFIG ----------
CLIENT_ID = "ca-pub-1624638390589829"
SLOT_TOP = "AAAAAAAAAA"       # AdSense'da yaratilgach → In-article slot ID (yuqori)
SLOT_BOTTOM = "BBBBBBBBBB"    # AdSense'da yaratilgach → In-article slot ID (pastki)

ROOT = Path(__file__).resolve().parent.parent

# ---------- MARKERS ----------
M_LOADER_OPEN = "<!-- adsense:loader -->"
M_LOADER_CLOSE = "<!-- /adsense:loader -->"
M_SLOT1_OPEN = "<!-- adsense:slot-top -->"
M_SLOT1_CLOSE = "<!-- /adsense:slot-top -->"
M_SLOT2_OPEN = "<!-- adsense:slot-bottom -->"
M_SLOT2_CLOSE = "<!-- /adsense:slot-bottom -->"
M_CSS_OPEN = "/* adsense:styles */"
M_CSS_CLOSE = "/* /adsense:styles */"

# ---------- TEMPLATES ----------
LOADER = f'''    {M_LOADER_OPEN}
    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={CLIENT_ID}"
         crossorigin="anonymous"></script>
    {M_LOADER_CLOSE}
'''

def slot_block(marker_open: str, marker_close: str, slot_id: str, indent: str = "        ") -> str:
    return (
        f"\n{indent}{marker_open}\n"
        f"{indent}<aside class=\"ad-slot container\" aria-label=\"Reklama\">\n"
        f"{indent}    <div class=\"ad-slot-label\">Reklama</div>\n"
        f"{indent}    <ins class=\"adsbygoogle\"\n"
        f"{indent}         style=\"display:block; text-align:center\"\n"
        f"{indent}         data-ad-layout=\"in-article\"\n"
        f"{indent}         data-ad-format=\"fluid\"\n"
        f"{indent}         data-ad-client=\"{CLIENT_ID}\"\n"
        f"{indent}         data-ad-slot=\"{slot_id}\"></ins>\n"
        f"{indent}    <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>\n"
        f"{indent}</aside>\n"
        f"{indent}{marker_close}\n"
    )

AD_CSS = f'''
{M_CSS_OPEN}
.ad-slot {{
    margin: 48px auto;
    max-width: 800px;
    padding: 0 var(--pad, 16px);
    min-height: 140px;
}}
.ad-slot-label {{
    font-size: 11px;
    color: var(--muted, #6b7280);
    text-align: center;
    margin-bottom: 10px;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    opacity: 0.75;
}}
.ad-slot ins.adsbygoogle {{
    background: transparent;
}}
.ad-slot ins.adsbygoogle[data-ad-status="unfilled"] {{
    display: none !important;
}}
.ad-slot ins.adsbygoogle[data-ad-status="unfilled"] + script + .ad-slot-label,
.ad-slot:has(ins[data-ad-status="unfilled"]) {{
    display: none;
}}
@media (max-width: 640px) {{
    .ad-slot {{ margin: 32px auto; min-height: 120px; }}
}}
{M_CSS_CLOSE}
'''

ADS_TXT = f"google.com, {CLIENT_ID.replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n"

# ---------- FILE DISCOVERY ----------
def all_html_files():
    """Barcha HTML fayllar (git/scripts/node_modules dan tashqari)."""
    skip = {".git", "node_modules", "scripts", "__pycache__"}
    for path in ROOT.rglob("*.html"):
        if any(part in skip for part in path.parts):
            continue
        yield path

def tool_pages():
    """Ad slot joylashtiriladigan sahifalar: tools/*, ru/tools/*, en/tools/*, hujjatlar/*, ru/hujjatlar/*."""
    patterns = [
        "tools/*/index.html",
        "ru/tools/*/index.html",
        "en/tools/*/index.html",
        "hujjatlar/*/index.html",
        "ru/hujjatlar/*/index.html",
    ]
    seen = set()
    for pat in patterns:
        for path in ROOT.glob(pat):
            if path in seen:
                continue
            seen.add(path)
            yield path

# ---------- MUTATIONS ----------
def inject_loader(html: str) -> tuple[str, bool]:
    """<head> ichiga loader qo'shadi. (yangi_html, o'zgardimi)."""
    if M_LOADER_OPEN in html:
        return html, False
    if "</head>" not in html:
        return html, False
    new = html.replace("</head>", f"{LOADER}</head>", 1)
    return new, True

def remove_between(html: str, m_open: str, m_close: str) -> tuple[str, bool]:
    """Ikki marker orasidagi barcha narsani, o'zi bilan birga olib tashlaydi."""
    pattern = re.compile(
        r"\n?[ \t]*" + re.escape(m_open) + r".*?" + re.escape(m_close) + r"\n?",
        re.DOTALL
    )
    new, n = pattern.subn("", html)
    return new, n > 0

def inject_slot_top(html: str) -> tuple[str, bool]:
    """Slot 1 — tool-workspace tugagach, tool-info dan oldin.
    Fallback: birinchi <section/div class="tool-info..."> dan oldin, qaysi
    tag ekanidan qat'iy nazar."""
    if M_SLOT1_OPEN in html:
        return html, False
    # Har qanday tag (section, div) + tool-info klasi
    m = re.search(r'(\n[ \t]*)<(?:section|div|article)[^>]*class="[^"]*tool-info[^"]*"', html)
    if not m:
        return html, False
    indent = m.group(1).lstrip("\n")
    block = slot_block(M_SLOT1_OPEN, M_SLOT1_CLOSE, SLOT_TOP, indent=indent)
    insert_at = m.start()
    new = html[:insert_at] + block + html[insert_at:]
    return new, True

def inject_slot_bottom(html: str) -> tuple[str, bool]:
    """Slot 2 — </main> dan oldin.
    Fallback: <footer class="site-footer"> dan oldin, agar </main> yo'q bo'lsa."""
    if M_SLOT2_OPEN in html:
        return html, False
    m = re.search(r'(\n[ \t]*)</main>', html)
    if not m:
        m = re.search(r'(\n[ \t]*)<footer[^>]*class="[^"]*site-footer[^"]*"', html)
    if not m:
        return html, False
    indent = m.group(1).lstrip("\n")
    block = slot_block(M_SLOT2_OPEN, M_SLOT2_CLOSE, SLOT_BOTTOM, indent=indent)
    insert_at = m.start()
    new = html[:insert_at] + block + html[insert_at:]
    return new, True

def update_styles_css(remove: bool = False) -> bool:
    """styles.css ga ad-slot uslublarini qo'shadi/olib tashlaydi."""
    css_path = ROOT / "assets" / "css" / "styles.css"
    if not css_path.exists():
        print(f"  ! styles.css topilmadi: {css_path}")
        return False
    content = css_path.read_text(encoding="utf-8")
    if remove:
        new, changed = remove_between(content, M_CSS_OPEN, M_CSS_CLOSE)
        if changed:
            css_path.write_text(new, encoding="utf-8")
        return changed
    if M_CSS_OPEN in content:
        return False
    css_path.write_text(content.rstrip() + "\n" + AD_CSS, encoding="utf-8")
    return True

def update_ads_txt(remove: bool = False) -> bool:
    """Sayt ildizida ads.txt yaratadi/o'chiradi."""
    ads_path = ROOT / "ads.txt"
    if remove:
        if ads_path.exists():
            ads_path.unlink()
            return True
        return False
    if ads_path.exists() and CLIENT_ID.replace("ca-", "") in ads_path.read_text():
        return False
    ads_path.write_text(ADS_TXT, encoding="utf-8")
    return True

# ---------- MAIN ----------
def process_file(path: Path, is_tool: bool, dry_run: bool, remove: bool) -> dict:
    """Bir faylni qayta ishlaydi. Nima o'zgarganini qaytaradi."""
    original = path.read_text(encoding="utf-8")
    html = original
    changes = {"loader": False, "slot_top": False, "slot_bottom": False}

    if remove:
        html, changes["loader"] = remove_between(html, M_LOADER_OPEN, M_LOADER_CLOSE)
        if is_tool:
            html, changes["slot_top"] = remove_between(html, M_SLOT1_OPEN, M_SLOT1_CLOSE)
            html, changes["slot_bottom"] = remove_between(html, M_SLOT2_OPEN, M_SLOT2_CLOSE)
    else:
        html, changes["loader"] = inject_loader(html)
        if is_tool:
            html, changes["slot_top"] = inject_slot_top(html)
            html, changes["slot_bottom"] = inject_slot_bottom(html)

    if html != original and not dry_run:
        path.write_text(html, encoding="utf-8")

    return changes

def main():
    ap = argparse.ArgumentParser(description="Toolbase.uz — AdSense injection")
    ap.add_argument("--dry-run", action="store_true", help="O'zgarishlarni ko'rsat, faylni tegma")
    ap.add_argument("--remove", action="store_true", help="Barcha AdSense qo'shimchalarini olib tashla")
    args = ap.parse_args()

    action = "OLIB TASHLASH" if args.remove else "QO'SHISH"
    mode = " (DRY-RUN — fayl saqlanmaydi)" if args.dry_run else ""
    print(f"\n==> AdSense {action}{mode}")
    print(f"    Client:  {CLIENT_ID}")
    if not args.remove:
        print(f"    Slot yuqori:  {SLOT_TOP}")
        print(f"    Slot pastki:  {SLOT_BOTTOM}")
    print(f"    Root:    {ROOT}\n")

    tool_paths = set(tool_pages())
    stats = {
        "html_total": 0,
        "loader_added": 0,
        "slot_top_added": 0,
        "slot_bottom_added": 0,
        "tool_pages": 0,
    }

    for path in all_html_files():
        stats["html_total"] += 1
        is_tool = path in tool_paths
        if is_tool:
            stats["tool_pages"] += 1
        ch = process_file(path, is_tool, args.dry_run, args.remove)
        if ch["loader"]:
            stats["loader_added"] += 1
        if ch["slot_top"]:
            stats["slot_top_added"] += 1
        if ch["slot_bottom"]:
            stats["slot_bottom_added"] += 1
        if any(ch.values()):
            rel = path.relative_to(ROOT)
            # L=loader, T=slot-top, B=slot-bottom
            marks = (
                ("L" if ch["loader"] else "·")
                + ("T" if ch["slot_top"] else "·")
                + ("B" if ch["slot_bottom"] else "·")
            )
            print(f"  [{marks}] {rel}")

    css_changed = update_styles_css(remove=args.remove) if not args.dry_run else False
    ads_changed = update_ads_txt(remove=args.remove) if not args.dry_run else False

    print(f"\n==> Xulosa")
    print(f"    HTML fayllar ko'rildi:     {stats['html_total']}")
    print(f"    Tool sahifalari:           {stats['tool_pages']}")
    print(f"    Loader {action.lower()}:            {stats['loader_added']}")
    print(f"    Slot (yuqori) {action.lower()}:     {stats['slot_top_added']}")
    print(f"    Slot (pastki) {action.lower()}:     {stats['slot_bottom_added']}")
    print(f"    styles.css o'zgardi:       {css_changed}")
    print(f"    ads.txt o'zgardi:          {ads_changed}")

    if not args.remove and not args.dry_run and stats["loader_added"] > 0:
        print(f"\n==> Keyingi qadamlar")
        print(f"    1. AdSense'da 2 ta In-article ad unit yarat.")
        print(f"    2. Ushbu skriptni och: scripts/add_adsense.py")
        print(f"    3. SLOT_TOP va SLOT_BOTTOM qiymatlarini AdSense'dan olingan slot ID'lar bilan almashtir.")
        print(f"    4. Fayllardagi joriy placeholder'larni yangilash uchun:")
        print(f"       python3 scripts/add_adsense.py --remove && python3 scripts/add_adsense.py")
        print(f"    5. AdSense dashboard'da domain'ni tasdiqla (ads.txt endi sayt ildizida).")

if __name__ == "__main__":
    main()
