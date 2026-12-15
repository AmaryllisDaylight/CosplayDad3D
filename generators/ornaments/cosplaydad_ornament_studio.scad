// ============================================================================
// CosplayDad3D — Parametric Helical Lattice & Personalized Name Ornament Studio
// Built for MakerWorld Parametric Model Maker (PMM v0.10.0+ & Manifold Engine)
// Author: @CosplayDad3D
//
// KEY FEATURES:
//   1. True Round Spherical Bauble with Closed Bottom Cap & Photo-Exact Weave:
//      Counter-rotating faceted helical ribs sweep from a solid closed South
//      Pole rosette cap up to the stepped North Pole collar & hanging ring —
//      100% true sphere, closed bottom, and engineered to print SUPPORT-FREE!
//   2. Personalized Curved Equatorial Name Banner (MW_69 Personalizer DNA!):
//      Type 1 to 8 names right in Tab 1 ("Mia", "Maggie", "Kevin", "Heather",
//      "The Miller's", "Rover", "York Hospital", "Gelest") — supports spaces,
//      apostrophes ('), &, #, and optional 2nd-line year ("2026")!
//   3. Crisp Front-Readable Arc + Spin-Proof Front & Back Placement:
//      Keeps names within a clean, undistorted front viewing arc (on both
//      Front & Back 180 deg apart so it always reads as the ornament spins)
//      and contours every letter & border rail to the true sphere radius!
//   4. 11 Built-In Procedural Mini Icons (Zero External SVGs!) + Multi-Plate
//      Bed Packing (`mw_plate_1` .. `mw_plate_4` + `mw_assembly_view`).
// ============================================================================

/* [1. Quick Personalizer — Type Names & Icon (Start Here!)] */

// Choose Personalized Name Ornaments (uses Name 1..8 below) or Classic Blank Lattice Baubles (exact photo look!)
preset_mode = "custom_names"; // [custom_names:Personalized Curved-Banner Ornaments (Uses Names Below), blank_pack:Classic Blank Helical Lattice Baubles (No Text)]

// Name / Text #1 (Supports apostrophes like The Miller's, spaces, #, &, - ; type PLAIN for a blank bauble in a set)
Name_1 = "Mia";

// Name / Text #2 (Leave blank to print only Name 1, or fill up to 8 names to auto-plate a family set!)
Name_2 = "";

// Name / Text #3 (Leave blank to skip)
Name_3 = "";

// Name / Text #4 (Leave blank to skip)
Name_4 = "";

// Name / Text #5 (Leave blank to skip)
Name_5 = "";

// Name / Text #6 (Leave blank to skip)
Name_6 = "";

// Name / Text #7 (Leave blank to skip)
Name_7 = "";

// Name / Text #8 (Leave blank to skip)
Name_8 = "";

// Optional 2nd smaller line under the name (e.g. "2026", "1st Xmas", "Est. 2024" — leave blank for single big line!)
Line_2_Text = "";

// Optional built-in mini icon flanking the name on the curved banner!
Badge_Icon = "none"; // [none:No Icon (Text Only), paw:Paw Print (Dog / Cat Pet), bone:Dog Bone (Puppy / Dog), bird:Little Bird (Tweety / Pet Bird), cat:Cat Silhouette (Kitty), heart:Heart (Family / Couples / Memorial), medical:Medical Cross (Hospital / Nurse / EMS), lab_hex:Molecule Hex (Science / Chem / Tech), star:Festive Star (Kids / All-Star), tree:Christmas Pine Tree, crown:Royal Crown (Princess / Kids), trophy:Championship Trophy (Sports Team)]

// Where to place the mini icon when Badge Icon is enabled
icon_layout = "flank_both"; // [flank_both:Matching Icons Left & Right of Name, left_only:Single Icon Before Name]

// Curved banner placement around the sphere (Front + Back ensures the name always shows when the ornament spins!)
banner_sides = "front_and_back"; // [front_and_back:Front + Back (2x 180-Deg Spin-Readable!), front_only:Front Only (Unbroken Lattice on Back), full_360_sash:Continuous 360-Deg Royal Equatorial Sash]

// Select your 3D printer build plate so batch layouts & margins auto-fit
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180 x 180 mm), 220x220:Standard 220 x 220 mm Bed, 256x228:Bambu X1C / P1S Cutter-Safe (256 x 228 mm), 256x256:Bambu P2S / P1S / X1C / A1 Full (256 x 256 mm), 300x320:Bambu H2D / H2C Dual Nozzle (300 x 320 mm), 340x320:Bambu H2S / H2D Large Bed (340 x 320 mm), custom:Custom Bed Size (Set in Tab 4)]

// 1-Color Default (prints fast with zero filament swaps!) or Optional 2-Color AMS Accent
color_mode = "one_color"; // [one_color:1-Color Raised Silk Relief (Default - Zero Swaps!), two_color_ams:2-Color AMS (Colored Name, Icon & Banner Trim), two_color_royal:2-Color Royal Trim (Colored Name, Trim + Top Collar Loop)]

/* [2. Spherical Weave Variations & Size] */

// Helical lattice weave variation on the true sphere (Classic Photo Diamond matches the reference photo!)
lattice_style = "classic_photo_diamond"; // [classic_photo_diamond:Classic Woven Helical Diamond (Reference Photo Match!), dense_heirloom_lace:Dense Heirloom Filigree Lace (22-Pair Fine Weave), bold_open_diamond:Bold Open Architectural Diamond (14-Pair Fast Print), victorian_twin_rib:Victorian Major & Minor Twin-Rib Weave, single_spiral_swirl:Sleek Unidirectional Twisted Flutes]

// Spherical ornament diameter preset (76 mm is classic Christmas tree bauble size!)
size_preset = "bauble_76"; // [mini_56:Mini Tree Bauble (56 mm - Fast Print!), bauble_76:Classic Christmas Tree Sphere (76 mm - Photo Size), large_90:Large Heirloom Sphere (90 mm), jumbo_112:Jumbo Centerpiece Sphere (112 mm), custom_size:Custom Sphere Diameter (Use Slider Below)]

// Custom sphere diameter in mm (only used when Size Preset = Custom Sphere Diameter)
custom_diameter_mm = 76.0; // [46.0:1.0:180.0]

// Curved banner frame style
banner_frame_style = "royal_cartouche"; // [royal_cartouche:Beveled Spherical Plaque, scroll_ribbon:Festive Swallowtail Ribbon Banner, sleek_band:Minimalist Top/Bottom Rail Band]

// Top collar & hanging loop style
cap_style = "classic_collar_loop"; // [classic_collar_loop:Classic Stepped Collar + Vertical Ring (Photo Match), wide_ribbon_loop:Wide Satin-Ribbon Slot Loop]

// Number of blank ornaments when Preset Mode = Classic Blank Helical Lattice Baubles
blank_pack_quantity = 1; // [1:1:16]

// Give each ornament in a multi-name batch a unique spherical weave variation when enabled
unique_variation_per_name = false;

