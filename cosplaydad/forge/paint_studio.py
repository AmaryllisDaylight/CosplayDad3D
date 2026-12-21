"""
Gemini Paint Concept Lookbook & Cosplay Paint Recipe Studio (`paint_studio.py`)
===============================================================================
Generates 4 photorealistic cosplay painted finish studies of the **exact forged geometry**
plus a structured step-by-step Cosplay Paint Recipe per card:
  Primer -> Basecoat -> Wash / Recess Shade -> Edge Drybrush -> Weathering -> Clearcoat.

Reads `GEMINI_API_KEY` from environment or repo `.env` (never prints or commits keys!).
When no API key is configured, returns curated studio finish cards + authentic recipes
with `mode="recipe_preview"` so the UI remains crisp and honest until the user adds a key.
"""

from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.config import find_workspace_root


FINISH_PRESETS: Dict[str, Dict[str, Any]] = {
    "ember_bronze": {
        "label": "Ember Bronze",
        "code": "01",
        "led_hex": "#ff9e2c",
        "led_label": "EmberCore Amber LED",
        "accent": "#f97316",
        "swatch": ["#1f130c", "#6c4828", "#b97a45", "#ff9e2c"],
        "prompt": "antiqued hammered bronze armor with deep blackened bronze recesses, subtle burnt-copper edge highlights, warm molten amber glowing LED light radiating through openwork filigree slits",
        "recipe": {
            "primer": "Matte Black Filler Primer (Rust-Oleum 2X)",
            "basecoat": "Brushed Dark Bronze (Vallejo Metal Color Exhaust + Gold 3:1)",
            "wash": "Burnt Umber & Black Oil Wash wiped off raised ridges",
            "drybrush": "Bright Antique Copper + light Rub'n'Buff Gold Leaf on crests",
            "weathering": "Soot darkening in lower flutes, tiny bright steel chip ticks",
            "clearcoat": "Satin Polyurethane (keeps metallic sheen soft, kills plastic gloss)",
        },
    },
    "carian_silver": {
        "label": "Carian Silver",
        "code": "02",
        "led_hex": "#38bdf8",
        "led_label": "Cold Cyan Arcane LED",
        "accent": "#38bdf8",
        "swatch": ["#111926", "#4b5a70", "#c8d4e3", "#38bdf8"],
        "prompt": "royal elven-gothic brushed silver-steel cosplay armor with cold blue-black gunmetal recesses, mirror-beveled trim edges, cool glacial cyan LED glow spilling from inner diffuser",
        "recipe": {
            "primer": "Gloss Black Primer (crucial under metallics)",
            "basecoat": "Airbrushed Duraluminium / Chrome Silver (Alclad or Vallejo)",
            "wash": "Payne's Grey / Indigo Pin Wash inside filigree seams",
            "drybrush": "Titanium Bright Silver along bevels & spire tips",
            "weathering": "Subtle blue-steel heat bloom near vent apertures",
            "clearcoat": "Semi-Gloss Lacquer (protects silver mirror finish)",
        },
    },
    "verdigris_patina": {
        "label": "Verdigris Patina",
        "code": "03",
        "led_hex": "#2dd4bf",
        "led_label": "Sea-Glass Teal LED",
        "accent": "#10b981",
        "swatch": ["#10201f", "#2f6b64", "#8a6239", "#5eead4"],
        "prompt": "ancient sunken oxidized copper armor with turquoise-verdigris mineral crust inside carved recesses, burnished raw copper high spots, warm sea-teal internal LED glow",
        "recipe": {
            "primer": "Matte Red-Oxide / Black Primer",
            "basecoat": "Hammered Aged Copper Acrylic",
            "wash": "Nihilakh Oxide / Verdigris Turquoise pooled heavily in crevices",
            "drybrush": "Raw Penny Copper on sharp outer ridges only",
            "weathering": "Chalky matte pale-teal stipple around rivets & lower cuffs",
            "clearcoat": "Ultra-Matte Varnish over patina, gloss brush-on over raised copper",
        },
    },
    "molten_obsidian": {
        "label": "Molten Obsidian",
        "code": "04",
        "led_hex": "#fb923c",
        "led_label": "Volcanic Magma LED",
        "accent": "#ea580c",
        "swatch": ["#0c0d10", "#22252c", "#d4a84f", "#f97316"],
        "prompt": "volcanic matte obsidian basalt cosplay armor inlaid with thin kintsugi antique gold trim lines and blazing molten lava-orange EmberCore LED light pouring from inner seams",
        "recipe": {
            "primer": "Flat Charcoal Black Primer",
            "basecoat": "Textured Obsidian Black + Graphitic Charcoal stipple",
            "wash": "Matte Ash-Grey Dry Dust in deep micro-texture",
            "drybrush": "Kintsugi Old Gold fine-brush trim + soft orange bounce OSL near slits",
            "weathering": "Fine scorch feathering along openwork apertures",
            "clearcoat": "Dead-Flat Matte on stone body, satin on gold trim",
        },
    },
    "battle_worn_iron": {
        "label": "Battle-Worn Iron",
        "code": "05",
        "led_hex": "#f59e0b",
        "led_label": "Forge Furnace LED",
        "accent": "#94a3b8",
        "swatch": ["#141518", "#3d4149", "#9ba3b0", "#f59e0b"],
        "prompt": "heavy hand-forged medieval blackened iron armor with scraped bright steel parry scratches, subtle rust warmth around rivets, warm forge-ember light inside crevices",
        "recipe": {
            "primer": "Black Filler Primer (leave light sanding streaks for grain)",
            "basecoat": "Gunmetal Iron + Black dry-stipple",
            "wash": "50/50 Raw Umber + Black grime wash + tiny Burnt Sienna rust dots",
            "drybrush": "Graphite Powder buff + Silver edge-chip sponge",
            "weathering": "Diagonal parry scratch lines on outer face",
            "clearcoat": "Satin-Matte Sealant (preserves raw wrought-iron tooth)",
        },
    },
    "arcane_gold": {
        "label": "Arcane Gold",
        "code": "06",
        "led_hex": "#a78bfa",
        "led_label": "Violet Astral LED",
        "accent": "#eab308",
        "swatch": ["#1c1528", "#7c5c1d", "#f0c954", "#a78bfa"],
        "prompt": "ornate cathedral paladin antique gold armor with deep violet-brown enamel recesses, jewel-bright champagne gold crests, ethereal arcane violet LED glow through openwork windows",
        "recipe": {
            "primer": "Warm Dark Brown / Gloss Black Primer",
            "basecoat": "Rich Burnished Gold (Vallejo Liquid Gold or Retributor Armor)",
            "wash": "Reikland Fleshshade + touch of Druchii Violet in shadows",
            "drybrush": "Pale Champagne Gold / Silver-Gold mix on highest edges",
            "weathering": "Light ivory dust in lower border folds",
            "clearcoat": "Satin Clearcoat (rich heirloom sheen)",
        },
    },
}


