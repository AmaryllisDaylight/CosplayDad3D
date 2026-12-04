// ============================================================================
// CosplayDad3D — Parametric Filigree Snowflake & Ornament Studio (.SCAD)
// Built for MakerWorld Parametric Model Maker (PMM v0.10.0+ & Manifold Engine)
// Author: @CosplayDad3D
//
// FEATURES BORROWED & UPGRADED FROM COSPLAYDAD3D STUDIO SUITE:
//   1. True Victorian Scrollwork + Nordic Ice Crystal Procedural Engine:
//      Combines smooth Archimedean C-scrolls, S-scrolls, and Heart-Lyre arches
//      with 60-deg crystalline dendrite chevrons, hollow diamond facets, and
//      kaleidoscope cathedral bridges — matching heirloom laser-cut snowflakes.
//   2. "Unique Seed Pack" OR "Custom Sculptor" Modes:
//      Generate an entire build plate where NO TWO SNOWFLAKES ARE ALIKE from a
//      single Seed number, or hand-pick all 6 radial zones + optional Center
//      Year / Monogram ("2026", "JOY", family initial).
//   3. Built-in Christmas Tree Ornament Ring Options:
//      Add a reinforced hanging eyelet right on the tip of one point (default),
//      tucked on the upper valley shoulder, dual top+bottom for hanging window
//      garlands, or turn it off for flat table scatter / window clings.
//   4. Smart Printer Compensation & Honeycomb Multi-Plate Auto-Plating:
//      Auto-fits Bambu A1 Mini (180x180), Standard (220x220), X1C/P1S/P2S/A1
//      (256x256), H2D/H2S (300x320 / 340x320), or Custom beds; enforces nozzle
//      wall-width minimums so thin filigree never drops out in the slicer; and
//      nests snowflakes in a hexagonal honeycomb across Plates 1–4 (`mw_plate_1`
//      .. `mw_plate_4` + `mw_assembly_view`).
// ============================================================================

/* [1. Generation Mode, Batch & Printer Bed] */

// Generate a variety pack of unique snowflakes from a Seed, or customize one exact design
generation_mode = "seed_pack"; // [seed_pack:Unique Seed Pack (Every Snowflake Different!), custom_design:Custom Sculptor (Use Zone Controls in Tab 4)]

// Artistic style family when Generation Mode = Unique Seed Pack
style_family = "mixed_heirloom"; // [mixed_heirloom:Mixed Heirloom (Victorian Filigree + Ice Crystal), victorian_scroll:Victorian Scrollwork & Heart Lyres, nordic_crystal:Nordic Crystalline Dendrites & Diamonds, cathedral_lace:Cathedral Geometric Star Lace, bold_chunky:Kid-Safe Bold & Sturdy Ornaments]

// Master Seed number (change this to generate an all-new set of snowflakes!)
random_seed = 2026; // [1:1:99999]

// Number of snowflakes to generate (ignored if Fill Plate 1 to Max Capacity is checked)
quantity = 5; // [1:1:36]

// Automatically pack Plate 1 to maximum safe capacity for your selected printer bed
fill_single_plate = false;

// Select your 3D printer build plate so batch grids, margins, and max diameter auto-fit
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180 x 180 mm), 220x220:Standard 220 x 220 mm Bed, 256x228:Bambu X1C / P1S Cutter-Safe (256 x 228 mm), 256x256:Bambu A1 / P2S / P1S / X1C Full (256 x 256 mm), 300x320:Bambu H2D / H2C Dual Nozzle (300 x 320 mm), 340x320:Bambu H2S / H2D Large Bed (340 x 320 mm), custom:Custom Bed Size (X x Y mm)]

// Custom Bed X width in mm (used when Printer Bed Size = Custom)
custom_bed_x = 256.0; // [80:1:500]

// Custom Bed Y depth in mm (used when Printer Bed Size = Custom)
custom_bed_y = 256.0; // [80:1:500]

// Safe keep-out margin inside build plate edges (mm)
bed_margin = 5.0; // [2.0:0.5:20.0]

// Plate packing layout (Hex Honeycomb tucks 6-point snowflakes into valleys to fit more per plate!)
plate_packing_mode = "hex_nest"; // [hex_nest:Hexagon Honeycomb Nesting (Fits Most Per Plate), grid:Aligned Grid (Rows x Columns)]

// Minimum edge-to-edge clearance between snowflakes on the build plate (mm)
batch_spacing = 4.0; // [2.0:0.5:15.0]

/* [2. Snowflake Size & Ornament Hanging Ring] */

// Point-to-point snowflake diameter (mm; auto-clamped if larger than your selected printer bed)
snowflake_diameter = 85.0; // [38.0:1.0:290.0]

// Total snowflake thickness (mm; 2.0 mm = 10 crisp layers at 0.20 mm layer height)
thickness = 2.0; // [1.0:0.2:5.0]

// Christmas tree ornament ring placement
ring_style = "tip_point"; // [tip_point:Small Ring on One Point Tip (Classic Tree Ornament), valley_collar:Side Shoulder Ring (Tucked Beside Top Point), dual_garland:Dual Rings Top & Bottom (Hanging Garland / Chandelier), none:No Ring (Pure Symmetrical Snowflake)]

// Inner hole diameter of the ornament hanging ring (mm; 3.6 mm fits tree hooks, twine & 3mm ribbon)
ring_inner_diameter = 3.6; // [2.0:0.2:8.0]

// Wall width around the ornament ring hole (mm; auto-clamped to nozzle minimum wall floor)
ring_wall_width = 1.55; // [1.10:0.05:3.00]

/* [3. Nozzle & Slicer Compensation + AMS Color] */

// Your printer nozzle diameter (enforces minimum printable filigree width so scrolls never vanish!)
nozzle_diameter = 0.40; // [0.20:0.20 mm Fine Detail Nozzle, 0.40:0.40 mm Standard Nozzle, 0.60:0.60 mm High-Flow / Glitter Nozzle, 0.80:0.80 mm Extra-Wide Nozzle]

// Base filigree & branch stroke width before nozzle floor clamping (mm at 85 mm reference scale)
stroke_width = 1.55; // [1.00:0.05:3.20]

// Scale stroke width proportionally when resizing Snowflake Diameter up or down (keeps nozzle floor safe!)
scale_stroke_with_size = true;

// Minimum perimeter wall lines enforced on all filigree strokes (3 walls x 0.4mm = 1.20 mm floor)
min_wall_lines = 3; // [2:1:5]

// XY contour size compensation (mm; positive thickens all struts/scrolls for delicate silk filaments)
xy_compensation = 0.00; // [-0.20:0.02:0.35]

// Organic junction fillet radius where scrolls & branches join the arms (mm; adds strength & laser-cut look)
junction_fillet = 0.28; // [0.00:0.04:0.70]

// Single-color flat print (fastest, textured PEI face) OR 2-color raised crystalline frost ridge
color_mode = "single_color"; // [single_color:1-Color Classic Flat Ornament, two_color_crest:2-Color Raised Frost Crest (AMS or Layer Pause)]

// Primary snowflake color (AMS Slot 1 — e.g. Crisp White or Ice Blue)
primary_color = "#F4F7FB"; // color

// Raised frost-crest / monogram accent color (AMS Slot 2 — used in 2-Color mode)
accent_color = "#7CC4F8"; // color

// Height of the raised 2-color frost ridge above the base layer (mm; only used in 2-Color mode)
crest_relief_height = 0.60; // [0.40:0.10:1.40]

/* [4. Custom Sculptor Zones (Used in Custom Sculptor Mode)] */

// Number of symmetrical crystal arms (6 = classic real ice crystal)
arm_count = 6; // [5:5-Point Frost Blossom, 6:6-Point Classic Ice Crystal, 8:8-Point Nordic Star, 12:12-Point Cathedral Rose]