/* [3. Font & Filament Colors] */

// Choose any font in MakerWorld's font picker (Bold Sans or Serif fonts print sharpest!)
text_font = "Liberation Sans:style=Bold"; // font

// Fine-tune name letter size multiplier
text_size_scale = 1.00; // [0.75:0.05:1.30]

// Primary bauble filament color (e.g. Silk Candy Red #C4161C, Matte Ivory #F3EFE6, Silk Gold #D99B26)
primary_color = "#C4161C"; // color

// Optional 2nd color for Raised Name, Icon & Banner Trim (used when Color Mode is 2-Color)
accent_color = "#F4E3B2"; // color

/* [4. Advanced Lattice, Rib & Printer Tweaks] */

// Override helical rib pair count (0 = Automatic per Lattice Style; e.g. 18 pairs = 36 total ribs)
custom_rib_pairs = 0; // [0:2:28]

// Rib tangential width at 76 mm reference diameter (mm)
rib_width_mm = 2.45; // [1.60:0.05:4.00]

// Rib radial depth at 76 mm reference diameter (mm)
rib_depth_mm = 3.10; // [2.00:0.10:5.00]

// Total helical twist sweep from bottom to top in degrees (96 deg = crown rosette + tall petals + wide equatorial diamond weave!)
custom_twist_deg = 96.0; // [45.0:2.5:140.0]

// Raised relief depth of curved letters & icons above the recessed banner floor (mm)
text_relief_depth = 1.25; // [0.70:0.05:2.00]

// Printer nozzle diameter (enforces minimum printable rib & stroke thickness)
nozzle_diameter = 0.40; // [0.20:0.20 mm Fine Nozzle, 0.40:0.40 mm Standard Nozzle, 0.60:0.60 mm High-Flow Nozzle, 0.80:0.80 mm Wide Nozzle]

// Hanging loop inner hole diameter (mm; 8.6 mm fits tree hooks, cord & ribbon!)
loop_inner_diameter = 8.6; // [4.5:0.5:14.0]

// Hanging loop cross-section thickness (mm)
loop_ring_thickness = 3.2; // [2.2:0.2:4.8]

// Minimum edge-to-edge spacing between ornaments on a build plate (mm)
batch_spacing = 10.0; // [5.0:1.0:25.0]

// Safe printable margin inside build plate edges (mm)
bed_margin = 6.0; // [2.0:1.0:20.0]

// Custom Bed X width in mm (used when Printer Bed Size = Custom)
custom_bed_x = 256.0; // [100:1:500]

// Custom Bed Y depth in mm (used when Printer Bed Size = Custom)
custom_bed_y = 256.0; // [100:1:500]

/* [Hidden] */

eps = 0.02;
cli_preview = false;
single_index_override = -1;
export_part = "all";

// --- Bed Envelope Lookup ---
function raw_bed_dims(preset, cx, cy) =
    (preset == "180x180") ? [180.0, 180.0] :
    (preset == "220x220") ? [220.0, 220.0] :
    (preset == "256x228") ? [256.0, 228.0] :
    (preset == "256x256") ? [256.0, 256.0] :
    (preset == "300x320") ? [300.0, 320.0] :
    (preset == "340x320") ? [340.0, 320.0] : [cx, cy];

bed_xy = raw_bed_dims(printer_bed_size, custom_bed_x, custom_bed_y);
is_two_color = (color_mode != "one_color");
ams_tower_reserve_y = is_two_color ? 22.0 : 0.0;
bed_safe_x = max(60.0, bed_xy[0] - 2.0 * bed_margin);
bed_safe_y = max(60.0, bed_xy[1] - 2.0 * bed_margin - ams_tower_reserve_y);

// --- True Sphere Size Resolution ---
raw_diam =
    (size_preset == "mini_56")   ? 56.0  :
    (size_preset == "bauble_76") ? 76.0  :
    (size_preset == "large_90")  ? 90.0  :
    (size_preset == "jumbo_112") ? 112.0 : custom_diameter_mm;

max_diam_bed = min(bed_safe_x - 4.0, bed_safe_y - 4.0);
eff_diam = max(44.0, min(raw_diam, max_diam_bed));
R_orb = 0.5 * eff_diam;
size_scale = eff_diam / 76.0;
rib_scale  = pow(size_scale, 0.72);

min_wall_w = max(0.85, 2.2 * nozzle_diameter);
eff_rib_w  = max(min_wall_w + 0.35, rib_width_mm * rib_scale);
eff_rib_d  = max(1.80, rib_depth_mm * rib_scale);

// --- Normalize Bulk Name Slots (MW_69 Pattern) ---
function normalize_name_entry(s) =
    (s == "PLAIN" || s == "plain" || s == "BLANK" || s == "blank" || s == " ") ? "" : s;

raw_name_slots = [Name_1, Name_2, Name_3, Name_4, Name_5, Name_6, Name_7, Name_8];
entered_names = [ for (w = raw_name_slots) if (len(w) > 0) normalize_name_entry(w) ];
active_name_list = (len(entered_names) > 0) ? entered_names : [""];

total_requested = (preset_mode == "custom_names") ? len(active_name_list) : blank_pack_quantity;

// --- Grid Plate Packing Envelope ---
item_footprint_xy = eff_diam + 2.0 * text_relief_depth + 2.5;
pitch_xy = item_footprint_xy + batch_spacing;
max_cols = max(1, floor((bed_safe_x + batch_spacing) / pitch_xy));
max_rows = max(1, floor((bed_safe_y + batch_spacing) / pitch_xy));
max_per_plate = max(1, max_cols * max_rows);
total_qty = max(1, min(total_requested, 4 * max_per_plate));

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

function item_primary_text(idx) =
    (preset_mode == "blank_pack") ? "" :
    active_name_list[idx % len(active_name_list)];

function item_style_for_idx(idx) =
    (!unique_variation_per_name || idx == 0) ? lattice_style :
    let(styles = ["classic_photo_diamond", "dense_heirloom_lace", "victorian_twin_rib", "bold_open_diamond"])
    styles[idx % len(styles)];

n_lat_steps = (total_qty > 4) ? 44 : 56;
$fn = (total_qty > 4) ? 48 : 68;

// ============================================================================
// VECTOR & PROPORTIONAL TEXT WIDTH HELPERS (From MW_69)
// ============================================================================
function vec3_add(a, b) = [a[0]+b[0], a[1]+b[1], a[2]+b[2]];
function vec3_sub(a, b) = [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
function vec3_scale(a, s) = [a[0]*s, a[1]*s, a[2]*s];
function vec3_norm(a) = sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2]);
function vec3_unit(a) = let(L = vec3_norm(a)) (L > 1e-8) ? [a[0]/L, a[1]/L, a[2]/L] : [0, 0, 1];
function vec3_cross(a, b) = [
    a[1]*b[2] - a[2]*b[1],
    a[2]*b[0] - a[0]*b[2],
    a[0]*b[1] - a[1]*b[0]
];

