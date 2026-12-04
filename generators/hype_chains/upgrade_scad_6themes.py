#!/usr/bin/env python3
"""
Upgrades `HypeChain_All_Styles_Customizer.scad` to include all 6 Themed Medallion
Collections (24 total designs) PLUS all 5 Championship Medallion Proportions,
Bold Ribbon-Filling Typography, +40% Emblem Scale, 1.6mm Dark Plaque Drop-Shadows,
Concave Baseplate Extrusion, and Full Compilation/Disjoint-Slot Fixes!
"""

from pathlib import Path
import re
import shutil

SCAD_MAIN = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail\HypeChain_All_Styles_Customizer.scad")
SCAD_MIRRORS = [
    Path(r"c:\P\CosplayDad3D\scripts\HypeChain_All_Styles_Customizer.scad"),
    Path(r"G:\My Drive\!cosplaydad3d\00_System_Scripts_And_Repo\scripts\HypeChain_All_Styles_Customizer.scad"),
]

orig_lines = SCAD_MAIN.read_text(encoding="utf-8").splitlines()

idx_sec4 = next(i for i, l in enumerate(orig_lines) if l.startswith("/* [4. Pendant Medallion Architecture"))
idx_hidden = next(i for i, l in enumerate(orig_lines) if l.startswith("/* [Hidden] */"))
idx_part_c = next(i for i, l in enumerate(orig_lines) if l.startswith("// PART C:"))
idx_part_d = next(i for i, l in enumerate(orig_lines) if l.startswith("// PART D: MAKERWORLD PMM"))

head_block = "\n".join(orig_lines[:idx_sec4])
mid_ab_block = "\n".join(orig_lines[idx_hidden : idx_part_c - 1])
tail_d_block = "\n".join(orig_lines[idx_part_d - 1 :])

NEW_PARAMS_BLOCK = r'''/* [4. Pendant Medallion Architecture (All 6 Themes)] */
// Outer silhouette of the multi-layered medallion (single centered top O-ring eyelet!)
Pendant_Shape = "Shield"; // [Shield:Layered Tournament / Club Shield, Octagon:Wide Studded Badge Octagon, Oval:Multi-Ring / Gear-Cog Oval, Banner:Tech Clamped / Gusseted Rectangle, Scalloped Heart:Ornate Scalloped Heart (Bride), Starburst Rosette:12-Point Scalloped Rosette (Award), Round:Classic Circular Crest (Monogram)]

// Compositional layout: Giant center word OR open center graphic w/ stacked ribbons!
Pendant_Layout = "Classic Varsity"; // [Classic Varsity:Giant 3D Center Word Over Crest, Icon Showcase:Open Center 3D Graphic + Top Arch + Stacked Bottom Ribbons, Dual Ribbon Frame:Top & Bottom Sweeping Ribbons + Open Center Graphic (Oval Badges), Wedding Rosette:Sweeping Center Ribbon + Crown Accents + Sub-Plaques]

// Stepped outer frame & industrial / botanical ornamentation
Border_Style = "Double Beveled"; // [Double Beveled:Stepped Dual-Ring Pinstripe Frame, Studded:Riveted / Iced-Out Perimeter Track, Gear Cog:Machined Gear-Toothed Outer Rim, Tech Clamps:6 Bolted Edge Clamps + Studded Inner Rail, Industrial Gussets:4 Heavy Corner Armor Plates + Side Louvers, Floral Vine:Botanical Leaf & Vine Filigree Track]

// Sunken textured backdrop sitting below the center emblem
Arena_Texture = "Diamond Mesh"; // [Diamond Mesh:Fine Diamond Knurl Mesh, Diamond Plate:Raised Metallic Tread-Plate Lozenges, PCB Circuit:Circuit-Board Traces & Solder Pads, Woodgrain:Carved Cedar / Stage Woodgrain Planks, Pixel Matrix:8-Bit Arcade Square Pixel Grid, Stage Curtains:Draped Theater Curtains + Starfield, Vertical Pinstripes:Executive Vertical Pinstripes, Concentric Steps:Nested Geometric Contour Rings, Smooth:Smooth Recessed Floor]

// Built-in 3D procedural centerpiece graphic (40 options across Sports, Fan/Tailgating, Office, Work, STEM, Arts & Wedding!)
Center_Emblem = "Baseball Medallion"; // [Baseball Medallion:Sports - 3D Baseball + Stitches & Bats, Softball Medallion:Sports - Fastpitch Softball + Stitches & Bats, Football Medallion:Sports - Tilted Pigskin Football + Laces & Stripes, Soccer Medallion:Sports - Classic Pentagon-Hexagon Soccer Ball, Basketball Medallion:Sports - 3D Basketball + Seams, Lacrosse Medallion:Sports - Crossed Woven Lacrosse Sticks & Ball, Cheer Medallion:Sports - 3D Cheer Megaphone & Spirit Pom-Star, Hockey Medallion:Sports - Crossed Taped Hockey Sticks & Puck, Volleyball Medallion:Sports - 18-Panel Swirled Volleyball, Wrestling Medallion:Sports - Wrestling Mat Seal & Headgear, Gymnastics Medallion:Sports - Leaping Gymnast + Ribbon & Stars, Track Winged Shoe:Sports - Winged Track Spike Shoe & Lanes, Swimming Medallion:Sports - Freestyle Swimmer & Pool Waves, Golf & Racquet Medallion:Sports - Crossed Clubs & Dimpled Ball, Foam Finger #1:Tailgate - Giant #1 Foam Finger & Stars, Tailgate Kettle Grill:Tailgate - Smoking BBQ Kettle Grill + Spatula & Fork, Tailgate Cheers Mugs:Tailgate - Clinking Frothy Stadium Mugs, Cornhole Boards & Bags:Tailgate - Twin Cornhole Boards & Flying Bags, Stadium Cowbell:Tailgate - Heavy More-Cowbell & Lightning Bolts, Faceted Star:Sports - 10-Facet 3D Beveled Star, Crest Shield:Sports - Nested Varsity Striped Shield, Monogram Shield:Sports - Giant Monogram in Shield, Coffee & Calendar:Office - Steaming Coffee Mug & Calendar, Thumbs Up Seal:Office - Circular Seal & 3D Thumbs-Up, Skeptical Mask:Office - Shield & Unamused Social Mask, Chores Trio:Office - Laundry Basket + Mail + Cash, Trophy & Laurels:Work - Championship Trophy & Laurel Wreath, Sales Growth Chart:Work - Circular Seal & Rising Bar Chart, Safety Hard Hat:Work - Ridged Safety Hard Hat & Shield, IT Tools Trio:Work - Wrench + Screwdriver + Gear + Loupe, Atom & DNA:STEM - 3D Atom Orbits & DNA Helix, Chef Hat & Rolling Pin:Baking - Toque Chef Hat + Rolling Pin + Wheat, Robotic Arm & Gears:STEM - Articulated Robot Arm & Meshing Gears, Gamer Controls:Gaming - Arcade D-Pad + Pixels + Face Buttons, Trumpet & Sticks:Arts - 3-Valve Brass Trumpet & Drumsticks, Comedy Tragedy Masks:Arts - Twin Theater Masks & Music Notes, Music Staff & Notes:Arts - Wavy 5-Line Musical Staff & Notes, Wedding Rings & Florals:Wedding - Interlocking Rings & Blossoms, Pine Trees & Mountains:Outdoors - Twin Mountain Peaks & 3 Pines, Guitar & Music Notes:Music - Shield + Guitar + Eighth Notes, None:Open Textured Arena Only]

// Overall pendant width in mm (auto-clamped to fit your selected Printer_Bed_Size!)
Pendant_Width_mm = 150; // [100:5:240]

/* [5. Overlapping Banners & 3D Block Typography] */
// Top banner text (Arched header or top ribbon — e.g. ALL-STAR, SURVIVED THAT MEETING, EMPLOYEE OF THE MONTH)
Pendant_Text_Top = "ALL-STAR";

// Top banner style: physical raised arched plaque or embossed floating header
Top_Banner_Style = "Arched Plaque"; // [Arched Plaque:Raised Arched Ribbon Plaque, Floating Text:Embossed Arced / Shield Header]

// Main text (Giant center 3D word in Classic Varsity, OR primary lower ribbon in Icon Showcase, e.g. CHAMPS, COULD HAVE BEEN, TOP CLOSER)
Pendant_Text_Main = "CHAMPS";

// Giant center monogram letter (used when Center_Emblem = "Monogram Shield", e.g. "V", "C", "M")
Pendant_Monogram = "V";

// Bottom sub-banner text (e.g. #07, AN EMAIL, I WAS PHYSICALLY THERE, FOR A FEW HOURS, LAN PARTY)
Pendant_Text_Bottom = "#07";

// Optional 4th sub-line / badge tag (e.g. EST. 2026, TEAM BRIDE, CREW, OUTDOORS — leave blank to omit)
Pendant_Text_Sub = "";

// Dimensional bottom badge style overlapping the lower border
Bottom_Banner_Style = "Chamfered Plate"; // [Chamfered Plate:Sleek Stepped Dog-Tag Plate (#07 / 2026), Swallowtail Ribbon:Sweeping Arched Scroll Ribbon (COACH / AWARD)]

// Overall pendant text scale multiplier
Pendant_Text_Scale = 1.00; // [0.70:0.05:1.30]

/* [6. Pendant AMS Color Mode (2-Color to 4-Color)] */
// Auto-alternates 2 spools cleanly, or unlocks 3-color / 4-color pro medallion palettes!
Pendant_Color_Mode = "4-Color Pro"; // [2-Color Alternating:2-Color High-Contrast (Dual Spool), 3-Color Athletic:3-Color Classic Crest, 4-Color Pro:4-Color Pro Medallion]

// AMS Slot 1: Structural Baseplate, Single Top O-Ring, Outer Wall & 1.6mm Drop-Shadow Frames
Pendant_Color_1 = "#183B28"; // color

// AMS Slot 2: Raised Pinstripe Rings, Rivets/Gears, 3D Emblem Graphics & Banner Rims
Pendant_Color_2 = "#D4A238"; // color

// AMS Slot 3: Recessed Arena Fill, Seal / Ribbon Interiors & Accent Clamps
Pendant_Color_3 = "#1F6E43"; // color

// AMS Slot 4: Top-Level 3D Varsity Block Letters & Sub-Banner Text
Pendant_Color_4 = "#F4F6FA"; // color
'''