// Zone 1 — Center Hub / Core Medallion style
custom_hub_style = 2; // [0:Solid Star Core, 1:Open Hexagonal Crystal Window, 2:Interlaced Star-of-Ice Hexagram, 3:Filigree Heart-Scroll Medallion, 4:Double Frost Halo + Spokes]

// Zone 2 — Primary Radial Arm Spine style
custom_spine_style = 0; // [0:Crisp Tapered Crystal Spine, 1:Split Hollow Lancet Spine, 2:Beaded Royal Scepter Spine]

// Zone 3 — Inner / Mid Bridging Web between arms
custom_web_style = 2; // [0:Open Airy Dendrite (No Mid Web), 1:Star Lattice Struts, 2:Nested Valley Kite Diamonds, 3:Scalloped Gothic Petal Arch, 4:Circular Filigree Halo Ring]

// Zone 4 — Inner & Mid Victorian Scrollwork (`r = 0.28R .. 0.62R`)
custom_inner_scroll = 1; // [0:None (Pure Straight Crystal), 1:Heart-Lyre Kissing Scrolls, 2:Outward C-Curl Scrolls, 3:Inward Fountain Scrolls, 4:Double S-Curve Filigree]

// Zone 5 — Outer Scrollwork & Dendrite Chevrons (`r = 0.56R .. 0.88R`)
custom_outer_motif = 3; // [0:Classic 60-Deg Triple Dendrite Chevrons, 1:Feathered Pine-Fern Barbs, 2:Wide Royal Lyre Scrolls, 3:Hybrid Scroll + Crystal Chevrons, 4:Diamond Wing Lattice]

// Zone 6 — Outer Arm Point Finial (`r = 0.84R .. 1.00R`)
custom_tip_style = 1; // [0:Spear / Trident Crystal Tip, 1:Hollow Diamond Kite Finial, 2:Fleur-de-Lis Crown Petal, 3:Split Swallowtail Fork, 4:Starburst Crosslet Finial]

// Optional Center Plaque Text / Year (e.g. "2026", "JOY", "M" — leave blank for open filigree center!)
center_text = "";

// Font for optional Center Plaque Text
center_font = "Liberation Sans:style=Bold"; // font

/* [Hidden] */

eps = 0.02;
// Local CLI preview flag (`openscad -D cli_preview=true`); stays false on MakerWorld PMM so plates never double-render!
cli_preview = false;
// Optional CLI single-item seed index override (`-D single_index_override=0`)
single_index_override = -1;

// --- Bed Safe Envelope Lookup ---
function raw_bed_dims(preset, cx, cy) =
    (preset == "180x180") ? [180.0, 180.0] :
    (preset == "220x220") ? [220.0, 220.0] :
    (preset == "256x228") ? [256.0, 228.0] :
    (preset == "256x256") ? [256.0, 256.0] :
    (preset == "300x320") ? [300.0, 320.0] :
    (preset == "340x320") ? [340.0, 320.0] : [cx, cy];

bed_xy = raw_bed_dims(printer_bed_size, custom_bed_x, custom_bed_y);
// Reserve extra Y margin when 2-color AMS prime tower is active
ams_tower_reserve_y = (color_mode == "two_color_crest") ? 14.0 : 0.0;
bed_safe_x = max(50.0, bed_xy[0] - 2.0 * bed_margin);
bed_safe_y = max(50.0, bed_xy[1] - 2.0 * bed_margin - ams_tower_reserve_y);

// --- Nozzle & Wall Compensation ---
eff_nozzle = nozzle_diameter;
min_printable_w = max(0.80, eff_nozzle * min_wall_lines);

// Ring outer overhang calculation before clamping diameter to bed
eff_ring_wall = max(min_printable_w, ring_wall_width + xy_compensation);
eff_ring_id   = max(1.8, ring_inner_diameter - xy_compensation);
eff_ring_od   = eff_ring_id + 2.0 * eff_ring_wall;

ring_top_extra =
    (ring_style == "tip_point" || ring_style == "dual_garland")
        ? (eff_ring_od - 0.85 * eff_ring_wall)
        : ((ring_style == "valley_collar") ? max(0.0, 0.30 * eff_ring_od) : 0.0);
ring_bot_extra = (ring_style == "dual_garland") ? ring_top_extra : 0.0;

// Clamp snowflake diameter so even 1 giant centerpiece + ornament ring fits inside the selected printer bed!
max_diam_for_bed = min(bed_safe_x - 1.0, bed_safe_y - ring_top_extra - ring_bot_extra - 1.0);
eff_diam = max(36.0, min(snowflake_diameter, max_diam_for_bed));
R_flake = 0.5 * eff_diam;

// Effective arm count (Seed Pack defaults to 6-fold true ice symmetry so honeycomb nesting packs tightly; Custom uses arm_count)
eff_arms_pack = (generation_mode == "custom_design") ? arm_count : 6;

// Effective stroke width scaled smoothly with diameter & clamped >= nozzle wall floor
scaled_raw_stroke = scale_stroke_with_size
    ? (stroke_width * pow(eff_diam / 85.0, 0.72))
    : stroke_width;
style_stroke_mult =
    (generation_mode == "seed_pack" && style_family == "bold_chunky") ? 1.28 :
    (generation_mode == "seed_pack" && style_family == "cathedral_lace") ? 0.94 : 1.00;
W_base = max(min_printable_w, scaled_raw_stroke * style_stroke_mult + xy_compensation);
W_fine = max(min_printable_w, 0.84 * W_base);
W_spine = max(min_printable_w + 0.15, 1.12 * W_base);

// Clamped junction fillet radius
eff_fillet = min(junction_fillet, 0.36 * W_fine);

// --- Exact Snowflake Bounding Box & Honeycomb / Grid Multi-Plate Packing ---
// For 6-arm snowflakes with Arm 0 at +Y (90 deg) and Arm 3 at -Y (-90 deg), X width is 2*R*sin(60) = 0.866025 * D!
x_envelope_ratio =
    (eff_arms_pack == 6) ? (2.0 * sin(60.0)) :
    (eff_arms_pack == 5) ? (2.0 * sin(72.0)) : 2.0;

flake_bbox_x = max(
    R_flake * x_envelope_ratio + 2.2 * W_spine,
    (ring_style == "valley_collar") ? (R_flake * x_envelope_ratio + 0.65 * eff_ring_od) : 0.0
);
flake_ymin = -R_flake - ring_bot_extra - 0.5 * W_spine;
flake_ymax = +R_flake + ring_top_extra + 0.5 * W_spine;
flake_bbox_y = flake_ymax - flake_ymin;
// Shift individual snowflake center slightly by -0.5*(ring_top_extra - ring_bot_extra) when centering in its cell
flake_cell_y_shift = -0.5 * (ring_top_extra - ring_bot_extra);

use_hex_raw = (plate_packing_mode == "hex_nest") && (eff_arms_pack == 6);

pitch_x = flake_bbox_x + batch_spacing;
hex_pitch_y  = 0.835 * flake_bbox_y + batch_spacing;
grid_pitch_y = flake_bbox_y + batch_spacing;

max_cols_even = max(1, floor((bed_safe_x + batch_spacing) / pitch_x));
odd_row_same_cols_fits = ((max_cols_even * pitch_x - batch_spacing + 0.5 * pitch_x) <= bed_safe_x + 0.01);
hex_cols_odd = odd_row_same_cols_fits ? max_cols_even : max(1, max_cols_even - 1);

hex_rows_bed  = max(1, floor((bed_safe_y - flake_bbox_y) / hex_pitch_y) + 1);
grid_rows_bed = max(1, floor((bed_safe_y - flake_bbox_y) / grid_pitch_y) + 1);

function hex_cap_calc(n_rows) =
    (n_rows <= 0) ? 0 :
    [ for (r = [0 : n_rows - 1]) ((r % 2 == 1) ? hex_cols_odd : max_cols_even) ] * [ for (r = [0 : n_rows - 1]) 1 ];