function polar_xy(r, ang_deg) = [r * sin(ang_deg), r * cos(ang_deg)];

module strut_2d(p1, p2, w1, w2 = -1) {
    wb = (w2 < 0) ? w1 : w2;
    dx = p2[0] - p1[0];
    dy = p2[1] - p1[1];
    L  = sqrt(dx * dx + dy * dy);
    if (L > 0.001) {
        nx = -dy / L;
        ny =  dx / L;
        polygon(points = [
            [p1[0] + 0.5 * w1 * nx, p1[1] + 0.5 * w1 * ny],
            [p2[0] + 0.5 * wb * nx, p2[1] + 0.5 * wb * ny],
            [p2[0] - 0.5 * wb * nx, p2[1] - 0.5 * wb * ny],
            [p1[0] - 0.5 * w1 * nx, p1[1] - 0.5 * w1 * ny]
        ]);
    }
    translate(p1) circle(d = w1, $fn = 16);
    translate(p2) circle(d = wb, $fn = 16);
}

function char_em_width(ch) =
    (ch == "'" || ch == "`" || ch == "." || ch == "," || ch == ":" || ch == ";" || ch == "!" || ch == "|") ? 0.30 :
    (ch == " ") ? 0.34 :
    (ch == "i" || ch == "l" || ch == "I" || ch == "j" || ch == "t" || ch == "f" || ch == "1" || ch == "-") ? 0.42 :
    (ch == "r" || ch == "J" || ch == "(" || ch == ")") ? 0.50 :
    (ch == "M" || ch == "W" || ch == "m" || ch == "w" || ch == "@" || ch == "%" || ch == "&") ? 0.88 :
    (ch >= "A" && ch <= "Z") ? 0.72 : 0.63;

function est_string_em(s, idx = 0) =
    (idx >= len(s)) ? 0.0 : (char_em_width(s[idx]) + est_string_em(s, idx + 1));

// ============================================================================
// 11 BUILT-IN PROCEDURAL MINI ICONS (MW_69 Library — Zero External SVGs!)
// ============================================================================
module mini_badge_icon_2d(icon_name, sz) {
    r = 0.5 * sz;
    if (icon_name == "paw") {
        translate([0, -0.22 * r])
            hull() {
                translate([-0.26 * r, -0.10 * r]) circle(r = 0.30 * r, $fn = 20);
                translate([+0.26 * r, -0.10 * r]) circle(r = 0.30 * r, $fn = 20);
                translate([0, +0.22 * r]) circle(r = 0.28 * r, $fn = 20);
            }
        for (cfg = [[-0.58, 0.24, 22], [-0.21, 0.56, 8], [0.21, 0.56, -8], [0.58, 0.24, -22]]) {
            translate([cfg[0] * r, cfg[1] * r])
                rotate([0, 0, cfg[2]])
                    scale([0.78, 1.15])
                        circle(r = 0.21 * r, $fn = 18);
        }
    } else if (icon_name == "bone") {
        strut_2d([-0.55 * r, 0], [+0.55 * r, 0], 0.44 * r);
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx * 0.64 * r, sy * 0.24 * r]) circle(r = 0.27 * r, $fn = 20);
    } else if (icon_name == "bird") {
        translate([-0.08 * r, -0.14 * r]) rotate([0, 0, -14]) scale([1.22, 0.86]) circle(r = 0.42 * r, $fn = 24);
        translate([+0.30 * r, +0.30 * r]) circle(r = 0.33 * r, $fn = 24);
        polygon(points = [[+0.56 * r, +0.40 * r], [+0.92 * r, +0.28 * r], [+0.56 * r, +0.16 * r]]);
        polygon(points = [[-0.36 * r, -0.12 * r], [-0.92 * r, +0.24 * r], [-0.86 * r, -0.18 * r], [-0.32 * r, -0.34 * r]]);
    } else if (icon_name == "cat") {
        translate([0, -0.12 * r]) scale([1.08, 0.92]) circle(r = 0.58 * r, $fn = 28);
        for (sx = [-1, 1])
            polygon(points = [[sx * 0.14 * r, +0.26 * r], [sx * 0.62 * r, +0.82 * r], [sx * 0.64 * r, +0.08 * r]]);
    } else if (icon_name == "heart") {
        // True cleft heart (two separate lobe-to-tip hulls so the top V-notch is deep & crisp!)
        for (sx = [-1, 1]) {
            hull() {
                translate([sx * 0.34 * r, +0.26 * r]) circle(r = 0.37 * r, $fn = 24);
                translate([0, -0.70 * r]) circle(r = 0.09 * r, $fn = 16);
            }
        }
    } else if (icon_name == "medical") {
        strut_2d([-0.62 * r, 0], [+0.62 * r, 0], 0.48 * r);
        strut_2d([0, -0.62 * r], [0, +0.62 * r], 0.48 * r);
    } else if (icon_name == "lab_hex") {
        rh = 0.62 * r;
        rw = max(0.24 * r, 0.85 * min_wall_w);
        for (k = [0 : 5]) strut_2d(polar_xy(rh, k * 60.0), polar_xy(rh, (k + 1) * 60.0), rw);
        for (k = [0, 2, 4]) translate(polar_xy(rh, k * 60.0)) circle(r = 0.24 * r, $fn = 18);
        circle(r = 0.20 * r, $fn = 18);
    } else if (icon_name == "star") {
        polygon(points = [ for (i = [0 : 9]) polar_xy((i % 2 == 0) ? (0.88 * r) : (0.38 * r), i * 36.0) ]);
    } else if (icon_name == "tree") {
        polygon(points = [[0, +0.88 * r], [-0.46 * r, +0.28 * r], [+0.46 * r, +0.28 * r]]);
        polygon(points = [[0, +0.48 * r], [-0.64 * r, -0.18 * r], [+0.64 * r, -0.18 * r]]);
        polygon(points = [[0, +0.06 * r], [-0.80 * r, -0.58 * r], [+0.80 * r, -0.58 * r]]);
        translate([0, -0.72 * r]) square([0.34 * r, 0.34 * r], center = true);
    } else if (icon_name == "crown") {
        polygon(points = [
            [-0.72 * r, -0.48 * r], [+0.72 * r, -0.48 * r],
            [+0.82 * r, +0.34 * r], [+0.36 * r, -0.06 * r],
            [0.0,       +0.52 * r], [-0.36 * r, -0.06 * r],
            [-0.82 * r, +0.34 * r]
        ]);
        for (pt = [[-0.82 * r, +0.40 * r], [0, +0.58 * r], [+0.82 * r, +0.40 * r]])
            translate(pt) circle(r = 0.16 * r, $fn = 16);
    } else if (icon_name == "trophy") {
        hull() {
            translate([0, +0.42 * r]) square([0.92 * r, 0.24 * r], center = true);
            translate([0, -0.04 * r]) circle(r = 0.36 * r, $fn = 20);
        }
        strut_2d([0, -0.08 * r], [0, -0.58 * r], 0.28 * r);
        strut_2d([-0.46 * r, -0.62 * r], [+0.46 * r, -0.62 * r], 0.26 * r);
        difference() {
            translate([0, +0.20 * r]) scale([1.35, 0.85]) circle(r = 0.56 * r, $fn = 24);
            translate([0, +0.20 * r]) scale([1.22, 0.70]) circle(r = 0.42 * r, $fn = 24);
        }
    }
}

