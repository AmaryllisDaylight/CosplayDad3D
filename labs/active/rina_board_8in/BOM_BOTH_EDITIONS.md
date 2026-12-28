# Rina-chan Board Cosplay Mask — Complete BOM & PLA Tough Print Guide (Both Editions)

## Print Settings (Bambu PLA Tough — Applies to BOTH Editions)
* **Filament:** Bambu PLA Tough (Satin Silver for front bezel, Matte Black for earcups/cradle/headband, Matte White for clover badges & Edition 2 carrier/faceplates, Dark Gunmetal/Grey for corner accents)
* **Profile:** `0.20mm Standard @BBL P2S` (or X1C/P1S/A1/H2S)
* **Walls / Infill:** **4 wall loops**, **25–30% Gyroid infill** (gives maximum impact toughness & XY bending stiffness across visor arms, earcups, and headband)
* **Supports:** **NONE (`0` supports required!)** — every single STL is already pre-oriented flat on `Z = 0` in its optimal continuous XY-fiber orientation!
* **Build Plate Fit:** All 24 STLs across both editions fit easily inside a standard `256 × 256 mm` plate.

---

## Edition 1: 8-Inch `4:3` IPS LCD + Raspberry Pi Zero 2 W (`out_8in_lcd/`)
**Total Estimated Printed Mass:** ~`357 g` PLA Tough (~`\$8–\$11` filament)  
**Total All-In Build Cost:** **~\$125–\$170** (AliExpress screen + DigiKey/PiShop Pi) | **~\$155–\$205** (All-Amazon)

### Electronics BOM
| Qty | Part | Exact Model / Part Number | Est. Cost | Where to Buy |
| :-: | :--- | :--- | ---: | :--- |
| 1 | 8.0" `4:3` IPS Screen + 5V HDMI/LVDS Kit | **Innolux `HJ080IA-01E`** (`1024×768`, `174×136×2.85 mm`, `125 g`) | \$28–\$42 | AliExpress (`"HJ080IA-01E HDMI kit"`) / Amazon |
| 1 | Single-Board Computer | **Raspberry Pi Zero 2 W** (`11 g`) | \$15–\$18 | DigiKey, PiShop.us, Amazon |
| 1 | microSD Card | 32 GB Class 10 / A1 microSD | \$6–\$8 | Amazon |
| 1 | Video Cable | Short `10–15 cm` flat FPC Mini-HDMI to HDMI ribbon | \$6–\$10 | Amazon / AliExpress |
| 1 | Rear Counterweight Power Bank | **Anker Nano 5,000 mAh (`A1653`, `99.8 g`)** *(42.5% counterbalance)* **OR** slim `10,000 mAh` pack (`~195 g`, velcro-strapped -> *69% counterbalance!*) | \$25–\$30 | Amazon, Best Buy, Micro Center |
| 1 | 5V Power Splitter | Short USB-C 5V Y-splitter / 90° leads (feeds Pi + 5V LCD driver) | \$6–\$9 | Amazon / AliExpress |
| 1 | Flex-Safe Hinge Wire | **BNTECHGO 22 AWG Silicone Wire** (Amazon ASIN `B01K4RPE0Y`) — 6 wires through right `Ø7.4 mm` coaxial axle | \$10–\$12 | Amazon |
| 4 | Earcup Controls | `6 × 6 × 5 mm` tactile pushbuttons (Next / Prev / Blush / Brightness) | \$2 | DigiKey / Amazon |
| 1 | Main Power Switch | `KCD11` `15 × 10 mm` mini rocker switch (`≥ 3A` rated) | \$2 | Amazon / AliExpress |
| 1 | Glare + Safety Film | 8" Matte Anti-Glare screen protector film (cut to `168 × 128 mm`) | \$6–\$8 | Amazon |

### Mechanical Fasteners & Magnets (Edition 1)
| Qty | Part | Purpose |
| :-: | :--- | :--- |
| 12 | `M3 × 4 × 5 mm` brass heat-set inserts | 8× Front Bezel + 4× Rear Cradle shroud mounts |
| 14 | `M3 × 10 mm` BHCS/SHCS screws | 8× Bezel-to-Cradle + 4× Rear Pi Shroud + 2× Arm Hard-Stop Steel Pins |
| 4 | `M4 × 6 × 6 mm` brass heat-set inserts + 4× `M4 × 12 mm` SHCS | Twin-M4 rotation-locked Visor Arm to Rear Cradle mounts |
| 1 | `M4 × 25 mm` bolt + `M4` nylon locknut + 2× `M4` TPU/nylon washers | Left Earcup pivot friction clutch |
| 2 | `M2.5 × 8 mm` screws + 1× thin `Ø24/16 mm` TPU/silicone washer | Right Earcup `E1_08b` Hollow Axle Retainer Clamp Cap + clutch friction |
| 4 | `M2.5 × 5 mm` screws | Raspberry Pi Zero 2 W standoff mounting inside Rear Shroud |
| 6 | **`Ø8 × 3 mm` N52 neodymium magnets** | 2× per Earcup (`0°` down & `92°` up) + 1× per Visor Arm (`140 N·mm` snap!) |
| 1 | Strip `3–5 mm` adhesive EVA foam + 20 mm Velcro strap | Headband crown/forehead cushion & optional 10,000 mAh dock strap |

---

## Edition 2: Low-Tech Magnetic Quick-Swap (`out_lowtech/`)
**Exact Reference Silhouette (`174 × 152 mm`, slim `11 mm` silver bezel, zero electronics!)**  
**Total Estimated Printed Mass:** ~`214 g` PLA Tough (~`\$4–\$6` filament)  
**Total All-In Build Cost:** **~\$14 – \$22 total!**

### Complete BOM (Edition 2)
| Qty | Part | Spec / Purpose | Est. Cost | Where to Buy |
| :-: | :--- | :--- | ---: | :--- |
| 12 | **`Ø6 × 3 mm` N52 neodymium magnets** | 6× Silver Magnetic Bezel + 6× Rear Carrier (`~48 N` crisp flat clamp!) | \$4–\$6 | Bambu Maker's Supply / Amazon |
| 6 | **`Ø8 × 3 mm` N52 neodymium magnets** | Flip-up hinge `0°` down & `92°` up detents (`120 N·mm` snap!) | \$3–\$4 | Bambu Maker's Supply / Amazon |
| 1 | **Black Cosplay Eye Mesh / Buckram** | One `120 × 45 mm` swatch glued onto Rear Carrier's front eye-window shelf (100% clear vision!) | \$2–\$4 | Craft store / Amazon |
| 1 pack | **110 lb (200–300 gsm) White Cardstock** | Print `Rina_LowTech_Magnetic_Face_Sheets_USLetter_100pct.pdf` at 100% scale for infinite swap faces! | \$3–\$5 | Office supply / Target |
| 4 | `M3 × 4 × 5 mm` heat-set inserts + 6× `M3 × 10 mm` screws | 4× Arm-to-Carrier + 2× Arm Hard-Stop Steel Pins | \$2 | Bambu Maker's Supply / Amazon |
| 2 | `M4 × 20 mm` bolts + 2× `M4` nylon locknuts + 4× nylon/TPU washers | Left & Right Flip-Up Hinge Friction Clutches | \$2 | Hardware store / Amazon |
| *(Opt.)* | `3/4"` (`20 mm`) Elastic Strap | Optional headphone-free wearing via hidden rear cheek slots! | \$2 | Craft store |
