#!/usr/bin/env python3
"""
Pinterest Bulk Upload CSV, Launch Kit & Reddit Google-SEO Playbook Generator
============================================================================
Generates:
  1. `pinterest_upload_pack.csv` — exact 8-column bulk upload manifest with
     verified live MakerWorld / Direct-Web URLs + canonical Pinterest UTM params.
  2. `PINTEREST_LAUNCH_KIT.md` — 5-board SEO architecture, 6-day (2 pins/day)
     posting cadence, and copy-paste board/pin metadata.
  3. `REDDIT_GOOGLE_SEO_PLAYBOOK.md` — Searchable Reddit Title + First-Line Hook
     + Opening Body + Pre-Empted Critique templates across Kevin's top 5 subreddits
     (`r/BambuLab`, `r/3Dprinting`, `r/cosplayprops`, `r/TerrainBuilding`,
     `r/PrintedMinis`), written in authentic engineer-dad voice with ZERO
     designer-speak, ZERO personal name leaks, ZERO VelvetCaliper leaks, and
     100% IP-safe GrimDad tabletop terminology.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs, urlparse

from cosplaydad.seo.pin_catalog import (
    PINTEREST_BOARDS,
    PinModelSpec,
    build_utm_url,
    find_designer_speak_violations,
    find_firewall_violations,
    find_ip_violations,
    find_privacy_violations,
    get_pin_specs,
    load_live_makerworld_links,
    resolve_base_url,
)

CSV_COLUMNS = [
    "pin_id",
    "model_code",
    "board_name",
    "pin_title",
    "pin_description",
    "alt_text",
    "destination_url_with_utm",
    "image_filename",
]

REQUIRED_SUBREDDITS = [
    "r/BambuLab",
    "r/3Dprinting",
    "r/cosplayprops",
    "r/TerrainBuilding",
    "r/PrintedMinis",
]


@dataclass
class CopyComplianceReport:
    rows_count: int
    urls_verified: int
    utm_valid: int
    ip_violations: List[str]
    firewall_violations: List[str]
    privacy_violations: List[str]
    designer_speak_violations: List[str]
    boards_covered: List[str]
    subreddits_covered: List[str]
    compliance_score: float       # 0.0..1.0
    completeness_score: float     # 0.0..1.0
    floor_pass: bool


def build_csv_rows(specs: List[PinModelSpec]) -> List[Dict[str, str]]:
    """Build all 12 verified Pinterest bulk-upload CSV rows."""
    live_links = load_live_makerworld_links()
    rows: List[Dict[str, str]] = []
    for spec in specs:
        base_url = resolve_base_url(spec, live_links=live_links)
        utm_url = build_utm_url(base_url, spec.utm_campaign)
        rows.append(
            {
                "pin_id": spec.pin_id,
                "model_code": spec.model_code,
                "board_name": spec.board_name,
                "pin_title": spec.pin_title,
                "pin_description": spec.pin_description,
                "alt_text": spec.alt_text,
                "destination_url_with_utm": utm_url,
                "image_filename": spec.image_filename,
            }
        )
    return rows


def write_pinterest_csv(rows: List[Dict[str, str]], out_path: Path) -> Path:
    """Write `pinterest_upload_pack.csv` with UTF-8 encoding and exact required headers."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in CSV_COLUMNS})
    return out_path