// ============================================================================
// TRUE SPHERE GEOMETRY, CLOSED SOUTH POLE CAP & MULTI-ZONE PHOTO TWIST
// ============================================================================
// Pure spherical globe (`97.5%` full round sphere!):
//   - South Pole flat bed contact disc is at `theta_flat = -72.0 deg` (`Z = 0`),
//     only `0.049 * R` (`1.85 mm` on a 76 mm ball!) above the theoretical bottom tip,
//     and 100% CLOSED across the bottom (`r = 0 .. r_cap`) so there is NO hole in the bottom!
//   - Helical ribs sweep all the way from `theta_bot_deg = -73.0 deg` (buried solidly inside
//     the closed South Pole spherical cap) up to `theta_top_deg = +75.5 deg` (into the top collar).
theta_flat_deg = -72.0;
theta_bot_deg  = -73.0;
theta_top_deg  = +75.5;

z_center     = -R_orb * sin(theta_flat_deg); // Places theta = -72 deg flat on Z = 0.000!
z_sphere_top = z_center + R_orb * sin(theta_top_deg);

// True sphere outer radius & Z height at latitude `theta_deg`
function surf_r_out(theta_deg) = R_orb * cos(theta_deg);
function surf_z(theta_deg)     = z_center + R_orb * sin(theta_deg);

// Self-supporting inner vault radius (top crown & closed bottom bowl):
r_in_vault_ref = (R_orb - eff_rib_d) * cos(50.0);
z_vault_ref    = surf_z(50.0);
r_collar_bore  = 1.8 * size_scale;

function surf_r_in(theta_deg, depth_mult = 1.0) =
    let(
        r_out_now = surf_r_out(theta_deg),
        d_now     = eff_rib_d * depth_mult,
        r_std     = max(r_collar_bore, r_out_now - d_now * cos(theta_deg * 0.42))
    )
    (theta_deg <= 50.0)
        ? r_std
        : let(
            dz_vault = max(0.0, surf_z(theta_deg) - z_vault_ref),
            r_vault  = max(r_collar_bore, r_in_vault_ref - 1.32 * dz_vault)
        )
        min(r_std, r_vault);

// Multi-Zone Photo-Exact Helical Twist Integral:
//   - Equator (theta = 0 deg): rate = 1.72 -> 3-4 rows of wide ~54-deg woven diamonds!
//   - Upper & Lower Petal Zones (theta = +/-40.4 deg): rate = 0.28 -> tall Gothic lancet petals!
//   - Top Collar & Closed Bottom Cap (theta = +/-72 deg): rate = 1.55 -> crisp miniature pole rosette!
function photo_weave_integral(theta_deg) =
    let(w = 4.45, A = 0.72)
    theta_deg + A * (180.0 / (PI * w)) * sin(w * theta_deg);

function smooth_swirl_integral(theta_deg) =
    0.35 * sin(theta_deg) + 0.65 * (0.75 * sin(theta_deg) + (1.0 / 12.0) * sin(3.0 * theta_deg));

function resolved_rib_pairs(style_name) =
    (custom_rib_pairs >= 6) ? custom_rib_pairs :
    (style_name == "dense_heirloom_lace") ? 22 :
    (style_name == "bold_open_diamond")   ? 14 :
    (style_name == "single_spiral_swirl") ? 24 : 18;

function resolved_twist_deg(style_name) =
    (custom_twist_deg != 96.0) ? custom_twist_deg :
    (style_name == "dense_heirloom_lace") ? 108.0 :
    (style_name == "bold_open_diamond")   ? 82.0  :
    (style_name == "single_spiral_swirl") ? 88.0  : 96.0;

function helix_phi_offset(theta_deg, total_twist_deg, style_name = "classic_photo_diamond") =
    let(
        use_swirl = (style_name == "single_spiral_swirl"),
        f_lo  = use_swirl ? smooth_swirl_integral(theta_bot_deg) : photo_weave_integral(theta_bot_deg),
        f_hi  = use_swirl ? smooth_swirl_integral(theta_top_deg) : photo_weave_integral(theta_top_deg),
        f_now = use_swirl ? smooth_swirl_integral(theta_deg)     : photo_weave_integral(theta_deg)
    )
    total_twist_deg * ((f_now - f_lo) / (f_hi - f_lo) - 0.5);

// ============================================================================
// CLOSED SINGLE-POLYHEDRON SWEPT FACETED HELICAL RIB
// ============================================================================
module single_helical_rib_3d(phi0_deg, twist_dir, total_twist_deg, style_name = "classic_photo_diamond", w_mult = 1.0, d_mult = 1.0) {
    N = n_lat_steps;
    t_lo = theta_bot_deg;
    t_hi = theta_top_deg + 0.6;

    thetas = [ for (i = [0 : N]) t_lo + (i / N) * (t_hi - t_lo) ];
    phis   = [ for (i = [0 : N]) phi0_deg + twist_dir * helix_phi_offset(thetas[i], total_twist_deg, style_name) ];

    centers = [
        for (i = [0 : N])
            let(r_o = surf_r_out(thetas[i]), z_o = surf_z(thetas[i]), p = phis[i])
            [r_o * cos(p), r_o * sin(p), z_o]
    ];

    tangents = [
        for (i = [0 : N])
            (i == 0) ? vec3_unit(vec3_sub(centers[1], centers[0])) :
            (i == N) ? vec3_unit(vec3_sub(centers[N], centers[N - 1])) :
                       vec3_unit(vec3_sub(centers[i + 1], centers[i - 1]))
    ];

    n_outs = [
        for (i = [0 : N])
            let(th = thetas[i], p = phis[i])
            vec3_unit([cos(th) * cos(p), cos(th) * sin(p), sin(th) * 0.78])
    ];

    b_sides = [
        for (i = [0 : N])
            vec3_unit(vec3_cross(tangents[i], n_outs[i]))
    ];

    ring_pts = [
        for (i = [0 : N])
            let(
                th       = thetas[i],
                r_o      = surf_r_out(th),
                r_i      = surf_r_in(th, d_mult),
                hd_full  = max(1.1, r_o - r_i),
                pole_tap = 0.54 + 0.46 * cos(th * 0.85),
                hw_outer = 0.50 * eff_rib_w * w_mult * pole_tap,
                hw_inner = 0.62 * hw_outer,
                hd_crest = min(0.32 * eff_rib_d, 0.28 * hd_full),
                hd_back  = 0.78 * hd_full,
                C        = centers[i],
                N_v      = n_outs[i],
                B_v      = b_sides[i],
                prof     = [
                    [ 0.0,       0.0      ],
                    [-hw_outer, -hd_crest ],
                    [-hw_inner, -hd_back  ],
                    [ 0.0,      -hd_full  ],
                    [+hw_inner, -hd_back  ],
                    [+hw_outer, -hd_crest ]
                ]
            )
            for (q = [0 : 5])
                vec3_add(
                    C,
                    vec3_add(vec3_scale(B_v, prof[q][0]), vec3_scale(N_v, prof[q][1]))
                )
    ];