hex_plate_cap  = max(1, hex_cap_calc(hex_rows_bed));
grid_plate_cap = max(1, max_cols_even * grid_rows_bed);

// Smart layout resolver: use Hex Honeycomb when it packs >= Grid (and doesn't needlessly split a batch that fits on 1 Grid plate!)
use_hex_pack = use_hex_raw && (
    fill_single_plate
        ? (hex_plate_cap >= grid_plate_cap)
        : !((quantity <= grid_plate_cap) && (quantity > hex_plate_cap))
);

pitch_y = use_hex_pack ? hex_pitch_y : grid_pitch_y;
max_cols_odd = use_hex_pack ? hex_cols_odd : max_cols_even;
max_rows_bed = use_hex_pack ? hex_rows_bed : grid_rows_bed;

function row_capacity(r) = ((r % 2 == 1) && use_hex_pack) ? max_cols_odd : max_cols_even;
function cumulative_capacity(n_rows) =
    (n_rows <= 0) ? 0 :
    [ for (r = [0 : n_rows - 1]) row_capacity(r) ] * [ for (r = [0 : n_rows - 1]) 1 ];

max_per_plate = max(1, cumulative_capacity(max_rows_bed));
requested_qty = fill_single_plate ? max_per_plate : quantity;
total_qty = max(1, min(requested_qty, 4 * max_per_plate));

// Adaptive curve resolution so single heroes are silky smooth and 24-piece plates compile in <3 seconds!
$fn = (total_qty > 12) ? 28 : ((total_qty > 4) ? 36 : 48);

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

// ============================================================================
// DETERMINISTIC PSEUDO-RANDOM DNA GENERATOR (No Two Snowflakes Alike!)
// ============================================================================
// Pure integer-safe trigonometric/linear-congruential hash returning [0.0 .. 1.0)
function hash01(seed_val, idx, salt) =
    let(
        h1 = ((seed_val * 1103 + idx * 7919 + salt * 3571 + 12345) % 104729),
        s  = abs(sin(h1 * 12.9898 + salt * 78.233 + idx * 43.121) * 43758.5453)
    )
    s - floor(s);

function pick_int(seed_val, idx, salt, lo, hi) =
    lo + floor(hash01(seed_val, idx, salt) * (hi - lo + 0.9999));

function pick_from(seed_val, idx, salt, arr) =
    arr[pick_int(seed_val, idx, salt, 0, len(arr) - 1)];

function pick_range(seed_val, idx, salt, lo, hi) =
    lo + hash01(seed_val, idx, salt) * (hi - lo);

// Returns a 14-parameter DNA vector describing Snowflake #idx:
//   [0] hub_style       (0..4)
//   [1] spine_style     (0..2)
//   [2] web_style       (0..4)
//   [3] inner_scroll    (0..4)
//   [4] outer_motif     (0..4)
//   [5] tip_style       (0..4)
//   [6] hub_ratio       (0.16 .. 0.25)
//   [7] web_ratio       (0.34 .. 0.50)
//   [8] scroll1_r_ratio (0.28 .. 0.44)
//   [9] scroll1_scale   (0.82 .. 1.18)
//  [10] outer_r_ratio   (0.56 .. 0.70)
//  [11] chevron_angle   (50 .. 66 deg)
//  [12] accent_dots     (0 or 1: subtle frost pearl buds at scroll/valley junctions)
//  [13] extra_sub_barbs (0 or 1: secondary crystal twigs)
function snowflake_dna(idx) =
    (generation_mode == "custom_design") ? [
        custom_hub_style,
        custom_spine_style,
        custom_web_style,
        custom_inner_scroll,
        custom_outer_motif,
        custom_tip_style,
        0.20,
        0.42,
        0.35,
        1.00,
        0.62,
        60.0,
        1,
        1
    ] :
    (style_family == "victorian_scroll") ? [
        pick_from(random_seed, idx, 1, [2, 3, 4, 1]),
        pick_from(random_seed, idx, 2, [0, 2, 1]),
        pick_from(random_seed, idx, 3, [3, 4, 2, 1]),
        pick_from(random_seed, idx, 4, [1, 2, 3, 4]),
        pick_from(random_seed, idx, 5, [2, 3, 4]),
        pick_from(random_seed, idx, 6, [1, 2, 3, 0]),
        pick_range(random_seed, idx, 7, 0.18, 0.24),
        pick_range(random_seed, idx, 8, 0.36, 0.48),
        pick_range(random_seed, idx, 9, 0.30, 0.42),
        pick_range(random_seed, idx, 10, 0.90, 1.16),
        pick_range(random_seed, idx, 11, 0.56, 0.66),
        pick_range(random_seed, idx, 12, 54.0, 64.0),
        pick_int(random_seed, idx, 13, 0, 1),
        pick_int(random_seed, idx, 14, 0, 1)
    ] :
    (style_family == "nordic_crystal") ? [
        pick_from(random_seed, idx, 1, [0, 1, 2, 4]),
        pick_from(random_seed, idx, 2, [0, 1]),
        pick_from(random_seed, idx, 3, [0, 1, 2]),
        pick_from(random_seed, idx, 4, [0, 1, 2]),
        pick_from(random_seed, idx, 5, [0, 1, 3, 4]),
        pick_from(random_seed, idx, 6, [0, 1, 3, 4]),
        pick_range(random_seed, idx, 7, 0.16, 0.23),
        pick_range(random_seed, idx, 8, 0.35, 0.48),
        pick_range(random_seed, idx, 9, 0.32, 0.43),
        pick_range(random_seed, idx, 10, 0.85, 1.05),
        pick_range(random_seed, idx, 11, 0.58, 0.68),
        pick_range(random_seed, idx, 12, 56.0, 64.0),
        pick_int(random_seed, idx, 13, 0, 1),
        1
    ] :
    (style_family == "cathedral_lace") ? [
        pick_from(random_seed, idx, 1, [1, 2, 3, 4]),
        pick_from(random_seed, idx, 2, [1, 0, 2]),
        pick_from(random_seed, idx, 3, [1, 2, 3, 4]),
        pick_from(random_seed, idx, 4, [1, 4, 3]),
        pick_from(random_seed, idx, 5, [2, 3, 4]),
        pick_from(random_seed, idx, 6, [1, 2, 4]),
        pick_range(random_seed, idx, 7, 0.19, 0.25),
        pick_range(random_seed, idx, 8, 0.38, 0.50),
        pick_range(random_seed, idx, 9, 0.31, 0.42),
        pick_range(random_seed, idx, 10, 0.92, 1.15),
        pick_range(random_seed, idx, 11, 0.56, 0.66),
        pick_range(random_seed, idx, 12, 55.0, 63.0),
        1,
        pick_int(random_seed, idx, 14, 0, 1)
    ] :
    (style_family == "bold_chunky") ? [
        pick_from(random_seed, idx, 1, [0, 1, 4]),
        0,
        pick_from(random_seed, idx, 3, [1, 2, 4]),
        pick_from(random_seed, idx, 4, [0, 1, 2]),
        pick_from(random_seed, idx, 5, [0, 3, 4]),
        pick_from(random_seed, idx, 6, [0, 1, 2]),
        pick_range(random_seed, idx, 7, 0.18, 0.23),
        pick_range(random_seed, idx, 8, 0.38, 0.46),
        pick_range(random_seed, idx, 9, 0.33, 0.40),
        pick_range(random_seed, idx, 10, 0.88, 1.05),
        pick_range(random_seed, idx, 11, 0.58, 0.66),
        60.0,
        0,
        0
    ] :
    // Default: "mixed_heirloom" — Rich gallery mix matching all 27 reference snowflakes!
    [
        pick_int(random_seed, idx, 1, 0, 4),
        pick_int(random_seed, idx, 2, 0, 2),
        pick_from(random_seed, idx, 3, [1, 2, 2, 3, 4, 0]),
        pick_from(random_seed, idx, 4, [1, 1, 2, 3, 4]),
        pick_from(random_seed, idx, 5, [0, 1, 2, 3, 3, 4]),
        pick_int(random_seed, idx, 6, 0, 4),
        pick_range(random_seed, idx, 7, 0.17, 0.24),
        pick_range(random_seed, idx, 8, 0.35, 0.49),
        pick_range(random_seed, idx, 9, 0.29, 0.43),
        pick_range(random_seed, idx, 10, 0.88, 1.15),
        pick_range(random_seed, idx, 11, 0.56, 0.68),
        pick_range(random_seed, idx, 12, 54.0, 65.0),
        pick_int(random_seed, idx, 13, 0, 1),
        pick_int(random_seed, idx, 14, 0, 1)
    ];

