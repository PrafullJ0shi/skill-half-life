"""Render short notes as handwriting with Ductus (github.com/PrafullJ0shi/ductus).

    DUCTUS_PY=/path/to/python DUCTUS_STYLE=/path/to/private/style python scripts/hand_notes.py [key ...]

Reads scripts/phrases.json, writes transparent PNGs to docs/hand/<key>-light.png and -dark.png.
Only these rendered images are committed. The style folder (photos of the writing) stays private.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "hand"
INK = {"light": (0x1B, 0x2A, 0x6B), "dark": (0x9F, 0xB0, 0xF0)}


def render(key, text, seed):
    py, style = os.environ["DUCTUS_PY"], os.environ["DUCTUS_STYLE"]
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / key
        subprocess.run([py, "-m", "ductus.cli", "write", "--text", text, "--style", style, "--look", "profile",
                        "--fast", "--no-pdf", "--ink", "#1B2A6B", "--seed", str(seed), "-q", "-o", str(base)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        g = np.asarray(Image.open(f"{base}.png").convert("L"), dtype=float)
    alpha = np.clip((235 - g) / 140, 0, 1)
    ys, xs = np.where(alpha > 0.08)
    pad = 6
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), xs.max() + pad, ys.max() + pad)
    OUT.mkdir(parents=True, exist_ok=True)
    for mode, rgb in INK.items():
        a = (alpha * 255).astype(np.uint8)
        im = np.zeros(g.shape + (4,), dtype=np.uint8)
        im[..., 0], im[..., 1], im[..., 2], im[..., 3] = rgb[0], rgb[1], rgb[2], a
        Image.fromarray(im).crop(box).save(OUT / f"{key}-{mode}.png")


if __name__ == "__main__":
    phrases = json.loads((ROOT / "scripts" / "phrases.json").read_text())
    for key, v in phrases.items():
        if len(sys.argv) > 1 and key not in sys.argv[1:]:
            continue
        render(key, v["text"], v.get("seed", 1))
        print("rendered", key)
