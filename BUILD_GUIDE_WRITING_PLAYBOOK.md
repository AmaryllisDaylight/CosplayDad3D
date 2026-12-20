# `@CosplayDad3D` Plain-English Build Guide Writing Playbook

> **CORE RULE**: Write every customer-facing Build Guide (`.docx` / `.pdf`), MakerWorld Description, and Assembly Slide for **a 14-year-old cosplayer or first-time maker who feels overwhelmed by a multi-part 3D print**.
>
> **Why**: An engineer can glance at one exploded picture and figure out the whole build in 5 seconds. Your words are for the nervous beginner sitting at the kitchen table with a pile of 3D-printed pieces and a bottle of super glue.

---

## 1. The "Kitchen Table Dad" Voice (LEGO Instruction Style)

- **Tone**: Warm, calm, encouraging, zero pretension — like a cosplay dad walking you through your first prop one easy step at a time.
- **Short sentences**: Max 1–2 short lines per action. Use **bold** for the action verb and the piece name, and put **`DO NOT GLUE`** in bold whenever a part needs to spin, slide, or stay removable.
- **Everyday piece names first**: Always refer to parts by what they *look like* (e.g., *"the gold spinning stick (`08A`)"*, *"the 4 little alignment pegs"*, *"the tiny C-clip"*, *"the center piece (`02`)"*), NOT intimidating CAD filenames alone.
- **Visual directions, NEVER coordinate axes**: Say *"wide bump faces the front"*, *"push down until it hits the stop"*, *"flat side down"* — **NEVER** say `"-Y to +Y"`, `"along +X"`, `"Z = 172 mm"`, or `"Ø22.54 mm"`.
- **Keep CAD QA internal**: Collision volumes (`0.0000 mm³`), clearances (`+0.24 mm/side`), mesh manifold checks, and wall-thickness numbers belong ONLY in developer scripts/logs (`MODEL_LISTING.md` / QA JSON) — **NEVER in a customer Build Guide PDF!**

---

## 2. Strictly BANNED Engineering Jargon -> Plain-English Swaps

Before exporting ANY customer-facing Build Guide `.docx`/`.pdf` (or MakerWorld description/caption), verify **ZERO** of these terms appear:

| BANNED in Customer Build Guides | Write This Instead (Plain English) |
| :--- | :--- |
| `Cross-Section Cutaway Audit (0.0000 mm^3 Interference Verified)` | `How the Inside Pieces Stack Together` |
| `Cosplay Prop Engineering Manual` | `Easy Step-by-Step Build Guide` |
| `outer race` / `inner race` / `thrust shoulder` | `outer metal ring` / `center hole of the bearing` / `built-in lip` |
| `radial clearance` / `+11.84 mm clearance` / `0.24 mm/side slip` | `plenty of room to spin freely without rubbing` / `slides right in` |
| `equatorial gemstone girdle` | `flat middle seam of the heart` |
| `asymmetric keyed tenon` / `mortise` / `septum` / `plunge` | `shaped peg` / `matching slot` *(it only fits the right way, so you can't put it on backwards!)* |
| `self-supporting 45° overhang` / `cantilever` / `Z-seam flutes` | *(Delete completely — beginners don't care why it printed cleanly!)* |
| `monolithic` / `double-shear` / `clevis` / `manifold` / `watertight` | `solid` / `hinge pin` / `slot` *(or delete)* |
| `per-object override`, `Arachne walls`, `Gyroid` *(unless troubleshooting)* | `Already set up for you in the print file — just slice and print!` |
| `Ø22.54 mm`, `Ø7.56 mm`, `Z = 172.0 mm`, `-Y to +Y` | `standard 608 skateboard bearing`, `pushes in until it stops`, `front/back` |
| `future N20 gearmotor coupling / 4.25 mm hex drive socket` | *(One tiny optional footnote max, or skip in the beginner steps!)* |

---

## 3. Standard Beginner-Friendly Build Guide Layout

Keep every Build Guide clean, visual, scannable, and **short (typically 2–4 pages max)**:

1. **Friendly Cover Header + Hero Photo**
   - Title: `How to Build: <Prop Name>` (`@CosplayDad3D Step-by-Step Guide`)
   - 2-sentence welcome: *"Don't let the pieces intimidate you — this goes together like a big LEGO kit! Just take it one step at a time and test-fit each piece before adding glue."*
2. **Before You Start (3 Quick Rules)**
   - **Test-fit first (no glue!)**: Slide pieces together dry so you know how they line up before using super glue.
   - **Painting?** It's way easier to paint the wings/parts *before* gluing them together!
   - **Never glue the spinning/moving parts**: Watch for the **NO GLUE** callouts in the steps below.
3. **What You Need (Simple Supplies Table)**
   - Plain everyday items (`Super glue gel`, `1× standard 608 skateboard bearing — optional, a printable spinner piece is included!`, filament colors).
   - Keep the Print Plate table dead-simple (`Plate 1`, `What's on it`, `Print time & filament`) — no slicer jargon walls.
4. **Inside Look (Optional Cutaway Diagram — Only If Moving Parts/LEDs Exist)**
   - Caption MUST be **1–2 friendly plain-English sentences** explaining *how the pieces sit inside* (e.g., *"Use this picture as a cheat sheet for Step 3: the bearing sits at the top, the little C-clip snaps right under it so the heart can't fall out, and the spacer ring sits below."*).
5. **Step-by-Step Assembly (Big Picture + 2–4 Short Bullets per Step)**
   - Each step has:
     - Clear numbered action title (`Step 2 — Put the Heart on the Spinning Stick`)
     - Clean step diagram
     - 2–4 short, concrete bullet points telling them **which piece**, **which way it faces**, **glue or NO GLUE**, and **what it should feel like when it's in right**.
   - If there are optional build modes (e.g. Bearing vs. Printable Spinner vs. Non-Spinning), explain them in **one simple "Pick Your Mode" box** (1 sentence each!).
6. **Optional Painting & Finishing Tips** (Simple color cheat-sheet table — 1 line per part).
7. **Need a Hand?**
   - Friendly closing line pointing to **`https://cosplaydad3d.web.app`** (`@CosplayDad3D` Builder Support) so nobody ever feels stuck alone.

---

## 4. Mandatory Self-Check Before Saving Any Guide

Before exporting a `.docx` to `.pdf`:
1. Scan the full document text for EVERY banned jargon term in Section 2 — **must be `0` hits**.
2. Read every caption and step out loud and ask: *"Would a 14-year-old building their first cosplay prop immediately know what to pick up and do next without Googling a single word?"* If not, rewrite it simpler!