// ============================================================================
// FAST 2D GEOMETRIC & VICTORIAN SCROLLWORK PRIMITIVES (ZERO 3D HULL LOOPS!)
// ============================================================================

function vec_len(v) = sqrt(v[0] * v[0] + v[1] * v[1]);
function vec_unit(v) = let(L = vec_len(v)) (L > 1e-6) ? [v[0] / L, v[1] / L] : [1.0, 0.0];
function rot2d(p, ang) = [p[0] * cos(ang) - p[1] * sin(ang), p[0] * sin(ang) + p[1] * cos(ang)];
function polar_xy(r, ang_from_y) = [r * sin(ang_from_y), r * cos(ang_from_y)];
function reverse_list(L) = [ for (i = [len(L) - 1 : -1 : 0]) L[i] ];

// Crisp rounded-cap 2D strut between p1 and p2 with optional start/end widths (tapered or uniform)
module strut_2d(p1, p2, w1, w2 = -1) {
    wb = (w2 < 0) ? w1 : w2;
    dx = p2[0] - p1[0];
    dy = p2[1] - p1[1];
    L = sqrt(dx * dx + dy * dy);
    if (L > 0.02) {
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

// Pointed crystal lance / spear tip (sharp outer apex, rounded root)
module spear_strut_2d(p_root, p_tip, w_root, w_tip_min = 0.45) {
    wt = max(w_tip_min, 0.32 * w_root);
    strut_2d(p_root, p_tip, w_root, wt);
}

// Closed polygon ribbon from a centerline point list `pts` and half-widths `hws` (100x faster than hull loops!)
module polyline_ribbon_2d(pts, hws, end_bead_d = 0) {
    n = len(pts);
    if (n >= 2) {
        tangents = [
            for (i = [0 : n - 1])
                (i == 0)     ? vec_unit([pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]]) :
                (i == n - 1) ? vec_unit([pts[n - 1][0] - pts[n - 2][0], pts[n - 1][1] - pts[n - 2][1]]) :
                               vec_unit([pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]])
        ];
        normals = [ for (t = tangents) [-t[1], t[0]] ];
        left_side  = [ for (i = [0 : n - 1]) [pts[i][0] + hws[i] * normals[i][0], pts[i][1] + hws[i] * normals[i][1]] ];
        right_side = [ for (i = [0 : n - 1]) [pts[i][0] - hws[i] * normals[i][0], pts[i][1] - hws[i] * normals[i][1]] ];

        polygon(points = concat(left_side, reverse_list(right_side)));
        translate(pts[0]) circle(r = hws[0], $fn = 16);
        translate(pts[n - 1]) circle(r = max(hws[n - 1], 0.5 * end_bead_d), $fn = 18);
    }
}

// True Cubic Bezier + Archimedean Spiral Scroll!
// Starts anchored directly on `p_start` (on the radial spine!), sweeps gracefully through `p_ctrl1`, `p_ctrl2`
// to `p_entry`, then coils smoothly inward around `coil_center` for `coil_turns` revolutions!
function bezier3(p0, p1, p2, p3, t) =
    let(u = 1.0 - t)
    [
        u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
        u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]
    ];

module victorian_scroll_2d(
    p_root,
    launch_deg,      // Launch angle clockwise from +Y spine (deg)
    stem_len,        // Length of sweeping stem before spiral entry
    coil_r_start,    // Outer radius of the spiral curl
    coil_r_end,      // Inner radius at spiral eye (clamped so coil gap stays open!)
    coil_turns,      // Number of turns (e.g. 1.15 .. 1.45)
    curl_dir,        // +1 = curls clockwise (down/inward), -1 = curls counter-clockwise (up/inward)
    w_start,
    w_end
) {
    // Guarantee >= 1.15 mm clear open air channel inside every spiral turn so curls NEVER fuse into solid commas!
    min_air_gap  = max(1.15, 2.6 * eff_nozzle);
    safe_r_end   = max(coil_r_end, 0.5 * w_end + 0.55 * min_air_gap);
    radial_pitch = 0.52 * w_start + 0.52 * w_end + min_air_gap;
    safe_r_start = max(coil_r_start, safe_r_end + coil_turns * radial_pitch);

    dir_v = [sin(launch_deg), cos(launch_deg)];
    nrm_v = [curl_dir * cos(launch_deg), -curl_dir * sin(launch_deg)];

    // Spiral center sits offset by `safe_r_start` perpendicular to the stem tangent at `p_entry`
    p_entry = [p_root[0] + stem_len * dir_v[0], p_root[1] + stem_len * dir_v[1]];
    c_center = [p_entry[0] + safe_r_start * nrm_v[0], p_entry[1] + safe_r_start * nrm_v[1]];

    // Angle from `c_center` to `p_entry`
    ang0 = atan2(p_entry[1] - c_center[1], p_entry[0] - c_center[0]);
    total_deg = 360.0 * coil_turns;

    n_stem = 10;
    n_coil = 24;

    p_c1 = [p_root[0] + 0.36 * stem_len * sin(launch_deg * 0.78), p_root[1] + 0.36 * stem_len * cos(launch_deg * 0.78)];
    p_c2 = [p_entry[0] - 0.32 * stem_len * dir_v[0], p_entry[1] - 0.32 * stem_len * dir_v[1]];

    stem_pts = [ for (i = [0 : n_stem - 1]) bezier3(p_root, p_c1, p_c2, p_entry, i / n_stem) ];
    coil_pts = [
        for (j = [0 : n_coil])
            let(
                u = j / n_coil,
                r_now = safe_r_start + (safe_r_end - safe_r_start) * pow(u, 0.88),
                a_now = ang0 - curl_dir * u * total_deg
            )
            [c_center[0] + r_now * cos(a_now), c_center[1] + r_now * sin(a_now)]
    ];

    all_pts = concat(stem_pts, coil_pts);
    n_tot = len(all_pts);
    all_hws = [
        for (k = [0 : n_tot - 1])
            0.5 * (w_start + (w_end - w_start) * (k / max(1, n_tot - 1)))
    ];

    polyline_ribbon_2d(all_pts, all_hws, end_bead_d = 1.22 * w_end);
}

// Hollow Diamond / Kite Facet Frame centered or spanning 4 vertices
module hollow_kite_2d(p_bot, p_right, p_top, p_left, w_frame) {
    strut_2d(p_bot,   p_right, w_frame);
    strut_2d(p_right, p_top,   w_frame);
    strut_2d(p_top,   p_left,  w_frame);
    strut_2d(p_left,  p_bot,   w_frame);
}

// Mirror across the primary +Y spine (`x -> -x`) AND rotate around all `n_arms` crystal axes!
module dihedral_symmetry_2d(n_arms) {
    step_deg = 360.0 / n_arms;
    for (k = [0 : n_arms - 1]) {
        rotate([0, 0, k * step_deg]) {
            children();
            mirror([1, 0, 0]) children();
        }
    }
}

