"""Shared pieces for the figure scripts: palette, HTML wrapper, note embedding, export."""
import base64, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = Path("/home/box/agent-data/diagram-design-kit")
PAL = {
    "light": dict(paper="#F6F2EA", ink="#1B1A18", muted="#5D5A53", rule="#D2CBBC", accent="#A3123A", tint="rgba(163,18,58,0.08)"),
    "dark": dict(paper="#141311", ink="#EFEAE0", muted="#A9A398", rule="#3A3731", accent="#E2486E", tint="rgba(226,72,110,0.12)"),
}
SERIF = "'Source Serif 4','Source Serif Pro',Georgia,serif"
SANS = "'IBM Plex Sans','Helvetica Neue',Arial,sans-serif"


def note_img(key, mode, x, y, w):
    """Embed a rendered handwriting PNG at (x, y) with width w."""
    from PIL import Image
    p = ROOT / "docs" / "hand" / f"{key}-{mode}.png"
    im = Image.open(p)
    h = round(w * im.height / im.width)
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'


def wrap(slug, title, desc, w, h, body, mode):
    c = PAL[mode]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>{title}</title>
<style>*{{margin:0;padding:0;box-sizing:border-box}}body{{background:{c['paper']};padding:0}}
.diagram-container{{overflow-x:auto}}svg{{display:block;min-width:{w}px;width:{w}px}}</style></head>
<body><div class="diagram-container">
<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{slug}-title {slug}-desc">
<title id="{slug}-title">{title}</title><desc id="{slug}-desc">{desc}</desc>
<defs>
<marker id="{slug}-ar" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c['muted']}"/></marker>
<marker id="{slug}-ac" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c['accent']}"/></marker>
</defs>
<rect width="100%" height="100%" fill="{c['paper']}"/>
{body}
</svg></div></body></html>"""


def export(html_path: Path, png_path: Path, check=True):
    if check:
        for s in ("self_check.py", "verify_geometry.py"):
            r = subprocess.run([sys.executable, str(KIT / "scripts" / s), str(html_path)], capture_output=True, text=True)
            print(s, "->", (r.stdout + r.stderr).strip().splitlines()[-1:] or r.returncode)
    r = subprocess.run(["/workspace/tools-venv-pw/bin/python", str(KIT / "scripts" / "export_png.py"), str(html_path), str(png_path), "2"],
                       capture_output=True, text=True)
    print("export", png_path.name, r.returncode, r.stderr.strip()[-200:])