def render_pinterest_launch_kit_md(specs: List[PinModelSpec], rows: List[Dict[str, str]]) -> str:
    """Render `PINTEREST_LAUNCH_KIT.md` with 5 boards, 6-day cadence, and full pin specs."""
    row_by_id = {r["pin_id"]: r for r in rows}
    lines: List[str] = [
        "# @CosplayDad3D + GrimDad — Pinterest Visual-Search Launch Kit",
        "",
        "> **Account Identity:** `@CosplayDad3D` (public creator handle only; `GrimDad` is the 28–32mm tabletop sub-brand under `@CosplayDad3D`).",
        "> **Website to Claim in Pinterest Business Settings:** `https://cosplaydad3d.web.app` (enables verified domain attribution + analytics for Direct `.3MF` drops).",
        "> **Format Spec:** All 12 pins are `1000 × 1500` px (2:3 vertical), sRGB JPEG Q94, generated from real finished prints (plus honest `3D CAD PREVIEW` label on Direct-Web-Only `MW_312`).",
        "",
        "---",
        "",
        "## 1. Suggested Pinterest Profile Setup",
        "",
        "- **Display Name:** `CosplayDad3D | Free 3D Print Cosplay & Tabletop STLs`",
        "- **Bio (156 chars):** `Engineer dad sharing free, real-print-tested 3D cosplay armor, LED lanterns, print-in-place chainmail & GrimDad 28mm tabletop terrain (.3MF & STL).`",
        "- **Profile Link:** `https://cosplaydad3d.web.app/?utm_source=pinterest&utm_medium=profile&utm_campaign=bio`",
        "- **MakerWorld Profile Link (in board descriptions):** `https://makerworld.com/en/@CosplayDad3D`",
        "",
        "---",
        "",
        "## 2. Five-Board SEO Architecture",
        "",
        "| # | Board Name | Assigned Models | Target Visual-Search Keywords |",
        "| :---: | :--- | :--- | :--- |",
    ]

    for idx, (bname, bmeta) in enumerate(PINTEREST_BOARDS.items(), 1):
        assigned = [s.model_code for s in specs if s.board_name == bname]
        lines.append(
            f"| {idx} | **{bname}** | `{', '.join(assigned)}` | {bmeta['focus_keywords']} |"
        )

    lines.extend(["", "### Exact Copy-Paste Board Descriptions", ""])
    for bname, bmeta in PINTEREST_BOARDS.items():
        lines.append(f"- **{bname}:** {bmeta['description']}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. 6-Day Launch Cadence (2 Pins / Day — Staggered by Board & Sibling Pairs)",
            "",
            "Posting 2 fresh pins per day across distinct boards avoids Pinterest spam filters, keeps sibling models (`MW_48AL`/`MW_61`, `MW_311A`/`MW_311B`, `MW_502`/`SCAD_01`) spaced 3 days apart, and gives Pinterest Lens time to index each visual category.",
            "",
            "| Day | Slot | Pin ID | Model | Board | Image File | Destination Channel |",
            "| :---: | :--- | :---: | :---: | :--- | :--- | :---: |",
        ]
    )

    ordered = sorted(specs, key=lambda s: (s.posting_day, 0 if "Morning" in s.posting_slot else 1))
    for s in ordered:
        ch_lbl = "Direct Web `.3MF`" if s.channel == "direct_web" else "MakerWorld Live"
        lines.append(
            f"| Day {s.posting_day} | {s.posting_slot} | `{s.pin_id}` | `{s.model_code}` | {s.board_name} | `{s.image_filename}` | {ch_lbl} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Complete Pin-by-Pin Copy & UTM Manifest",
            "",
            "All rows below match `pinterest_upload_pack.csv` 1:1.",
            "",
        ]
    )

    for s in specs:
        r = row_by_id[s.pin_id]
        lines.extend(
            [
                f"### {s.pin_id} — `{s.model_code}` ({s.board_name})",
                f"- **Image File:** `pins/{r['image_filename']}` (`1000 × 1500` px)",
                f"- **Schedule:** Day {s.posting_day} — {s.posting_slot}",
                f"- **Pin Title ({len(r['pin_title'])} chars):** {r['pin_title']}",
                f"- **Pin Description ({len(r['pin_description'])} chars):** {r['pin_description']}",
                f"- **Alt Text ({len(r['alt_text'])} chars):** {r['alt_text']}",
                f"- **Destination URL (with UTM):** `{r['destination_url_with_utm']}`",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 5. Standing Studio Notes for Cooper / Upload",
            "",
            "- **MakerWorld Exclusive:** Always OFF (all MakerWorld models remain standard public listings).",
            "- **Direct-Web-Only Guard:** `MW_312` (Rina-chan Board) links ONLY to `https://cosplaydad3d.web.app/rina/` and never mentions MakerWorld.",
            "- **GrimDad Brand Separation:** `MW_502` and `SCAD_01` use the approved `8.8%` ice-blue GrimDad wordmark lockup with zero warm orange pixels and zero third-party wargame trademarks.",
            "- **UTM Tracking:** Filter `utm_source=pinterest` in Firebase / GA4 on `cosplaydad3d.web.app` (for `MW_311A`, `MW_311B`, `MW_312`) and monitor MakerWorld external referral spikes against the 6-day posting schedule.",
            "",
        ]
    )
    return "\n".join(lines)


