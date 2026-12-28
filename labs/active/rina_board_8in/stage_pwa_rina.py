"""
Stage MW_312 Rina-chan Board onto `pwa_public/` (`https://cosplaydad3d.web.app/rina/`)
======================================================================================
1. Copies official PDFs into `pwa_public/files/guides/`
2. Builds two clean self-contained direct-download ZIPs + standalone editable `.docx` in
   `pwa_public/files/dl/rina_board_mw312/`
3. Copies web-optimized gallery renders into `pwa_public/images/rina_mw312/`
4. Generates a sleek mobile-friendly landing page `pwa_public/rina/index.html` so you can
   share ONE clean link (`https://cosplaydad3d.web.app/rina/`) straight to the cosplayer!
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from PIL import Image

from cosplaydad.config import find_drive_root, find_workspace_root

LAB_DIR = Path(__file__).resolve().parent
WS = find_workspace_root()
DRIVE = find_drive_root()

MW_DIR = DRIVE / "04_MakerWorld_Models" / "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask"
MWR_DIR = MW_DIR / "MakerWorld_Ready"
STL_E1 = MW_DIR / "04_Final_STLs_mm" / "Edition1_8in_LCD"
STL_E2 = MW_DIR / "04_Final_STLs_mm" / "Edition2_LowTech_Magnetic"
THREEMF_DIR = MW_DIR / "06_Bambu_3MF_Profile"
PI_DIR = LAB_DIR / "pi_software"

PWA = WS / "pwa_public"
PWA_GUIDES = PWA / "files" / "guides"
PWA_DL = PWA / "files" / "dl" / "rina_board_mw312"
PWA_IMG = PWA / "images" / "rina_mw312"
PWA_PAGE = PWA / "rina"

for d in (PWA_GUIDES, PWA_DL, PWA_IMG, PWA_PAGE):
    d.mkdir(parents=True, exist_ok=True)


def stage_assets():
    # 1. Sync official PDFs into pwa_public/files/guides/
    guide_pdf = PWA_GUIDES / "MW_312_Rina_Mask_Build_Guide_And_BOM.pdf"
    faces_pdf = PWA_GUIDES / "MW_312_Rina_16_Faces_Printable_USLetter.pdf"
    code_pdf = PWA_GUIDES / "MW_312_Rina_Pi_Zero_2W_Python_Code.pdf"
    shutil.copy2(MWR_DIR / "12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf", guide_pdf)
    shutil.copy2(MWR_DIR / "13_DOC_Rina_16_Faces_Printable_USLetter.pdf", faces_pdf)
    shutil.copy2(MWR_DIR / "15_DOC_Pi_Zero_2W_Python_Code.pdf", code_pdf)

    # Standalone editable Word 16-face pack in dl/
    faces_docx_dl = PWA_DL / "Rina_16_Faces_Editable_Templates.docx"
    shutil.copy2(MWR_DIR / "14_DOC_Rina_16_Faces_Editable.docx", faces_docx_dl)

    # 2. Build self-contained ZIP for Edition 2 (Low-Tech Magnetic Quick-Swap — Primary for her!)
    z2_path = PWA_DL / "Rina_LowTech_Magnetic_Kit_STLs_3MF_16Faces.zip"
    with zipfile.ZipFile(z2_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for stl in sorted(STL_E2.glob("*.stl")):
            zf.write(stl, f"01_STLs_LowTech_Magnetic/{stl.name}")
        zf.write(
            THREEMF_DIR / "MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf",
            "02_Bambu_Studio_3MF/MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf",
        )
        zf.write(guide_pdf, "03_Build_Guide_And_16_Faces/Rina_Mask_Build_Guide_And_BOM.pdf")
        zf.write(faces_pdf, "03_Build_Guide_And_16_Faces/Rina_16_Faces_Printable_USLetter_100pct.pdf")
        zf.write(faces_docx_dl, "03_Build_Guide_And_16_Faces/Rina_16_Faces_Editable_Templates.docx")

    # 3. Build self-contained ZIP for Edition 1 (8-Inch 4:3 IPS LCD + Pi Zero 2 W Electronic Kit!)
    z1_path = PWA_DL / "Rina_8in_LCD_Electronic_Kit_STLs_3MF_PiCode.zip"
    with zipfile.ZipFile(z1_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for stl in sorted(STL_E1.glob("*.stl")):
            zf.write(stl, f"01_STLs_8in_LCD_Electronic/{stl.name}")
        zf.write(
            THREEMF_DIR / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf",
            "02_Bambu_Studio_3MF/MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf",
        )
        zf.write(guide_pdf, "03_Build_Guide/Rina_Mask_Build_Guide_And_BOM.pdf")
        zf.write(code_pdf, "03_Build_Guide/Rina_Pi_Zero_2W_Python_Code.pdf")
        for fn in ("rina_face_os.py", "README_PI_SETUP.md"):
            zf.write(PI_DIR / fn, f"04_Raspberry_Pi_Zero_2W_Software/{fn}")
        for png in sorted((PI_DIR / "faces").glob("*.png")):
            zf.write(png, f"04_Raspberry_Pi_Zero_2W_Software/faces/{png.name}")

    # 4. Copy web-optimized 1400px gallery JPGs into pwa_public/images/rina_mw312/
    gallery_map = [
        ("06_Gallery_1_LowTech_Hero_And_FlipUp_CAD_4x3.jpg", "01_lowtech_hero.jpg"),
        ("07_Gallery_2_LowTech_Exploded_Magnetic_Swap_CAD_4x3.jpg", "02_lowtech_exploded.jpg"),
        ("08_Gallery_3_LowTech_All_Parts_Knolling_CAD_4x3.jpg", "03_lowtech_parts.jpg"),
        ("11_Gallery_7_16_Character_Faces_Pack_4x3.jpg", "04_16_faces_grid.jpg"),
        ("09_Gallery_4_8in_LCD_Hero_And_FlipUp_CAD_4x3.jpg", "05_lcd_hero.jpg"),
        ("10_Gallery_5_8in_LCD_Exploded_Electronics_CAD_4x3.jpg", "06_lcd_exploded.jpg"),
        ("10b_Gallery_6_8in_LCD_All_Parts_Knolling_CAD_4x3.jpg", "07_lcd_parts.jpg"),
        ("11b_Gallery_8_Bambu_Build_Plates_CAD_4x3.jpg", "08_bambu_plates.jpg"),
    ]
    for src_name, dst_name in gallery_map:
        im = Image.open(MWR_DIR / src_name).convert("RGB")
        im.thumbnail((1400, 1050), Image.Resampling.LANCZOS)
        im.save(PWA_IMG / dst_name, quality=88, optimize=True)

    # 5. Build gorgeous standalone project hub page: pwa_public/rina/index.html
    z2_mb = z2_path.stat().st_size / (1024 * 1024)
    z1_mb = z1_path.stat().st_size / (1024 * 1024)
    g_mb = guide_pdf.stat().st_size / (1024 * 1024)
    f_mb = faces_pdf.stat().st_size / (1024 * 1024)

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Rina-chan Board Cosplay Mask (Both Editions) — @CosplayDad3D</title>
  <meta name="description" content="Free 3D-printable Rina-chan Board cosplay mask in two complete editions: Easy ~$15 Low-Tech Magnetic Quick-Swap (16 printable faces) + Full 8-Inch LCD Raspberry Pi Zero 2 W edition." />
  <style>
    :root {{
      --bg: #0e1118; --card: #161b26; --border: #283246;
      --cyan: #22d3ee; --pink: #f44898; --text: #f3f6fc; --muted: #9aa7bf;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: radial-gradient(circle at top, #182235 0%, var(--bg) 52%);
      color: var(--text); line-height: 1.55;
    }}
    .wrap {{ max-width: 1120px; margin: 0 auto; padding: 28px 18px 64px; }}
    .topbar {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 24px; }}
    .brand {{ font-weight: 800; letter-spacing: .04em; color: var(--cyan); text-decoration: none; font-size: 1rem; }}
    .pill {{ display: inline-block; background: rgba(244,72,152,.16); border: 1px solid var(--pink); color: #ff9ccc; padding: 4px 12px; border-radius: 999px; font-size: .82rem; font-weight: 700; }}
    h1 {{ font-size: clamp(1.8rem, 4vw, 2.8rem); margin: 8px 0 10px; line-height: 1.12; }}
    .lead {{ color: var(--muted); max-width: 780px; font-size: 1.05rem; margin: 0 0 26px; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px; margin-bottom: 30px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 22px; }}
    .card.pink {{ border-color: rgba(244,72,152,.55); }}
    .card.cyan {{ border-color: rgba(34,211,238,.55); }}
    .card h2 {{ margin: 0 0 8px; font-size: 1.3rem; }}
    .card ul {{ padding-left: 20px; margin: 12px 0 18px; color: var(--muted); }}
    .card li {{ margin-bottom: 6px; }}
    .btn {{
      display: inline-block; padding: 12px 18px; border-radius: 12px; font-weight: 700;
      text-decoration: none; margin: 5px 6px 5px 0; font-size: .95rem; transition: transform .12s;
    }}
    .btn:hover {{ transform: translateY(-1px); }}
    .btn-pink {{ background: var(--pink); color: #fff; }}
    .btn-cyan {{ background: var(--cyan); color: #05161e; }}
    .btn-ghost {{ background: #222a3a; color: var(--text); border: 1px solid var(--border); }}
    .docs-bar {{
      background: var(--card); border: 1px solid var(--border); border-radius: 18px;
      padding: 20px 22px; margin-bottom: 34px;
    }}
    .docs-bar h3 {{ margin: 0 0 10px; color: var(--cyan); }}
    .gallery-title {{ font-size: 1.45rem; margin: 30px 0 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }}
    .shot {{
      background: var(--card); border: 1px solid var(--border); border-radius: 14px;
      overflow: hidden;
    }}
    .shot img {{ width: 100%; display: block; }}
    .shot figcaption {{ padding: 10px 14px; font-size: .9rem; color: var(--muted); }}
    footer {{ margin-top: 48px; text-align: center; color: var(--muted); font-size: .9rem; }}
    footer a {{ color: var(--cyan); }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="/">← @CosplayDad3D Builder Hub</a>
      <span class="pill">MW_312 • FREE DUAL-EDITION COSPLAY KIT</span>
    </div>

    <h1>Rina-chan Board Flip-Up Cosplay Mask</h1>
    <p class="lead">
      Two complete, zero-support 3D-printable builds tuned for <strong>Bambu PLA Tough</strong> (fits any 256×256 mm build plate):
      an easy <strong>~$15 Low-Tech Magnetic Quick-Swap Edition</strong> with 16 printable character faces, AND the full
      <strong>8-Inch 4:3 IPS LCD + Raspberry Pi Zero 2 W Electronic Edition</strong> with zero black rim showing.
    </p>

    <div class="cards">
      <div class="card pink">
        <h2>✨ Edition 2: Easy Low-Tech Magnetic (~$15 Build)</h2>
        <ul>
          <li><strong>Exact reference silhouette</strong> (174 × 152 mm, slim silver bezel, zero electronics!).</li>
          <li><strong>1-second magnetic face swaps:</strong> pop off the 6-magnet silver frame, drop in any of the <strong>16 printable cardstock faces</strong> (or 3D-printed starter plates), snap back on!</li>
          <li><strong>Clear vision:</strong> open eye window with recessed black eye-mesh shelf + flip-up headphones (or hidden 3/4" elastic strap slots).</li>
          <li><strong>Print specs:</strong> ~214 g PLA Tough, 6 single-color plates, 0 supports!</li>
        </ul>
        <a class="btn btn-pink" href="/files/dl/rina_board_mw312/Rina_LowTech_Magnetic_Kit_STLs_3MF_16Faces.zip" download>
          ⬇ Download Low-Tech Kit ZIP ({z2_mb:.1f} MB)
        </a>
      </div>

      <div class="card cyan">
        <h2>⚡ Edition 1: 8-Inch LCD Electronic (Pi Zero 2 W)</h2>
        <ul>
          <li><strong>Zero black rim showing:</strong> sculpted silver bezel hides 100% of the 8-inch HJ080IA-01E screen border.</li>
          <li><strong>Zero-kink 92° flip-up hinge:</strong> silicone wires route through the center of the hollow right earcup axle with a bolted retainer cap + magnetic detents.</li>
          <li><strong>Zero 3rd-party app lock-in:</strong> open-source Python switcher (4 earcup buttons + local phone browser remote + 16 1024×768 PNG faces).</li>
          <li><strong>Print specs:</strong> ~356 g PLA Tough, 8 single-color plates, 0 supports!</li>
        </ul>
        <a class="btn btn-cyan" href="/files/dl/rina_board_mw312/Rina_8in_LCD_Electronic_Kit_STLs_3MF_PiCode.zip" download>
          ⬇ Download 8-Inch LCD Kit ZIP ({z1_mb:.1f} MB)
        </a>
      </div>
    </div>

    <div class="docs-bar">
      <h3>📄 Step-by-Step Build Guide &amp; 16 Printable Character Faces</h3>
      <a class="btn btn-ghost" href="/files/guides/MW_312_Rina_Mask_Build_Guide_And_BOM.pdf" target="_blank">
        📖 Illustrated Build Guide &amp; BOM (PDF, {g_mb:.1f} MB)
      </a>
      <a class="btn btn-pink" href="/files/guides/MW_312_Rina_16_Faces_Printable_USLetter.pdf" target="_blank">
        🎭 16 Character Faces — Print 100% PDF ({f_mb:.1f} MB)
      </a>
      <a class="btn btn-ghost" href="/files/dl/rina_board_mw312/Rina_16_Faces_Editable_Templates.docx" download>
        📝 16 Character Faces — Editable Word (.docx)
      </a>
      <a class="btn btn-ghost" href="/files/guides/MW_312_Rina_Pi_Zero_2W_Python_Code.pdf" target="_blank">
        💻 Pi Zero 2 W Python Code (Copy-Paste PDF)
      </a>
    </div>

    <h2 class="gallery-title">🎭 16 Included Character Expressions</h2>
    <figure class="shot" style="margin:0 0 28px;">
      <img src="/images/rina_mw312/04_16_faces_grid.jpg" alt="16 Included Rina Character Expressions" />
      <figcaption>All 16 expressions come ready to print at exact 1:1 millimeter scale (PDF + editable Word .docx) AND as 1024×768 PNGs for the 8-inch LCD edition!</figcaption>
    </figure>

    <h2 class="gallery-title">🛠️ Full 3D CAD Renders — Low-Tech Magnetic &amp; 8-Inch LCD Editions</h2>
    <div class="grid">
      <figure class="shot">
        <img src="/images/rina_mw312/01_lowtech_hero.jpg" alt="Low-Tech Edition Down and Flipped Up" />
        <figcaption>Low-Tech Magnetic Edition: 0° Down (clear see-through mesh eye slots) and 92° Flipped Up clearing wigs cleanly.</figcaption>
      </figure>
      <figure class="shot">
        <img src="/images/rina_mw312/02_lowtech_exploded.jpg" alt="Low-Tech Magnetic Exploded Sandwich" />
        <figcaption>Exploded Low-Tech Assembly: Magnetic Silver Frame + Paper/Rigid Faceplate + Eye Mesh + Rear Carrier + Flip-Up Headphones.</figcaption>
      </figure>
      <figure class="shot">
        <img src="/images/rina_mw312/03_lowtech_parts.jpg" alt="Low-Tech All 10 Parts" />
        <figcaption>All 10 Low-Tech printable parts — prints flat with zero supports (~214 g PLA Tough).</figcaption>
      </figure>
      <figure class="shot">
        <img src="/images/rina_mw312/05_lcd_hero.jpg" alt="8-Inch LCD Edition Down and Flipped Up" />
        <figcaption>8-Inch 4:3 IPS LCD Edition: zero black rim, 15.8 mm nose clearance, and 92° overhead flip-up lock.</figcaption>
      </figure>
      <figure class="shot">
        <img src="/images/rina_mw312/06_lcd_exploded.jpg" alt="8-Inch LCD Exploded Electronics" />
        <figcaption>Exploded 8-Inch LCD Electronics: Bezel, LCD, Rear Cradle, Vented Pi Shroud, Hollow Wire Pivot, and Anker Rear Dock.</figcaption>
      </figure>
      <figure class="shot">
        <img src="/images/rina_mw312/07_lcd_parts.jpg" alt="8-Inch LCD All Parts" />
        <figcaption>All 8-Inch LCD printable parts — zero supports, single-color-per-plate (~356 g PLA Tough).</figcaption>
      </figure>
    </div>

    <figure class="shot" style="margin:20px 0 0;">
      <img src="/images/rina_mw312/08_bambu_plates.jpg" alt="Bambu Studio Multi-Plate .3mf Profiles" />
      <figcaption>Pre-packed, audited Bambu Studio multi-plate .3mf profiles for BOTH editions (0.20 mm Standard, 4 walls, 25% Gyroid, 0 supports).</figcaption>
    </figure>

    <footer>
      Need a hand printing, gluing magnets, or setting up the Pi? Ask anytime on the
      <a href="/">@CosplayDad3D Builder Support Hub</a>!
    </footer>
  </div>
</body>
</html>
"""
    (PWA_PAGE / "index.html").write_text(html, encoding="utf-8")
    print(f"STAGED PWA PAGE: {PWA_PAGE / 'index.html'}")
    print(f"  Low-Tech ZIP: {z2_path} ({z2_mb:.2f} MB)")
    print(f"  8in LCD ZIP : {z1_path} ({z1_mb:.2f} MB)")
    print(f"  Guides PDFs : 3 copied to {PWA_GUIDES}")


if __name__ == "__main__":
    stage_assets()