// ============================================================================
// 6-ZONE PROCEDURAL SNOWFLAKE HALF-SECTOR & CORE MODULES
// ============================================================================

// --- ZONE 1: Center Hub / Core Rosette (100% Open Airy Lace — Never Clogged!) ---
module zone1_center_hub_2d(n_arms, R, dna, w_b, w_f) {
    hub_style = dna[0];
    r_hub = R * dna[6];
    half_ang = 180.0 / n_arms;

    if (hub_style == 0) {
        // 0: Crisp Faceted Star Hub + Valley Spokes (`obj_10`, `obj_25`)
        r_star = 0.72 * r_hub;
        r_val  = 0.34 * r_hub;
        pts = [
            for (i = [0 : 2 * n_arms - 1])
                polar_xy((i % 2 == 0) ? r_star : r_val, i * half_ang)
        ];
        polygon(points = pts);
        dihedral_symmetry_2d(n_arms) {
            spear_strut_2d([0, 0], polar_xy(1.06 * r_hub, half_ang), w_f, 0.65 * w_f);
        }
    } else if (hub_style == 1) {
        // 1: Open Hexagonal / Polygonal Crystal Window (`obj_5_Body14` signature look!)
        r_ring = 0.78 * r_hub;
        dihedral_symmetry_2d(n_arms) {
            strut_2d(polar_xy(r_ring, 0), polar_xy(r_ring, half_ang), w_b);
            strut_2d(polar_xy(r_hub * 1.12, 0), polar_xy(r_hub * 1.04, half_ang), w_f);
        }
    } else if (hub_style == 2) {
        // 2: Interlaced Star-of-Ice Hexagram (`{N/2}` crystal star lattice — `obj_1`, `obj_16`!)
        r_inner_v = 0.46 * r_hub;
        dihedral_symmetry_2d(n_arms) {
            strut_2d([0, 0], [0, r_hub], w_b);
            strut_2d([0, r_hub * 1.05], polar_xy(r_inner_v, half_ang), w_f);
            strut_2d([0, 0.56 * r_hub], polar_xy(0.92 * r_hub, half_ang), w_f);
        }
    } else if (hub_style == 3) {
        // 3: Open Scalloped Petal Rosette Ring (`obj_6_Body15` airy floral center!)
        r_med = 1.22 * r_hub;
        difference() {
            circle(r = r_med + 0.5 * w_b, $fn = 56);
            circle(r = max(0.5, r_med - 0.5 * w_b), $fn = 56);
        }
        // Open center jewel ring + petal arches inside the medallion
        r_eye = max(1.6 * w_b, 0.34 * r_med);
        difference() {
            circle(r = r_eye + 0.45 * w_f, $fn = 36);
            circle(r = max(0.5, r_eye - 0.45 * w_f), $fn = 36);
        }
        dihedral_symmetry_2d(n_arms) {
            strut_2d([0, r_eye], [0, r_med], w_f);
            // Sweeping open petal arch from arm to valley inside the medallion ring
            p0 = [0, r_eye + 0.14 * r_med];
            p1 = polar_xy(0.76 * r_med, half_ang * 0.48);
            p2 = polar_xy(0.94 * r_med, half_ang * 0.85);
            p3 = polar_xy(0.74 * r_med, half_ang);
            pts = [ for (i = [0 : 10]) bezier3(p0, p1, p2, p3, i / 10) ];
            hws = [ for (i = [0 : 10]) 0.46 * w_f ];
            polyline_ribbon_2d(pts, hws);
        }
    } else {
        // 4: Double Concentric Frost Halo + Open Diamond Spokes
        r1 = 0.56 * r_hub;
        r2 = 1.08 * r_hub;
        difference() {
            circle(r = r1 + 0.5 * w_f, $fn = 40);
            circle(r = max(0.4, r1 - 0.5 * w_f), $fn = 40);
        }
        difference() {
            circle(r = r2 + 0.5 * w_b, $fn = 48);
            circle(r = max(0.6, r2 - 0.5 * w_b), $fn = 48);
        }
        dihedral_symmetry_2d(n_arms) {
            strut_2d([0, r1], [0, r2], w_b);
            strut_2d(polar_xy(r1, half_ang), polar_xy(r2, half_ang), w_f);
        }
    }
}

// --- ZONE 2: Primary Radial Spine (`r_start .. r_end`) ---
module zone2_half_spine_2d(R, dna, w_sp, w_f) {
    hub_style   = dna[0];
    spine_style = dna[1];
    r_hub = R * dna[6];
    // Open-center hubs (`1`, `3`, `4`) keep their central crystal eye open unless center_text is active!
    r_start =
        (len(center_text) > 0) ? 0.0 :
        (hub_style == 1) ? (0.76 * r_hub) :
        (hub_style == 3) ? (1.22 * r_hub * 0.34) :
        (hub_style == 4) ? (0.56 * r_hub) : 0.0;
    r_end = R * 0.90;

    if (spine_style == 1 && R >= 32.0) {
        // 1: Split Hollow Lancet Spine (`obj_21_Body3` cathedral slit!)
        r_split_lo = max(r_start + 2.5, R * 0.24);
        r_split_hi = R * 0.58;
        half_gap = max(0.65 * w_f, R * 0.034);
        strut_2d([0, r_start], [0, r_split_lo], w_sp);
        strut_2d([0, r_split_lo], [half_gap, 0.5 * (r_split_lo + r_split_hi)], 0.86 * w_sp);
        strut_2d([half_gap, 0.5 * (r_split_lo + r_split_hi)], [0, r_split_hi], 0.86 * w_sp);
        strut_2d([0, r_split_hi], [0, r_end], w_sp, 0.84 * w_sp);
    } else if (spine_style == 2) {
        // 2: Faceted Diamond-Node Spine
        strut_2d([0, r_start], [0, r_end], w_sp, 0.84 * w_sp);
        for (u = [0.34, 0.56]) {
            translate([0, R * u])
                rotate([0, 0, 45])
                    square([1.45 * w_sp, 1.45 * w_sp], center = true);
        }
    } else {
        // 0: Crisp Tapered Crystal Spine
        strut_2d([0, r_start], [0, r_end], w_sp, 0.84 * w_sp);
    }
}

// --- ZONE 3: Inner / Mid Bridging Web (`r = 0.22R .. 0.54R` across `half_ang` valley) ---
module zone3_half_web_2d(n_arms, R, dna, w_b, w_f) {
    web_style = dna[2];
    r_hub = R * dna[6];
    r_web = R * dna[7];
    half_ang = 180.0 / n_arms;