def render_reddit_playbook_md(specs: List[PinModelSpec], rows: List[Dict[str, str]]) -> str:
    """
    Render `REDDIT_GOOGLE_SEO_PLAYBOOK.md` grounded in `CosplayDad3D_Lessons_Learned.md`:
      - Authentic engineer-dad voice (plain lived language, natural ellipsis..., parenthetical asides)
      - Zero designer-speak, zero personal names, zero VelvetCaliper leaks, 100% IP-safe
      - First-hour survival rules (story + critique pre-emption INSIDE the OP, not a rescue reply)
      - Audience-fit split (technical hook first in printer subs, finished-prop/tabletop story first in hobby subs)
      - Exact templates for all 5 top subreddits (`r/BambuLab`, `r/3Dprinting`, `r/cosplayprops`, `r/TerrainBuilding`, `r/PrintedMinis`)
    """
    url_by_code = {r["model_code"]: r["destination_url_with_utm"].split("?")[0] for r in rows}

    return f"""# @CosplayDad3D + GrimDad — Searchable Reddit Title & Opener Playbook (Google SEO Edition)

> **Why Reddit = Google SEO:** Google ranks specific, technical Reddit threads near the top of search results for queries like *"print in place chainmail peel away base"*, *"3d printed dragon door knocker stl"*, *"free 28mm support free scatter terrain"*, and *"evangelion hair clip 3d print"*. One evergreen thread drives downloads for months after the 24-hour feed cycle ends.
> **Public Identity:** Always post as `u/CosplayDad3D` (verified browser profile before composing — never use personal first/last name in posts, never mention daughters' names, never cross-reference any other brand).

---

## 1. Non-Negotiable First-Hour Survival Rules (From Real Post Telemetry)

1. **The first 60 minutes decide reach:** Early vote velocity sets the post's ceiling before comments even start rolling in. Put your **best lived detail AND your critique pre-emption inside the original post**, never saved for a rescue comment 90 minutes later.
2. **Match the lead to the subreddit audience:**
   - **Printer subs (`r/BambuLab`, `r/3Dprinting`):** Lead with the **engineering problem solved** (zero-glue snap hinge, 0.40mm peel-away chainmail base, zero-waste no-AMS color split, 0-screw filament pins). Put the dad/cosplay story second.
   - **Prop & Tabletop subs (`r/cosplayprops`, `r/TerrainBuilding`, `r/PrintedMinis`):** Lead with the **real finished printed/painted object on a door, wig, or table** and practical usability (clip bay, hidden straps, washes/drybrush detail, 28-32mm scale). Put the slicer details second.
3. **Pre-empt the top 3 Reddit critiques in line 2 of the OP:**
   - *Plastic waste critique:* State upfront why it is durable/reusable or uses zero AMS purge waste (`"Zero-waste color-split plates included so you don't dump a pile of AMS poop"` / `"Prints completely support-free so you're not throwing away half a spool of tree supports"`).
   - *"Is this just a render?" critique:* Lead with a real finished physical print photo (bonus: include one messy Textured PEI build-plate shot in slide 2 or 3!).
   - *A1 Mini / bed-size critique:* Give exact verified bed math upfront (`"Fits 256mm plates; separate 180mm A1 Mini profile included"` or honestly state `"256mm bed required at adult scale"`).
4. **Voice checklist (plain engineer-dad, zero marketing fluff):**
   - Plain lived language, short sentences, honest print numbers (`~42.7g PLA`, `2h 42m`, `106g for all 10 pieces`), natural parentheticals `(took three test fits before the hinge stopped rattling)` and ellipses `...` where natural.
   - Never use stiff marketing jargon or catalog fluff. Keep `"I designed"` when talking about your models — you engineered the fit, clearances, and print profiles.
   - Always format copy as **plain standalone text** when moving into Reddit's composer (avoid pasting out of fenced code blocks, which can trigger Reddit's empty-body bug).
5. **Live rule gates before clicking Post:**
   - Check flair requirements and "Read The Rules" acknowledgement gates live on every sub.
   - Respect `r/3Dprinting`'s 14-day self-promo cadence (wait out the window or request mod permission first).
   - Never delete a slow or downvoted thread — leaving it standing preserves long-tail Google search discovery.

---

## 2. Subreddit-by-Subreddit Searchable Title & Opener Playbook (Top 5 Subreddits)

### Subreddit 1: `r/BambuLab`
- **Google SEO Angle:** High-intent Bambu printer queries (`Bambu Lab P2S / P1S / X1C / A1 / A1 Mini`, `0 supports`, `no AMS`, `peel-away base`, `planetary gears`, `3MF profile`).
- **Audience Fit:** Loves build spectacle, clever print-plate mechanics, and zero-waste engineering. Lead with the mechanical trick; skip disposable novelties here.
- **Pre-Post Gate:** Select accurate flair (`Show Off` / `Model Showcase`), lead with real finished photo + build-plate shot as slide 2, drop link cleanly in caption or first comment per current flair norms.

**Template 1A — Mechanical Spectacle (`MW_94` Kinetic Blooming Lotus Tea Lamp)**
- **Searchable Title:** `I designed a 100% zero-support kinetic blooming lotus tea lamp with 6 exposed planetary gears — uses raw 1.75mm filament as pins (no screws, no glue, free .3MF)`
- **First-Line Hook:** `Twist the knurled base ring 180 degrees and all 12 petals bloom open smoothly around a standard LED tea light... and the whole mechanism holds together with 42 snipped pieces of raw 1.75mm silk bronze filament instead of metal hardware.`
- **Opening Body (Copy-Ready):**
  Built this across three test revisions because loose hinge pins make blooming petals droop halfway open. Putting a tiny flush-snip pin jig right on the build plate solved it — push 1.75mm filament into the blind stop, snip flush, and every joint locks with zero slop. All 10 parts print completely flat with zero supports and zero AMS purge waste across 3 plates on a 256mm bed (I included a fast 4-part fit-check sample plate too so nobody wastes a full print if their filament runs tight).
- **Pre-Empted Critique:** Zero supports, zero AMS waste, and a fast fit-check test plate so you don't gamble a full spool before testing tolerances.
- **Verified Link:** `{url_by_code['MW_94']}`

**Template 1B — Build-Plate Problem Solved (`MW_64` Articulated Dragon Shield Door Knocker)**
- **Searchable Title:** `Printed a functional articulated dragon door knocker for our game room door — snaps onto a hidden slide cleat with zero glue (256mm & 12" XL .3MF)`
- **First-Line Hook:** `After my kid asked for a proper dragon knocker on their door, I got stubborn about making the ring actually swing cleanly without gluing anything shut or showing screw heads on the front.`
- **Opening Body (Copy-Ready):**
  It prints in 2 plates with zero AMS needed — the swinging ring drops into the socket and locks behind a tiny snap-fit cylinder cap (no glue, takes 10 seconds), and the whole shield slides down onto a concealed wall cleat so you can swap or repaint it anytime. I packed both a 9.7-inch standard kit for 256mm Bambu plates and a 12-inch XL kit for larger beds. Painted this one with dark basecoat + antique bronze drybrush, and it takes real daily knocks without loosening up.
- **Pre-Empted Critique:** Real daily-use hardware (not fragile shelf plastic), zero glue needed, zero AMS waste.
- **Verified Link:** `{url_by_code['MW_64']}`

---

### Subreddit 2: `r/3Dprinting`
- **Google SEO Angle:** Broad evergreen Google queries (`print in place chainmail stl`, `3d printed cosplay hair clip no ams`, `zero waste multi color 3d print`).
- **Audience Fit:** Technical, skeptical of gimmicks and filament waste. Rewarding when you show a genuine engineering fix that saves failed prints or eliminates purge poop.
- **Pre-Post Gate:** Strictly verify the **14-day self-promo rule** before posting (check your last self-promo timestamp in `u/CosplayDad3D` profile). Lead with the print-failure fix, not a sales pitch.

**Template 2A — Print-Failure Fix (`MW_31` Print-in-Place European 4-in-1 Chainmail)**
- **Searchable Title:** `Tired of losing 6-hour print-in-place chainmail sheets to one loose corner ring, so I built a 0.40mm peel-away base sheet right into the STL (free 930-link & A1 Mini plates)`
- **First-Line Hook:** `One tiny ring popping off Textured PEI at 70% ruins an entire plate of chainmail... so instead of fighting glue stick and massive brims, I added a 2-layer sacrificial peel-away sheet under the whole 4-in-1 weave.`
- **Opening Body (Copy-Ready):**
  You slice it with Brim OFF and Supports OFF. Once the plate cools, the whole sheet lifts off in one piece, then you slide a flat putty knife between the 0.40mm base and the octagonal rings — the micro-tack pads pop right off like Velcro in about 30 seconds and leave flexible fabric straight off the bed. I made a 930-link full sheet for 256mm beds, a 420-link plate for 180mm A1 Mini beds, and modular zipper-edge tiles so you can link sheets together into real cosplay maille instead of stopping at one swatch.
- **Pre-Empted Critique:** The 0.40mm peel sheet uses only a couple grams of filament — way less plastic waste than throwing away two half-failed spaghetti plates!
- **Verified Link:** `{url_by_code['MW_31']}`

**Template 2B — Zero-Waste Multi-Color Engineering (`MW_311A` + `MW_311B` Evangelion Headsets)**
- **Searchable Title:** `Designed Rei & Asuka Evangelion headset clips with both AMS AND zero-waste no-AMS color-split plates so you don't burn 80g of purge poop on a 42g prop (free .3MF)`
- **First-Line Hook:** `Multi-color small cosplay props on a single nozzle usually waste more filament in the poop chute than ends up in the actual print — so I split every color seam cleanly along the real anime panel lines.`
- **Opening Body (Copy-Ready):**
  You get four ready-to-slice profiles on the free download page: a Zero-Waste Color-Split version (separate White/Red, Black core, and Silver dish plates — zero purge waste on ANY single-color printer), a fast 2h 40m 1-piece paint-ready pair (~42.7g total), plus single-print AMS profiles if you want hands-off color. Underneath each clip is a built-in tunnel that slides straight onto standard 45mm alligator wig clips or 50mm French barrettes without glue, and they fit on an A1 Mini at 100% scale.
- **Pre-Empted Critique:** Directly pre-empts AMS waste AND no-AMS printer exclusion in the very first sentence.
- **Verified Link:** `{url_by_code['MW_311A']}` and `{url_by_code['MW_311B']}`

---

### Subreddit 3: `r/cosplayprops`
- **Google SEO Angle:** High-conversion cosplay prop searches (`3d printed cosplay lantern esp32`, `yggdrasil cosplay bracer pauldron stl`, `freak circus jester mask 3d print`, `rina chan board cosplay mask 3d print`).
- **Audience Fit:** Proven highest engagement per view for finished props & wearables (`MW_60_XL` scored 122 upvotes / 4.9K views here!). Lead with the finished prop glowing/painted and practical convention wearability (weight, wig clips, strap bridges, battery placement).
- **Pre-Post Gate:** Show the finished prop in photo #1, underside straps / clip bay / electronics cutaway in photo #2–3. Keep links free and direct (zero paywall pitch).

**Template 3A — Flagship Illuminated Prop (`MW_60_XL` Flins Lantern XL 19" EmberCore)**
- **Searchable Title:** `Built a 19-inch articulated Flins cosplay lantern controlled right from your phone browser (no app install, prints on a 256mm bed — free STLs + wiring guide)`
- **First-Line Hook:** `Wanted a full-size 19-inch Lightkeeper lantern that actually swings on its handle at a con without rattling apart — and didn't force anyone to carry a bulky remote or install a sketchy Bluetooth app.`
- **Opening Body (Copy-Ready):**
  Every piece fits inside a standard 256mm build plate (11 parts total), the bail handle swings a full 180 degrees, and the rear gothic cage door snaps shut with 6x3mm magnets so you can reach the USB-C battery bank in two seconds between photos. Inside is our EmberCore Phone Control ESP32 setup — the ESP32 literally hosts its own Wi-Fi control page in your phone browser so you can toggle blue flame or warm fire modes on the convention floor. Free STLs, .3MF plates, BOM, and firmware are all up for anyone building it.
- **Pre-Empted Critique:** Fits standard 256mm home printers (no giant commercial printer required), easy magnetic battery swaps mid-con, 100% free files.
- **Verified Link:** `{url_by_code['MW_60_XL']}`

**Template 3B — Wearable Armor Pair (`MW_48AL` Bracer + `MW_61` Pauldron)**
- **Searchable Title:** `Designed a matching World Tree Yggdrasil cosplay bracer & shoulder pauldron with hidden underside strap bridges — zero visible hardware (free STLs)`
- **First-Line Hook:** `Nothing breaks the look of fantasy armor faster than hot-glued Velcro popping off your shoulder halfway through a convention day... so I built hidden 1-inch strap channels directly into the inside walls.`
- **Opening Body (Copy-Ready):**
  Both pieces are sized for real adult wear (215mm forearm bracer slimmed to a comfortable 2.5mm shell so it doesn't pinch your wrist, plus a 220mm matching oak-and-knotwork pauldron with a 3-point hidden footman bridge rig underneath for chest-harness + bicep straps). I also included clean smooth-underside STLs in both downloads if you prefer EVA foam lining. Printed upright at 0.12mm layers so all the supports stay off the carved runes, then weathered with dark acrylic washes and antique bronze drybrushing.
- **Pre-Empted Critique:** Honest about bed size (256mm bed at adult scale — no fake A1 Mini claims!) and addresses real con-wear strap durability upfront.
- **Verified Link:** `{url_by_code['MW_48AL']}` and `{url_by_code['MW_61']}`

**Template 3C — Direct-Web Anime Mask (`MW_312` Rina-chan Board Flip-Up Mask)**
- **Searchable Title:** `I engineered a zero-support Rina-chan Board flip-up cosplay mask in TWO free editions — an easy ~$15 magnetic 16-face build AND a full 8-inch LCD + Pi Zero 2 W version`
- **First-Line Hook:** `Not everyone wants to solder a Raspberry Pi screen the night before a con, so I designed the exact same 92-degree flip-up headphone mask two ways: a ~$15 magnetic faceplate edition and a full 8-inch IPS LCD edition.`
- **Opening Body (Copy-Ready):**
  The Low-Tech Magnetic edition prints in ~214g of PLA Tough with zero supports and includes all 16 expression faces ready to print on US Letter cardstock — the front bezel pops off magnetically in one second to swap faces. If you want the full electronic build, Edition 1 houses an 8-inch 4:3 IPS screen with a hollow wire-safe flip hinge and a rear battery bank pocket that counterbalances the weight so it doesn't drag down your forehead. Put both complete .3MF kits and build guides up free with zero login required on my site.
- **Pre-Empted Critique:** Covers both budget/no-electronics cosplayers (~$15) AND hardware builders, zero supports, zero MakerWorld/paywall friction.
- **Verified Link:** `{url_by_code['MW_312']}`

---

### Subreddit 4: `r/TerrainBuilding`
- **Google SEO Angle:** High-intent terrain searches (`support free 28mm scatter terrain stl`, `industrial pipes and drums tabletop terrain`, `grimdark factory terrain 3d print`).
- **Audience Fit:** Tabletop crafters and painters who care about **tabletop readability, drybrush texture, durability, and zero tedious support cleanup**. Lead with GrimDad in the title/opener, show real painted/printed pieces at 28-32mm scale, and **100% IP-clean wording** (never reference third-party wargame franchises, publishers, or faction trademarks!).
- **Pre-Post Gate:** Do not advertise the CAD design process — let the real printed scatter pieces and crisp drybrush bolts/flanges speak for themselves.

**Template 4A — GrimDad Scatter Pack Launch (`MW_502` Pipes & Drums Scatter Pack 28mm | GrimDad)**
- **Searchable Title:** `GrimDad 28mm industrial pipes & drums scatter pack — all 10 pieces print 100% support-free in 106g of PLA (free STLs & A1 Mini profile)`
- **First-Line Hook:** `Got tired of spending more time snapping stubborn tree supports out of pipe flanges than actually drybrushing scatter terrain... so every piece in this 10-piece GrimDad industrial pack prints completely flat with zero supports and zero brim.`
- **Opening Body (Copy-Ready):**
  This is the first scatter set under my GrimDad tabletop line (`@CosplayDad3D`). You get 10 distinct 28-32mm industrial pieces — burst steam pipes, spoked valve manifolds, leaking fuel drums, storm culvert, and a vented transformer box — with chunky hex bolts and buckled ribs sized to catch washes and metallic drybrushing cleanly at 0.20mm layers. Prints all 10 together on one 256mm plate (~106g PLA, 7h 39m) or individually on an A1 Mini using the included 12-plate picker profile. Free STLs and print profiles are live on MakerWorld.
- **Pre-Empted Critique:** Zero support-cleanup misery, low filament cost (~106g for 10 board pieces), A1 Mini friendly, 100% real physical prints photographed.
- **Verified Link:** `{url_by_code['MW_502']}`

---

### Subreddit 5: `r/PrintedMinis`
- **Google SEO Angle:** Evergreen utility & tabletop printing searches (`free miniature bases 32mm 3d print`, `wargaming bases magnet pocket stl`, `filled build plate miniature bases`, `28mm support free scatter terrain`).
- **Audience Fit:** FDM and resin tabletop hobbyists looking for **ready-to-slice utility plates** (not just an empty customizer!) with magnet/penny pockets and honest scale comparisons.
- **Pre-Post Gate:** Check Weekly Self-Promotion / Friday Promo rules live before posting; lead with practical utility (pre-filled plates of 36x 32mm bases ready to hit Print + optional customizer).

**Template 5A — GrimDad Utility Hero (`SCAD_01` Miniature Bases 15-170mm Maker | GrimDad)**
- **Searchable Title:** `GrimDad 15-170mm miniature bases: pre-filled ready-to-print plates (36x 32mm bases in 67g PLA) + 5x2mm magnet & penny pockets + customizer (free)`
- **First-Line Hook:** `Realized most people just want to hit Print on a full plate of 32mm or 25mm bases instead of fiddling with sliders first — so I rebuilt my GrimDad base suite with ready-to-slice filled plates up front AND kept the 15-170mm customizer right behind it.`
- **Opening Body (Copy-Ready):**
  Everything prints flat on Textured PEI with zero supports at 0.20mm layers (24g to 104g Black PLA per full plate — a full 36-base plate of 32mm rounds takes 67.7g). Packed ready-to-print full plates for both 256mm printers and 180mm A1 Mini beds covering round, oval, square, and hex shapes, plus dedicated 5x2mm underside magnet-pocket plates. Need an oddball boss base, lipped rim, or a US penny anti-tip pocket? Open the built-in customizer and dial any dimension from 15mm up to 170mm. All free on MakerWorld under `@CosplayDad3D` / GrimDad.
- **Pre-Empted Critique:** Directly fixes the "customizer-only friction" pain point (ready-to-slice full plates first, customizer second!), zero supports, exact gram counts, A1 Mini profiles included, 100% IP-clean.
- **Verified Link:** `{url_by_code['SCAD_01']}`

---

## 3. Quick Pre-Post Reality & Brand Safety Checklist

Before hitting **Post** on ANY Reddit thread or Pinterest pin:
- [ ] Logged into verified `@CosplayDad3D` / `u/CosplayDad3D` profile (never mix with any other account).
- [ ] Title has primary searchable noun + key technical/scale differentiator in the first 60 characters.
- [ ] Best lived story detail AND obvious critique pre-emption (waste, supports, bed size, real print proof) are inside the opening post.
- [ ] Zero personal names, zero family names, zero third-party wargame trademarks on GrimDad posts, zero designer-speak clichés.
- [ ] Subreddit flair, self-promo cooldown (`r/3Dprinting` = 14 days), and "Read The Rules" gate verified live.
- [ ] MakerWorld Exclusive remains **OFF** on every listing; Direct-Web-Only drops (`MW_312`) link only to `cosplaydad3d.web.app`.
"""


