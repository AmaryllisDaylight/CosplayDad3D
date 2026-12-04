#!/usr/bin/env python3
r"""
Generates the Central Master Strategy & Gap Audit Hub:
  `G:\My Drive\!cosplaydad3d\08_Instagram_Advertising_And_MakerWorld_Funnel\`
    - `00_MASTER_INSTAGRAM_TO_MAKERWORLD_AD_PLAYBOOK_AND_GAP_AUDIT.docx`
    - `MakerWorld_Bio_Link_Hub_Preview.html`
Also copies a shortcut copy of the Master Strategy `.docx` into `07_Universal_Tabletop_Base_And_Tray_Suite/`!
"""

from __future__ import annotations

import shutil
from pathlib import Path
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
FUNNEL_DIR = DRIVE_ROOT / "08_Instagram_Advertising_And_MakerWorld_Funnel"
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"


def build_master_docx(out_path: Path) -> None:
    doc = docx.Document()
    norm = doc.styles["Normal"]
    norm.font.name = "Calibri"
    norm.font.size = Pt(11)

    h0 = doc.add_heading(
        "@CosplayDad3D — Master Instagram-to-MakerWorld Advertising Strategy, Audience Blueprint & Gap Audit",
        level=1,
    )
    h0.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p_exec = doc.add_paragraph()
    p_exec.add_run(
        "STATUS: 6 Complete Instagram_Ready/ Carousel Campaigns (37 Ad-Grade 1440x1800 4:5 Slides + 6 Per-Post Word Guides) "
        "Are Built & Ready on Google Drive — NO Ads Are Running Yet."
    ).bold = True

    # --- SECTION 1: WHERE EVERYTHING LIVES & LIVE MAKERWORLD URL AUDIT ---
    doc.add_heading("1. Complete Inventory of Ready Posts & Live MakerWorld Link Audit", level=2)
    doc.add_paragraph(
        "We audited Google Drive for every MakerWorld_Ready project created today AND searched MakerWorld for your "
        "@CosplayDad3D creator profile to verify which direct links are already live right now:"
    )

    tbl1 = doc.add_table(rows=1, cols=4)
    tbl1.style = "Table Grid"
    h_cells = tbl1.rows[0].cells
    h_cells[0].text = "Campaign / Model"
    h_cells[1].text = "Instagram_Ready/ Folder Location"
    h_cells[2].text = "MakerWorld Live Status & Direct Link"
    h_cells[3].text = "DM Keyword"
    for c in h_cells:
        for r in c.paragraphs[0].runs:
            r.bold = True

    inv_rows = [
        (
            "00. FULL 4-PART TABLETOP SUITE (Highest Paid Ad ROI!)",
            r"07_Universal_Tabletop_Base_And_Tray_Suite\00_Full_4Part_Suite_Ad_Campaign_Instagram_Ready",
            "Profile LIVE: https://makerworld.com/en/@CosplayDad3D (Tip: Group 01–04 into a public MakerWorld Collection!)",
            "WARGAME",
        ),
        (
            "01. Universal Miniature Bases (15–170mm)",
            r"07_Universal_Tabletop_Base_And_Tray_Suite\01_Universal_Miniature_Bases\Instagram_Ready",
            "LIVE NOW (#3713706): https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm",
            "BASES",
        ),
        (
            "02. Parametric Movement Trays (15–170mm)",
            r"07_Universal_Tabletop_Base_And_Tray_Suite\02_Parametric_Movement_Trays\Instagram_Ready",
            "FLAGGED: Not indexed yet — publish MakerWorld_Ready/ first, then grab /en/models/XXXXXXX URL",
            "TRAYS",
        ),
        (
            "03. Base Size Converters & Rings (15–160mm)",
            r"07_Universal_Tabletop_Base_And_Tray_Suite\03_Base_Size_Converters\Instagram_Ready",
            "LIVE NOW (#3714660): https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings",
            "REBASE",
        ),
        (
            "04. Display Plinths & Flight Stands",
            r"07_Universal_Tabletop_Base_And_Tray_Suite\04_Display_Plinths_And_Flight_Stands\Instagram_Ready",
            "FLAGGED: Not indexed yet — publish MakerWorld_Ready/ first, then grab /en/models/XXXXXXX URL",
            "PLINTH",
        ),
        (
            "05. Custom Hype Chain & 40 Medallions",
            r"04_MakerWorld_Models\Hype_Chain_Bail\Instagram_Ready",
            "FLAGGED: Not indexed yet — publish MakerWorld_Ready/ first, then grab /en/models/XXXXXXX URL",
            "CHAIN",
        ),
    ]
    for r0, r1, r2, r3 in inv_rows:
        rc = tbl1.add_row().cells
        rc[0].text = r0
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = r1
        rc[2].text = r2
        rc[3].text = r3

    doc.add_paragraph()

    # --- SECTION 2: LINK MECHANICS (MODEL PAGE VS .SCAD VS ORGANIC VS PAID) ---
    doc.add_heading("2. How to Link from Instagram to MakerWorld (Read Before Posting!)", level=2)
    link_rules = [
        (
            "NEVER Link Directly to a Raw .SCAD File: ",
            "Over 85% of Instagram users scroll on their phones. If a phone user taps a raw .scad file link, it downloads "
            "an un-openable text/code file to their phone — and worse, you get ZERO MakerWorld download credit, ZERO "
            "Exclusive points, and ZERO Boosts! Always link directly to the MakerWorld Model Page (e.g., "
            "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm) where users click the "
            "green 'Customize' button, open in Bambu Handy, or tap 'Collect / Bookmark' so it syncs to Bambu Studio on their PC.",
        ),
        (
            "How Organic Instagram Traffic Reaches MakerWorld (3 Free Channels): ",
            "Instagram disables clickable links inside normal post captions! To turn organic viewers into MakerWorld downloads:\n"
            "  1) Native 5-Links-in-Bio: On your @cosplaydad3d Instagram profile, tap 'Edit Profile -> Links -> Add External Link'. "
            "Instagram lets you add up to 5 titled links natively (or use the included MakerWorld_Bio_Link_Hub_Preview.html!).\n"
            "  2) Story Link Stickers + Highlights: Every time you post a carousel, share Slide 01 to your Instagram Story, "
            "add Instagram's clickable 'Link' sticker with the exact MakerWorld Model URL (titled 'FREE CUSTOMIZER'), and "
            "pin that Story to a 'Wargame CAD' or 'Hype Chains' Highlight on your profile.\n"
            "  3) Free ManyChat Comment-to-DM Automation (Pro Secret): Connect a free ManyChat.com account to @cosplaydad3d. "
            "When someone comments 'BASES' or 'REBASE', ManyChat automatically DMs them the clickable MakerWorld button "
            "within 2 seconds — AND all those comments trigger Instagram's algorithm to push your post to 3x–5x more people for free!",
        ),
        (
            "How Paid Instagram Ad Traffic Reaches MakerWorld: ",
            "Paid ads DO get a big clickable button ('Learn More') right underneath the carousel images! Even better: when "
            "you use Meta Ads Manager on your PC and choose 'Use Existing Post', you attach that clickable MakerWorld "
            "model URL directly onto your existing organic post — so every paid like, save, and comment stays permanently on your profile!",
        ),
        (
            "Solving the Mobile-to-PC Slicer Gap (Built Into Every Slide 06!): ",
            "Most wargamers scroll Instagram on the couch at night, not sitting in front of Bambu Studio on their PC. "
            "That is why Slide 06 of every carousel explicitly tells mobile users: 'Scrolling on your phone? Tap Collect / Save "
            "on MakerWorld so it's waiting in Bambu Studio when you sit at your PC!' MakerWorld Collections convert "
            "heavily into weekend prints and Boost tokens.",
        ),
    ]
    for k, v in link_rules:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 3: AUDIENCE BRAINSTORM & TARGETING MATRIX ---
    doc.add_heading("3. Audience Brainstorm & Meta Ads Manager Targeting Matrix", level=2)
    p_aud = doc.add_paragraph(
        "CRITICAL TARGETING PRINCIPLE: Never advertise 3D-printable MakerWorld files to broad hobbyists without "
        "narrowing ('Define Further: AND Must Also Match') by 3D Printing interests! Millions of people like sports or "
        "board games, but ONLY people who own (or have access to) a 3D printer can download & print your files on MakerWorld."
    )
    p_aud.runs[0].bold = True

    tbl2 = doc.add_table(rows=1, cols=4)
    tbl2.style = "Table Grid"
    th2 = tbl2.rows[0].cells
    th2[0].text = "Audience Persona"
    th2[1].text = "Which Campaigns to Show Them"
    th2[2].text = "Interest Layer 1 (Hobby / Need)  +  AND Layer 2 (3D Printer)"
    th2[3].text = "Why They Click & Download"
    for c in th2:
        for r in c.paragraphs[0].runs:
            r.bold = True

    aud_rows = [
        (
            "Persona A: Tabletop Wargamers & Army Painters w/ 3D Printers (Core High-LTV Tribe)",
            "00 Full 4-Part Suite (#1 Best Test!), 01 Bases, 02 Trays, 03 Converters, 04 Plinths",
            "Layer 1: Miniature wargaming, Painting miniatures, Tabletop game, Role-playing games, Scale model\n"
            "AND Layer 2: 3D printing, Bambu Lab, STL (file format), Prusa Research, 3D modeling",
            "Retail bases, movement trays & plinths cost $15–$40 per squad; edition changes force painful rebasing. One click saves them $100+.",
        ),
        (
            "Persona B: Youth Sports / Travel-Ball Parents, Coaches & Tailgaters w/ Bambu AMS",
            "05 Custom Hype Chain & 40-Medallion Studio (Use 01b IP-Safe Paid Hero!)",
            "Layer 1: Little League Baseball, Youth sports, Softball, Basketball, Football, Tailgate party, Coaching\n"
            "AND Layer 2: 3D printing, Bambu Lab, STL (file format)",
            "Custom dugout turnover chains sell on Etsy for $45–$85 each! Printing custom team/player # chains for $2 of PLA is a no-brainer.",
        ),
        (
            "Persona C: Makers Printing Funny Office Awards, STEM/Robotics & Band Trophies",
            "05 Custom Hype Chain (Slide 05 Office Humor / STEM / Band angle)",
            "Layer 1: Bambu Lab, 3D printing (Broad Maker Audience — Ages 25–55, US/UK/CA/AU)",
            "Bambu AMS owners constantly hunt fun multicolor weekend prints that show off their printer at work, school, or clubs.",
        ),
        (
            "Persona D: Warm Retargeting (Lowest Cost Per Click!)",
            "00 Full 4-Part Suite + Any Newly Published Model",
            "Custom Audience: Anyone who engaged with @cosplaydad3d on Instagram (likes, saves, carousel swipes, 50% Reel views, profile visits) in the past 365 days",
            "Already knows your work — costs pennies to bring back whenever you drop a new parametric suite or EmberCore armor piece!",
        ),
    ]
    for a0, a1, a2, a3 in aud_rows:
        rc = tbl2.add_row().cells
        rc[0].text = a0
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = a1
        rc[2].text = a2
        rc[3].text = a3

    doc.add_paragraph()

    # --- SECTION 4: HONEST GAP & WEAKNESS AUDIT (FLAGGED ITEMS!) ---
    doc.add_heading("4. Honest Audit — Everything Flagged Before You Spend $1 on Ads", level=2)
    flags = [
        (
            "FLAG 1 [BLOCKER FOR 3 MODELS] — Publish 02, 04 & Hype Chain on MakerWorld First: ",
            "Tonight #3713706 (Universal Miniature Bases) and #3714660 (Base Size Converters) are live on MakerWorld, "
            "while 02 Movement Trays, 04 Display Plinths & Flight Stands, and Hype Chain were not publicly indexed yet. "
            "Publish those 3 using their MakerWorld_Ready/ folders first so every Instagram carousel points to a live, "
            "direct MakerWorld model page!",
        ),
        (
            "FLAG 2 [BIGGEST AD MULTIPLIER] — Zero 9:16 Vertical Video Reels Yet (15-Minute Fix!): ",
            "All 5 MakerWorld_Ready projects currently only have still photos and CAD renders. Our new 4:5 Carousels look "
            "pro-grade and are 100% ready to post, BUT on Instagram in 2026, short 8–12 second 9:16 vertical videos (Reels) "
            "achieve 3x–5x more organic reach and 40–60% lower paid Cost-Per-Click than static posts alone! Before spending "
            "ad money, shoot these 4 quick phone clips (no fancy editing needed):\n"
            "  • Clip A (Converters): Snap a painted 25mm mini into the 32mm flex-slit ring & drop it into the 30mm square adapter (6 sec).\n"
            "  • Clip B (Movement Trays): Load 10 painted minis into the 5x2 tray and slide the whole squad across a game mat (7 sec).\n"
            "  • Clip C (Bases): Peel a batch of bases off the Textured PEI plate & pop a US penny + 2 magnets into the underside (8 sec).\n"
            "  • Clip D (Hype Chain): Click 3 word links ('MVP', 'GOAT', 'CLUTCH') together by hand and drape the chain on (8 sec).",
        ),
        (
            "FLAG 3 [VISUAL THUMB-STOP GAP] — Empty Grey Plastic on 02 Trays & 03 Converters: ",
            "Look how 04 Display Plinths immediately pops because IMG_4681 has a painted crimson warrior standing on top of "
            "'CHAMPION'! By contrast, 02 Movement Trays and 03 Base Size Converters only show empty grey prints. Adding 1 "
            "photo with painted miniatures sitting in the movement tray and converter ring will dramatically boost wargamer CTR.",
        ),
        (
            "FLAG 4 [PAID AD POLICY PROTECTION] — NCAA / MLB Team Names on Hype Chain ('GATORS' / 'BRAVES'): ",
            "Your real Orange & Blue Gators/Braves chain photo (Slide 01a) is awesome for organic posts, but Meta's automated "
            "ad-review bots can flag NCAA/MLB team names in PAID ads. We solved this proactively by building Slide 01b "
            "(01b_IG_Hero_PaidAd_IPSafe_Generic_4x5_1440x1800.jpg) using generic 'ALL-STAR CHAMPS / PLAYOFF BEAST / GOAT / MVP' "
            "artwork + your real 8-word link stack. When running a paid ad for Hype Chain, omit 01a and lead with 01b!",
        ),
        (
            "FLAG 5 [SAVE 30% INSTANTLY] — NEVER Tap the Blue 'Boost Post' Button on Your iPhone: ",
            "Since 2024, Apple charges a 30% App Store commission on every Instagram 'Boost' purchased inside the iOS Instagram "
            "app ($100 spent = $30 lost to Apple before 1 ad is shown!), AND the mobile Boost button hides the 'AND Must Also "
            "Match: 3D Printing' narrowing filter. Always open adsmanager.facebook.com in Chrome/Edge on your PC!",
        ),
        (
            "FLAG 6 [ECONOMICS & PIXEL REALITY] — No Meta Pixel on MakerWorld.com -> Run the 4-in-1 Suite Bundle First: ",
            "Because you cannot install a Meta tracking pixel on makerworld.com, never select 'Sales / Website Conversions' "
            "in Meta Ads Manager (it will get 0 conversion signals). Choose 'Traffic -> Landing Page Views' (with Desktop + "
            "Mobile placements) OR 'Engagement -> Post Engagement' paired with ManyChat Comment-to-DM. And test Campaign 00 "
            "(the Full 4-Part Tabletop Suite Bundle) FIRST, because 1 click to a MakerWorld Collection of all 4 generators "
            "earns up to 4x as many downloads, prints, and Boosts per click as promoting a single ring converter!",
        ),
        (
            "FLAG 7 [QUICK WIN ON 04 PLINTHS] — Single-Color Sample on Nameplate: ",
            "Your white/grey 'CHAMPION' test print proves the geometry cleanly, but printing just ONE 2-color plinth "
            "(matte black body + silk gold 'CHAMPION' letters) will make miniature painters stop scrolling immediately.",
        ),
    ]
    for k, v in flags:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 5: PHASED GAME PLAN ---
    doc.add_heading("5. Recommended Step-by-Step Game Plan (When You Are Ready)", level=2)
    plan_steps = [
        (
            "Step 1 — Finish Publishing on MakerWorld & Create 1 'Tabletop Wargaming Suite' Collection: ",
            "Upload 02 Movement Trays, 04 Display Plinths & Flight Stands, and Hype Chain using their MakerWorld_Ready/ "
            "folders. Put Parts 01, 02, 03, and 04 into a public MakerWorld Collection on @CosplayDad3D so any visitor "
            "who lands on one tool sees all four!",
        ),
        (
            "Step 2 — Upgrade Your @cosplaydad3d Instagram Bio (2 Minutes, $0): ",
            "Update your bio to clearly state both niches & point downward:\n"
            "  'Kevin • 3D Printable Wargaming Tools, Custom Hype Chains & LED Cosplay Armor 🛠️🎲\n"
            "   100% Free Parametric Customizers on MakerWorld 👇'\n"
            "Add your MakerWorld Profile URL + top live model links to Instagram's native Bio Links.",
        ),
        (
            "Step 3 — Post the 6 Carousels Organically Over 10–14 Days ($0 Spend): ",
            "Post 1 carousel every 2–3 days from its Instagram_Ready/ folder + share Slide 01 to your Story with a "
            "clickable MakerWorld Link Sticker. Watch which post gets the highest organic Saves, Shares, and Comments — "
            "organic Save rate is the #1 predictor of a winning paid ad!",
        ),
        (
            "Step 4 — Optional $5/Day Paid Test on PC Meta Ads Manager: ",
            "Take your #1 organic winner (plus the 00 Full 4-Part Suite Carousel) into adsmanager.facebook.com -> "
            "Traffic (Landing Page Views) -> $5/day -> Persona A (Wargamers AND 3D Printing) -> 'Use Existing Post' -> "
            "CTA Button: 'Learn More' -> Direct MakerWorld URL. Let it run 4 days ($20 total test), check your MakerWorld "
            "Creator Analytics spike in Downloads/Collections/Boosts, and scale only if you love the return!",
        ),
    ]
    for idx, (k, v) in enumerate(plan_steps, 1):
        p = doc.add_paragraph(style="List Number")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def build_bio_link_hub_html(html_path: Path) -> None:
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>@CosplayDad3D — Free MakerWorld 3D Customizers</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top, #162231 0%, #0b0f16 70%);
      color: #f8fafc;
      min-height: 100vh;
      padding: 28px 16px 48px;
    }
    .wrap { max-width: 480px; margin: 0 auto; text-align: center; }
    .badge {
      display: inline-block; background: #14ca76; color: #061a10;
      font-weight: 800; font-size: 12px; letter-spacing: 0.06em;
      padding: 6px 14px; border-radius: 999px; margin-bottom: 12px;
    }
    h1 { font-size: 28px; font-weight: 800; margin-bottom: 6px; }
    p.sub { color: #cbd5e1; font-size: 14px; line-height: 1.45; margin-bottom: 22px; }
    .tip {
      background: rgba(232, 179, 86, 0.12); border: 1px solid rgba(232, 179, 86, 0.45);
      color: #f6d28b; font-size: 12.5px; border-radius: 12px; padding: 10px 12px; margin-bottom: 20px;
    }
    a.btn {
      display: block; text-decoration: none; text-align: left;
      background: #121924; border: 2px solid #243244; border-radius: 16px;
      padding: 15px 18px; margin-bottom: 12px; transition: transform 0.12s, border-color 0.12s;
    }
    a.btn:hover { transform: translateY(-2px); border-color: #14ca76; }
    a.btn.primary { border-color: #14ca76; background: linear-gradient(135deg, #112620 0%, #121924 100%); }
    .btn-tag { font-size: 11px; font-weight: 800; color: #14ca76; text-transform: uppercase; letter-spacing: 0.05em; }
    .btn-title { font-size: 16.5px; font-weight: 800; color: #ffffff; margin: 3px 0; }
    .btn-desc { font-size: 13px; color: #94a3b8; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="badge">100% FREE ON MAKERWORLD</div>
    <h1>@CosplayDad3D</h1>
    <p class="sub">Support-Free Parametric Wargaming Generators, Custom Team Hype Chains &amp; LED Cosplay Props</p>
    <div class="tip">📱 <strong>On your phone?</strong> Tap any model below &amp; hit <strong>Collect / Save</strong> on MakerWorld so it's waiting in Bambu Studio on your PC!</div>

    <a class="btn primary" href="https://makerworld.com/en/@CosplayDad3D" target="_blank" rel="noopener">
      <div class="btn-tag">All Models &amp; Customizers</div>
      <div class="btn-title">🚀 Visit @CosplayDad3D on MakerWorld</div>
      <div class="btn-desc">Browse the full 4-Part Tabletop Suite, Hype Chains &amp; Cosplay Armory</div>
    </a>

    <a class="btn" href="https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm" target="_blank" rel="noopener">
      <div class="btn-tag">Part 01 • Live Customizer</div>
      <div class="btn-title">🎲 Universal Miniature Bases (15–170mm)</div>
      <div class="btn-desc">Round, Oval, Square, Rect &amp; Hex + Penny Weight &amp; Magnet Pockets</div>
    </a>

    <a class="btn" href="https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings" target="_blank" rel="noopener">
      <div class="btn-tag">Part 03 • Live Customizer</div>
      <div class="btn-title">🔧 Snap-Fit Base Size Converters (15–160mm)</div>
      <div class="btn-desc">Upgrade or cross-convert painted minis without ripping bases off!</div>
    </a>

    <a class="btn" href="https://makerworld.com/en/@CosplayDad3D" target="_blank" rel="noopener">
      <div class="btn-tag">Part 02 &amp; Part 04 • Tabletop Suite</div>
      <div class="btn-title">⚔️ Movement Trays + Plinths &amp; Flight Stands</div>
      <div class="btn-desc">Grid/Staggered Trays, Custom Nameplate Pedestals &amp; Curved Flight Stems</div>
    </a>

    <a class="btn" href="https://makerworld.com/en/@CosplayDad3D" target="_blank" rel="noopener">
      <div class="btn-tag">Multicolor AMS Studio</div>
      <div class="btn-title">⛓️ Custom Word Hype Chain &amp; 40 Medallions</div>
      <div class="btn-desc">Type custom team words/numbers + 40 Sports, Tailgate &amp; Office Emblems</div>
    </a>
  </div>
</body>
</html>
"""
    html_path.write_text(html, encoding="utf-8")


def main() -> None:
    FUNNEL_DIR.mkdir(parents=True, exist_ok=True)
    master_docx = FUNNEL_DIR / "00_MASTER_INSTAGRAM_TO_MAKERWORLD_AD_PLAYBOOK_AND_GAP_AUDIT.docx"
    build_master_docx(master_docx)
    shutil.copy2(master_docx, SUITE_DIR / "00_MASTER_INSTAGRAM_TO_MAKERWORLD_AD_PLAYBOOK_AND_GAP_AUDIT.docx")
    build_bio_link_hub_html(FUNNEL_DIR / "MakerWorld_Bio_Link_Hub_Preview.html")
    print(f"Built Master Playbook & Bio Link Hub in {FUNNEL_DIR}!")


if __name__ == "__main__":
    main()