def _load_gemini_api_key() -> Optional[str]:
    """Safely look up GEMINI_API_KEY / GOOGLE_API_KEY without ever logging its value."""
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        v = os.environ.get(k)
        if v and v.strip():
            return v.strip()
    ws = find_workspace_root()
    for env_path in (ws / ".env", ws / "gem_image_studio" / ".env"):
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if s.startswith("#") or "=" not in s:
                    continue
                key, val = s.split("=", 1)
                if key.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and val.strip().strip('"').strip("'"):
                    return val.strip().strip('"').strip("'")
    return None


def _compose_tinted_preview(
    base_img: Optional[Image.Image],
    preset: Dict[str, Any],
    title: str,
    width: int = 768,
    height: int = 768,
) -> Image.Image:
    """
    Create a crisp color-graded finish study preview from the captured 3D clay/snapshot
    render when live Gemini image generation is unavailable (clearly labeled as preview).
    """
    def _hex_rgb(hx: str):
        hx = hx.lstrip("#")
        return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))

    sw = [_hex_rgb(c) for c in preset["swatch"]]
    if base_img is not None:
        gray = base_img.convert("L").resize((width, height), Image.Resampling.LANCZOS)
        import numpy as np
        arr = np.asarray(gray, dtype=np.float32) / 255.0
        # 3-stop gradient map (shadow -> mid -> highlight) + subtle LED edge bloom
        c0, c1, c2, ce = [np.array(c, dtype=np.float32) for c in sw]
        rgb = np.zeros((height, width, 3), dtype=np.float32)
        m1 = arr < 0.55
        t1 = np.clip(arr / 0.55, 0.0, 1.0)[..., None]
        t2 = np.clip((arr - 0.55) / 0.45, 0.0, 1.0)[..., None]
        rgb = np.where(m1[..., None], c0 * (1.0 - t1) + c1 * t1, c1 * (1.0 - t2) + c2 * t2)
        # Warm rim/glow tint in brightest inner slits
        glow_mask = np.clip((arr - 0.78) / 0.22, 0.0, 1.0)[..., None]
        rgb = np.clip(rgb + ce * glow_mask * 0.42, 0, 255).astype(np.uint8)
        out = Image.fromarray(rgb, "RGB")
    else:
        out = Image.new("RGB", (width, height), sw[0])
        dr = ImageDraw.Draw(out)
        for y in range(height):
            t = y / max(1, height - 1)
            col = tuple(int(sw[0][i] * (1 - t) + sw[1][i] * t) for i in range(3))
            dr.line([(0, y), (width, y)], fill=col)

    dr = ImageDraw.Draw(out, "RGBA")
    # Dark bottom vignette strip
    for y in range(height - 130, height):
        alpha = int(210 * ((y - (height - 130)) / 130.0))
        dr.line([(0, y), (width, y)], fill=(7, 11, 20, alpha))

    font_big = ImageFont.load_default()
    try:
        fp = Path(r"C:\Windows\Fonts\bahnschrift.ttf")
        if fp.exists():
            font_big = ImageFont.truetype(str(fp), 30)
            font_sm = ImageFont.truetype(str(fp), 18)
        else:
            font_sm = font_big
    except Exception:
        font_sm = font_big

    dr.text((24, 20), f"{preset['label']}", fill=(248, 250, 252, 240), font=font_big)
    dr.text((24, height - 48), f"{preset['code']} // {preset['label']} & {preset['led_label']}", fill=(226, 232, 240, 235), font=font_sm)
    return out