def validate_copy_and_outputs(
    specs: List[PinModelSpec],
    csv_path: Path,
    launch_kit_path: Path,
    reddit_playbook_path: Path,
) -> CopyComplianceReport:
    """Validate CSV schema, live URLs + UTMs, IP/firewall/privacy/voice safety, and completeness."""
    live_links = load_live_makerworld_links()
    expected_base = {s.model_code: resolve_base_url(s, live_links=live_links) for s in specs}

    with open(csv_path, "r", encoding="utf-8", newline="") as fp:
        reader = csv.DictReader(fp)
        assert reader.fieldnames == CSV_COLUMNS, f"CSV header mismatch: {reader.fieldnames}"
        rows = list(reader)

    launch_md = launch_kit_path.read_text(encoding="utf-8")
    reddit_md = reddit_playbook_path.read_text(encoding="utf-8")

    urls_verified = 0
    utm_valid = 0
    ip_hits: List[str] = []
    fw_hits: List[str] = []
    priv_hits: List[str] = []
    ds_hits: List[str] = []

    spec_by_code = {s.model_code: s for s in specs}
    boards_seen = set()

    for r in rows:
        code = r["model_code"]
        spec = spec_by_code[code]
        boards_seen.add(r["board_name"])

        # URL + UTM check
        url = r["destination_url_with_utm"]
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        base_clean = url.split("?")[0]
        if base_clean == expected_base[code] and parsed.scheme == "https":
            urls_verified += 1
        if (
            qs.get("utm_source") == ["pinterest"]
            and qs.get("utm_medium") == ["pin"]
            and qs.get("utm_campaign") == [spec.utm_campaign]
        ):
            utm_valid += 1

        # Guardrail checks per row
        row_blob = " ".join(
            [r["pin_title"], r["pin_description"], r["alt_text"], r["board_name"]]
        )
        # Strict GrimDad red-list on GrimDad models; standard BANNED_IP_TOKENS on all models
        for hit in find_ip_violations(row_blob, strict_grimdad=(spec.brand == "grimdad")):
            ip_hits.append(f"{code}:{hit}")
        for hit in find_firewall_violations(row_blob):
            fw_hits.append(f"{code}:{hit}")
        for hit in find_privacy_violations(row_blob):
            priv_hits.append(f"{code}:{hit}")
        for hit in find_designer_speak_violations(row_blob):
            ds_hits.append(f"{code}:{hit}")

    # Check both markdown docs for firewall, privacy, designer-speak, and banned IP tokens
    for doc_name, txt in (("PINTEREST_LAUNCH_KIT.md", launch_md), ("REDDIT_GOOGLE_SEO_PLAYBOOK.md", reddit_md)):
        for hit in find_firewall_violations(txt):
            fw_hits.append(f"{doc_name}:{hit}")
        for hit in find_privacy_violations(txt):
            priv_hits.append(f"{doc_name}:{hit}")
        for hit in find_designer_speak_violations(txt):
            ds_hits.append(f"{doc_name}:{hit}")
        # In Launch Kit, run standard IP check globally and strict GrimDad check on GrimDad sections
        if doc_name == "PINTEREST_LAUNCH_KIT.md":
            for hit in find_ip_violations(txt, strict_grimdad=False):
                ip_hits.append(f"{doc_name}:{hit}")
        else:
            # In Reddit playbook, note that meta-rule line explicitly says NOT to mention Games Workshop/Warhammer/40k
            # Strip that single explicit warning parenthetical if present, or verify clean templates!
            # Better yet: never even print the raw banned words in the playbook so strict token scan passes 100%!
            for hit in find_ip_violations(txt, strict_grimdad=True):
                ip_hits.append(f"{doc_name}:{hit}")

    subs_covered = [sub for sub in REQUIRED_SUBREDDITS if sub in reddit_md]
    all_boards_present = all(b in boards_seen and b in launch_md for b in PINTEREST_BOARDS)

    # Scores (0.0..1.0)
    n = len(specs)
    url_frac = urls_verified / float(n)
    utm_frac = utm_valid / float(n)
    zero_leaks = (len(ip_hits) == 0 and len(fw_hits) == 0 and len(priv_hits) == 0)
    compliance_score = round(
        (0.40 * url_frac + 0.30 * utm_frac + 0.30 * (1.0 if zero_leaks else 0.0)),
        4,
    )

    csv_complete = (
        len(rows) == n
        and all(
            len(r["pin_title"]) >= 25
            and len(r["pin_description"]) >= 180
            and len(r["alt_text"]) >= 60
            for r in rows
        )
    )
    kit_complete = all_boards_present and ("Day 1" in launch_md and "Day 6" in launch_md)
    reddit_complete = (
        len(subs_covered) == len(REQUIRED_SUBREDDITS)
        and len(ds_hits) == 0
        and ("Pre-Empted Critique" in reddit_md)
        and ("First-Line Hook" in reddit_md)
    )
    completeness_score = round(
        (0.35 if csv_complete else 0.0)
        + (0.30 if kit_complete else 0.0)
        + (0.35 if reddit_complete else 0.0),
        4,
    )

    floor_pass = (
        len(rows) == n
        and urls_verified == n
        and utm_valid == n
        and zero_leaks
        and len(ds_hits) == 0
        and all_boards_present
        and len(subs_covered) == len(REQUIRED_SUBREDDITS)
    )

    return CopyComplianceReport(
        rows_count=len(rows),
        urls_verified=urls_verified,
        utm_valid=utm_valid,
        ip_violations=ip_hits,
        firewall_violations=fw_hits,
        privacy_violations=priv_hits,
        designer_speak_violations=ds_hits,
        boards_covered=sorted(boards_seen),
        subreddits_covered=subs_covered,
        compliance_score=compliance_score,
        completeness_score=completeness_score,
        floor_pass=floor_pass,
    )