    side_faces = [
        for (i = [0 : N - 1])
            for (q = [0 : 5])
                let(
                    q2  = (q + 1) % 6,
                    v00 = i * 6 + q,
                    v01 = i * 6 + q2,
                    v11 = (i + 1) * 6 + q2,
                    v10 = (i + 1) * 6 + q
                )
                for (tri = [[v00, v01, v11], [v00, v11, v10]])
                    tri
    ];

    bot_faces = [[0, 5, 4], [0, 4, 3], [0, 3, 2], [0, 2, 1]];
    top_ofs = N * 6;
    top_faces = [
        [top_ofs + 0, top_ofs + 1, top_ofs + 2],
        [top_ofs + 0, top_ofs + 2, top_ofs + 3],
        [top_ofs + 0, top_ofs + 3, top_ofs + 4],
        [top_ofs + 0, top_ofs + 4, top_ofs + 5]
    ];

    polyhedron(
        points = ring_pts,
        faces  = concat(side_faces, bot_faces, top_faces),
        convexity = 12
    );
}

// ============================================================================
// HELICAL LATTICE SPHERE + CLOSED SOUTH POLE CAP + CROWN COLLAR + LOOP
// ============================================================================
module bauble_helical_cage_3d(style_name) {
    n_pairs   = resolved_rib_pairs(style_name);
    twist_deg = resolved_twist_deg(style_name);
    step_phi  = 360.0 / n_pairs;

    // 1. Counter-Rotating (or Unidirectional) Helical Ribs
    for (k = [0 : n_pairs - 1]) {
        phi0 = k * step_phi;
        is_minor = (style_name == "victorian_twin_rib") && (k % 2 == 1);
        wm = is_minor ? 0.68 : 1.00;
        dm = is_minor ? 0.84 : 1.00;

        single_helical_rib_3d(phi0, +1.0, twist_deg, style_name, wm, dm);

        if (style_name != "single_spiral_swirl") {
            single_helical_rib_3d(phi0, -1.0, twist_deg, style_name, wm, dm);
        }
    }

    // 2. CLOSED Spherical South Pole Base Cap (`r = 0` to `theta_cap_top = -65.5 deg`):
    //    Follows the EXACT outer sphere curve down to a discreet `Z = 0` contact pad
    //    and seals the entire bottom pole solid (NO hole in the bottom!), with a smooth
    //    concave interior bowl (`2.6 mm` thick floor) so all 36 ribs converge cleanly!
    theta_cap_top = -65.5;
    n_cap = 10;
    cap_outer_pts = [
        for (i = [0 : n_cap])
            let(th = theta_flat_deg + (i / n_cap) * (theta_cap_top - theta_flat_deg))
            [surf_r_out(th), max(0.0, surf_z(th))]
    ];
    z_floor_in = max(2.2, 2.5 * size_scale);
    r_cap_in_top = max(2.0, surf_r_in(theta_cap_top));
    z_cap_in_top = max(z_floor_in + 0.6, surf_z(theta_cap_top));

    rotate_extrude($fn = 84) {
        polygon(points = concat(
            [[0.0, 0.0]],
            cap_outer_pts,
            [[r_cap_in_top, z_cap_in_top], [0.0, z_floor_in]]
        ));
    }

    // 3. Stepped Crown Collar at North Pole (exact match to photo's crisp top collar!)
    r_top_out  = surf_r_out(theta_top_deg);
    r_col_rim  = r_top_out * 1.03;
    h_col_rim  = 1.8 * size_scale;
    r_stem_bot = 0.56 * r_col_rim;
    r_stem_top = 0.46 * r_col_rim;
    h_stem     = 7.8 * size_scale;
    z_col_base = z_sphere_top - 1.5 * size_scale;

    union() {
        // Closed stepped collar seat + tapered cylindrical neck boss (`r = 0` solid center)
        rotate_extrude($fn = 84) {
            polygon(points = [
                [0.0, z_col_base - 2.0 * size_scale],
                [surf_r_out(theta_top_deg - 4.2), surf_z(theta_top_deg - 4.2)],
                [r_col_rim, z_sphere_top],
                [r_col_rim, z_sphere_top + 0.65 * h_col_rim],
                [r_col_rim - 0.6 * size_scale, z_sphere_top + h_col_rim],
                [r_stem_bot + 0.9 * size_scale, z_sphere_top + h_col_rim],
                [r_stem_bot, z_sphere_top + h_col_rim + 1.0 * size_scale],
                [r_stem_top, z_sphere_top + h_col_rim + h_stem],
                [0.0, z_sphere_top + h_col_rim + h_stem]
            ]);
        }

        if (color_mode != "two_color_royal") {
            bauble_top_hanging_loop_3d(z_sphere_top + h_col_rim + h_stem, r_stem_top);
        }
    }
}

module bauble_top_hanging_loop_3d(z_neck_top, r_stem_top) {
    r_wire = 0.5 * loop_ring_thickness * pow(size_scale, 0.55);
    r_id   = 0.5 * loop_inner_diameter * pow(size_scale, 0.65);
    r_maj  = r_id + r_wire;

    if (cap_style == "wide_ribbon_loop") {
        span_x = 0.55 * r_id;
        z_loop_c = z_neck_top + r_maj - 0.55 * r_wire;
        difference() {
            hull() {
                for (sx = [-1, 1])
                    translate([sx * span_x, 0, z_loop_c])
                        rotate([90, 0, 0])
                            cylinder(r = r_id + r_wire, h = 2.1 * r_wire, center = true, $fn = 40);
                translate([0, 0, z_neck_top - 1.2])
                    cylinder(r = r_stem_top * 0.92, h = 1.4, $fn = 36);
            }
            hull() {
                for (sx = [-1, 1])
                    translate([sx * span_x, 0, z_loop_c])
                        rotate([90, 0, 0])
                            cylinder(r = r_id, h = 4.0 * r_wire, center = true, $fn = 36);
                translate([0, 0, z_loop_c + 0.25 * r_id])
                    rotate([90, 0, 0])
                        cylinder(r = 0.82 * r_id, h = 4.0 * r_wire, center = true, $fn = 32);
            }
        }
    } else {
        // Classic Vertical Torus Loop on Top of Cylindrical Stem (Exact Photo Match!)
        z_torus_c = z_neck_top + r_maj - 0.62 * r_wire;
        union() {
            translate([0, 0, z_torus_c])
                rotate([90, 0, 0])
                    rotate_extrude($fn = 60)
                        translate([r_maj, 0])
                            circle(r = r_wire, $fn = 28);
            hull() {
                translate([0, 0, z_neck_top - 1.8 * size_scale])
                    cylinder(r = r_stem_top * 0.92, h = 1.6 * size_scale, $fn = 40);
                translate([0, 0, z_neck_top + 0.65 * r_wire])
                    scale([0.96, 0.76, 1.0])
                        cylinder(r = 0.68 * r_stem_top, h = 0.6 * r_wire, $fn = 36);
            }
        }
    }
}