def generate_paint_lookbook(
    item_title: str,
    selected_preset: str = "ember_bronze",
    custom_prompt: str = "",
    reference_image_bytes: Optional[bytes] = None,
    out_dir: Optional[Path] = None,
    preset_keys: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate 4 paint & weathering concept studies + structured Cosplay Paint Recipes.
    Uses `google.genai` when `GEMINI_API_KEY` is configured; otherwise transparently
    produces high-contrast color-graded geometry study previews + full real paint recipes.
    """
    keys = preset_keys or []
    if not keys:
        keys = [selected_preset] if selected_preset in FINISH_PRESETS else ["ember_bronze"]
        for k in ("carian_silver", "verdigris_patina", "molten_obsidian", "ember_bronze"):
            if k not in keys and len(keys) < 4:
                keys.append(k)
    keys = keys[:4]

    api_key = _load_gemini_api_key()
    base_img: Optional[Image.Image] = None
    if reference_image_bytes:
        try:
            base_img = Image.open(io.BytesIO(reference_image_bytes)).convert("RGB")
        except Exception:
            base_img = None

    used_mode = "recipe_graded_preview"
    gemini_error: Optional[str] = None
    client = None
    if api_key:
        try:
            from google import genai  # type: ignore
            client = genai.Client(api_key=api_key)
        except Exception as exc:
            gemini_error = str(exc)[:200]

    studies: List[Dict[str, Any]] = []
    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

    for idx, pk in enumerate(keys, start=1):
        preset = FINISH_PRESETS.get(pk, FINISH_PRESETS["ember_bronze"])
        prompt_text = (
            f"Photorealistic studio product photograph of this exact 3D-printed cosplay armor piece "
            f"({item_title}), keeping the exact silhouette, bevels, and openwork geometry unchanged. "
            f"Painted finish: {preset['prompt']}. "
            + (f"Additional art direction: {custom_prompt.strip()}. " if custom_prompt.strip() else "")
            + "Dark obsidian museum studio backdrop, dramatic rim light, ultra-sharp macro texture, no text or watermarks."
        )

        img_out: Optional[Image.Image] = None
        if client is not None:
            try:
                from google.genai import types  # type: ignore
                contents: List[Any] = [prompt_text]
                if base_img is not None:
                    buf = io.BytesIO()
                    base_img.save(buf, format="PNG")
                    contents.append(types.Part.from_bytes(data=buf.getvalue(), mime_type="image/png"))
                resp = client.models.generate_content(
                    model="gemini-2.5-flash-image",
                    contents=contents,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
                )
                for cand in (resp.candidates or []):
                    for part in (cand.content.parts or []):
                        if getattr(part, "inline_data", None) and part.inline_data.data:
                            img_out = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                            used_mode = "gemini_live"
                            break
                    if img_out is not None:
                        break
            except Exception as exc:
                gemini_error = str(exc)[:220]

        if img_out is None:
            img_out = _compose_tinted_preview(base_img, preset, item_title)

        # Save lightweight JPG (< 300 KB) & base64 data URL for instant browser display
        img_out_sm = img_out.copy()
        img_out_sm.thumbnail((820, 820), Image.Resampling.LANCZOS)
        buf_jpg = io.BytesIO()
        img_out_sm.save(buf_jpg, format="JPEG", quality=84, optimize=True)
        jpg_bytes = buf_jpg.getvalue()
        saved_path = None
        if out_dir is not None:
            sp = out_dir / f"paint_study_{idx:02d}_{pk}.jpg"
            sp.write_bytes(jpg_bytes)
            saved_path = str(sp)

        studies.append({
            "index": idx,
            "preset_id": pk,
            "label": preset["label"],
            "code": f"{idx:02d}",
            "caption": f"{idx:02d} // {preset['label']} & {preset['led_label']}",
            "led_hex": preset["led_hex"],
            "accent": preset["accent"],
            "swatch": preset["swatch"],
            "recipe": preset["recipe"],
            "image_path": saved_path,
            "image_data_url": "data:image/jpeg;base64," + base64.b64encode(jpg_bytes).decode("ascii"),
            "generated_by": "gemini" if (img_out is not None and used_mode == "gemini_live") else "geometry_graded_preview",
        })

    return {
        "item_title": item_title,
        "mode": used_mode,
        "gemini_configured": bool(api_key),
        "note": (
            "Live Gemini paint renders generated from your exact geometry."
            if used_mode == "gemini_live"
            else "Geometry-graded finish previews + full Cosplay Paint Recipes (set GEMINI_API_KEY in .env to enable live Gemini diffusion)."
        ),
        "error": gemini_error,
        "studies": studies,
    }
