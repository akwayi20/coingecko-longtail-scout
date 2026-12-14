"""Generate README screenshots (SVG + PNG) and a short demo video.

Uses labelled demo-mode reports only. Requires Pillow + ffmpeg for PNG/MP4;
SVG generation is stdlib-only.
"""
from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from token_scout.agent import build_report  # noqa: E402

ASSETS = ROOT / "assets"


def svg_card(report: dict, title: str) -> str:
    flags = report["flags"][:5]
    rows = "".join(
        f'<text x="48" y="{300 + i * 44}" font-size="21" fill="#e8eefc">'
        f'[{html.escape(f["severity"])}] {html.escape(f["code"])} (+{f["points"]}) — '
        f'{html.escape(f["evidence"][:74])}</text>' for i, f in enumerate(flags))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
<rect width="1280" height="720" fill="#0b1220"/>
<text x="48" y="70" font-family="sans-serif" font-size="40" font-weight="bold" fill="#ffffff">🦎 LongTail Scout — {html.escape(title)}</text>
<text x="48" y="115" font-family="sans-serif" font-size="22" fill="#9fb0d0">Demo mode · SAMPLE DATA · Data by CoinGecko API in live mode · Not financial advice</text>
<text x="48" y="205" font-family="sans-serif" font-size="64" font-weight="bold" fill="#34d399">{report["risk_score_0_100"]}/100 {html.escape(report["risk_level"])} risk</text>
<text x="48" y="250" font-family="sans-serif" font-size="23" fill="#e8eefc">{html.escape(report["summary"][:118])}</text>
<g font-family="sans-serif">{rows}</g>
<text x="48" y="680" font-family="sans-serif" font-size="20" fill="#9fb0d0">Every flag cites its evidence · CoinGecko data + Solana read-only RPC · EN/FR</text>
</svg>
'''


def main() -> int:
    ASSETS.mkdir(exist_ok=True)
    reports = [("01-high-risk-demo", build_report("meme"), "high-risk long-tail token"),
               ("02-lower-risk-demo", build_report("solana"), "lower-risk token"),
               ("03-french-report", build_report("meme", lang="fr"), "rapport en français")]
    for name, report, title in reports:
        (ASSETS / f"{name}.svg").write_text(svg_card(report, title))
        print("wrote", name + ".svg")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Pillow missing: SVG only")
        return 0
    font = ImageFont.load_default(size=30)
    small = ImageFont.load_default(size=22)
    frames = []
    for name, report, title in reports:
        img = Image.new("RGB", (1280, 720), (11, 18, 32))
        d = ImageDraw.Draw(img)
        d.text((48, 40), f"LongTail Scout — {title}", font=font, fill="white")
        d.text((48, 95), "Demo mode - SAMPLE DATA - Not financial advice", font=small, fill=(159, 176, 208))
        d.text((48, 150), f"{report['risk_score_0_100']}/100 {report['risk_level']} risk",
               font=ImageFont.load_default(size=56), fill=(52, 211, 153))
        y = 250
        for flag in report["flags"][:6]:
            d.text((48, y), f"[{flag['severity']}] {flag['code']} (+{flag['points']})",
                   font=small, fill=(232, 238, 252))
            d.text((48, y + 28), flag["evidence"][:96], font=small, fill=(159, 176, 208))
            y += 68
        d.text((48, 675), "Every flag cites evidence - CoinGecko + Solana read-only - EN/FR",
               font=small, fill=(159, 176, 208))
        png = ASSETS / f"{name}.png"
        img.save(png)
        frames.append(png)
        print("wrote", png.name)
    concat = ASSETS / "frames.txt"
    concat.write_text("".join(f"file '{p.name}'\nduration 8\n" for p in frames)
                      + f"file '{frames[-1].name}'\n")
    out = ASSETS / "demo.mp4"
    result = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", str(out)],
        capture_output=True, text=True)
    print("demo.mp4", "ok" if result.returncode == 0 else result.stderr[-400:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