    if (web_style == 1) {
        // 1: Star Lattice Struts (crisp crystalline star web meeting at valley bisector)
        p_valley_lo = polar_xy(0.68 * r_web, half_ang);
        p_valley_hi = polar_xy(0.96 * r_web, half_ang);
        strut_2d([0, r_web], p_valley_lo, w_b);
        strut_2d([0, 0.64 * r_web], p_valley_hi, w_f);
        if (dna[12] == 1) {
            translate(p_valley_hi) circle(d = 1.55 * w_f, $fn = 18);
        }
    } else if (web_style == 2) {
        // 2: Nested Valley Kite Diamonds (`obj_5_Body14` & `obj_16` signature gem facets!)
        p_bot   = polar_xy(max(r_hub * 0.92, 0.50 * r_web), half_ang);
        p_top   = polar_xy(1.12 * r_web, half_ang);
        // Side corner sits right on the primary +Y spine (`x = 0`) -> 100% fused between adjacent arms!
        p_spine = [0, 0.80 * r_web];
        strut_2d(p_bot, p_spine, w_b);
        strut_2d(p_spine, p_top, w_b);
        // Inner nested facet chevron when large enough to leave crisp open space
        if ((1.12 * r_web - 0.50 * r_web) > 4.2 * w_f) {
            p_bot_in   = polar_xy(max(r_hub * 0.92, 0.50 * r_web) + 1.9 * w_f, half_ang);
            p_top_in   = polar_xy(1.12 * r_web - 1.9 * w_f, half_ang);
            p_spine_in = polar_xy(0.80 * r_web, half_ang * 0.38);
            strut_2d(p_bot_in, p_spine_in, 0.90 * w_f);
            strut_2d(p_spine_in, p_top_in, 0.90 * w_f);
        }
    } else if (web_style == 3) {
        // 3: Scalloped Gothic Petal Arch (`obj_1` & `obj_25` sweeping arch across valley)
        p0 = [0, 1.06 * r_web];
        p3 = polar_xy(0.76 * r_web, half_ang);
        p1 = polar_xy(1.04 * r_web, half_ang * 0.38);
        p2 = polar_xy(0.94 * r_web, half_ang * 0.78);
        pts = [ for (i = [0 : 14]) bezier3(p0, p1, p2, p3, i / 14) ];
        hws = [ for (i = [0 : 14]) 0.5 * w_b ];
        polyline_ribbon_2d(pts, hws);
        // Supporting inner gothic rib
        strut_2d([0, 0.62 * r_web], p3, w_f);
    } else if (web_style == 4) {
        // 4: Circular Filigree Halo Ring (`obj_6_Body15` crisp mid-radius ring!)
        r_halo = 0.92 * r_web;
        n_seg = 12;
        pts = [ for (i = [0 : n_seg]) polar_xy(r_halo, (i / n_seg) * half_ang) ];
        hws = [ for (i = [0 : n_seg]) 0.5 * w_b ];
        polyline_ribbon_2d(pts, hws);
        // Tiny valley spire on the halo ring
        strut_2d(polar_xy(r_halo - 1.2 * w_f, half_ang), polar_xy(r_halo + 2.2 * w_f, half_ang), w_f, 0.65 * w_f);
    }
}

// --- ZONE 4: Signature Victorian Filigree Scrollwork (`r = 0.36R .. 0.68R` — Wide Airy Valley Scrolls!) ---
module zone4_half_inner_scrolls_2d(n_arms, R, dna, w_b, w_f) {
    sc_style = dna[3];
    // Anchor in the wider mid-span (`0.38R .. 0.50R`) so every spiral eye stays crisp and open!
    r_root   = R * (dna[8] + 0.08);
    sc_scale = dna[9] * (6.0 / n_arms);
    half_ang = 180.0 / n_arms;