NEW_PART_C_BLOCK = r'''// ============================================================================
// PART C: ALL-6-THEMES MULTI-TIER MEDALLION SYSTEM (40 PRESETS, 2 TO 4 COLORS)
// ============================================================================
// Features ONLY a single standardized center round O-ring eyelet (`10.9 mm` ID,
// `4.25 mm` snap-zone height, 100% `p_c1` with stepped outer bevel rim), bold
// ribbon-filling typography (`0.62` tracking, `0.95` spacing, `+0.25mm` stroke),
// `+40%` scaled 3D emblems (`0.31 / 0.30`), `1.6 mm` dark drop-shadow frames
// around every plaque/ribbon, and concave-safe baseplate lofts!
// ============================================================================

// Polyline perimeter, arc-length point & tangent sampler helpers (Studded, Gear Cog, Floral Vine & Tech Clamps!)
function poly_cum_len(pts, idx = 0, acc = [0]) =
    (idx >= len(pts)) ? acc :
    let(
        p0 = pts[idx],
        p1 = pts[(idx + 1) % len(pts)],
        d  = norm([p1[0] - p0[0], p1[1] - p0[1]])
    )
    poly_cum_len(pts, idx + 1, concat(acc, [acc[len(acc) - 1] + d]));

function poly_point_at_dist(pts, cum, d, idx = 0) =
    (idx >= len(pts) - 1 || d <= cum[idx + 1]) ?
        let(
            seg = max(0.0001, cum[idx + 1] - cum[idx]),
            t   = max(0.0, min(1.0, (d - cum[idx]) / seg)),
            p0  = pts[idx],
            p1  = pts[(idx + 1) % len(pts)]
        )
        [p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])]
    : poly_point_at_dist(pts, cum, d, idx + 1);

function poly_tangent_deg_at_dist(pts, cum, d, idx = 0) =
    (idx >= len(pts) - 1 || d <= cum[idx + 1]) ?
        let(
            p0 = pts[idx],
            p1 = pts[(idx + 1) % len(pts)]
        )
        atan2(p1[1] - p0[1], p1[0] - p0[0])
    : poly_tangent_deg_at_dist(pts, cum, d, idx + 1);

p_is_shield   = (Pendant_Shape == "Shield");
p_is_octagon  = (Pendant_Shape == "Octagon");
p_is_oval     = (Pendant_Shape == "Oval");
p_is_banner   = (Pendant_Shape == "Banner");
p_is_heart    = (Pendant_Shape == "Scalloped Heart");
p_is_rosette  = (Pendant_Shape == "Starburst Rosette");
p_is_round    = (Pendant_Shape == "Round");
p_is_mono     = (Center_Emblem == "Monogram Shield");

lay_varsity   = (Pendant_Layout == "Classic Varsity");
lay_icon      = (Pendant_Layout == "Icon Showcase");
lay_dual_rib  = (Pendant_Layout == "Dual Ribbon Frame");
lay_wedding   = (Pendant_Layout == "Wedding Rosette");

has_p_top  = (len(Pendant_Text_Top) > 0);
has_p_main = (len(Pendant_Text_Main) > 0);
has_p_bot  = (len(Pendant_Text_Bottom) > 0);
has_p_sub  = (len(Pendant_Text_Sub) > 0);

// Smart AMS Palette Resolver (2-Color Alternating, 3-Color, or 4-Color Pro!)
p_c1 = Pendant_Color_1;
p_c2 = Pendant_Color_2;
p_c3 = (Pendant_Color_Mode == "2-Color Alternating") ? Pendant_Color_1 : Pendant_Color_3;
p_c4 = (Pendant_Color_Mode == "2-Color Alternating") ? Pendant_Color_2 :
       ((Pendant_Color_Mode == "3-Color Athletic")   ? Pendant_Color_2 : Pendant_Color_4);

p_aspect = p_is_shield  ? 1.04 :
           p_is_heart   ? 0.98 :
           p_is_rosette ? 0.98 :
           p_is_round   ? 1.00 :
           p_is_octagon ? 0.82 :
           p_is_oval    ? 0.72 :
                          0.72;

p_y_span_factor = ((p_is_shield || p_is_heart) ? 0.97 : 1.00) * p_aspect;
p_max_w_from_y  = (pend_bed_max_y - 21.0) / p_y_span_factor;

p_w = min(Pendant_Width_mm, min(pend_bed_max_x, p_max_w_from_y));
p_h = p_w * p_aspect;

// Chunky 12.00 mm Championship Medallion Z-Stack (`1.5–2.2 mm` dramatic tier steps!)
p_z_floor       = 3.00;  // Solid single-color structural baseplate (0..3.00mm -> 0 bottom swaps!)
p_z_arena_fill  = 3.60;  // Recessed arena floor skin
p_z_knurl       = 4.40;  // Arena texture: mesh, diamond plate, woodgrain, PCB, pixels
p_z_inner_ring  = 6.20;  // Inner frame rail & center emblem/seal base
p_z_outer_wall  = 7.40;  // Heavy stepped outer bezel wall
p_z_pinstripe   = 8.40;  // Raised pinstripe rings, 3D icons, gears, clamps & rivets
p_z_plaque_fill = 8.60;  // Recessed fill inside overlapping ribbons & plaques
p_z_plaque_rim  = 10.00; // Raised border rims around ribbons/plaques (drop-shadow = 9.65mm!)
p_z_main_back   = 10.20; // Chunky 3D shadow backing behind main block letters
p_z_sub_text    = 11.10; // Embossed bold letters on ribbons & sub-plaques
p_z_main_trim   = 11.20; // Mid-tier outline step on main block letters
p_z_main_face   = 12.00; // Top face of main 3D varsity block letters!

p_bezel_w     = max(8.5, p_w * 0.076);
p_inner_gap   = max(2.0, p_w * 0.016);
p_inner_rail  = max(3.0, p_w * 0.025);
p_arena_inset = p_bezel_w + p_inner_gap + p_inner_rail;

// Top Y attachment point for the SINGLE centered round O-ring eyelet (`100% p_c1`!)
p_top_y   = p_is_shield ? (0.465 * p_h) :
            p_is_heart  ? (0.385 * p_h) :
                          (0.495 * p_h);
eye_r_in  = 5.45;   // 10.90 mm bore ID (generous clearance for 4.65 mm Mini-Link bar!)
eye_r_out = 10.95;  // 21.90 mm outer collar OD
eye_cy    = p_top_y + 7.20;

// --- 1. Outer & Nested Medallion Silhouettes (7 Shapes!) ---
function shield_crest_pts(w_s, h_s) = [
    [ 0.00 * w_s,  0.465 * h_s],
    [ 0.25 * w_s,  0.442 * h_s],
    [ 0.468 * w_s, 0.360 * h_s],
    [ 0.450 * w_s, 0.025 * h_s],
    [ 0.325 * w_s,-0.255 * h_s],
    [ 0.00 * w_s, -0.488 * h_s],
    [-0.325 * w_s,-0.255 * h_s],
    [-0.450 * w_s, 0.025 * h_s],
    [-0.468 * w_s, 0.360 * h_s],
    [-0.25 * w_s,  0.442 * h_s]
];

function heart_core_pts(w_s, h_s) = [
    for (k = [0 : 71])
        let(
            deg = 360.0 * (k / 72.0),
            xh  = pow(sin(deg), 3),
            yh  = (13 * cos(deg) - 5 * cos(2 * deg) - 2 * cos(3 * deg) - cos(4 * deg)) / 16.0
        )
        [0.47 * w_s * xh, (0.50 * h_s * yh) + 0.055 * h_s]
];

function rosette_pts(r_base, n_lobes = 12, amp = 3.8) = [
    for (k = [0 : 143])
        let(
            deg = 360.0 * (k / 144.0),
            rr  = r_base + amp * abs(cos(n_lobes * 0.5 * deg))
        )
        [rr * cos(deg), rr * sin(deg)]
];

module pendant_shape_2d(inset_d = 0.0) {
    if (p_is_shield) {
        r_rnd = max(0.8, 3.2 - 0.15 * inset_d);
        offset(r = -inset_d, $fn = 24)
            offset(r = r_rnd, $fn = 24)
                polygon(points = shield_crest_pts(p_w - 2 * r_rnd, p_h - 2 * r_rnd));
    } else if (p_is_heart) {
        offset(r = -inset_d, $fn = 20)
            offset(r = 1.2, $fn = 16) offset(r = -1.2, $fn = 16)
                union() {
                    polygon(points = heart_core_pts(p_w, p_h));
                    if (inset_d < p_bezel_w * 0.85) {
                        h_pts = heart_core_pts(p_w * 0.96, p_h * 0.96);
                        for (idx = [0 : 3 : 69]) {
                            translate(h_pts[idx])
                                circle(r = p_w * 0.046, $fn = 20);
                        }
                    }
                }
    } else if (p_is_rosette) {
        polygon(points = rosette_pts(max(8.0, 0.465 * p_w - inset_d), 12, max(1.2, 4.2 - 0.12 * inset_d)));
    } else if (p_is_round) {
        circle(r = max(4.0, 0.5 * p_w - inset_d), $fn = 84);
    } else if (p_is_octagon) {
        p_cc = min(p_w, p_h) * 0.25;
        polygon(points = oct_pts_2d(0.5 * p_w, 0.5 * p_h, p_cc, inset_d));
    } else if (p_is_oval) {
        scale([1.0, p_h / p_w])
            circle(r = max(6.0, 0.5 * p_w - inset_d), $fn = 84);
    } else {
        r_bn = max(1.5, 10.5 - 0.60 * inset_d);
        w_core = max(8.0, p_w - 2 * inset_d - 2 * r_bn);
        h_core = max(8.0, p_h - 2 * inset_d - 2 * r_bn);
        offset(r = r_bn, $fn = 32)
            square([w_core, h_core], center = true);
    }
}

// --- 2. Standardized Single Center Top Round O-Ring Eyelet (`100% p_c1` + Stepped Outer Bevel!) ---
module eyelet_outer_tab_2d(shrink = 0.0) {
    hull() {
        translate([0, eye_cy])
            circle(r = max(2.0, eye_r_out - shrink), $fn = 56);
        translate([0, p_top_y - 7.0])
            offset(r = max(0.5, 2.2 - 0.3 * shrink), $fn = 18)
                square([max(6.0, 25.0 - 2 * shrink), 7.5], center = true);
    }
}

// Subtle stepped outer bevel rim on O-ring (`100% p_c1`, keeping inner snap zone <= 4.25mm!)
module eyelet_stepped_rim_2d(shrink_r = 0.0) {
    difference() {
        translate([0, eye_cy])
            circle(r = eye_r_out - 0.85 - shrink_r, $fn = 56);
        translate([0, eye_cy])
            circle(r = eye_r_in + 2.35 + shrink_r, $fn = 56);
        pendant_shape_2d(0.6);
    }
}

module eyelet_bore_3d() {
    translate([0, eye_cy, -1.0]) {
        cylinder(h = 18.0, r = eye_r_in, $fn = 56);
        translate([0, 0, 1.0 - eps])
            cylinder(h = 0.85, r1 = eye_r_in + 0.85, r2 = eye_r_in, $fn = 56);
        translate([0, 0, 1.0 + 4.25 - 0.85 + eps])
            cylinder(h = 9.00, r1 = eye_r_in, r2 = eye_r_in + 9.00, $fn = 56);
    }
}

// --- 3. Border Ornamentation Helpers (7-Shape Contour-Tracking Gear Teeth, Vine, Clamps & Gussets) ---
// Counter-clockwise perimeter polyline for ALL 7 shapes (`tang_deg - 90` = true outward normal everywhere!)
function banner_ccw_pts(inset_m) =
    let(
        r_b = max(1.5, 10.5 - 0.60 * inset_m),
        hx_b = max(4.0, 0.5 * p_w - inset_m - r_b),
        hy_b = max(4.0, 0.5 * p_h - inset_m - r_b),
        corners = [
            [ hx_b, -hy_b, -90],
            [ hx_b,  hy_b,   0],
            [-hx_b,  hy_b,  90],
            [-hx_b, -hy_b, 180]
        ]
    )
    [
        for (c = corners)
            for (k = [0 : 6])
                let(a = c[2] + 90.0 * (k / 6.0))
                [c[0] + r_b * cos(a), c[1] + r_b * sin(a)]
    ];

function shape_bezel_mid_pts(inset_m) =
    p_is_shield ? (
        let(raw_s = shield_crest_pts(p_w - 2 * inset_m, p_h - 2 * inset_m))
        [for (i = [len(raw_s) - 1 : -1 : 0]) raw_s[i]]
    ) :
    p_is_heart ? (
        let(raw_h = heart_core_pts(p_w - 2 * inset_m, p_h - 2 * inset_m))
        [for (i = [len(raw_h) - 1 : -1 : 0]) raw_h[i]]
    ) :
    p_is_rosette ? rosette_pts(max(8.0, 0.465 * p_w - inset_m), 12, max(1.2, 4.2 - 0.12 * inset_m)) :
    p_is_round   ? [for (k = [0 : 63]) let(a = 360.0 * k / 64.0) [(0.5 * p_w - inset_m) * cos(a), (0.5 * p_w - inset_m) * sin(a)]] :
    p_is_octagon ? oct_pts_2d(0.5 * p_w, 0.5 * p_h, min(p_w, p_h) * 0.25, inset_m) :
    p_is_oval    ? [for (k = [0 : 63]) let(a = 360.0 * k / 64.0) [(0.5 * p_w - inset_m) * cos(a), (0.5 * p_h - inset_m) * sin(a)]] :
                   banner_ccw_pts(inset_m);

module gear_cog_outer_teeth_2d() {
    if (Border_Style == "Gear Cog") {
        perim_pts = shape_bezel_mid_pts(0.85);
        cum_g     = poly_cum_len(perim_pts);
        tot_g     = cum_g[len(cum_g) - 1];
        n_teeth   = max(28, round(tot_g / 11.2));
        for (i = [0 : n_teeth - 1]) {
            dist_g   = (i / n_teeth) * tot_g;
            pt       = poly_point_at_dist(perim_pts, cum_g, dist_g);
            tang_deg = poly_tangent_deg_at_dist(perim_pts, cum_g, dist_g);
            out_deg  = tang_deg - 90.0;
            if (norm([pt[0], pt[1] - eye_cy]) > eye_r_out + 4.2) {
                translate([pt[0], pt[1]])
                    rotate([0, 0, out_deg])
                        translate([0.85, 0])
                            offset(r = 0.65, $fn = 10)
                                square([4.4, 4.2], center = true);
            }
        }
    }
}

// Exact keep-out check so Studded / Tech Clamps rivets NEVER collide with edge clamps or vent tab!
function in_tech_clamp_keepout(px, py, pad) =
    (Border_Style != "Tech Clamps") ? false :
    let(
        cw = p_w * 0.072 + 2.4,
        ch = p_bezel_w * 1.32 + 2.4,
        hit_tb = (abs(abs(px) - 0.34 * p_w) < (0.5 * cw + pad)) && (abs(abs(py) - (0.5 * p_h - 0.42 * ch)) < (0.5 * ch + pad)),
        hit_lr = (abs(abs(px) - (0.5 * p_w - 0.42 * ch)) < (0.5 * ch + pad)) && (abs(abs(py) - 0.18 * p_h) < (0.5 * cw + pad)),
        hit_vt = (!has_p_sub) && (abs(px) < (0.12 * p_w + pad)) && (py < (-0.5 * p_h + ch + pad))
    )
    (hit_tb || hit_lr || hit_vt);

module tech_edge_clamps_2d(inset_c = 0.0) {
    if (Border_Style == "Tech Clamps") {
        cw = p_w * 0.072 - 2 * inset_c;
        ch = p_bezel_w * 1.32 - 2 * inset_c;
        for (sx = [-1, 1]) {
            for (sy = [-1, 1]) {
                translate([sx * 0.34 * p_w, sy * (0.5 * p_h - 0.42 * ch)])
                    offset(r = 1.2, $fn = 12) square([max(2.0, cw), max(2.0, ch)], center = true);
                translate([sx * (0.5 * p_w - 0.42 * ch), sy * 0.18 * p_h])
                    offset(r = 1.2, $fn = 12) square([max(2.0, ch), max(2.0, cw)], center = true);
            }
        }
        if (!has_p_sub) {
            bw_t = p_w * 0.22 - 2 * inset_c;
            bh_t = p_bezel_w * 1.15 - 2 * inset_c;
            translate([0, -0.5 * p_h + 0.52 * bh_t + 1.5])
                polygon(points = [
                    [-0.50 * bw_t,  0.5 * bh_t],
                    [ 0.50 * bw_t,  0.5 * bh_t],
                    [ 0.38 * bw_t, -0.5 * bh_t],
                    [-0.38 * bw_t, -0.5 * bh_t]
                ]);
        }
    }
}

module industrial_corner_gussets_2d(shrink_g = 0.0) {
    if (Border_Style == "Industrial Gussets") {
        gw = p_w * 0.24;
        gh = p_h * 0.29;
        intersection() {
            pendant_shape_2d(1.0 + shrink_g);
            offset(r = -shrink_g, $fn = 16)
                for (sx = [-1, 1])
                    for (sy = [-1, 1])
                        translate([sx * (0.5 * p_w - 0.5 * gw), sy * (0.5 * p_h - 0.5 * gh)])
                            offset(r = 2.5, $fn = 16)
                                square([gw - 5.0, gh - 5.0], center = true);
        }
    }
}

module industrial_side_louver_cutouts_2d() {
    if (Border_Style == "Industrial Gussets") {
        lw = p_bezel_w * 0.85;
        lh = p_h * 0.32;
        for (sx = [-1, 1])
            translate([sx * (0.5 * p_w - 0.55 * p_bezel_w), 0])
                offset(r = 1.6, $fn = 12) square([lw, lh], center = true);
    }
}

module industrial_side_louver_ribs_2d() {
    if (Border_Style == "Industrial Gussets") {
        lw = p_bezel_w * 0.72;
        lh = p_h * 0.30;
        n_ribs = 7;
        intersection() {
            industrial_side_louver_cutouts_2d();
            for (sx = [-1, 1])
                for (k = [0 : n_ribs - 1]) {
                    ry = -0.5 * lh + (k + 0.5) * (lh / n_ribs);
                    translate([sx * (0.5 * p_w - 0.55 * p_bezel_w), ry])
                        square([lw, (lh / n_ribs) * 0.48], center = true);
                }
        }
    }
}

module floral_vine_border_2d() {
    if (Border_Style == "Floral Vine") {
        vine_pts = shape_bezel_mid_pts(0.50 * p_bezel_w);
        cum_v    = poly_cum_len(vine_pts);
        tot_v    = cum_v[len(cum_v) - 1];
        n_leaves = max(24, round(tot_v / 15.5));
        intersection() {
            difference() {
                pendant_shape_2d(p_bezel_w * 0.18);
                pendant_shape_2d(p_bezel_w * 0.86);
            }
            union() {
                difference() {
                    pendant_shape_2d(p_bezel_w * 0.44);
                    pendant_shape_2d(p_bezel_w * 0.58);
                }
                for (i = [0 : n_leaves - 1]) {
                    dist_v   = (i / n_leaves) * tot_v;
                    pt       = poly_point_at_dist(vine_pts, cum_v, dist_v);
                    tang_deg = poly_tangent_deg_at_dist(vine_pts, cum_v, dist_v);
                    side_s   = ((i % 2) == 0) ? 1 : -1;
                    translate([pt[0], pt[1]])
                        rotate([0, 0, tang_deg + side_s * 34.0])
                            translate([0, side_s * 1.35])
                                scale([1.85, 0.72]) circle(r = 2.3, $fn = 16);
                }
            }
        }
    }
}

// --- 4. Sunken Arena Backdrop Textures (9 Styles!) ---
module arena_texture_pattern_2d() {
    diag = p_w + p_h;
    if (Arena_Texture == "Diamond Mesh") {
        pitch = 5.6;
        cnt   = ceil(diag / pitch);
        for (ang = [45, -45])
            rotate([0, 0, ang])
                for (i = [-cnt : cnt])
                    translate([i * pitch, 0])
                        square([1.25, diag], center = true);
    } else if (Arena_Texture == "Diamond Plate") {
        px = 11.5;
        py = 11.5;
        nx = ceil(0.5 * p_w / px);
        ny = ceil(0.5 * p_h / py);
        for (ix = [-nx : nx])
            for (iy = [-ny : ny]) {
                ox = ix * px + ((abs(iy) % 2 == 1) ? 0.5 * px : 0.0);
                oy = iy * py;
                rot_d = (((ix + iy) % 2 == 0) ? 35 : -55);
                translate([ox, oy])
                    rotate([0, 0, rot_d])
                        scale([2.4, 0.72]) circle(r = 2.0, $fn = 16);
            }
    } else if (Arena_Texture == "PCB Circuit") {
        for (sx = [-1, 1])
            for (k = [-5 : 5]) {
                y0 = k * (p_h * 0.075);
                x0 = sx * (p_w * 0.42);
                x1 = sx * (p_w * (0.20 + 0.03 * (abs(k) % 3)));
                hull() {
                    translate([x0, y0]) circle(r = 0.75, $fn = 12);
                    translate([x1, y0]) circle(r = 0.75, $fn = 12);
                }
                hull() {
                    translate([x1, y0]) circle(r = 0.75, $fn = 12);
                    translate([x1 - sx * 5.5, y0 + ((k >= 0) ? 5.5 : -5.5)]) circle(r = 0.75, $fn = 12);
                }
                translate([x1 - sx * 5.5, y0 + ((k >= 0) ? 5.5 : -5.5)])
                    difference() { circle(r = 2.1, $fn = 16); circle(r = 0.85, $fn = 12); }
            }
    } else if (Arena_Texture == "Woodgrain") {
        plank_w = 11.0;
        cnt_p   = ceil(0.5 * p_w / plank_w) + 1;
        for (i = [-cnt_p : cnt_p]) {
            translate([i * plank_w, 0]) square([1.3, p_h * 1.2], center = true);
            for (ky = [-2, 0, 2])
                translate([i * plank_w + 0.5 * plank_w, ky * 18.0 + (i % 2) * 7.0])
                    difference() {
                        scale([0.45, 2.6]) circle(r = 4.2, $fn = 20);
                        scale([0.45, 2.6]) circle(r = 2.9, $fn = 20);
                    }
        }
    } else if (Arena_Texture == "Pixel Matrix") {
        ps = 5.5;
        nx = ceil(0.5 * p_w / ps);
        ny = ceil(0.5 * p_h / ps);
        for (ix = [-nx : nx])
            for (iy = [-ny : ny])
                if (((ix * 7 + iy * 13) % 3) != 0)
                    translate([ix * ps, iy * ps])
                        square([ps * 0.74, ps * 0.74], center = true);
    } else if (Arena_Texture == "Stage Curtains") {
        for (sx = [-1, 1])
            for (f = [0 : 3]) {
                cx_c = sx * (0.38 * p_w - f * 4.2);
                translate([cx_c, 0.04 * p_h])
                    rotate([0, 0, sx * (4.0 + f * 2.5)])
                        square([2.8, 0.76 * p_h], center = true);
            }
    } else if (Arena_Texture == "Vertical Pinstripes") {
        pitch = 4.8;
        cnt   = ceil(p_w / pitch);
        for (i = [-cnt : cnt])
            translate([i * pitch, 0])
                square([1.45, p_h * 1.2], center = true);
    } else if (Arena_Texture == "Concentric Steps") {
        for (step_k = [1 : 4])
            difference() {
                pendant_shape_2d(p_arena_inset + step_k * 6.5);
                pendant_shape_2d(p_arena_inset + step_k * 6.5 + 2.8);
            }
    }
}

// --- 5. Scaled-Up (+35% to +45%) 40 Procedural 2.5D/3D Centerpiece Emblems ---
function star5_pts(r_outer, r_inner) = [
    for (i = [0 : 9])
        let(r = (i % 2 == 0) ? r_outer : r_inner, a = 90 + i * 36)
        [r * cos(a), r * sin(a)]
];

emblem_uses_seal = (
    Center_Emblem == "Thumbs Up Seal" ||
    Center_Emblem == "Sales Growth Chart" ||
    Center_Emblem == "Chef Hat & Rolling Pin" ||
    Center_Emblem == "Pine Trees & Mountains" ||
    Center_Emblem == "Wrestling Medallion" ||
    Center_Emblem == "Tailgate Kettle Grill"
);

is_oct_seal = (lay_icon && p_is_octagon && emblem_uses_seal);

emblem_y = is_oct_seal                      ? (0.122 * p_h) :
           (lay_icon && p_is_banner && has_p_sub) ? (0.075 * p_h) :
           (lay_icon && p_is_banner)        ? (0.055 * p_h) :
           (lay_icon && p_is_octagon)       ? (0.038 * p_h) :
           lay_icon                         ? (0.048 * p_h) :
           lay_dual_rib                     ? (0.000 * p_h) :
           (lay_wedding && p_is_heart)      ? (-0.058 * p_h) :
           lay_wedding                      ? (0.035 * p_h) :
           p_is_mono                        ? (0.060 * p_h) :
                                              (0.015 * p_h);

// +35% to +45% larger emblem radius (`0.31 / 0.30`, and `0.255` on Octagon circular seals & multi-line Banners so emblems never collide with stacked ribbons!)
emblem_r = min(p_w, p_h) * (is_oct_seal ? 0.255 : ((lay_icon && p_is_banner && has_p_sub) ? 0.255 : ((lay_icon && p_is_octagon) ? 0.275 : (lay_icon ? 0.305 : (lay_dual_rib ? 0.300 : 0.280)))));

// Solid rounded dark backing plate behind `Gamer Controls` so D-pad & buttons pop over `Pixel Matrix`!
module gamer_controls_backing_2d() {
    if (Center_Emblem == "Gamer Controls") {
        u = emblem_r / 26.0;
        translate([0, emblem_y])
            offset(r = 5.5 * u, $fn = 24)
                square([44.0 * u, 11.5 * u], center = true);
    }
}

module pigskin_vesica_2d(r_fb) {
    intersection() {
        translate([0, -0.52 * r_fb]) circle(r = 1.28 * r_fb, $fn = 64);
        translate([0,  0.52 * r_fb]) circle(r = 1.28 * r_fb, $fn = 64);
    }
}

module center_emblem_fill_2d() {
    u = emblem_r / 26.0;
    translate([0, emblem_y]) {
        if (
            Center_Emblem == "Baseball Medallion" ||
            Center_Emblem == "Softball Medallion" ||
            Center_Emblem == "Basketball Medallion" ||
            Center_Emblem == "Volleyball Medallion"
        ) {
            circle(r = emblem_r + 1.8, $fn = 72);
        } else if (Center_Emblem == "Soccer Medallion") {
            // White/accent hexagonal ball surface with recessed dark `p_c1` pentagons!
            difference() {
                circle(r = emblem_r + 1.8, $fn = 72);
                rotate([0, 0, 90]) circle(r = 0.34 * emblem_r, $fn = 5);
                for (a = [0 : 72 : 288])
                    rotate([0, 0, a])
                        translate([0, 0.87 * emblem_r])
                            rotate([0, 0, -90]) circle(r = 0.31 * emblem_r, $fn = 5);
            }
        } else if (Center_Emblem == "Football Medallion") {
            rotate([0, 0, 20]) pigskin_vesica_2d(emblem_r + 1.6);
        } else if (Center_Emblem == "Lacrosse Medallion") {
            for (sx = [-1, 1])
                rotate([0, 0, sx * (-32)])
                    hull() {
                        translate([0,  9.0 * u]) square([4.8 * u, 2.0 * u], center = true);
                        translate([0, 24.5 * u]) circle(r = 6.2 * u, $fn = 24);
                    }
        } else if (Center_Emblem == "Cheer Medallion") {
            rotate([0, 0, 18])
                hull() {
                    translate([-14.5 * u, 0]) square([2.2 * u,  6.5 * u], center = true);
                    translate([ 14.5 * u, 0]) square([2.2 * u, 22.5 * u], center = true);
                }
        } else if (Center_Emblem == "Hockey Medallion") {
            translate([0, -5.5 * u]) circle(r = 10.8 * u, $fn = 48);
        } else if (Center_Emblem == "Golf & Racquet Medallion") {
            for (sx = [-1, 1])
                rotate([0, 0, sx * (-30)])
                    translate([0, 12.5 * u]) scale([0.78, 1.05]) circle(r = 8.2 * u, $fn = 36);
        } else if (Center_Emblem == "Foam Finger #1") {
            // Giant Foam Finger interior body (`p_c3`)
            union() {
                translate([0.5 * u, -4.5 * u]) offset(r = 2.8 * u, $fn = 18) square([14.5 * u, 13.5 * u], center = true);
                hull() {
                    translate([-4.2 * u,  1.5 * u]) circle(r = 2.8 * u, $fn = 18);
                    translate([-4.2 * u, 16.5 * u]) circle(r = 2.6 * u, $fn = 18);
                }
            }
        } else if (Center_Emblem == "Tailgate Cheers Mugs") {
            for (sx = [-1, 1])
                translate([sx * 8.2 * u, -2.5 * u])
                    rotate([0, 0, sx * (-13)])
                        offset(r = 1.4 * u, $fn = 14) square([10.2 * u, 14.8 * u], center = true);
        } else if (Center_Emblem == "Cornhole Boards & Bags") {
            for (sx = [-1, 1])
                translate([sx * 11.5 * u, -1.5 * u])
                    rotate([0, 0, sx * (-12)])
                        difference() {
                            offset(r = 1.2 * u, $fn = 14) square([11.8 * u, 19.5 * u], center = true);
                            translate([0, 4.8 * u]) circle(r = 2.8 * u, $fn = 24);
                        }
        } else if (Center_Emblem == "Stadium Cowbell") {
            rotate([0, 0, -14])
                hull() {
                    translate([0,  9.5 * u]) square([11.5 * u, 2.0 * u], center = true);
                    translate([0, -8.5 * u]) square([18.5 * u, 2.2 * u], center = true);
                }
        } else if (emblem_uses_seal) {
            circle(r = emblem_r * 1.12, $fn = 72);
        } else if (
            Center_Emblem == "Crest Shield" ||
            Center_Emblem == "Monogram Shield" ||
            Center_Emblem == "Skeptical Mask" ||
            Center_Emblem == "Safety Hard Hat" ||
            Center_Emblem == "Guitar & Music Notes"
        ) {
            sw = p_w * (p_is_mono ? 0.60 : (lay_dual_rib ? 0.38 : 0.54));
            sh = p_h * (p_is_mono ? 0.70 : (lay_dual_rib ? 0.54 : 0.68));
            offset(r = 2.0, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
        }
    }
}

module center_emblem_footprint_2d(pad = 0.0) {
    if (Center_Emblem != "None") {
        offset(r = pad, $fn = 12)
            union() {
                center_emblem_fill_2d();
                gamer_controls_backing_2d();
                center_emblem_gold_details_2d();
            }
    }
}

module center_emblem_gold_details_2d() {
    u = emblem_r / 26.0;
    translate([0, emblem_y]) {
        if (Center_Emblem == "Baseball Medallion" || Center_Emblem == "Softball Medallion") {
            is_sb = (Center_Emblem == "Softball Medallion");
            for (sx = [-1, 1])
                rotate([0, 0, sx * (is_sb ? 39 : 36)])
                    hull() {
                        translate([0,  emblem_r * 1.25]) circle(r = (is_sb ? 2.0 : 2.3) * u, $fn = 16);
                        translate([0, -emblem_r * 1.25]) circle(r = 1.2 * u, $fn = 14);
                    }
            difference() { circle(r = emblem_r + 2.2, $fn = 72); circle(r = emblem_r - 1.0, $fn = 72); }
            intersection() {
                circle(r = emblem_r - 1.2, $fn = 64);
                for (sx = [-1, 1]) {
                    translate([sx * emblem_r * (is_sb ? 0.98 : 1.05), 0]) {
                        difference() { circle(r = emblem_r * 0.76 + 1.0, $fn = 56); circle(r = emblem_r * 0.76 - 1.0, $fn = 56); }
                        for (a = [-42 : 11 : 42])
                            rotate([0, 0, (sx > 0) ? (180 - a) : a])
                                translate([emblem_r * 0.76, 0])
                                    square([4.4, 1.45], center = true);
                    }
                }
            }
        } else if (Center_Emblem == "Basketball Medallion") {
            difference() { circle(r = emblem_r + 2.2, $fn = 72); circle(r = emblem_r - 1.0, $fn = 72); }
            intersection() {
                circle(r = emblem_r - 1.0, $fn = 64);
                union() {
                    square([2 * emblem_r, 2.2], center = true);
                    square([2.2, 2 * emblem_r], center = true);
                    for (sx = [-1, 1])
                        translate([sx * emblem_r * 0.72, 0])
                            difference() { circle(r = emblem_r * 0.72 + 1.1, $fn = 48); circle(r = emblem_r * 0.72 - 1.1, $fn = 48); }
                }
            }
        } else if (Center_Emblem == "Football Medallion") {
            rotate([0, 0, 20]) {
                difference() {
                    pigskin_vesica_2d(emblem_r + 2.0);
                    offset(r = -2.4, $fn = 24) pigskin_vesica_2d(emblem_r + 2.0);
                }
                intersection() {
                    offset(r = -2.2, $fn = 24) pigskin_vesica_2d(emblem_r + 2.0);
                    union() {
                        // Collegiate end-stripes + central stitch bar & 5 cross-laces!
                        for (sx = [-1, 1]) translate([sx * 0.72 * emblem_r, 0]) square([3.2 * u, 1.6 * emblem_r], center = true);
                        square([0.82 * emblem_r, 2.4 * u], center = true);
                        for (k = [-2 : 2]) translate([k * 0.165 * emblem_r, 0]) square([2.2 * u, 0.36 * emblem_r], center = true);
                    }
                }
            }
        } else if (Center_Emblem == "Soccer Medallion") {
            difference() { circle(r = emblem_r + 2.2, $fn = 72); circle(r = emblem_r - 1.0, $fn = 72); }
            intersection() {
                circle(r = emblem_r - 0.8, $fn = 64);
                union() {
                    difference() {
                        rotate([0, 0, 90]) circle(r = 0.38 * emblem_r, $fn = 5);
                        rotate([0, 0, 90]) circle(r = 0.31 * emblem_r, $fn = 5);
                    }
                    for (a = [0 : 72 : 288]) {
                        rotate([0, 0, a]) {
                            translate([0, 0.56 * emblem_r]) square([1.8 * u, 0.42 * emblem_r], center = true);
                            translate([0, 0.87 * emblem_r])
                                difference() {
                                    rotate([0, 0, -90]) circle(r = 0.35 * emblem_r, $fn = 5);
                                    rotate([0, 0, -90]) circle(r = 0.28 * emblem_r, $fn = 5);
                                }
                        }
                    }
                }
            }
        } else if (Center_Emblem == "Lacrosse Medallion") {
            for (sx = [-1, 1])
                rotate([0, 0, sx * (-32)]) {
                    // Crosse shaft + butt cap + grip ring
                    translate([0, -11.5 * u]) square([2.7 * u, 40.0 * u], center = true);
                    translate([0, -31.0 * u]) offset(r = 0.8 * u, $fn = 12) square([3.8 * u, 2.8 * u], center = true);
                    // Flared crosse head sidewall + woven diamond mesh strings!
                    difference() {
                        hull() {
                            translate([0,  7.5 * u]) square([5.8 * u, 2.4 * u], center = true);
                            translate([0, 24.8 * u]) circle(r = 7.8 * u, $fn = 28);
                        }
                        hull() {
                            translate([0,  9.5 * u]) square([3.4 * u, 2.0 * u], center = true);
                            translate([0, 24.4 * u]) circle(r = 5.4 * u, $fn = 24);
                        }
                    }
                    intersection() {
                        hull() {
                            translate([0,  9.5 * u]) square([3.4 * u, 2.0 * u], center = true);
                            translate([0, 24.4 * u]) circle(r = 5.4 * u, $fn = 24);
                        }
                        for (da = [38, -38])
                            for (dk = [-3 : 3])
                                translate([0, 18.0 * u + dk * 3.4 * u])
                                    rotate([0, 0, da]) square([16.0 * u, 0.95 * u], center = true);
                    }
                }
            translate([0, -15.5 * u]) circle(r = 5.2 * u, $fn = 32);
        } else if (Center_Emblem == "Cheer Medallion") {
            // 3D Angled Cheer Megaphone + Ruffled Spirit Starburst!
            rotate([0, 0, 18]) {
                difference() {
                    hull() {
                        translate([-15.5 * u, 0]) square([2.6 * u,  8.5 * u], center = true);
                        translate([ 15.5 * u, 0]) square([2.6 * u, 25.5 * u], center = true);
                    }
                    hull() {
                        translate([-13.5 * u, 0]) square([2.0 * u,  5.2 * u], center = true);
                        translate([ 13.5 * u, 0]) square([2.0 * u, 19.5 * u], center = true);
                    }
                }
                // Center spirit band + mouthpiece + bell rim + handle
                square([3.2 * u, 16.5 * u], center = true);
                translate([-16.2 * u, 0]) offset(r = 0.9 * u, $fn = 12) square([2.4 * u, 9.2 * u], center = true);
                translate([ 16.0 * u, 0]) offset(r = 0.9 * u, $fn = 12) square([2.4 * u, 26.8 * u], center = true);
                translate([-4.5 * u, -9.2 * u]) rotate([0, 0, -24])
                    difference() {
                        offset(r = 1.4 * u, $fn = 14) square([7.5 * u, 5.2 * u], center = true);
                        square([4.6 * u, 2.6 * u], center = true);
                    }
                for (ry_s = [-1, 0, 1])
                    translate([22.5 * u, ry_s * 6.8 * u]) rotate([0, 0, ry_s * 16])
                        offset(r = 0.6 * u, $fn = 10) square([5.2 * u, 1.3 * u], center = true);
            }
            // Layered 12-Frond Spirit Pom-Starburst at upper-left!
            translate([-15.0 * u, 10.5 * u])
                for (pa = [0 : 30 : 150])
                    rotate([0, 0, pa]) offset(r = 0.7 * u, $fn = 10) square([14.5 * u, 1.6 * u], center = true);
        } else if (Center_Emblem == "Hockey Medallion") {
            for (sx = [-1, 1]) {
                hull() {
                    translate([-sx * 17.5 * u,  22.5 * u]) circle(r = 1.65 * u, $fn = 14);
                    translate([ sx * 10.5 * u, -12.5 * u]) circle(r = 1.65 * u, $fn = 14);
                }
                // Curved taped hockey blade at bottom left & bottom right!
                hull() {
                    translate([sx * 10.5 * u, -12.5 * u]) circle(r = 2.0 * u, $fn = 14);
                    translate([sx * 23.5 * u, -14.8 * u]) offset(r = 1.5 * u, $fn = 14) square([5.5 * u, 4.2 * u], center = true);
                }
            }
            // Central Beveled Vulcanized Puck Ring
            translate([0, -5.5 * u]) {
                difference() { circle(r = 11.4 * u, $fn = 48); circle(r = 8.4 * u, $fn = 48); }
                circle(r = 3.2 * u, $fn = 28);
            }
        } else if (Center_Emblem == "Volleyball Medallion") {
            difference() { circle(r = emblem_r + 2.2, $fn = 72); circle(r = emblem_r - 1.0, $fn = 72); }
            intersection() {
                circle(r = emblem_r - 1.0, $fn = 64);
                for (va = [0, 120, 240])
                    rotate([0, 0, va]) {
                        translate([0, 0.50 * emblem_r]) square([2.1 * u, emblem_r], center = true);
                        intersection() {
                            polygon(points = [[0, 0], [1.8 * emblem_r * cos(30), 1.8 * emblem_r * sin(30)], [1.8 * emblem_r * cos(150), 1.8 * emblem_r * sin(150)]]);
                            for (rk = [0.46, 0.78])
                                translate([0.28 * emblem_r, -0.18 * emblem_r])
                                    difference() {
                                        circle(r = rk * emblem_r + 0.95 * u, $fn = 48);
                                        circle(r = rk * emblem_r - 0.95 * u, $fn = 48);
                                    }
                        }
                    }
            }
        } else if (Center_Emblem == "Wrestling Medallion") {
            difference() { circle(r = emblem_r * 1.14, $fn = 72); circle(r = emblem_r * 1.05, $fn = 72); }
            difference() { circle(r = emblem_r * 0.78, $fn = 64); circle(r = emblem_r * 0.70, $fn = 64); }
            for (sx = [-1, 1]) translate([sx * emblem_r * 0.92, -2 * u]) polygon(points = star5_pts(3.2 * u, 1.4 * u));
            // Classic Earguard Wrestling Headgear (twin ventilated ear cups + crown & chin straps!)
            difference() {
                translate([0, 3.0 * u]) scale([1.08, 0.92]) circle(r = 10.2 * u, $fn = 40);
                translate([0, 2.2 * u]) scale([1.05, 0.90]) circle(r = 7.8 * u, $fn = 36);
                translate([0, -7.5 * u]) square([24.0 * u, 10.0 * u], center = true);
            }
            difference() {
                translate([0, -2.0 * u]) scale([0.98, 0.88]) circle(r = 9.5 * u, $fn = 36);
                translate([0, -1.2 * u]) scale([0.95, 0.85]) circle(r = 7.5 * u, $fn = 36);
                translate([0,  6.0 * u]) square([24.0 * u, 12.0 * u], center = true);
            }
            for (sx = [-1, 1])
                translate([sx * 8.6 * u, -0.5 * u])
                    difference() {
                        scale([0.74, 1.15]) circle(r = 5.4 * u, $fn = 28);
                        for (vy = [-2.2, 0.0, 2.2]) translate([0, vy * u]) circle(r = 0.85 * u, $fn = 12);
                    }
        } else if (Center_Emblem == "Gymnastics Medallion") {
            // 3 Championship Stars + Swirling Ribbon + Leaping Split-Jump Gymnast!
            for (kx = [-1, 0, 1])
                translate([kx * 12.5 * u, 16.5 * u - abs(kx) * 2.5 * u])
                    polygon(points = star5_pts((kx == 0 ? 4.2 : 3.1) * u, (kx == 0 ? 1.8 : 1.3) * u));
            translate([0, 7.8 * u]) circle(r = 3.1 * u, $fn = 24);
            hull() { translate([0, 4.2 * u]) circle(r = 2.2 * u, $fn = 16); translate([-1.2 * u, -3.5 * u]) circle(r = 1.9 * u, $fn = 16); }
            for (sx = [-1, 1]) {
                hull() { translate([0, 3.8 * u]) circle(r = 1.4 * u, $fn = 14); translate([sx * 13.5 * u, 9.5 * u + sx * 1.5 * u]) circle(r = 1.0 * u, $fn = 12); }
                hull() { translate([-1.0 * u, -3.5 * u]) circle(r = 1.7 * u, $fn = 14); translate([sx * 17.5 * u, -4.5 * u + sx * 1.8 * u]) circle(r = 1.05 * u, $fn = 12); }
            }
            translate([0, -11.5 * u])
                difference() {
                    scale([2.2, 0.45]) circle(r = 10.2 * u, $fn = 48);
                    translate([0, -1.6 * u]) scale([2.1, 0.45]) circle(r = 9.0 * u, $fn = 48);
                }
        } else if (Center_Emblem == "Track Winged Shoe") {
            // Sprinting Track Spike Shoe + 4 Swept Mercury Wings + Stadium Lanes!
            hull() {
                translate([-11.5 * u, -4.5 * u]) circle(r = 4.2 * u, $fn = 20);
                translate([ -8.5 * u,  1.5 * u]) circle(r = 3.5 * u, $fn = 18);
                translate([  3.5 * u, -3.2 * u]) circle(r = 3.8 * u, $fn = 18);
                translate([ 14.5 * u, -6.2 * u]) circle(r = 2.3 * u, $fn = 16);
            }
            for (spk = [-2 : 3])
                translate([(-5.0 + spk * 3.5) * u, -9.2 * u])
                    polygon(points = [[-1.0 * u, 1.2 * u], [1.0 * u, 1.2 * u], [0, -1.8 * u]]);
            for (wk = [0 : 3])
                hull() {
                    translate([-7.5 * u, (1.5 + wk * 2.8) * u]) circle(r = 1.4 * u, $fn = 12);
                    translate([(-21.5 + wk * 2.2) * u, (6.0 + wk * 3.8) * u]) circle(r = 0.95 * u, $fn = 12);
                }
            for (ly = [-13.0, -16.2])
                translate([0, ly * u]) square([40.0 * u, 1.6 * u], center = true);
        } else if (Center_Emblem == "Swimming Medallion") {
            // Freestyle Swimmer Surging Above 3 Sculpted Pool Wave Crests!
            translate([7.5 * u, 5.5 * u]) circle(r = 3.6 * u, $fn = 24);
            hull() { translate([-12.5 * u, 1.0 * u]) circle(r = 2.0 * u, $fn = 16); translate([3.5 * u, 4.2 * u]) circle(r = 3.2 * u, $fn = 18); }
            hull() { translate([2.5 * u, 5.5 * u]) circle(r = 1.8 * u, $fn = 14); translate([-6.5 * u, 12.0 * u]) circle(r = 1.6 * u, $fn = 14); }
            hull() { translate([-6.5 * u, 12.0 * u]) circle(r = 1.6 * u, $fn = 14); translate([14.5 * u, 9.8 * u]) circle(r = 1.2 * u, $fn = 14); }
            for (wy = [-3.5, -9.0, -14.5])
                for (wx = [-2 : 2])
                    translate([wx * 9.0 * u, wy * u])
                        difference() {
                            circle(r = 5.6 * u, $fn = 28);
                            circle(r = 3.4 * u, $fn = 24);
                            translate([0, -5.6 * u]) square([13.0 * u, 8.0 * u], center = true);
                        }
        } else if (Center_Emblem == "Golf & Racquet Medallion") {
            for (sx = [-1, 1])
                rotate([0, 0, sx * (-30)]) {
                    translate([0, -7.5 * u]) square([2.4 * u, 30.0 * u], center = true);
                    translate([0, 12.5 * u])
                        difference() {
                            scale([0.78, 1.05]) circle(r = 9.4 * u, $fn = 36);
                            scale([0.78, 1.05]) circle(r = 7.0 * u, $fn = 32);
                        }
                    intersection() {
                        translate([0, 12.5 * u]) scale([0.78, 1.05]) circle(r = 7.2 * u, $fn = 32);
                        union() {
                            for (gx = [-2 : 2]) translate([gx * 2.4 * u, 12.5 * u]) square([0.85 * u, 18.0 * u], center = true);
                            for (gy = [-2 : 2]) translate([0, 12.5 * u + gy * 2.6 * u]) square([16.0 * u, 0.85 * u], center = true);
                        }
                    }
                }
            translate([0, -12.5 * u]) circle(r = 5.4 * u, $fn = 32);
        } else if (Center_Emblem == "Faceted Star") {
            difference() {
                offset(r = 3.0, $fn = 12) polygon(points = star5_pts(emblem_r * 1.12, emblem_r * 0.47));
                polygon(points = star5_pts(emblem_r * 1.02, emblem_r * 0.43));
            }
        } else if (Center_Emblem == "Crest Shield" || Center_Emblem == "Monogram Shield") {
            sw = p_w * (p_is_mono ? 0.60 : 0.54);
            sh = p_h * (p_is_mono ? 0.70 : 0.68);
            difference() {
                offset(r = 2.2, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
                offset(r = -3.2, $fn = 18) offset(r = 2.2, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
            }
            if (!p_is_mono) {
                intersection() {
                    offset(r = -5.0, $fn = 18) offset(r = 2.2, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
                    translate([0, -0.24 * sh])
                        for (k = [-1, 0, 1]) translate([k * (sw * 0.16), 0]) square([sw * 0.085, 0.48 * sh], center = true);
                }
            }
        } else if (Center_Emblem == "Coffee & Calendar") {
            translate([-5 * u, -9 * u]) scale([1.8, 0.35]) circle(r = 9.5 * u, $fn = 32);
            translate([-5 * u, -1 * u])
                hull() {
                    translate([0,  5.5 * u]) square([17 * u, 2 * u], center = true);
                    translate([0, -5.5 * u]) offset(r = 3.5 * u, $fn = 18) square([10 * u, 2 * u], center = true);
                }
            translate([4.5 * u, -0.5 * u])
                difference() { circle(r = 4.6 * u, $fn = 24); circle(r = 2.4 * u, $fn = 20); }
            for (kx = [-1, 0, 1])
                translate([-5 * u + kx * 4.2 * u, 10.5 * u])
                    rotate([0, 0, 12]) scale([0.42, 1.35]) circle(r = 3.2 * u, $fn = 16);
            translate([13.5 * u, -0.5 * u]) {
                difference() {
                    offset(r = 1.6 * u, $fn = 14) square([13 * u, 13 * u], center = true);
                    translate([0, -1.8 * u]) square([11 * u, 9 * u], center = true);
                }
                for (rx = [-1, 1]) translate([rx * 3.8 * u, 7.2 * u]) offset(r = 0.8 * u, $fn = 10) square([1.6 * u, 3.2 * u], center = true);
                for (gx = [-1, 0, 1]) for (gy = [-1, 0])
                    translate([gx * 3.4 * u, gy * 3.2 * u - 0.6 * u]) square([2.1 * u, 2.0 * u], center = true);
            }
        } else if (Center_Emblem == "Thumbs Up Seal") {
            difference() { circle(r = emblem_r * 1.14, $fn = 72); circle(r = emblem_r * 1.05, $fn = 72); }
            difference() { circle(r = emblem_r * 0.78, $fn = 64); circle(r = emblem_r * 0.70, $fn = 64); }
            for (sx = [-1, 1]) translate([sx * emblem_r * 0.92, -2 * u]) polygon(points = star5_pts(3.2 * u, 1.4 * u));
            translate([-7.0 * u, -3.2 * u]) offset(r = 1.1 * u, $fn = 12) square([5.0 * u, 11.5 * u], center = true);
            translate([ 0.5 * u, -3.2 * u]) offset(r = 2.5 * u, $fn = 16) square([8.0 * u, 9.2 * u], center = true);
            for (fy = [-1.4, 1.4, 4.2, 7.0])
                translate([5.8 * u, -6.8 * u + fy * u]) offset(r = 1.2 * u, $fn = 14) square([4.2 * u, 0.9 * u], center = true);
            hull() {
                translate([-1.4 * u, 2.2 * u]) circle(r = 2.6 * u, $fn = 16);
                translate([ 1.1 * u, 10.6 * u]) circle(r = 2.3 * u, $fn = 16);
            }
        } else if (Center_Emblem == "Skeptical Mask") {
            sw = p_w * 0.38;
            sh = p_h * 0.54;
            difference() {
                offset(r = 1.8, $fn = 18) polygon(points = shield_crest_pts(sw, sh));
                offset(r = -2.6, $fn = 16) offset(r = 1.8, $fn = 18) polygon(points = shield_crest_pts(sw, sh));
            }
            difference() {
                scale([0.78, 1.02]) circle(r = 12.8 * u, $fn = 40);
                for (sx = [-1, 1]) {
                    translate([sx * 4.0 * u, 2.5 * u]) scale([1.6, 0.65]) circle(r = 1.9 * u, $fn = 16);
                    translate([sx * 4.0 * u, 5.6 * u]) rotate([0, 0, sx * (-8)]) square([5.2 * u, 1.3 * u], center = true);
                }
                translate([0.5 * u, -5.2 * u]) rotate([0, 0, 9]) square([9.2 * u, 1.7 * u], center = true);
            }
        } else if (Center_Emblem == "Chores Trio") {
            translate([-18.5 * u, -1 * u]) rotate([0, 0, 14]) offset(r = 1.0 * u, $fn = 10) square([8.2 * u, 10.2 * u], center = true);
            difference() {
                hull() {
                    translate([0,  4.5 * u]) square([19.5 * u, 2.2 * u], center = true);
                    translate([0, -6.5 * u]) square([14.5 * u, 2.2 * u], center = true);
                }
                for (gx = [-2 : 2]) for (gy = [-1 : 1])
                    translate([gx * 3.0 * u, gy * 2.7 * u - 1.2 * u]) square([1.9 * u, 1.8 * u], center = true);
            }
            translate([18.5 * u, -1.5 * u]) rotate([0, 0, -18]) {
                difference() {
                    offset(r = 0.9 * u, $fn = 10) square([10.2 * u, 6.0 * u], center = true);
                    square([2.5 * u, 6.6 * u], center = true);
                }
            }
        } else if (Center_Emblem == "Trophy & Laurels") {
            translate([0, -11.5 * u]) offset(r = 0.9 * u, $fn = 10) square([11.5 * u, 2.8 * u], center = true);
            translate([0, -7.2 * u]) square([3.4 * u, 6.5 * u], center = true);
            hull() {
                translate([0, 7.8 * u]) square([15.5 * u, 2.2 * u], center = true);
                translate([0, -2.5 * u]) circle(r = 5.2 * u, $fn = 24);
            }
            for (sx = [-1, 1]) {
                translate([sx * 8.2 * u, 3.5 * u])
                    difference() { circle(r = 3.8 * u, $fn = 20); circle(r = 2.0 * u, $fn = 16); }
                for (deg = [-42 : 16 : 54]) {
                    lx = sx * (16.5 * u) * cos(deg);
                    ly = (15.5 * u) * sin(deg);
                    translate([lx, ly])
                        rotate([0, 0, sx * (deg + 45)])
                            scale([1.9, 0.72]) circle(r = 1.9 * u, $fn = 14);
                }
            }
        } else if (Center_Emblem == "Sales Growth Chart") {
            difference() { circle(r = emblem_r * 1.14, $fn = 72); circle(r = emblem_r * 1.05, $fn = 72); }
            difference() { circle(r = emblem_r * 0.78, $fn = 64); circle(r = emblem_r * 0.70, $fn = 64); }
            for (i = [0 : 3]) {
                bh_i = (5.2 + i * 3.1) * u;
                translate([(-7.0 + i * 4.7) * u, -8.0 * u + 0.5 * bh_i])
                    square([3.2 * u, bh_i], center = true);
            }
            hull() { translate([-8.5 * u, -0.5 * u]) circle(r = 1.25 * u, $fn = 12); translate([-2.4 * u, 5.0 * u]) circle(r = 1.25 * u, $fn = 12); }
            hull() { translate([-2.4 * u, 5.0 * u]) circle(r = 1.25 * u, $fn = 12); translate([1.1 * u, 2.2 * u]) circle(r = 1.25 * u, $fn = 12); }
            hull() { translate([1.1 * u, 2.2 * u]) circle(r = 1.25 * u, $fn = 12); translate([8.0 * u, 9.5 * u]) circle(r = 1.25 * u, $fn = 12); }
            translate([8.2 * u, 9.8 * u]) rotate([0, 0, 42]) polygon(points = [[3.0 * u, 0], [-2.4 * u, 3.0 * u], [-2.4 * u, -3.0 * u]]);
        } else if (Center_Emblem == "Safety Hard Hat") {
            sw = p_w * 0.38;
            sh = p_h * 0.54;
            difference() {
                offset(r = 1.8, $fn = 18) polygon(points = shield_crest_pts(sw, sh));
                offset(r = -2.6, $fn = 16) offset(r = 1.8, $fn = 18) polygon(points = shield_crest_pts(sw, sh));
            }
            translate([0, 1.5 * u]) {
                intersection() {
                    circle(r = 11.4 * u, $fn = 40);
                    translate([0, 6 * u]) square([26 * u, 13 * u], center = true);
                }
                translate([0, 7.0 * u]) offset(r = 1.2 * u, $fn = 12) square([3.5 * u, 9.5 * u], center = true);
                translate([-0.8 * u, -0.5 * u]) rotate([0, 0, -6]) scale([2.2, 0.36]) circle(r = 6.6 * u, $fn = 28);
            }
        } else if (Center_Emblem == "IT Tools Trio") {
            translate([-17.5 * u, 0]) {
                rotate([0, 0, 42]) square([2.2 * u, 13.0 * u], center = true);
                rotate([0, 0, -42]) square([2.2 * u, 13.0 * u], center = true);
            }
            difference() {
                union() {
                    circle(r = 6.0 * u, $fn = 32);
                    for (g = [0 : 45 : 315]) rotate([0, 0, g]) square([15.2 * u, 2.7 * u], center = true);
                }
                circle(r = 2.9 * u, $fn = 24);
            }
            translate([17.5 * u, 1.2 * u]) {
                difference() { circle(r = 5.2 * u, $fn = 28); circle(r = 3.3 * u, $fn = 24); }
                rotate([0, 0, -40]) translate([7.2 * u, 0]) offset(r = 0.8 * u, $fn = 10) square([5.2 * u, 1.8 * u], center = true);
            }
        } else if (Center_Emblem == "Atom & DNA") {
            translate([-4.5 * u, 0.5 * u]) {
                circle(r = 3.2 * u, $fn = 24);
                for (ang = [0, 60, 120])
                    rotate([0, 0, ang])
                        difference() {
                            scale([1.95, 0.68]) circle(r = 8.2 * u, $fn = 48);
                            scale([1.95, 0.68]) circle(r = 6.6 * u, $fn = 48);
                        }
            }
            translate([16.0 * u, -0.5 * u]) rotate([0, 0, -24]) {
                for (sy = [-3 : 3]) {
                    yy = sy * 3.3 * u;
                    xx = 3.5 * u * sin(sy * 55);
                    translate([ xx, yy]) circle(r = 1.25 * u, $fn = 12);
                    translate([-xx, yy]) circle(r = 1.25 * u, $fn = 12);
                    hull() { translate([ xx, yy]) circle(r = 0.65 * u, $fn = 10); translate([-xx, yy]) circle(r = 0.65 * u, $fn = 10); }
                }
            }
        } else if (Center_Emblem == "Chef Hat & Rolling Pin") {
            difference() { circle(r = emblem_r * 1.14, $fn = 72); circle(r = emblem_r * 1.05, $fn = 72); }
            difference() { circle(r = emblem_r * 0.78, $fn = 64); circle(r = emblem_r * 0.70, $fn = 64); }
            translate([0, 5.8 * u]) circle(r = 5.0 * u, $fn = 28);
            for (sx = [-1, 1]) translate([sx * 4.8 * u, 4.4 * u]) circle(r = 4.1 * u, $fn = 24);
            translate([0, -0.8 * u]) offset(r = 0.8 * u, $fn = 12) square([10.8 * u, 4.1 * u], center = true);
            translate([0, -6.8 * u]) {
                offset(r = 0.8 * u, $fn = 12) square([15.2 * u, 3.2 * u], center = true);
                square([23.5 * u, 1.5 * u], center = true);
            }
        } else if (Center_Emblem == "Robotic Arm & Gears") {
            translate([-8 * u, -10 * u]) offset(r = 1.0 * u, $fn = 12) square([13 * u, 3.8 * u], center = true);
            hull() { translate([-8 * u, -7.5 * u]) circle(r = 3.0 * u, $fn = 18); translate([-13 * u, 2.5 * u]) circle(r = 2.6 * u, $fn = 18); }
            hull() { translate([-13 * u, 2.5 * u]) circle(r = 2.8 * u, $fn = 18); translate([1.5 * u, 9.2 * u]) circle(r = 2.4 * u, $fn = 18); }
            hull() { translate([1.5 * u, 9.2 * u]) circle(r = 2.2 * u, $fn = 16); translate([10.5 * u, 4.5 * u]) circle(r = 1.8 * u, $fn = 16); }
            for (ca = [28, -32])
                translate([10.5 * u, 4.5 * u]) rotate([0, 0, ca]) translate([3.8 * u, 0]) square([6.2 * u, 1.7 * u], center = true);
            translate([7.5 * u, -6.5 * u])
                difference() {
                    union() {
                        circle(r = 5.2 * u, $fn = 24);
                        for (g = [0 : 45 : 315]) rotate([0, 0, g]) square([13.2 * u, 2.4 * u], center = true);
                    }
                    circle(r = 2.4 * u, $fn = 18);
                }
        } else if (Center_Emblem == "Gamer Controls") {
            translate([-17.5 * u, 0]) {
                offset(r = 0.8 * u, $fn = 10) square([12.2 * u, 4.1 * u], center = true);
                offset(r = 0.8 * u, $fn = 10) square([4.1 * u, 12.2 * u], center = true);
            }
            for (px = [-2 : 2]) for (py = [-1 : 1])
                if (((px + py) % 2) == 0)
                    translate([px * 3.0 * u, py * 3.0 * u]) square([2.2 * u, 2.2 * u], center = true);
            translate([17.5 * u, 0])
                for (ba = [0, 90, 180, 270])
                    rotate([0, 0, ba]) translate([4.5 * u, 0]) circle(r = 2.1 * u, $fn = 18);
        } else if (Center_Emblem == "Trumpet & Sticks") {
            for (sa = [24, -24]) rotate([0, 0, sa]) square([40 * u, 1.7 * u], center = true);
            translate([-2 * u, 0]) square([32 * u, 2.3 * u], center = true);
            translate([0, -3.1 * u])
                difference() {
                    offset(r = 1.5 * u, $fn = 14) square([13.5 * u, 4.0 * u], center = true);
                    square([10.5 * u, 2.1 * u], center = true);
                }
            for (vx = [-1, 0, 1]) translate([vx * 3.1 * u, 1.5 * u]) square([1.8 * u, 8.2 * u], center = true);
            hull() {
                translate([11.5 * u, 0]) circle(r = 1.6 * u, $fn = 14);
                translate([20.0 * u, 0]) scale([0.35, 1.0]) circle(r = 6.8 * u, $fn = 24);
            }
        } else if (Center_Emblem == "Comedy Tragedy Masks") {
            // Distinct Cheerful Smiling Comedy Mask (`sx = -1`) vs Furrowed Sad Tragedy Mask (`sx = +1`)!
            for (sx = [-1, 1]) {
                translate([sx * 8.6 * u, 0.5 * u])
                    rotate([0, 0, sx * (-10)])
                        difference() {
                            scale([0.80, 1.06]) circle(r = 10.4 * u, $fn = 36);
                            for (ex = [-1, 1]) {
                                translate([ex * 3.3 * u, 2.5 * u])
                                    rotate([0, 0, (sx < 0) ? (ex * -8) : (ex * 16)])
                                        scale([1.45, 0.78]) circle(r = 1.65 * u, $fn = 14);
                                // Raised cheerful brows (`sx < 0`) vs sad slanted brows (`sx > 0`)!
                                translate([ex * 3.4 * u, 5.4 * u])
                                    rotate([0, 0, (sx < 0) ? (ex * -14) : (ex * 22)])
                                        square([3.8 * u, 1.05 * u], center = true);
                            }
                            if (sx < 0) {
                                // Wide upward crescent smile!
                                translate([0, -1.2 * u])
                                    difference() {
                                        circle(r = 5.4 * u, $fn = 28);
                                        translate([0, 2.6 * u]) circle(r = 5.6 * u, $fn = 28);
                                    }
                            } else {
                                // Deep downward crescent frown!
                                translate([0, -7.8 * u])
                                    difference() {
                                        circle(r = 5.4 * u, $fn = 28);
                                        translate([0, -2.6 * u]) circle(r = 5.6 * u, $fn = 28);
                                    }
                            }
                        }
            }
        } else if (Center_Emblem == "Music Staff & Notes") {
            for (ly = [-2 : 2]) translate([0, ly * 2.0 * u]) square([40 * u, 0.85 * u], center = true);
            for (nx = [-13, -4, 5, 14]) {
                ny = ((nx % 3) - 1) * 1.7 * u;
                translate([nx * u, ny - 1.4 * u]) scale([1.3, 0.9]) circle(r = 1.8 * u, $fn = 16);
                translate([(nx + 1.4) * u, ny + 2.1 * u]) square([1.1 * u, 7.2 * u], center = true);
            }
        } else if (Center_Emblem == "Wedding Rings & Florals") {
            // Interlocking Wedding Bands centered cleanly at `emblem_y = -0.07 * p_h` + Crown Blossoms above `BRIDE`!
            for (sx = [-1, 1]) {
                translate([sx * 4.2 * u, 0])
                    difference() { circle(r = 5.8 * u, $fn = 36); circle(r = 3.9 * u, $fn = 32); }
                translate([sx * 14.5 * u, 0.2 * u])
                    for (pa = [0 : 72 : 288]) rotate([0, 0, pa]) translate([2.2 * u, 0]) circle(r = 1.65 * u, $fn = 14);
            }
            for (fx = [-11, 0, 11])
                translate([fx * u, (fx == 0 ? 31.5 : 29.0) * u])
                    for (pa = [0 : 72 : 288]) rotate([0, 0, pa]) translate([2.1 * u, 0]) circle(r = 1.6 * u, $fn = 14);
        } else if (Center_Emblem == "Pine Trees & Mountains") {
            difference() { circle(r = emblem_r * 1.12, $fn = 64); circle(r = emblem_r * 1.02, $fn = 64); }
            for (tx = [-1, 0, 1]) {
                sc_t = (tx == 0) ? 1.16 : 0.85;
                translate([tx * 7.8 * u, -1.5 * u]) scale([sc_t, sc_t]) {
                    for (tier = [0, 1, 2])
                        translate([0, tier * 4.0 * u])
                            polygon(points = [[0, 6.2 * u], [-5.0 * u + tier * 0.8 * u, -1.1 * u], [5.0 * u - tier * 0.8 * u, -1.1 * u]]);
                    translate([0, -3.0 * u]) square([2.1 * u, 4.0 * u], center = true);
                }
            }
        } else if (Center_Emblem == "Guitar & Music Notes") {
            sw = p_w * 0.52;
            sh = p_h * 0.68;
            difference() {
                offset(r = 2.2, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
                offset(r = -3.2, $fn = 18) offset(r = 2.2, $fn = 20) polygon(points = shield_crest_pts(sw, sh));
            }
            for (sx = [-1, 1]) {
                translate([sx * 0.31 * p_w, 0.16 * p_h]) {
                    translate([-2.4 * u, -2.8 * u]) circle(r = 2.1 * u, $fn = 16);
                    translate([ 2.4 * u, -1.8 * u]) circle(r = 2.1 * u, $fn = 16);
                    translate([-0.8 * u, 1.5 * u]) square([1.1 * u, 8.2 * u], center = true);
                    translate([ 4.0 * u, 2.5 * u]) square([1.1 * u, 8.2 * u], center = true);
                    translate([ 1.6 * u, 6.0 * u]) rotate([0, 0, 12]) square([5.8 * u, 1.7 * u], center = true);
                }
            }
        } else if (Center_Emblem == "Foam Finger #1") {
            // Giant #1 Foam Finger Outline + Knuckles + Cuff + Flanking Stadium Stars!
            difference() {
                union() {
                    translate([0.5 * u, -4.5 * u]) offset(r = 4.2 * u, $fn = 20) square([14.5 * u, 13.5 * u], center = true);
                    hull() {
                        translate([-4.2 * u,  1.5 * u]) circle(r = 4.1 * u, $fn = 20);
                        translate([-4.2 * u, 16.8 * u]) circle(r = 3.8 * u, $fn = 20);
                    }
                    hull() {
                        translate([-6.5 * u, -3.5 * u]) circle(r = 2.8 * u, $fn = 16);
                        translate([-10.2 * u, 1.8 * u]) circle(r = 2.5 * u, $fn = 16);
                    }
                }
                union() {
                    translate([0.5 * u, -4.5 * u]) offset(r = 2.2 * u, $fn = 18) square([13.2 * u, 12.0 * u], center = true);
                    hull() {
                        translate([-4.2 * u,  1.5 * u]) circle(r = 2.2 * u, $fn = 16);
                        translate([-4.2 * u, 16.5 * u]) circle(r = 2.0 * u, $fn = 16);
                    }
                }
            }
            // Bold `#1` Graphic on Foam Palm + Flanking Superfan Stars!
            translate([1.8 * u, -5.2 * u]) square([2.2 * u, 8.8 * u], center = true);
            translate([0.6 * u, -1.6 * u]) rotate([0, 0, 28]) square([3.6 * u, 1.7 * u], center = true);
            translate([1.8 * u, -9.2 * u]) square([5.4 * u, 1.7 * u], center = true);
            for (sx = [-1, 1])
                translate([sx * 18.5 * u, 2.5 * u])
                    polygon(points = star5_pts(4.6 * u, 1.9 * u));
        } else if (Center_Emblem == "Tailgate Kettle Grill") {
            // Circular Championship Seal + Crossed BBQ Spatula/Fork + Smoking Kettle Grill!
            difference() { circle(r = emblem_r * 1.14, $fn = 72); circle(r = emblem_r * 1.05, $fn = 72); }
            difference() { circle(r = emblem_r * 0.78, $fn = 64); circle(r = emblem_r * 0.70, $fn = 64); }
            for (sx = [-1, 1]) translate([sx * emblem_r * 0.92, -2 * u]) polygon(points = star5_pts(3.2 * u, 1.4 * u));
            // Crossed BBQ Spatula (`+38°`) & 2-Prong Grill Fork (`-38°`) behind kettle!
            for (sx = [-1, 1])
                rotate([0, 0, sx * 38])
                    square([1.7 * u, 26.0 * u], center = true);
            rotate([0, 0, 38]) translate([0, 11.2 * u]) offset(r = 0.6 * u, $fn = 10) square([4.4 * u, 5.4 * u], center = true);
            // Kettle Grill Dome + Rim Grate + Tripod Legs + 3 Smoke Plumes!
            translate([0, -1.2 * u]) {
                intersection() {
                    circle(r = 10.2 * u, $fn = 40);
                    translate([0, -5.2 * u]) square([22.0 * u, 11.0 * u], center = true);
                }
                intersection() {
                    circle(r = 9.6 * u, $fn = 40);
                    translate([0,  5.5 * u]) square([21.0 * u,  9.2 * u], center = true);
                }
                square([22.2 * u, 2.0 * u], center = true);
                translate([0, 6.2 * u]) offset(r = 0.6 * u, $fn = 10) square([4.6 * u, 1.8 * u], center = true);
                for (lx = [-1, 0, 1])
                    translate([lx * 4.2 * u, -9.2 * u]) rotate([0, 0, lx * (-18)]) square([1.6 * u, 7.8 * u], center = true);
            }
            for (kx = [-1, 0, 1])
                translate([kx * 4.2 * u, 10.6 * u]) rotate([0, 0, 14]) scale([0.42, 1.30]) circle(r = 2.6 * u, $fn = 14);
        } else if (Center_Emblem == "Tailgate Cheers Mugs") {
            // Twin Clinking Frothy Stadium Mugs (`±13°`) + Foam Heads & Celebration Rays!
            for (sx = [-1, 1]) {
                translate([sx * 8.2 * u, -2.5 * u])
                    rotate([0, 0, sx * (-13)]) {
                        difference() {
                            offset(r = 1.6 * u, $fn = 14) square([11.8 * u, 16.2 * u], center = true);
                            offset(r = 0.8 * u, $fn = 12) square([ 8.6 * u, 13.0 * u], center = true);
                        }
                        for (fx = [-2.4, 0.0, 2.4])
                            translate([fx * u, -1.0 * u]) square([1.15 * u, 9.6 * u], center = true);
                        // Outer mug handle
                        translate([sx * 7.2 * u, -0.5 * u])
                            difference() {
                                offset(r = 1.4 * u, $fn = 14) square([4.2 * u, 8.6 * u], center = true);
                                square([2.2 * u, 5.6 * u], center = true);
                            }
                        // Sculpted frothy 3-cloud foam head!
                        for (cx_f = [-3.6, 0.0, 3.6])
                            translate([cx_f * u, 8.6 * u + (cx_f == 0 ? 1.0 : 0.0) * u])
                                circle(r = (cx_f == 0 ? 3.6 : 2.9) * u, $fn = 20);
                    }
            }
            for (ra = [-28, 0, 28])
                translate([0, 12.5 * u]) rotate([0, 0, ra]) translate([0, 3.8 * u])
                    offset(r = 0.5 * u, $fn = 10) square([1.2 * u, 4.4 * u], center = true);
        } else if (Center_Emblem == "Cornhole Boards & Bags") {
            // Twin Angled Regulation Cornhole Boards + Target Holes & Tossed Beanbags!
            for (sx = [-1, 1]) {
                translate([sx * 11.5 * u, -1.5 * u])
                    rotate([0, 0, sx * (-12)]) {
                        difference() {
                            offset(r = 1.4 * u, $fn = 14) square([13.2 * u, 21.0 * u], center = true);
                            offset(r = 0.6 * u, $fn = 12) square([ 9.8 * u, 17.6 * u], center = true);
                        }
                        translate([0, 4.8 * u])
                            difference() { circle(r = 3.8 * u, $fn = 24); circle(r = 2.4 * u, $fn = 20); }
                        // Classic V-stripe chevron on lower board!
                        polygon(points = [[-4.8 * u, -7.8 * u], [0, -1.2 * u], [4.8 * u, -7.8 * u], [3.0 * u, -7.8 * u], [0, -3.6 * u], [-3.0 * u, -7.8 * u]]);
                    }
            }
            // Tossed Air-Mail Beanbags above center!
            translate([-2.5 * u, 11.2 * u]) rotate([0, 0, 24]) offset(r = 0.8 * u, $fn = 10) square([4.6 * u, 4.6 * u], center = true);
            translate([ 3.8 * u,  8.5 * u]) rotate([0, 0, -18]) offset(r = 0.8 * u, $fn = 10) square([4.2 * u, 4.2 * u], center = true);
        } else if (Center_Emblem == "Stadium Cowbell") {
            // Heavy Tapered More-Cowbell + Top Loop Handle + Clapper Ball & Sound Bolts!
            rotate([0, 0, -14]) {
                difference() {
                    hull() {
                        translate([0,  9.8 * u]) square([13.0 * u, 2.4 * u], center = true);
                        translate([0, -8.8 * u]) square([20.2 * u, 2.6 * u], center = true);
                    }
                    hull() {
                        translate([0,  7.8 * u]) square([ 9.6 * u, 2.0 * u], center = true);
                        translate([0, -6.8 * u]) square([16.0 * u, 2.0 * u], center = true);
                    }
                }
                translate([0, 12.2 * u])
                    difference() {
                        offset(r = 1.2 * u, $fn = 12) square([6.8 * u, 4.0 * u], center = true);
                        square([4.2 * u, 1.8 * u], center = true);
                    }
                translate([0, -10.8 * u]) circle(r = 2.8 * u, $fn = 20);
            }
            for (sx = [-1, 1])
                for (ry_b = [-1, 1])
                    translate([sx * 16.5 * u, ry_b * 5.0 * u]) rotate([0, 0, sx * ry_b * 22])
                        offset(r = 0.6 * u, $fn = 10) square([5.4 * u, 1.4 * u], center = true);
        }
    }
}

// True 3D 10-Facet Pyramidal Roof-Beveled Star (`Slot 2` ONLY — zero Slot 3 overlap!)
module faceted_3d_star_solid() {
    if (Center_Emblem == "Faceted Star") {
        s_pts = star5_pts(emblem_r * 1.00, emblem_r * 0.42);
        translate([0, emblem_y, 0])
            for (i = [0 : 9]) {
                p0 = s_pts[i];
                p1 = s_pts[(i + 1) % 10];
                hull() {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_inner_ring - p_z_floor)
                            polygon(points = [[0, 0], p0, p1]);
                    translate([0, 0, p_z_pinstripe + 0.55])
                        cylinder(h = 0.05, r = 0.6, $fn = 12);
                }
            }
    }
}

// --- 6. Bold, Tight, Ribbon-Filling Typography (`+28%` Size, `0.62` Arc Tracking, `0.95` Spacing, `+0.25` Stroke) ---
use_gators_layout = p_is_mono && has_p_main;
p_usable_w = p_w - 2 * p_bezel_w - 5.0;
p_usable_h = p_h - 2 * p_bezel_w - 5.0;

module arced_string_2d(txt_s, char_sz, y_mid, r_arc, arch_down = true) {
    n_c = len(txt_s);
    if (n_c > 0) {
        step_deg = ((char_sz * 0.62) / r_arc) * (180 / PI);
        span_deg = (n_c - 1) * step_deg;
        offset(r = 0.25, $fn = 8) {
            if (arch_down) {
                translate([0, y_mid - r_arc])
                    for (i = [0 : n_c - 1]) {
                        ang = 0.5 * span_deg - i * step_deg;
                        rotate([0, 0, ang])
                            translate([0, r_arc])
                                text(text = txt_s[i], size = char_sz, font = Font_Name, halign = "center", valign = "center", $fn = 24);
                    }
            } else {
                translate([0, y_mid + r_arc])
                    for (i = [0 : n_c - 1]) {
                        ang = -0.5 * span_deg + i * step_deg;
                        rotate([0, 0, ang])
                            translate([0, -r_arc])
                                text(text = txt_s[i], size = char_sz, font = Font_Name, halign = "center", valign = "center", $fn = 24);
                    }
            }
        }
    }
}

// Top Arched Plaque (~28% bolder text + tightly hugging banner padding!)
top_sz_raw = p_usable_h * (lay_dual_rib ? 0.195 : 0.178) * Pendant_Text_Scale;
top_sz_eff = has_p_top ? min(top_sz_raw, (p_usable_w * 0.84) / max(1.0, len(Pendant_Text_Top) * 0.59)) : 0.0;
top_r_arc  = p_w * (lay_dual_rib ? 0.58 : 0.70);
top_y_mid  = p_usable_h * (lay_dual_rib ? 0.31 : (p_is_banner ? 0.325 : 0.355));

module top_arched_plaque_2d(inset_d = 0.0) {
    if (has_p_top && (Top_Banner_Style == "Arched Plaque" || lay_dual_rib || lay_icon)) {
        intersection() {
            pendant_shape_2d(p_bezel_w * 0.45);
            step_deg = ((top_sz_eff * 0.62) / top_r_arc) * (180 / PI);
            half_ang = 0.5 * (len(Pendant_Text_Top) - 1) * step_deg + (4.6 - inset_d * 0.55);
            r_in_p   = top_r_arc - 0.66 * top_sz_eff - 2.1 + inset_d;
            r_out_p  = top_r_arc + 0.66 * top_sz_eff + 2.1 - inset_d;
            pts_out  = [for (k = [0 : 18]) let(a = 90 + half_ang - 2 * half_ang * (k / 18.0)) [r_out_p * cos(a), (top_y_mid - top_r_arc) + r_out_p * sin(a)]];
            pts_in   = [for (k = [0 : 18]) let(a = 90 - half_ang + 2 * half_ang * (k / 18.0)) [r_in_p  * cos(a), (top_y_mid - top_r_arc) + r_in_p  * sin(a)]];
            offset(r = 1.2, $fn = 12) offset(r = -1.2, $fn = 12)
                polygon(points = concat(pts_out, pts_in));
        }
    }
}

module top_banner_letters_2d() {
    if (has_p_top) {
        intersection() {
            pendant_shape_2d(p_bezel_w * 0.50);
            if (len(Pendant_Text_Top) > 2 && (Top_Banner_Style == "Arched Plaque" || lay_dual_rib || lay_icon)) {
                arced_string_2d(Pendant_Text_Top, top_sz_eff, top_y_mid, top_r_arc, arch_down = true);
            } else {
                offset(r = 0.25, $fn = 8)
                    translate([0, top_y_mid])
                        text(text = Pendant_Text_Top, size = top_sz_eff, font = Font_Name, halign = "center", valign = "center", spacing = 0.95, $fn = 24);
            }
        }
    }
}

// Primary Lower / Stacked Ribbon (`Icon Showcase` & `Wedding Rosette` — clean parallel separation, zero overlap w/ sub-plates!)
has_mid_ribbon = (lay_icon || lay_wedding) && has_p_main;
mid_rib_y      = (lay_wedding && p_is_heart)        ? (0.135 * p_h) :
                 lay_wedding                        ? (0.108 * p_h) :
                 is_oct_seal                        ? (-0.158 * p_h) :
                 (p_is_octagon && lay_icon)         ? (-0.155 * p_h) :
                 (p_is_banner && has_p_sub)         ? (-0.125 * p_h) :
                 p_is_banner                        ? (-0.162 * p_h) :
                                                      (-0.192 * p_h);
mid_rib_sz_raw = p_usable_h * ((lay_wedding && p_is_heart) ? 0.198 : (lay_wedding ? 0.158 : (has_p_sub ? 0.138 : (p_is_octagon ? 0.146 : 0.158)))) * Pendant_Text_Scale;
mid_rib_sz     = has_mid_ribbon ? min(mid_rib_sz_raw, (p_usable_w * 0.78) / max(1.0, len(Pendant_Text_Main) * 0.59)) : 0.0;
mid_rib_h_mult = 1.06;
mid_rib_h_pad  = 2.4;
mid_rib_min_hw = p_is_octagon ? 29.0 : 22.5;
mid_rib_arch   = lay_wedding ? 2.2 : (has_p_bot ? 0.0 : 2.0);

module mid_scroll_ribbon_2d(inset_d = 0.0) {
    if (has_mid_ribbon) {
        sc_hw = min((p_is_heart ? 0.36 : (p_is_octagon ? 0.35 : 0.39)) * p_w, max(mid_rib_min_hw, 0.5 * len(Pendant_Text_Main) * mid_rib_sz * 0.62 + 5.8)) - inset_d;
        bh    = mid_rib_sz * mid_rib_h_mult + mid_rib_h_pad - 2 * inset_d;
        intersection() {
            pendant_shape_2d(1.4);
            pts_t = [for (k = [0 : 14]) let(u = -1.0 + 2.0 * (k / 14.0)) [u * sc_hw, mid_rib_y + 0.5 * bh + mid_rib_arch * (1.0 - u * u)]];
            pts_b = [for (k = [0 : 14]) let(u =  1.0 - 2.0 * (k / 14.0)) [u * sc_hw, mid_rib_y - 0.5 * bh + mid_rib_arch * (1.0 - u * u)]];
            polygon(points = concat(pts_t, pts_b));
        }
    }
}

module mid_scroll_letters_2d() {
    if (has_mid_ribbon) {
        sc_hw_m = min((p_is_heart ? 0.36 : (p_is_octagon ? 0.35 : 0.39)) * p_w, max(mid_rib_min_hw, 0.5 * len(Pendant_Text_Main) * mid_rib_sz * 0.62 + 5.8));
        intersection() {
            mid_scroll_ribbon_2d(1.6);
            if (abs(mid_rib_arch) > 0.3 && len(Pendant_Text_Main) > 3) {
                r_arc_m = (sc_hw_m * sc_hw_m) / (2.0 * abs(mid_rib_arch));
                arced_string_2d(Pendant_Text_Main, mid_rib_sz, mid_rib_y + mid_rib_arch, r_arc_m, arch_down = true);
            } else {
                offset(r = 0.25, $fn = 8)
                    translate([0, mid_rib_y])
                        text(text = Pendant_Text_Main, size = mid_rib_sz, font = Font_Name, halign = "center", valign = "center", spacing = 0.95, $fn = 24);
            }
        }
    }
}

// Bottom Sub-Plate OR Swallowtail Scroll Ribbon (Clean dark gap below `mid_scroll_ribbon_2d` & clear of lower border!)
bot_active_txt = use_gators_layout ? Pendant_Text_Main : Pendant_Text_Bottom;
has_bot_badge  = (len(bot_active_txt) > 0);
use_scroll     = use_gators_layout || lay_dual_rib || (Bottom_Banner_Style == "Swallowtail Ribbon" && !lay_icon);

bot_sz_raw = p_usable_h * (use_gators_layout ? 0.255 : (lay_dual_rib ? 0.185 : (has_p_sub ? 0.116 : (lay_icon ? 0.125 : 0.162)))) * Pendant_Text_Scale;
bot_max_w  = p_w * (use_scroll ? (Border_Style == "Industrial Gussets" ? 0.44 : 0.68) : (p_is_heart ? 0.38 : (p_is_shield ? 0.46 : 0.60)));
bot_sz_eff = has_bot_badge ? min(bot_sz_raw, bot_max_w / max(1.0, len(bot_active_txt) * 0.59)) : 0.0;
bot_y_mid  = use_gators_layout                     ? (-0.275 * p_h) :
             (lay_wedding && p_is_heart)           ? (-0.200 * p_h) :
             (lay_wedding && has_p_sub)            ? (-0.188 * p_h) :
             lay_dual_rib                          ? (-0.275 * p_h) :
             is_oct_seal                           ? (-0.294 * p_h) :
             (lay_icon && p_is_octagon)            ? (-0.292 * p_h) :
             (lay_icon && p_is_banner && has_p_sub)? (-0.268 * p_h) :
             (lay_icon && p_is_banner)             ? (-0.328 * p_h) :
             lay_icon                              ? (-0.348 * p_h) :
             (use_scroll && p_is_banner)           ? (-0.265 * p_h) : (-0.325 * p_h);

module ribbon_tails_pair_2d(ref_y, ref_sz, ref_tx, is_mid, inset_d = 0.0) {
    max_sc_hw = (Border_Style == "Industrial Gussets") ? (0.235 * p_w) : ((p_is_heart && is_mid) ? (0.36 * p_w) : ((p_is_octagon && is_mid) ? (0.35 * p_w) : (0.39 * p_w)));
    min_sc_hw = is_mid ? mid_rib_min_hw : 21.0;
    scroll_hw = min(max_sc_hw, max(min_sc_hw, 0.5 * len(ref_tx) * ref_sz * 0.62 + 5.8));
    bh        = ref_sz * (is_mid ? mid_rib_h_mult : 1.20) + (is_mid ? mid_rib_h_pad : 3.0);
    tail_w    = max(8.2, p_w * 0.074);
    intersection() {
        pendant_shape_2d(1.4);
        offset(r = -inset_d, $fn = 12)
            for (sx = [-1, 1]) {
                scale([sx, 1])
                    polygon(points = [
                        [scroll_hw - 0.3,          ref_y + 0.38 * bh],
                        [scroll_hw + tail_w,       ref_y + 0.30 * bh],
                        [scroll_hw + tail_w - 4.0, ref_y - 0.08 * bh],
                        [scroll_hw + tail_w + 1.0, ref_y - 0.50 * bh],
                        [scroll_hw - 0.3,          ref_y - 0.40 * bh]
                    ]);
            }
    }
}

module bottom_ribbon_tails_2d(inset_d = 0.0) {
    union() {
        if (has_mid_ribbon) {
            ribbon_tails_pair_2d(mid_rib_y, mid_rib_sz, Pendant_Text_Main, true, inset_d);
        }
        if (has_bot_badge && use_scroll) {
            ribbon_tails_pair_2d(bot_y_mid, bot_sz_eff, bot_active_txt, false, inset_d);
        }
    }
}

module bottom_main_plaque_2d(inset_d = 0.0) {
    if (has_bot_badge) {
        intersection() {
            pendant_shape_2d(p_is_heart ? (p_bezel_w * 0.55) : 1.4);
            if (use_scroll) {
                max_sc_hw = (Border_Style == "Industrial Gussets") ? (0.235 * p_w) : (0.39 * p_w);
                scroll_hw = min(max_sc_hw, max(21.0, 0.5 * len(bot_active_txt) * bot_sz_eff * 0.62 + 5.8)) - inset_d;
                bh        = bot_sz_eff * 1.20 + 3.0 - 2 * inset_d;
                arch_s    = lay_dual_rib ? -3.4 : 2.4;
                pts_top = [for (k = [0 : 14]) let(u = -1.0 + 2.0 * (k / 14.0)) [u * scroll_hw, bot_y_mid + 0.5 * bh + arch_s * (1.0 - u * u)]];
                pts_bot = [for (k = [0 : 14]) let(u =  1.0 - 2.0 * (k / 14.0)) [u * scroll_hw, bot_y_mid - 0.5 * bh + arch_s * (1.0 - u * u)]];
                offset(r = 1.2, $fn = 12) offset(r = -1.2, $fn = 12)
                    polygon(points = concat(pts_top, pts_bot));
            } else {
                max_tag_hw = p_is_heart ? (0.22 * p_w) : (p_is_shield ? (0.25 * p_w) : (0.33 * p_w));
                min_tag_hw = is_oct_seal ? 24.0 : 15.0;
                tag_hw = min(max_tag_hw, max(min_tag_hw, 0.5 * len(bot_active_txt) * bot_sz_eff * 0.62 + 5.0));
                tag_hh = (has_p_sub || lay_icon || lay_wedding ? 0.46 : 0.53) * bot_sz_eff + (has_p_sub || lay_icon || lay_wedding ? 1.65 : 2.05);
                translate([0, bot_y_mid])
                    polygon(points = oct_pts_2d(tag_hw, tag_hh, 2.3, inset_d));
            }
        }
    }
}

module bottom_plaque_placed_2d(inset_d = 0.0) {
    bottom_main_plaque_2d(inset_d);
}

module bottom_banner_letters_2d() {
    if (has_bot_badge) {
        max_sc_hw = (Border_Style == "Industrial Gussets") ? (0.235 * p_w) : (0.39 * p_w);
        sc_hw_b   = min(max_sc_hw, max(21.0, 0.5 * len(bot_active_txt) * bot_sz_eff * 0.62 + 5.8));
        arch_b    = lay_dual_rib ? -3.4 : 2.4;
        r_arc_b   = (sc_hw_b * sc_hw_b) / (2.0 * abs(arch_b));
        intersection() {
            bottom_plaque_placed_2d(1.6);
            if (use_scroll && len(bot_active_txt) > 3) {
                if (lay_dual_rib) {
                    arced_string_2d(bot_active_txt, bot_sz_eff, bot_y_mid + arch_b, r_arc_b, arch_down = false);
                } else {
                    arced_string_2d(bot_active_txt, bot_sz_eff, bot_y_mid + arch_b, r_arc_b, arch_down = true);
                }
            } else {
                offset(r = 0.25, $fn = 8)
                    translate([0, bot_y_mid])
                        text(text = bot_active_txt, size = bot_sz_eff, font = Font_Name, halign = "center", valign = "center", spacing = 0.95, $fn = 24);
            }
        }
    }
}

// Optional 4th Sub-Tag Plaque (`Pendant_Text_Sub` — clears Heart point & Rosette rivets cleanly!)
sub_y_mid  = p_is_heart   ? (-0.318 * p_h) :
             p_is_rosette ? (-0.314 * p_h) :
                            (-0.398 * p_h);
sub_sz_eff = has_p_sub ? min(p_usable_h * 0.104 * Pendant_Text_Scale, (p_w * (p_is_heart ? 0.28 : 0.38)) / max(1.0, len(Pendant_Text_Sub) * 0.62)) : 0.0;

module fourth_sub_plaque_2d(inset_d = 0.0) {
    if (has_p_sub) {
        max_sub_hw = p_is_heart ? (0.19 * p_w) : (p_is_rosette ? (0.24 * p_w) : (0.26 * p_w));
        intersection() {
            pendant_shape_2d(p_is_heart ? (p_bezel_w * 0.65) : 1.4);
            translate([0, sub_y_mid])
                polygon(points = oct_pts_2d(min(max_sub_hw, max(13.0, 0.5 * len(Pendant_Text_Sub) * sub_sz_eff * 0.62 + 4.6)), 0.50 * sub_sz_eff + 1.8, 2.2, inset_d));
        }
    }
}

module fourth_sub_letters_2d() {
    if (has_p_sub) {
        intersection() {
            fourth_sub_plaque_2d(1.5);
            offset(r = 0.25, $fn = 8)
                translate([0, sub_y_mid])
                    text(text = Pendant_Text_Sub, size = sub_sz_eff, font = Font_Name, halign = "center", valign = "center", spacing = 0.95, $fn = 24);
        }
    }
}

// Center Heavy 3D Varsity Block Letters (`Classic Varsity` or `Monogram Shield` ONLY!)
center_word_str = use_gators_layout ? Pendant_Monogram : ((lay_varsity && !p_is_mono) ? Pendant_Text_Main : "");
has_center_word = (len(center_word_str) > 0);
center_y_pos    = use_gators_layout ? (emblem_y + 0.05 * p_h) : 0.0;
center_sz_raw   = p_usable_h * (use_gators_layout ? 0.58 : 0.38) * Pendant_Text_Scale;
center_max_w    = p_w * (use_gators_layout ? 0.46 : 0.84);
center_sz_eff   = has_center_word ? min(center_sz_raw, center_max_w / max(1.0, len(center_word_str) * 0.60)) : 0.0;

module center_block_letters_face_2d() {
    if (has_center_word) {
        intersection() {
            pendant_shape_2d(p_bezel_w * 0.42);
            translate([0, center_y_pos])
                text(text = center_word_str, size = center_sz_eff, font = Font_Name, halign = "center", valign = "center", spacing = 0.96, $fn = 32);
        }
    }
}

module center_block_letters_trim_2d() {
    if (has_center_word) {
        intersection() {
            pendant_shape_2d(p_bezel_w * 0.32);
            offset(r = 1.35, $fn = 8)
                center_block_letters_face_2d();
        }
    }
}

module center_block_letters_shadow_2d() {
    if (has_center_word) {
        intersection() {
            pendant_shape_2d(p_bezel_w * 0.25);
            offset(r = 3.05, $fn = 8)
                center_block_letters_face_2d();
        }
    }
}

// `1.6 mm` Dark Drop-Shadow / Separation Frames Behind All Ribbons & Plaques!
module all_plaques_and_ribbons_2d() {
    union() {
        top_arched_plaque_2d(0.0);
        mid_scroll_ribbon_2d(0.0);
        bottom_plaque_placed_2d(0.0);
        bottom_ribbon_tails_2d(0.0);
        fourth_sub_plaque_2d(0.0);
    }
}

module plaques_drop_shadow_2d() {
    intersection() {
        pendant_shape_2d(0.8);
        offset(r = 1.60, $fn = 12)
            all_plaques_and_ribbons_2d();
    }
}

module upper_plaques_and_text_mask_2d(pad = 0.0) {
    offset(r = pad, $fn = 8)
        union() {
            center_block_letters_shadow_2d();
            plaques_drop_shadow_2d();
            if (Top_Banner_Style != "Arched Plaque" && !lay_dual_rib && !lay_icon && has_p_top) {
                offset(r = 1.8, $fn = 8) top_banner_letters_2d();
            }
        }
}

// --- 7. Complete Disjoint Multi-Color 3D Medallion Assembly ---
module render_customizable_hype_pendant() {
    // =========================================================================
    // SLOT 1 (`p_c1`): Concave-Safe Baseplate + Single Top O-Ring + 1.6mm Drop Shadows
    // =========================================================================
    color(p_c1) {
        difference() {
            union() {
                // 1A. Concave-Preserving Stepped Baseplate + Single O-Ring (`NO hull()`, preserves Heart/Rosette/Gear valleys!)
                linear_extrude(height = p_z_floor - 0.85)
                    union() { pendant_shape_2d(0.0); gear_cog_outer_teeth_2d(); eyelet_outer_tab_2d(0.0); }
                translate([0, 0, p_z_floor - 0.85 - eps])
                    linear_extrude(height = 0.85 + eps)
                        union() {
                            pendant_shape_2d(0.85);
                            offset(r = -0.45, $fn = 8) gear_cog_outer_teeth_2d();
                            eyelet_outer_tab_2d(0.80);
                        }

                // 1B. Eyelet Top Snap Zone (`Z = p_z_floor .. 4.25 mm`) + Stepped Outer Bevel Rim (`100% p_c1`!)
                translate([0, 0, p_z_floor - eps])
                    linear_extrude(height = 4.25 - p_z_floor + eps)
                        eyelet_outer_tab_2d(0.80);
                translate([0, 0, 4.25 - eps])
                    linear_extrude(height = 0.65 + eps)
                        eyelet_stepped_rim_2d(0.0);
                translate([0, 0, 4.90 - eps])
                    linear_extrude(height = 0.35 + eps)
                        eyelet_stepped_rim_2d(0.35);

                // 1C. Outer Stepped Bezel Wall
                translate([0, 0, p_z_floor - eps])
                    linear_extrude(height = p_z_outer_wall - p_z_floor + eps)
                        difference() {
                            pendant_shape_2d(0.85);
                            pendant_shape_2d(p_bezel_w);
                            if (Border_Style == "Double Beveled") {
                                difference() {
                                    pendant_shape_2d(p_bezel_w * 0.30);
                                    pendant_shape_2d(p_bezel_w * 0.62);
                                }
                            }
                            if (Border_Style == "Floral Vine") {
                                floral_vine_border_2d();
                            }
                            tech_edge_clamps_2d(0.0);
                            industrial_side_louver_cutouts_2d();
                            upper_plaques_and_text_mask_2d(0.0);
                        }

                // 1D. Industrial Side Louver Grille Slats
                translate([0, 0, p_z_floor - eps])
                    linear_extrude(height = p_z_inner_ring - p_z_floor + eps)
                        difference() {
                            industrial_side_louver_ribs_2d();
                            upper_plaques_and_text_mask_2d(0.0);
                        }

                // 1E. Sunken Arena Backdrop Texture Ribs + Solid Dark Backing Behind `Gamer Controls`!
                translate([0, 0, p_z_floor - eps])
                    linear_extrude(height = p_z_knurl - p_z_floor + eps)
                        difference() {
                            intersection() {
                                pendant_shape_2d(p_arena_inset);
                                arena_texture_pattern_2d();
                            }
                            center_emblem_footprint_2d(0.8);
                            upper_plaques_and_text_mask_2d(0.0);
                        }
                if (Center_Emblem == "Gamer Controls") {
                    translate([0, 0, p_z_floor - eps])
                        linear_extrude(height = p_z_inner_ring - p_z_floor + eps)
                            difference() {
                                gamer_controls_backing_2d();
                                center_emblem_gold_details_2d();
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }

                // 1F. `1.6 mm` Dark Drop-Shadow Frames Around All Plaques & Ribbons (`Z = p_z_floor .. p_z_plaque_rim - 0.35`)
                translate([0, 0, p_z_floor - eps])
                    linear_extrude(height = (p_z_plaque_rim - 0.35) - p_z_floor + eps)
                        difference() {
                            plaques_drop_shadow_2d();
                            all_plaques_and_ribbons_2d();
                            center_block_letters_shadow_2d();
                        }

                // 1G. Chunky 3D Varsity Block Letter Shadow Plate + Floating Header Shadow
                if (has_center_word) {
                    translate([0, 0, p_z_floor - eps])
                        linear_extrude(height = p_z_main_back - p_z_floor + eps)
                            difference() {
                                center_block_letters_shadow_2d();
                                center_block_letters_trim_2d();
                            }
                }
                if (has_p_top && Top_Banner_Style != "Arched Plaque" && !lay_dual_rib && !lay_icon) {
                    translate([0, 0, p_z_floor - eps])
                        linear_extrude(height = p_z_plaque_fill - p_z_floor + eps)
                            difference() {
                                intersection() {
                                    pendant_shape_2d(p_bezel_w * 0.50);
                                    offset(r = 1.8, $fn = 8) top_banner_letters_2d();
                                }
                                top_banner_letters_2d();
                                center_block_letters_shadow_2d();
                            }
                }
            }
            eyelet_bore_3d();
        }
    }

    // =========================================================================
    // SLOT 3 (`p_c3`): Recessed Arena Skin, Seal / Emblem Interiors (Excludes Faceted Star!), Clamps & Ribbon Fills
    // =========================================================================
    color(p_c3) {
        difference() {
            union() {
                // 3A. Sunken Arena Floor Skin
                translate([0, 0, p_z_floor])
                    linear_extrude(height = p_z_arena_fill - p_z_floor)
                        difference() {
                            pendant_shape_2d(p_arena_inset);
                            if (Arena_Texture != "Smooth") {
                                arena_texture_pattern_2d();
                            }
                            center_emblem_footprint_2d(0.8);
                            upper_plaques_and_text_mask_2d(0.0);
                        }

                // 3B. Tech Edge Clamps
                if (Border_Style == "Tech Clamps") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_pinstripe + 0.45 - p_z_floor)
                            difference() {
                                intersection() {
                                    pendant_shape_2d(0.2);
                                    tech_edge_clamps_2d(0.0);
                                }
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }

                // 3C. Center Emblem / Circular Seal Interior Body (`Faceted Star` excluded so zero overlap w/ Slot 2!)
                if (Center_Emblem != "None" && Center_Emblem != "Faceted Star" && Center_Emblem != "Gamer Controls") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_inner_ring - p_z_floor)
                            difference() {
                                center_emblem_fill_2d();
                                center_emblem_gold_details_2d();
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }

                // 3D. Top, Mid, Bottom & 4th Sub-Plaque Interior Fills
                if (has_p_top && (Top_Banner_Style == "Arched Plaque" || lay_dual_rib || lay_icon)) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_fill - p_z_floor)
                            difference() {
                                top_arched_plaque_2d(1.8);
                                center_block_letters_shadow_2d();
                                top_banner_letters_2d();
                            }
                }
                if (has_mid_ribbon) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_fill - p_z_floor)
                            difference() {
                                mid_scroll_ribbon_2d(1.8);
                                mid_scroll_letters_2d();
                            }
                }
                if (has_bot_badge) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_fill - p_z_floor)
                            difference() {
                                bottom_plaque_placed_2d(1.8);
                                center_block_letters_shadow_2d();
                                bottom_banner_letters_2d();
                            }
                }
                if ((has_bot_badge && use_scroll) || has_mid_ribbon) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_arena_fill + 0.45 - p_z_floor)
                            difference() {
                                bottom_ribbon_tails_2d(1.6);
                                mid_scroll_ribbon_2d(0.0);
                                bottom_plaque_placed_2d(0.0);
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_p_sub) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_fill - p_z_floor)
                            difference() {
                                fourth_sub_plaque_2d(1.5);
                                fourth_sub_letters_2d();
                            }
                }
            }
            eyelet_bore_3d();
        }
    }

    // =========================================================================
    // SLOT 2 (`p_c2`): Pinstripe Rings, Gear Rim, Clamp-Safe Rivets, +40% 3D Graphics & Rims
    // =========================================================================
    color(p_c2) {
        difference() {
            union() {
                // 2A. Pinstripe / Gear-Cog / Floral Vine Accent Border
                if (Border_Style == "Double Beveled") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_pinstripe - p_z_floor)
                            difference() {
                                pendant_shape_2d(p_bezel_w * 0.30);
                                pendant_shape_2d(p_bezel_w * 0.62);
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                } else if (Border_Style == "Gear Cog") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_outer_wall + 0.30 - p_z_floor)
                            difference() {
                                gear_cog_outer_teeth_2d();
                                pendant_shape_2d(0.85);
                            }
                } else if (Border_Style == "Floral Vine") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_pinstripe - p_z_floor)
                            difference() {
                                floral_vine_border_2d();
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }

                // 2B. Industrial Corner Armor Gussets
                if (Border_Style == "Industrial Gussets") {
                    translate([0, 0, p_z_outer_wall - eps])
                        linear_extrude(height = p_z_pinstripe - p_z_outer_wall + 0.35)
                            difference() {
                                industrial_corner_gussets_2d(0.6);
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }

                // 2C. Inner Concentric Medallion Frame Rail
                translate([0, 0, p_z_floor])
                    linear_extrude(height = p_z_inner_ring - p_z_floor + 0.35)
                        difference() {
                            pendant_shape_2d(p_bezel_w + p_inner_gap);
                            pendant_shape_2d(p_arena_inset);
                            center_emblem_footprint_2d(0.4);
                            upper_plaques_and_text_mask_2d(0.0);
                        }

                // 2D. Riveted / Iced-Out Studs (Skips `Tech Clamps` keep-outs cleanly!)
                if (Border_Style == "Studded" || Border_Style == "Tech Clamps") {
                    r_stud  = max(1.9, p_bezel_w * 0.22);
                    mid_pts = shape_bezel_mid_pts(0.50 * p_bezel_w);
                    cum_l   = poly_cum_len(mid_pts);
                    tot_l   = cum_l[len(cum_l) - 1];
                    n_studs = max(20, round(tot_l / 14.5));
                    for (i = [0 : n_studs - 1]) {
                        pt = poly_point_at_dist(mid_pts, cum_l, (i / n_studs) * tot_l);
                        in_col   = (norm([pt[0], pt[1] - eye_cy]) < (eye_r_out + r_stud + 2.5));
                        in_gus   = (abs(pt[0]) < (15.0 + r_stud) && pt[1] > (p_top_y - p_bezel_w * 1.2));
                        in_clamp = in_tech_clamp_keepout(pt[0], pt[1], r_stud + 1.5);
                        if (!in_col && !in_gus && !in_clamp) {
                            translate([pt[0], pt[1], p_z_outer_wall - eps])
                                rotate([0, 0, 22.5])
                                    cylinder(h = 1.25, r1 = r_stud, r2 = r_stud * 0.40, $fn = 8);
                        }
                    }
                }

                // 2E. All 40 Raised Procedural Centerpiece Graphics!
                if (Center_Emblem != "None") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_pinstripe - p_z_floor)
                            difference() {
                                center_emblem_gold_details_2d();
                                upper_plaques_and_text_mask_2d(0.0);
                            }
                }
                if (Center_Emblem == "Faceted Star") {
                    difference() {
                        faceted_3d_star_solid();
                        translate([0, 0, p_z_floor - 0.5])
                            linear_extrude(height = p_z_main_face + 2.0)
                                upper_plaques_and_text_mask_2d(0.0);
                    }
                }

                // 2F. Top, Mid, Bottom & 4th Plaque/Ribbon Raised Border Rims + Swallowtail Tails
                if (has_p_top && (Top_Banner_Style == "Arched Plaque" || lay_dual_rib || lay_icon)) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_rim - p_z_floor)
                            difference() {
                                top_arched_plaque_2d(0.0);
                                top_arched_plaque_2d(1.8);
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_mid_ribbon) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_rim - p_z_floor)
                            difference() {
                                mid_scroll_ribbon_2d(0.0);
                                mid_scroll_ribbon_2d(1.8);
                            }
                }
                if ((has_bot_badge && use_scroll) || has_mid_ribbon) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_outer_wall + 0.40 - p_z_floor)
                            difference() {
                                bottom_ribbon_tails_2d(0.0);
                                bottom_ribbon_tails_2d(1.6);
                                mid_scroll_ribbon_2d(0.0);
                                bottom_plaque_placed_2d(0.0);
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_bot_badge) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_rim - p_z_floor)
                            difference() {
                                bottom_plaque_placed_2d(0.0);
                                bottom_plaque_placed_2d(1.8);
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_p_sub) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_plaque_rim - p_z_floor)
                            difference() {
                                fourth_sub_plaque_2d(0.0);
                                fourth_sub_plaque_2d(1.5);
                            }
                }

                // 2G. Mid-Tier Trim Step around Main 3D Varsity Block Letters
                if (has_center_word && Pendant_Color_Mode != "2-Color Alternating") {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_main_trim - p_z_floor)
                            difference() {
                                center_block_letters_trim_2d();
                                center_block_letters_face_2d();
                            }
                }
            }
            eyelet_bore_3d();
        }
    }

    // =========================================================================
    // SLOT 4 (`p_c4`): Top-Level Heavy 3D Varsity Block Letters + Bold Ribbon & Sub-Text!
    // =========================================================================
    color(p_c4) {
        difference() {
            union() {
                if (has_center_word) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_main_face - p_z_floor)
                            if (Pendant_Color_Mode == "2-Color Alternating") {
                                center_block_letters_trim_2d();
                            } else {
                                center_block_letters_face_2d();
                            }
                }
                if (has_p_top) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_sub_text - p_z_floor)
                            difference() {
                                top_banner_letters_2d();
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_mid_ribbon) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_sub_text + 0.25 - p_z_floor)
                            mid_scroll_letters_2d();
                }
                if (has_bot_badge) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_sub_text - p_z_floor)
                            difference() {
                                bottom_banner_letters_2d();
                                center_block_letters_shadow_2d();
                            }
                }
                if (has_p_sub) {
                    translate([0, 0, p_z_floor])
                        linear_extrude(height = p_z_sub_text - p_z_floor)
                            fourth_sub_letters_2d();
                }
            }
            eyelet_bore_3d();
        }
    }
}
'''

full_scad = "\n".join([head_block, NEW_PARAMS_BLOCK, mid_ab_block, NEW_PART_C_BLOCK, tail_d_block]) + "\n"

SCAD_MAIN.write_text(full_scad, encoding="utf-8")
for dst in SCAD_MIRRORS:
    shutil.copy2(SCAD_MAIN, dst)

print(f"SUCCESS! Upgraded {SCAD_MAIN.name} ({full_scad.count(chr(10))} lines) with all 5 fixes and synced mirrors!")