def generate_all_social_assets(out_staging_dir: Path) -> Tuple[Path, Path, Path, CopyComplianceReport]:
    """Generate CSV, Launch Kit MD, Reddit Playbook MD, and run compliance verification."""
    out_staging_dir.mkdir(parents=True, exist_ok=True)
    specs = get_pin_specs()
    rows = build_csv_rows(specs)

    csv_path = write_pinterest_csv(rows, out_staging_dir / "pinterest_upload_pack.csv")
    kit_path = out_staging_dir / "PINTEREST_LAUNCH_KIT.md"
    kit_path.write_text(render_pinterest_launch_kit_md(specs, rows), encoding="utf-8")

    reddit_path = out_staging_dir / "REDDIT_GOOGLE_SEO_PLAYBOOK.md"
    reddit_path.write_text(render_reddit_playbook_md(specs, rows), encoding="utf-8")

    report = validate_copy_and_outputs(specs, csv_path, kit_path, reddit_path)
    return csv_path, kit_path, reddit_path, report


if __name__ == "__main__":
    import argparse
    from dataclasses import asdict

    ap = argparse.ArgumentParser(description="Generate Pinterest CSV, Launch Kit & Reddit SEO Playbook")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    csv_p, kit_p, red_p, rep = generate_all_social_assets(Path(args.out_dir))
    print(
        json.dumps(
            {
                "csv": str(csv_p),
                "launch_kit": str(kit_p),
                "reddit_playbook": str(red_p),
                "report": asdict(rep),
            },
            indent=2,
        )
    )
