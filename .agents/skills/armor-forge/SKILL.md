---
name: armor-forge
description: >-
  Guides both Tripo cosplay armor surgery (bracers & shoulder pauldrons, `MW_37AL`–`MW_58AL`) and programmatic zero-Tripo cosplay armor generation (`cosplaydad.cad.armor.*`, V5 dual-mode `--mode solid|embercore` switch, V6 MW_49 Druid, V7 Irish Celtic Darboux weave, V8 floating non-flat silhouettes & blind inner-bore straps).
  Trigger whenever building, slimming, hollowing, strapping, or iterating on cosplay bracers, pauldrons, greaves, or wearable armor.
---

# `armor-forge` Skill

## 1. Canonical Python SDK (`cosplaydad.cad.armor` & `cosplaydad.cad.libs`)
- **Master Dual-Mode Switch (`--mode solid` vs `--mode embercore`):** `cosplaydad.cad.armor.v5_unified_switch_forge` (`9.00–9.35/10`, `0/9,000` light leaks in solid mode, `70.1 mm` forearm bore)
- **Floating Silhouettes & Blind Inner-Bore Straps (Latest V8):** `cosplaydad.cad.armor.v8_silhouette_forge` (`9.0–9.4/10`, breaks upright `Z=0` flowerpot flat rims!)
- **Irish Celtic & Repeating Woven Interlace (V7):** `cosplaydad.cad.armor.v7_celtic_forge` + `cosplaydad.cad.libs.celtic_knotwork_weave` (`9.20–9.40/10`, `0.50–0.54` golden strap-to-pitch ratio)
- **Botanical / Bark & `184°` Horseshoe Carrier (V6):** `cosplaydad.cad.armor.mw49_druid_forge` (`9.25/10`, V-chevron bed anchor)
- **3D Organic Volumetric Forge (V4) & 2.5D Rule-Grammar Forge (V3):** `v4_organic_forge`, `v3_rule_grammar_forge`, `embercore_v3_engine`
- **Tripo Armor Surgery:** `bracer_slimmer` (`scripts/slim_and_unpinch_bracer.py`), `pauldron_slimmer` (`scripts/slim_shoulder_pauldron.py`), `cosplaydad.cad.led_layers` (`"core it"`)

## 2. Non-Negotiable Armor Engineering Laws
- **Safety & Hygiene:** Never modify `.stl`/mesh files inside `MW_XXAL_*`. Lock `*_v1.stl` read-only and verify SHA-256. Keep only 3 STLs in `05_Final_STL_Under500k/` (`*_v1`, `*_Clean_mm`, `*_StrapSlots_mm`/`*_StrapBridges_mm`). Every export MUST pass `cosplaydad.cad.mesh_qa` (`open=0, nm=0, degen=0, isl=1`).
- **Forearm Bracer Fit (`215–255 mm`):** `>= 62–65 mm` clear inner wrist width, `0.0000 mm³` clash against `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl`, smooth concave inner wear channel (`>= 5.0 mm` wall on Tripo; `4.75 mm` solid inner shield on programmatic), 4× `1-inch` (`27.8 × 3.8 mm`) tucked rear diamond-tip strap slots or V8 blind inner-bore footman tunnels.
- **Shoulder Pauldrons (`220 mm`):** Pole-free `(z, phi)` 3D elliptical dome hollowing (`>= 5.0 mm` wall, `isl=1`) + 3-Point Hidden Underside `1-Inch` (`26.0 × 3.6 mm`) Footman-Bridge Rig (`~10–14 mm` inside outer borders).
- **Programmatic Sweetspot Rules:** Preserve quiet framing rest zones (overdriving micro-detail onto structural borders drops quality); use two-stage pre/post-Taubin assembly (fair organic host shell, union razor-crisp hero anatomy after); render bracers **floating in wearable stance** (never upright flowerpots) via `cd3d render --preset floating`.

## 3. Deep Reference Docs
- Tripo armor surgery: `docs/playbooks/ARMOR_PROCESSING_PLAYBOOK.md`
- Programmatic rule laws (Laws 1–27): `docs/playbooks/PROGRAMMATIC_ARMOR_RULE_ENGINE_PLAYBOOK.md`
- Wearable genome: `docs/taxonomies/EMBERCORE_BRACER_TAXONOMY.md`
