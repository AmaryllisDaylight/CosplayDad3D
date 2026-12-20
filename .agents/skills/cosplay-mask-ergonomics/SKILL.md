---
name: cosplay-mask-ergonomics
description: >-
  Converts raw Tripo/AI 3D mask, half-mask, visor, and helmet sculpts (`*_v1.stl`) into adult-wearable, anatomically contoured, watertight 2-manifold cosplay STLs (`*_Clean_mm.stl`, `*_StrapBridges_mm.stl`, and flat Wig-Safe Clasp Kits) using the hybrid Headless Blender 5.2 + `manifold3d` + `build123d` + 3D Adult Head Mannequin toolchain.
  Trigger whenever the user asks to fix, wrap, hollow, scale, check face conformity, or add hidden strap attachments / visor slots / wig clasps to a cosplay mask or helmet.
---

# `cosplay-mask-ergonomics` Skill

Whenever triggered, read and follow **`c:\P\CosplayDad3D\docs\playbooks\HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md`** first!

## Core Engineering Workflow
1. **Non-Destructive Gold-Master Protection**:
   - Never modify `MW_XXAL_*` STLs unless explicitly unlocked.
   - Lock `*_v1.stl` read-only (`stat.S_IREAD`) and assert its SHA-256 is 100% unchanged after running.
2. **100% Edge-to-Edge Rear Ridge Elimination (`360°` Oversized `BackShaver` via `manifold3d`)**:
   - Guard **only** front-facing exterior sculpt triangles (`normal.y < -0.22`) — never protect Tripo's inward-jutting rear perimeter lip! Sweep a smooth $C^2$ `BackShaver` `30+ mm` past all `360°` of outer, lower, and medial borders in flat space *before* wrapping so the back is an edge-to-edge flush `~5.0 mm` shell with zero digging ridges.
3. **Parallel-Frame $C^\infty$ Anatomical Face-Wrap & True Face-Chord Sizing (Headless Blender 5.2)**:
   - On horned masks, size by **actual nose-to-temple face chord** (`~98–102 mm` for large/XL adult heads, `R_temple ≈ 88 mm`, `~50 × 28 mm` eye window -> `~305 mm` total height, which fits both Bambu H2S upright and `256³ mm` plates inside a `~208³ mm` 45°-diagonal box!).
4. **Pre-Slotted Hidden Underside Strap Bridges (`m_slotted = m_bridge - m_cutter`, THEN `m_clean + m_slotted`) + Topological Genus Lock**:
   - **Full/Symmetrical Masks (`MW_62` pattern)**: Left & Right hidden temple Footman bridges (`scripts/archive_jobs/build_mw62_dottore_mask.py`).
   - **Asymmetric Half-Masks (`MW_63` pattern)**: Pre-slot all 3 contour-parallel hidden `3/4"` (`20 mm` -> `21.6 × 3.5 mm`) bridges (`UpperTemple` + `LowerCheek` + `InnerBrowWig`) *before* unioning onto `Clean_mm`, and assert `genus(StrapBridges) == genus(Clean) + N_bridges` so exterior cheek holes are mathematically impossible (`scripts/build_mw63_dainsleif_mask.py`).
5. **Standard Mask/Helmet Clip Option (`scripts/cosplaydad_mask_buckle.py` v2.0)**:
   - Default to the `@CosplayDad3D` **v2.0 Long-Lever 3-Prong Fastex** low-profile `6.6 mm` compliant side-release mask buckle (`build_side_release_buckle(strap_w=21.4, top_strap_hub=False|True)`) as our preferred/standard clip style (or primary clip option) on mask & helmet builds. It provides a `~2.9 N` click-in, `-6°` self-energizing deadbolt, zero-sag floor-to-roof mouth ribs (`0` supports), calibrated anti-jam hard-stop (`<= 1.68%` PLA strain), built-in no-sew wavy-grip tails (`3/4"` or `1"` elastic), and optional 3-way crown hub — never ship open G-hooks.
6. **Mandatory 6-Angle Head-Mannequin Visual Verification**:
   - Render `Front`, `Inner Back`, `Seated Front`, `Seated 3/4`, `Seated Side`, and `Seated Top-Down` on `Adult_Cosplay_Head_Mannequin_mm.stl` into a single composite sheet and inspect via `read_file` to confirm `0.0 mm` bridge protrusion, clear pupil alignment, and clean nasal/brow/cheek/temple clearances.