// ============================================================================
// UNDISTORTED SPHERICAL-CONTOURED NAME BANNER & 42-DEG SUPPORT-FREE LETTERS
// ============================================================================
// Keeps single names within a crisp front-readable arc (`58..116 deg` instead of 156 deg!)
// so letters like "Heather" face straight toward the viewer with zero edge-wrap distortion!
function calc_curved_banner_metrics(name_str) =
    let(
        has_l1    = (len(name_str) > 0),
        has_l2    = (len(Line_2_Text) > 0) && has_l1,
        has_icon  = (Badge_Icon != "none") && has_l1,
        em1       = max(1.1, est_string_em(name_str)),
        em2       = has_l2 ? max(1.1, est_string_em(Line_2_Text)) : 0.0,

        rail_w    = max(1.25, 1.38 * size_scale),
        pad_v     = 1.05 * rail_w,
        end_pad_u = 3.2 * rail_w,

        // Tighter front-readable max span (`104 deg` Front+Back, `132 deg` Front Only) keeps icons & end letters facing forward!
        max_span_deg =
            (banner_sides == "front_only")    ? 132.0 :
            (banner_sides == "full_360_sash") ? 172.0 : 104.0,
        min_span_deg =
            (banner_sides == "full_360_sash") ? 180.0 : 56.0,

        max_arc_w = (max_span_deg * PI / 180.0) * R_orb,
        min_arc_w = (min_span_deg * PI / 180.0) * R_orb,

        ideal_h1  = R_orb * (has_l2 ? 0.168 : 0.200) * text_size_scale,
        icon_u_em = (!has_icon) ? 0.0 :
                    (icon_layout == "flank_both") ? 2.35 : 1.25,

        req_arc_w  = (em1 * 1.36 + icon_u_em) * ideal_h1 + 2.0 * end_pad_u,
        used_arc_w = max(min_arc_w, min(max_arc_w, req_arc_w)),
        span_deg   = (banner_sides == "full_360_sash") ? 180.0 : (used_arc_w * 180.0 / (PI * R_orb)),

        avail_u    = max(8.0, used_arc_w - 2.0 * end_pad_u),
        h1         = min(ideal_h1, avail_u / (em1 * 1.36 + icon_u_em)),
        h2         = has_l2 ? min(0.60 * h1, avail_u / (em2 * 1.36)) : 0.0,

        line_gap   = has_l2 ? (0.24 * h1) : 0.0,
        text_tot_h = h1 + (has_l2 ? (h2 + line_gap) : 0.0),
        band_h     = max(0.265 * R_orb, text_tot_h + 1.85 * pad_v + 2.0 * rail_w),

        y1         = has_l2 ? (+0.5 * (h2 + line_gap)) : 0.0,
        y2         = has_l2 ? (-0.5 * (h1 + line_gap)) : 0.0,
        icon_d     = has_icon ? (1.02 * h1) : 0.0
    )
    [span_deg, band_h, h1, y1, h2, y2, icon_d, rail_w];

module banner_flat_graphics_2d(name_str) {
    if (len(name_str) > 0) {
        m = calc_curved_banner_metrics(name_str);
        h1 = m[2]; y1 = m[3]; h2 = m[4]; y2 = m[5]; icon_d = m[6];
        has_icon = (Badge_Icon != "none");
        em1 = max(1.0, est_string_em(name_str));
        text_w_est = em1 * h1 * 1.24;

        union() {
            if (has_icon && icon_layout == "left_only") {
                shift_x = 0.62 * icon_d;
                translate([shift_x, y1])
                    text(text = name_str, size = h1, font = text_font, halign = "center", valign = "center", $fn = 36);
                translate([-0.5 * text_w_est - 0.15 * icon_d, y1])
                    mini_badge_icon_2d(Badge_Icon, icon_d);
            } else {
                translate([0, y1])
                    text(text = name_str, size = h1, font = text_font, halign = "center", valign = "center", $fn = 36);

                if (has_icon) {
                    flank_x = 0.5 * text_w_est + 0.64 * icon_d;
                    for (sx = [-1, 1]) {
                        translate([sx * flank_x, y1])
                            mini_badge_icon_2d(Badge_Icon, icon_d);
                    }
                }
            }

            if (h2 > 0) {
                translate([0, y2])
                    text(text = Line_2_Text, size = h2, font = text_font, halign = "center", valign = "center", $fn = 32);
            }
        }
    }
}

module banner_beveled_layer_2d(name_str, down_shift) {
    if (down_shift <= 0.02) {
        banner_flat_graphics_2d(name_str);
    } else {
        union() {
            banner_flat_graphics_2d(name_str);
            translate([0, -0.50 * down_shift])
                offset(r = -0.04)
                    banner_flat_graphics_2d(name_str);
            translate([0, -down_shift])
                offset(r = -0.08)
                    banner_flat_graphics_2d(name_str);
        }
    }
}

// True sphere radius at vertical offset `dz` from equator (`z_center`)
function eq_band_surf_r(dz) =
    sqrt(max(4.0, R_orb * R_orb - dz * dz));

// Wraps `banner_beveled_layer_2d` onto the TRUE SPHERE (conforming both horizontally AND vertically!)
module curved_wrapped_graphics_3d(name_str, center_phi_deg, r_floor_eq, r_ofs_lo, r_ofs_hi, total_relief) {
    m = calc_curved_banner_metrics(name_str);
    span_deg = m[0];
    band_h   = m[1];
    arc_w    = (span_deg * PI / 180.0) * r_floor_eq;

    n_strips = max(16, min(48, ceil(span_deg / 2.2)));
    strip_u  = arc_w / n_strips;
    d_phi    = span_deg / n_strips;

    n_rad = (r_ofs_hi - r_ofs_lo > 0.45) ? 4 : 2;
    dr    = (r_ofs_hi - r_ofs_lo) / n_rad;