    if (sc_style == 1) {
        // 1: Heart-Lyre Kissing Scrolls (`obj_1`, `obj_10`, `obj_16`, `obj_25`!)
        // Sweeps cleanly into the valley so mirrored neighbors kiss along `half_ang` without crossing!
        victorian_scroll_2d(
            p_root       = [0, r_root],
            launch_deg   = half_ang + 6.0,
            stem_len     = R * 0.165 * sc_scale,
            coil_r_start = R * 0.095 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.18,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
    } else if (sc_style == 2) {
        // 2: Outward C-Curl Scrolls (sweeps upward along the arm and curls gracefully into the open valley)
        victorian_scroll_2d(
            p_root       = [0, r_root * 0.94],
            launch_deg   = half_ang * 0.82,
            stem_len     = R * 0.195 * sc_scale,
            coil_r_start = R * 0.098 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.22,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
    } else if (sc_style == 3) {
        // 3: Inward Fountain Scrolls (sweeps gracefully from upper-mid spine into the open valley!)
        victorian_scroll_2d(
            p_root       = [0, r_root + R * 0.14],
            launch_deg   = 84.0,
            stem_len     = R * 0.165 * sc_scale,
            coil_r_start = R * 0.102 * sc_scale,
            coil_r_end   = R * 0.036 * sc_scale,
            coil_turns   = 1.12,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
    } else if (sc_style == 4) {
        // 4: Opposing S-Scroll Pair (well-separated radial stations so curls stay open & airy!)
        victorian_scroll_2d(
            p_root       = [0, r_root * 0.80],
            launch_deg   = half_ang + 2.0,
            stem_len     = R * 0.145 * sc_scale,
            coil_r_start = R * 0.088 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.08,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
        victorian_scroll_2d(
            p_root       = [0, r_root + R * 0.21],
            launch_deg   = 66.0,
            stem_len     = R * 0.150 * sc_scale,
            coil_r_start = R * 0.088 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.08,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
    }
}

// --- ZONE 5: Outer Dendrite Chevrons & Outer Royal Scrolls (`r = 0.56R .. 0.88R`) ---
module zone5_half_outer_motif_2d(n_arms, R, dna, w_b, w_f) {
    out_style = dna[4];
    r_out     = R * dna[10];
    chev_ang  = dna[11];
    sc_scale  = dna[9] * (6.0 / n_arms);
    half_ang  = 180.0 / n_arms;

    if (out_style == 0) {
        // 0: Classic 60-Deg Triple Dendrite Chevrons (`obj_6`, `obj_10`, `obj_21`)
        lengths = [0.27 * R, 0.21 * R, 0.13 * R];
        roots   = [r_out - 0.04 * R, r_out + 0.09 * R, r_out + 0.20 * R];
        for (i = [0 : 2]) {
            p0 = [0, roots[i]];
            p1 = [p0[0] + lengths[i] * sin(chev_ang), p0[1] + lengths[i] * cos(chev_ang)];
            spear_strut_2d(p0, p1, w_b, 0.65 * w_f);
            // Tiny secondary frost barb on longest chevron
            if (i == 0 && dna[13] == 1) {
                pm = [0.55 * p1[0], p0[1] + 0.55 * (p1[1] - p0[1])];
                ps = [pm[0] + 0.075 * R * sin(chev_ang - 42.0), pm[1] + 0.075 * R * cos(chev_ang - 42.0)];
                spear_strut_2d(pm, ps, w_f, 0.65 * w_f);
            }
        }
    } else if (out_style == 1) {
        // 1: Feathered Pine-Fern Crystal Barbs (`obj_13`, `obj_18`, `obj_27`)
        for (i = [0 : 3]) {
            u = i / 3.0;
            rr = (r_out - 0.05 * R) + u * 0.25 * R;
            LL = (0.26 - 0.14 * u) * R * (6.0 / n_arms);
            p0 = [0, rr];
            p1 = [LL * sin(chev_ang), rr + LL * cos(chev_ang)];
            spear_strut_2d(p0, p1, (i < 2) ? w_b : w_f, 0.65 * w_f);
        }
    } else if (out_style == 2) {
        // 2: Wide Royal Lyre Outer Scrolls (`obj_1_Body1` dramatic scrolled canopy!)
        victorian_scroll_2d(
            p_root       = [0, r_out - 0.02 * R],
            launch_deg   = 52.0,
            stem_len     = R * 0.20 * sc_scale,
            coil_r_start = R * 0.115 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.28,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
        // Crown accent barb above the scroll
        p_b0 = [0, r_out + 0.16 * R];
        p_b1 = [0.14 * R * sin(54.0), p_b0[1] + 0.14 * R * cos(54.0)];
        spear_strut_2d(p_b0, p_b1, w_b, 0.65 * w_f);
    } else if (out_style == 3) {
        // 3: Hybrid Victorian Scroll + Crisp Outer Chevrons (`obj_10`, `obj_16`, `obj_25` — THE #1 HERO LOOK!)
        victorian_scroll_2d(
            p_root       = [0, r_out - 0.04 * R],
            launch_deg   = 58.0,
            stem_len     = R * 0.175 * sc_scale,
            coil_r_start = R * 0.102 * sc_scale,
            coil_r_end   = R * 0.029 * sc_scale,
            coil_turns   = 1.25,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
        // Two crisp 60-deg crystal chevrons flanking the upper arm tip above the scroll!
        for (i = [0 : 1]) {
            rr = r_out + (0.11 + 0.10 * i) * R;
            LL = (0.19 - 0.06 * i) * R;
            spear_strut_2d([0, rr], [LL * sin(chev_ang), rr + LL * cos(chev_ang)], w_b, 0.65 * w_f);
        }
    } else {
        // 4: Diamond-Tipped Crystal Wing Chevrons (`obj_5_Body14` & `obj_3_Body12` faceted side-diamonds!)
        p0 = [0, r_out - 0.03 * R];
        p_stem = [0.16 * R * sin(chev_ang), p0[1] + 0.16 * R * cos(chev_ang)];
        strut_2d(p0, p_stem, w_b);
        // Crisp hollow mini-diamond perched at the end of the side chevron!
        u_dir = [sin(chev_ang), cos(chev_ang)];
        n_dir = [cos(chev_ang), -sin(chev_ang)];
        d_len = 0.11 * R;
        d_wid = max(1.8 * w_f, 0.052 * R);
        p_d_tip = [p_stem[0] + d_len * u_dir[0], p_stem[1] + d_len * u_dir[1]];
        p_d_l   = [p_stem[0] + 0.5 * d_len * u_dir[0] + d_wid * n_dir[0], p_stem[1] + 0.5 * d_len * u_dir[1] + d_wid * n_dir[1]];
        p_d_r   = [p_stem[0] + 0.5 * d_len * u_dir[0] - d_wid * n_dir[0], p_stem[1] + 0.5 * d_len * u_dir[1] - d_wid * n_dir[1]];
        hollow_kite_2d(p_stem, p_d_l, p_d_tip, p_d_r, w_f);
        // Clean upper guard barb below Zone 6 finial
        p_u0 = [0, r_out + 0.11 * R];
        p_u1 = [0.14 * R * sin(chev_ang), p_u0[1] + 0.14 * R * cos(chev_ang)];
        spear_strut_2d(p_u0, p_u1, w_b, 0.68 * w_f);
    }
}

// --- ZONE 6: Point Finial / Crown Tip (`r = 0.82R .. 1.00R`) ---
module zone6_half_tip_2d(R, dna, w_sp, w_b, w_f) {
    tip_style = dna[5];

    if (tip_style == 1) {
        // 1: Hollow Diamond Kite Finial (`obj_5`, `obj_6`, `obj_25`, and MakerWorld reference cover!)
        r_bot = 0.81 * R;
        r_mid = 0.905 * R;
        r_top = 1.00 * R;
        w_kite = max(2.2 * w_b, 0.088 * R);
        strut_2d([0, r_bot], [w_kite, r_mid], w_b);
        strut_2d([w_kite, r_mid], [0, r_top], w_b, 0.78 * w_b);
    } else if (tip_style == 2) {
        // 2: Fleur-de-Lis / Crown Petal Tip (`obj_1_Body1`)
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.72 * w_b);
        p0 = [0, 0.83 * R];
        p1 = [0.065 * R, 0.89 * R];
        p2 = [0.095 * R, 0.95 * R];
        p3 = [0.042 * R, 0.965 * R];
        pts = [ for (i = [0 : 10]) bezier3(p0, p1, p2, p3, i / 10) ];
        hws = [ for (i = [0 : 10]) 0.5 * (w_b - 0.18 * w_b * (i / 10)) ];
        polyline_ribbon_2d(pts, hws, end_bead_d = 1.15 * w_f);
    } else if (tip_style == 3) {
        // 3: Split Swallowtail Crystal Fork
        strut_2d([0, 0.82 * R], [0, 0.90 * R], w_sp);
        spear_strut_2d([0, 0.88 * R], [0.072 * R, 0.99 * R], w_b, 0.68 * w_f);
        spear_strut_2d([0, 0.90 * R], [0, 0.965 * R], 0.85 * w_b, 0.65 * w_f);
    } else if (tip_style == 4) {
        // 4: Starburst Crosslet Finial
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.70 * w_b);
        strut_2d([0, 0.90 * R], [0.085 * R, 0.90 * R], w_b, 0.72 * w_f);
        translate([0, 0.90 * R]) circle(d = 1.6 * w_b, $fn = 18);
    } else {
        // 0: Crisp Spear / Trident Crystal Tip (`obj_10`, `obj_16`)
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.70 * w_b);
        spear_strut_2d([0, 0.85 * R], [0.088 * R, 0.945 * R], w_b, 0.68 * w_f);
    }
}

// --- Optional Center Monogram / Year Plaque (Symmetrical Hexagon + Solid Floor so '0'/'6'/'8' Never Drop!) ---
module optional_center_plaque_base_2d(R, n_arms, w_b) {
    if (len(center_text) > 0) {
        r_plaque = max(R * 0.25, 3.8 * w_b + 1.9 * len(center_text));
        // Flat top & bottom horizontal edges on 6-arm hexagon (`rotate 30 deg`) so horizontal text sits level!
        rot_deg = (n_arms == 6) ? 30.0 : 0.0;
        rotate([0, 0, rot_deg])
            circle(r = r_plaque, $fn = (n_arms == 6) ? 6 : 48);
    }
}

module optional_center_plaque_recess_2d(R, n_arms, w_b) {
    if (len(center_text) > 0) {
        r_plaque = max(R * 0.25, 3.8 * w_b + 1.9 * len(center_text));
        rot_deg = (n_arms == 6) ? 30.0 : 0.0;
        difference() {
            rotate([0, 0, rot_deg])
                circle(r = max(1.0, r_plaque - 1.15 * w_b), $fn = (n_arms == 6) ? 6 : 48);
            optional_center_text_2d(R, w_b);
        }
    }
}

module optional_center_text_2d(R, w_b) {
    if (len(center_text) > 0) {
        r_plaque = max(R * 0.25, 3.8 * w_b + 1.9 * len(center_text));
        char_cnt = max(1, len(center_text));
        txt_sz = min(r_plaque * 0.88, (1.40 * r_plaque) / (0.62 * char_cnt + 0.38));
        text(
            text   = center_text,
            size   = txt_sz,
            font   = center_font,
            halign = "center",
            valign = "center",
            $fn    = 32
        );
    }
}

// ============================================================================
// ORNAMENT HANGING RING SYSTEM (Reinforced Collar + Through-Bore)
// ============================================================================

function ornament_ring_centers(R) =
    (ring_style == "tip_point") ? [
        [0.0, R + 0.5 * eff_ring_od - 0.85 * eff_ring_wall]
    ] :
    (ring_style == "dual_garland") ? [
        [0.0, +(R + 0.5 * eff_ring_od - 0.85 * eff_ring_wall)],
        [0.0, -(R + 0.5 * eff_ring_od - 0.85 * eff_ring_wall)]
    ] :
    (ring_style == "valley_collar") ? [
        [0.52 * eff_ring_od + 0.55 * W_spine, 0.83 * R]
    ] : [];

module ornament_ring_outer_2d(R) {
    r_centers = ornament_ring_centers(R);
    for (rc = r_centers) {
        translate(rc) circle(d = eff_ring_od, $fn = 36);
        if (ring_style == "valley_collar") {
            // Structural gusset bridge into the +Y primary arm spine
            strut_2d([0, rc[1] - 0.04 * R], rc, max(eff_ring_wall, W_base));
            strut_2d([0, rc[1] + 0.03 * R], rc, eff_ring_wall);
        } else {
            // Crisp collar anchored right at the point apex so hollow tip facets below stay 100% open!
            sgn = (rc[1] >= 0) ? 1.0 : -1.0;
            strut_2d(
                [0.0, sgn * (R - 0.75 * W_base)],
                [0.0, rc[1] - sgn * 0.30 * eff_ring_od],
                max(1.22 * W_spine, 0.42 * eff_ring_od),
                0.68 * eff_ring_od
            );
        }
    }
}

module ornament_ring_holes_2d(R) {
    for (rc = ornament_ring_centers(R)) {
        translate(rc) circle(d = eff_ring_id, $fn = 36);
    }
}

// ============================================================================
// COMPLETE 2D & 3D SNOWFLAKE ASSEMBLY (1-Color Flat OR 2-Color Frost Crest)
// ============================================================================

module raw_snowflake_core_2d(idx, n_arms) {
    dna = snowflake_dna(idx);
    union() {
        zone1_center_hub_2d(n_arms, R_flake, dna, W_base, W_fine);
        dihedral_symmetry_2d(n_arms) {
            zone2_half_spine_2d(R_flake, dna, W_spine, W_fine);
            zone3_half_web_2d(n_arms, R_flake, dna, W_base, W_fine);
            zone4_half_inner_scrolls_2d(n_arms, R_flake, dna, W_base, W_fine);
            zone5_half_outer_motif_2d(n_arms, R_flake, dna, W_base, W_fine);
            zone6_half_tip_2d(R_flake, dna, W_spine, W_base, W_fine);
        }
        optional_center_plaque_base_2d(R_flake, n_arms, W_base);
        ornament_ring_outer_2d(R_flake);
    }
}

module finished_snowflake_2d(idx) {
    difference() {
        if (eff_fillet > 0.02) {
            // Concave interior fillet smooths every scroll/branch junction & eliminates stress points!
            offset(r = -eff_fillet, $fn = 14)
                offset(r = +eff_fillet, $fn = 14)
                    raw_snowflake_core_2d(idx, eff_arms_pack);
        } else {
            raw_snowflake_core_2d(idx, eff_arms_pack);
        }
        // Always cut ornament eyelet hole(s) cleanly through!
        ornament_ring_holes_2d(R_flake);
    }
}

// Raised crystalline spine / filigree frost crest for 2-Color AMS / Layer-Swap mode
module frost_crest_2d(idx) {
    inset_amt = max(0.22, min(0.32 * W_base, 0.42));
    difference() {
        union() {
            offset(r = -inset_amt, $fn = 12)
                difference() {
                    finished_snowflake_2d(idx);
                    if (len(center_text) > 0) {
                        optional_center_plaque_recess_2d(R_flake, eff_arms_pack, W_base);
                    }
                }
            if (len(center_text) > 0) {
                optional_center_text_2d(R_flake, W_base);
            }
        }
        ornament_ring_holes_2d(R_flake);
    }
}

module single_snowflake_3d(idx) {
    base_h = (color_mode == "two_color_crest")
        ? max(0.80, thickness - crest_relief_height)
        : thickness;
    plaque_floor_h = min(0.80, 0.50 * base_h);

    translate([0, flake_cell_y_shift, 0]) {
        color(primary_color)
            difference() {
                linear_extrude(height = base_h, convexity = 10)
                    finished_snowflake_2d(idx);
                // Recessed dish around raised center text in 1-Color mode -> keeps '0'/'6'/'8' 100% attached (`islands == 1`)!
                if (len(center_text) > 0) {
                    translate([0, 0, plaque_floor_h])
                        linear_extrude(height = thickness + 1.0, convexity = 8)
                            optional_center_plaque_recess_2d(R_flake, eff_arms_pack, W_base);
                }
            }

        if (color_mode == "two_color_crest") {
            color(accent_color)
                translate([0, 0, base_h - eps])
                    linear_extrude(height = crest_relief_height + eps, convexity = 10)
                        frost_crest_2d(idx);
        }
    }
}

// ============================================================================
// PRINTER-AWARE HONEYCOMB & GRID PLATE PACKER (Auto-Centers & Respects Bed)
// ============================================================================

// Computes how many items precede row `r` when packing `n_items` onto a single plate
function plate_row_cols(r, cols_even, cols_odd) =
    ((r % 2 == 1) && use_hex_pack) ? cols_odd : cols_even;

function plate_items_before_row(r, cols_even, cols_odd) =
    (r <= 0) ? 0 :
    [ for (k = [0 : r - 1]) plate_row_cols(k, cols_even, cols_odd) ] * [ for (k = [0 : r - 1]) 1 ];

function find_rows_needed(n_items, cols_even, cols_odd, r_try = 1) =
    (plate_items_before_row(r_try, cols_even, cols_odd) >= n_items || r_try >= max_rows_bed)
        ? r_try
        : find_rows_needed(n_items, cols_even, cols_odd, r_try + 1);

module render_snowflake_plate(plate_idx) {
    n_items = items_on_plate(plate_idx);
    start_seed_idx = (plate_idx - 1) * max_per_plate;

    if (n_items == 1) {
        idx_use = (single_index_override >= 0) ? single_index_override : start_seed_idx;
        single_snowflake_3d(idx_use);
    } else if (n_items > 1) {
        // Choose compact balanced column count that respects bed X/Y bounds
        target_cols_even = min(
            max_cols_even,
            max(1, ceil(sqrt(n_items * (pitch_y / pitch_x))))
        );
        // Ensure target_cols_even provides enough rows within max_rows_bed; expand up to max_cols_even if needed
        cols_even_used =
            (find_rows_needed(n_items, target_cols_even, max(1, min(max_cols_odd, target_cols_even))) <= max_rows_bed)
                ? target_cols_even
                : max_cols_even;
        even_stagger_fits = ((cols_even_used * pitch_x - batch_spacing + 0.5 * pitch_x) <= bed_safe_x + 0.01);
        cols_odd_used = use_hex_pack
            ? (even_stagger_fits ? cols_even_used : max(1, cols_even_used - 1))
            : cols_even_used;

        rows_used = find_rows_needed(n_items, cols_even_used, cols_odd_used);

        // Compute exact X/Y cluster bounding centers so even staggered hex clusters sit dead-center on the bed!
        pos_list = [
            for (r = [0 : rows_used - 1])
                let(
                    prev_cnt = plate_items_before_row(r, cols_even_used, cols_odd_used),
                    rem_cnt  = max(0, n_items - prev_cnt),
                    r_cap    = plate_row_cols(r, cols_even_used, cols_odd_used),
                    row_cnt  = min(r_cap, rem_cnt),
                    stagger  = (use_hex_pack && (r % 2 == 1) && (row_cnt == cols_even_used))
                                 ? (0.5 * pitch_x)
                                 : 0.0,
                    x0       = -0.5 * (row_cnt - 1) * pitch_x + stagger,
                    y0       = (0.5 * (rows_used - 1) - r) * pitch_y
                )
                for (c = [0 : row_cnt - 1])
                    [x0 + c * pitch_x, y0, start_seed_idx + prev_cnt + c]
        ];

        xs = [ for (p = pos_list) p[0] ];
        ys = [ for (p = pos_list) p[1] ];
        cx_shift = -0.5 * (min(xs) + max(xs));
        cy_shift = -0.5 * (min(ys) + max(ys));

        for (p = pos_list) {
            translate([p[0] + cx_shift, p[1] + cy_shift, 0])
                single_snowflake_3d(p[2]);
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================

module mw_plate_1() {
    render_snowflake_plate(1);
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_snowflake_plate(2);
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_snowflake_plate(3);
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_snowflake_plate(4);
    }
}

// Live 3D Customizer Preview (Displays all active plates side-by-side in MakerWorld PMM)
module mw_assembly_view() {
    active_plates = max(1, ceil(total_qty / max_per_plate));
    plate_stride_x = bed_safe_x + 28.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    for (p = [1 : active_plates]) {
        translate([origin_shift_x + (p - 1) * plate_stride_x, 0, 0])
            render_snowflake_plate(p);
    }
}

// Silent on MakerWorld PMM v0.10.0+ so plates never double-render; active when local CLI passes -D cli_preview=true
if (cli_preview) {
    mw_assembly_view();
}