    // Trim outer face to exact spherical shell `R_orb - 0.42 + r_ofs_hi` so tall letters curve vertically with the sphere!
    intersection() {
        translate([0, 0, z_center])
            sphere(r = R_orb - 0.42 + r_ofs_hi, $fn = 112);

        union() {
            for (s = [0 : n_strips - 1]) {
                u_mid   = -0.5 * arc_w + (s + 0.5) * strip_u;
                phi_now = center_phi_deg + (s + 0.5 - 0.5 * n_strips) * d_phi;

                rotate([0, 0, phi_now])
                    translate([r_floor_eq, 0, z_center])
                        rotate([90, 0, 90]) {
                            for (k = [0 : n_rad - 1]) {
                                r0 = r_ofs_lo + k * dr;
                                rem_front = max(0.0, total_relief - (r0 + 0.5 * dr));
                                down_sh   = 0.76 * rem_front;

                                translate([0, 0, r0 - 0.04])
                                    linear_extrude(height = dr + 0.45, convexity = 8)
                                        translate([-u_mid, 0])
                                            intersection() {
                                                banner_beveled_layer_2d(name_str, down_sh);
                                                translate([u_mid, 0])
                                                    square([strip_u + 0.08, band_h + 4.0], center = true);
                                            }
                            }
                        }
            }
        }
    }
}

module curved_banner_inlay_recess_3d(name_str, center_phi_deg) {
    m        = calc_curved_banner_metrics(name_str);
    span_deg = (banner_sides == "full_360_sash") ? 182.0 : m[0];
    band_h   = m[1];
    rail_w   = m[7];
    hy_in    = max(1.5, 0.5 * band_h - rail_w);
    end_deg  = (banner_sides == "full_360_sash") ? 0.0 : ((rail_w * 180.0) / (PI * R_orb));
    cut_span = max(4.0, span_deg - 2.0 * end_deg);

    n_seg = 10;
    in_pts = [
        for (i = [0 : n_seg])
            let(dz = -hy_in + (2.0 * hy_in * i / n_seg))
            [eq_band_surf_r(dz) - 1.05, dz]
    ];
    out_pts = [
        for (i = [n_seg : -1 : 0])
            let(dz = -hy_in + (2.0 * hy_in * i / n_seg))
            [eq_band_surf_r(dz) + 4.0, dz]
    ];

    rotate([0, 0, center_phi_deg - 0.5 * cut_span])
        translate([0, 0, z_center])
            rotate_extrude(angle = cut_span, $fn = 128)
                polygon(points = concat(in_pts, out_pts));

    if (banner_frame_style == "scroll_ribbon" && banner_sides != "full_360_sash") {
        tail_deg = min(10.0, 8.5 / max(0.7, size_scale));
        r_t_out  = eq_band_surf_r(0.0) + 0.15;
        for (sgn = [-1, 1]) {
            phi_tip = center_phi_deg + sgn * (0.5 * span_deg + tail_deg - 0.4);
            rotate([0, 0, phi_tip])
                translate([r_t_out, 0, z_center - 0.05 * band_h])
                    rotate([0, 0, 45])
                        cube([3.2 * eff_rib_d, 0.36 * band_h, 0.36 * band_h], center = true);
        }
    }
}

module curved_banner_base_shell_3d(name_str, center_phi_deg) {
    m = calc_curved_banner_metrics(name_str);
    span_deg = (banner_sides == "full_360_sash") ? 182.0 : m[0];
    band_h   = m[1];
    hy       = 0.5 * band_h;
    n_arc    = 12;

    outer_arc = [
        for (i = [0 : n_arc])
            let(dz = -hy + (2.0 * hy * i / n_arc))
            [eq_band_surf_r(dz) - 0.40, dz]
    ];
    inner_arc = [
        for (i = [n_arc : -1 : 0])
            let(dz = (-hy - 1.05) + (2.0 * (hy + 1.05) * i / n_arc))
            [eq_band_surf_r(dz) - 0.68 * eff_rib_d, dz]
    ];

    rotate([0, 0, center_phi_deg - 0.5 * span_deg])
        translate([0, 0, z_center])
            rotate_extrude(angle = span_deg, $fn = 128) {
                polygon(points = concat(outer_arc, inner_arc));
            }

    if (banner_frame_style == "scroll_ribbon" && banner_sides != "full_360_sash") {
        tail_deg = min(10.0, 8.5 / max(0.7, size_scale));
        for (sgn = [-1, 1]) {
            phi_edge = center_phi_deg + sgn * 0.5 * span_deg;
            r_t_out  = eq_band_surf_r(0.0) + 0.12;
            r_t_in   = eq_band_surf_r(0.0) - 0.66 * eff_rib_d;
            rotate([0, 0, (sgn > 0) ? phi_edge - 0.4 : (phi_edge - tail_deg + 0.4)])
                translate([0, 0, z_center - 0.05 * band_h])
                    difference() {
                        rotate_extrude(angle = tail_deg, $fn = 36) {
                            polygon(points = [
                                [r_t_in,  -0.38 * band_h - 1.0],
                                [r_t_out, -0.38 * band_h],
                                [r_t_out, +0.38 * band_h],
                                [r_t_in,  +0.38 * band_h + 1.0]
                            ]);
                        }
                        rotate([0, 0, (sgn > 0) ? tail_deg : 0.0])
                            translate([r_t_out, 0, 0])
                                rotate([0, 0, 45])
                                    cube([4.0 * eff_rib_d, 0.36 * band_h, 0.36 * band_h], center = true);
                    }
        }
    }

    rail_proud = is_two_color ? (0.36 * text_relief_depth) : (0.88 * text_relief_depth);
    curved_banner_rails_band_3d(m, center_phi_deg, rail_proud, include_skirt = true);
}

module curved_banner_rails_band_3d(m, center_phi_deg, proud_ofs, include_skirt = true) {
    span_deg = (banner_sides == "full_360_sash") ? 182.0 : m[0];
    band_h   = m[1];
    rail_w   = m[7];
    hy       = 0.5 * band_h;

    r_top_surf = eq_band_surf_r(+hy) - 0.40;
    r_bot_surf = eq_band_surf_r(-hy) - 0.40;
    r_top_in   = include_skirt ? (r_top_surf - 0.62 * eff_rib_d) : (r_top_surf + 0.33 * text_relief_depth);
    r_bot_in   = include_skirt ? (r_bot_surf - 0.62 * eff_rib_d) : (r_bot_surf + 0.33 * text_relief_depth);
    r_top_out  = r_top_surf + proud_ofs;
    r_bot_out  = r_bot_surf + proud_ofs;

    dz_bot_bev = max(0.28, (r_bot_out - r_bot_in) * 0.95);
    dz_top_bev = max(0.28, (r_top_out - r_top_in) * 0.95);

    rotate([0, 0, center_phi_deg - 0.5 * span_deg])
        translate([0, 0, z_center])
            rotate_extrude(angle = span_deg, $fn = 128) {
                polygon(points = [
                    [r_bot_in,  -hy - dz_bot_bev],
                    [r_bot_out, -hy],
                    [r_bot_out, -hy + rail_w],
                    [r_bot_in,  -hy + rail_w + (include_skirt ? 0.0 : 0.22 * rail_w)]
                ]);
                polygon(points = [
                    [r_top_in,  +hy - rail_w - (include_skirt ? 0.45 * dz_top_bev : 0.32 * dz_top_bev)],
                    [r_top_out, +hy - rail_w],
                    [r_top_out, +hy],
                    [r_top_in,  +hy + 0.68 * dz_top_bev]
                ]);
            }

    if (banner_sides != "full_360_sash" && banner_frame_style != "sleek_band") {
        end_deg = (rail_w * 180.0) / (PI * R_orb);
        n_e = 10;
        e_out = [
            for (i = [0 : n_e])
                let(dz = (-hy - 0.03) + (2.0 * (hy + 0.03) * i / n_e))
                [eq_band_surf_r(dz) - 0.40 + proud_ofs + 0.03, dz]
        ];
        e_in = [
            for (i = [n_e : -1 : 0])
                let(
                    dz_lim = hy + (include_skirt ? 0.65 * dz_top_bev : 0.05),
                    dz     = -dz_lim + (2.0 * dz_lim * i / n_e),
                    r_base = eq_band_surf_r(dz) - 0.40
                )
                [include_skirt ? (r_base - 0.64 * eff_rib_d) : (r_base + 0.31 * text_relief_depth), dz]
        ];
        for (sgn = [-1, 1]) {
            phi_start = (sgn < 0)
                ? (center_phi_deg - 0.5 * span_deg - 0.06)
                : (center_phi_deg + 0.5 * span_deg - end_deg + 0.06);
            rotate([0, 0, phi_start])
                translate([0, 0, z_center])
                    rotate_extrude(angle = end_deg, $fn = 24) {
                        polygon(points = concat(e_out, e_in));
                    }
        }
    }
}

// ============================================================================
// COMPLETE SINGLE SPHERICAL ORNAMENT (SLOT 1 PRIMARY & SLOT 2 ACCENT VOLUMES)
// ============================================================================
function banner_azimuth_list(has_text) =
    (!has_text) ? [] :
    (banner_sides == "front_only") ? [-90.0] : [-90.0, +90.0];

module ornament_slot1_base_3d(item_idx, dx = 0.0, dy = 0.0) {
    name_str   = item_primary_text(item_idx);
    style_name = item_style_for_idx(item_idx);
    has_text   = (len(name_str) > 0);
    r_floor_eq = eq_band_surf_r(0.0) - 0.42;

    translate([dx, dy, 0]) {
        difference() {
            union() {
                difference() {
                    bauble_helical_cage_3d(style_name);
                    if (has_text) {
                        for (phi_c = banner_azimuth_list(has_text)) {
                            curved_banner_inlay_recess_3d(name_str, phi_c);
                        }
                    }
                }

                if (has_text) {
                    for (phi_c = banner_azimuth_list(has_text)) {
                        curved_banner_base_shell_3d(name_str, phi_c);

                        if (!is_two_color) {
                            curved_wrapped_graphics_3d(
                                name_str, phi_c, r_floor_eq,
                                -0.95, text_relief_depth, text_relief_depth
                            );
                        } else {
                            curved_wrapped_graphics_3d(
                                name_str, phi_c, r_floor_eq,
                                -0.95, 0.40 * text_relief_depth, text_relief_depth
                            );
                        }
                    }
                }
            }
            // Guarantee dead-flat Z = 0.000 closed bottom disc!
            translate([0, 0, -10.0])
                cube([3.0 * eff_diam, 3.0 * eff_diam, 20.0], center = true);
        }
    }
}

module ornament_slot2_accent_3d(item_idx, dx = 0.0, dy = 0.0) {
    if (is_two_color) {
        name_str   = item_primary_text(item_idx);
        has_text   = (len(name_str) > 0);
        r_floor_eq = eq_band_surf_r(0.0) - 0.42;

        translate([dx, dy, 0]) {
            union() {
                if (has_text) {
                    m = calc_curved_banner_metrics(name_str);
                    for (phi_c = banner_azimuth_list(has_text)) {
                        curved_wrapped_graphics_3d(
                            name_str, phi_c, r_floor_eq,
                            0.40 * text_relief_depth, text_relief_depth, text_relief_depth
                        );
                        curved_banner_rails_band_3d(
                            m, phi_c, 0.88 * text_relief_depth, include_skirt = false
                        );
                    }
                }

                if (color_mode == "two_color_royal") {
                    r_top_out  = surf_r_out(theta_top_deg);
                    r_col_rim  = r_top_out * 1.03;
                    h_col_rim  = 1.8 * size_scale;
                    r_stem_top = 0.46 * r_col_rim;
                    h_stem     = 7.8 * size_scale;
                    bauble_top_hanging_loop_3d(z_sphere_top + h_col_rim + h_stem, r_stem_top);
                }
            }
        }
    }
}

// ============================================================================
// PRINTER-AWARE PLATE PACKER & MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER
// ============================================================================
function calc_plate_placements(plate_idx) =
    let(
        n_items   = items_on_plate(plate_idx),
        start_idx = (plate_idx - 1) * max_per_plate
    )
    (n_items <= 0) ? [] :
    (n_items == 1) ? [[0.0, 0.0, start_idx]] :
    let(
        cols_used = min(max_cols, max(1, ceil(sqrt(n_items)))),
        rows_used = ceil(n_items / cols_used),
        raw_pos = [
            for (r = [0 : rows_used - 1])
                let(
                    prev_cnt = r * cols_used,
                    row_cnt  = min(cols_used, max(0, n_items - prev_cnt)),
                    x0       = -0.5 * (row_cnt - 1) * pitch_xy,
                    y0       = (0.5 * (rows_used - 1) - r) * pitch_xy
                )
                for (c = [0 : row_cnt - 1])
                    [x0 + c * pitch_xy, y0, start_idx + prev_cnt + c]
        ]
    )
    raw_pos;

module render_ornament_plate(plate_idx, x_plate_shift = 0.0) {
    placements = calc_plate_placements(plate_idx);
    if (len(placements) > 0) {
        if (export_part != "accent_only") {
            color(primary_color) {
                for (p = placements) {
                    ornament_slot1_base_3d(p[2], p[0] + x_plate_shift, p[1]);
                }
            }
        }
        if (is_two_color && export_part != "base_only") {
            color(accent_color) {
                for (p = placements) {
                    ornament_slot2_accent_3d(p[2], p[0] + x_plate_shift, p[1]);
                }
            }
        }
    }
}

module mw_plate_1() {
    render_ornament_plate(1, 0.0);
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_ornament_plate(2, 0.0);
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_ornament_plate(3, 0.0);
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_ornament_plate(4, 0.0);
    }
}

module mw_assembly_view() {
    active_plates  = max(1, ceil(total_qty / max_per_plate));
    plate_stride_x = bed_safe_x + 30.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    if (export_part != "accent_only") {
        color(primary_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    ornament_slot1_base_3d(p[2], p[0] + x_sh, p[1]);
                }
            }
        }
    }
    if (is_two_color && export_part != "base_only") {
        color(accent_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    ornament_slot2_accent_3d(p[2], p[0] + x_sh, p[1]);
                }
            }
        }
    }
}

if (cli_preview) {
    mw_assembly_view();
}
