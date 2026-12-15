// ============================================================================
// CosplayDad3D — Personalized Name, Pet & Keepsake Snowflake Studio (.SCAD)
// Built for MakerWorld Parametric Model Maker (PMM v0.10.0+ & Manifold Engine)
// Author: @CosplayDad3D
//
// WHY THIS SNOWFLAKE CUSTOMIZER STANDS OUT ON MAKERWORLD:
//   1. Kid-Easy Stocking Stuffers, Gift Tags, Pet & Coworker Ornaments:
//      Type 1 to 8 names right in Tab 1 ("Mia", "Maggie", "Kevin", "Heather",
//      "The Miller's", "Rover", "York Hospital", "Gelest") — supports spaces,
//      apostrophes ('), &, #, and periods!
//   2. Smart Auto-Widening Banner + Translucent Lit-Glow Plaque Floor:
//      Short words ("Mia", "2026") frame neatly in the center, while longer
//      names ("The Miller's", "York Hospital") automatically stretch into a
//      bold sweeping banner across the snowflake so letters NEVER shrink tiny!
//   3. 1-Color Default (Zero AMS Needed!) + Optional 2-Color AMS Pop:
//      Default 1-Color mode prints deep high-contrast raised letters over a
//      0.80 mm lit-glow plaque floor (all apostrophes, 'i' dots & '0'/'e'/'a'
//      centers stay 100% solid — zero loose parts!). Optional 2-Color AMS mode
//      colors only the top raised relief layers for fast, low-waste swaps!
//   4. 11 Built-In Procedural Mini Icons (Zero External SVGs!):
//      Paw Print, Dog Bone, Little Bird, Cat, Heart, Medical Cross, Chemistry
//      Molecule Hex, Festive Star, Pine Tree, Crown, and Sports Trophy.
//   5. Smart Printer Bed Compensation & Native Multi-Plate .3MF Overflow:
//      Auto-packs plates for Bambu A1 Mini, Standard 220, P2S / P1S / X1C / A1,
//      and H2D / H2S across `mw_plate_1` .. `mw_plate_4` + `mw_assembly_view`.
// ============================================================================

/* [1. Quick Personalizer — Type Names & Icon (Start Here!)] */

// Choose Personalized Name Ornaments (uses Name 1..8 below) or Blank No-Text Snowflakes
preset_mode = "custom_names"; // [custom_names:Personalized Name / Text Snowflakes (Uses Names Below), blank_pack:Classic Blank Filigree Snowflakes (No Text)]

// Name / Text #1 (Supports apostrophes like The Miller's, spaces, #, &, - ; type PLAIN for a blank flake)
Name_1 = "Mia";

// Name / Text #2 (Leave blank to print only Name 1, or fill up to 8 names to auto-plate a whole set!)
Name_2 = "Maggie";

// Name / Text #3 (Leave blank to skip)
Name_3 = "Kevin";

// Name / Text #4 (Leave blank to skip)
Name_4 = "Heather";

// Name / Text #5 (Leave blank to skip)
Name_5 = "";

// Name / Text #6 (Leave blank to skip)
Name_6 = "";

// Name / Text #7 (Leave blank to skip)
Name_7 = "";

// Name / Text #8 (Leave blank to skip)
Name_8 = "";

// Optional 2nd smaller line under the name (e.g. "2026", "1st Xmas", "ER Team" — leave blank for single big line!)
Line_2_Text = "";

// Optional built-in mini icon crowned at the top of the name plaque!
Badge_Icon = "none"; // [none:No Icon (Text Only), paw:Paw Print (Dog / Cat Pet), bone:Dog Bone (Puppy / Dog), bird:Little Bird (Tweety / Pet Bird), cat:Cat Silhouette (Kitty), heart:Heart (Family / Couples / Memorial), medical:Medical Cross (Hospital / Nurse / EMS), lab_hex:Molecule Hex (Science / Chem / Tech), star:Festive Star (Kids / All-Star), tree:Christmas Pine Tree, crown:Royal Crown (Princess / Kids), trophy:Championship Trophy (Sports Team)]

// Give every name on the build plate its own unique one-of-a-kind snowflake filigree pattern!
unique_flake_per_name = true;

// Select your 3D printer build plate so batch layouts & margins auto-fit
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180 x 180 mm), 220x220:Standard 220 x 220 mm Bed, 256x228:Bambu X1C / P1S Cutter-Safe (256 x 228 mm), 256x256:Bambu P2S / P1S / X1C / A1 Full (256 x 256 mm), 300x320:Bambu H2D / H2C Dual Nozzle (300 x 320 mm), 340x320:Bambu H2S / H2D Large Bed (340 x 320 mm), custom:Custom Bed Size (Set in Tab 4)]

// 1-Color Default (prints great on ANY printer with zero color swaps!) or Optional 2-Color AMS Contrast
color_mode = "one_color"; // [one_color:1-Color Raised Relief (Default - No AMS Needed!), two_color_ams:2-Color Optional (White Flake + Colored Name & Border), two_color_full_crest:2-Color Full Frost Crest (Colored Name + Snowflake Ridge)]

/* [2. Size, Banner Style & Hanging Loop] */

// Kid-friendly size presets (Stocking Stuffer prints super fast; Tree Ornament is classic 88mm)
size_preset = "tree_88"; // [charm_64:Kids Stocking Stuffer / Backpack Charm (64 mm - Fast Print!), tree_88:Standard Christmas Tree Ornament (88 mm), large_105:Large Family / Company Keepsake (105 mm), door_135:Door / Cubicle Wreath Sign (135 mm), giant_200:Giant Window Centerpiece (200 mm), custom_size:Custom Diameter (Use Slider Below)]

// Custom snowflake diameter in mm (only used when Size Preset = Custom Diameter)
custom_diameter_mm = 88.0; // [45.0:1.0:290.0]

// Name plaque frame shape (Auto uses a neat badge on short words & stretches into a sleek banner on long names!)
plaque_shape = "auto"; // [auto:Smart Auto-Fit Banner (Best for Any Name Length!), chamfer_plaque:Faceted Crystal Plaque, stadium_pill:Smooth Rounded Stadium Pill, scroll_ribbon:Festive Swallowtail Scroll Ribbon, center_hex:Center Hexagon Medallion (Best for 1-5 Chars)]

// Hanging loop style at the top of the snowflake
ring_style = "tip_point"; // [tip_point:Tree Hook Ring on Top Point (Classic Ornament), gift_ribbon_slot:Wide Gift-Tag Ribbon Slot (Tie onto Wrapped Presents!), keychain_heavy:Heavy-Duty Backpack Keyring Loop, valley_collar:Side Shoulder Ring (Tucked Beside Top Point), dual_garland:Dual Rings Top & Bottom (Hanging Garland Chain), none:No Ring (Window Cling / Table Scatter)]

// Overall snowflake filigree style
style_family = "mixed_heirloom"; // [mixed_heirloom:Mixed Heirloom (Victorian Filigree + Ice Crystal), victorian_scroll:Victorian Scrollwork & Heart Lyres, nordic_crystal:Nordic Pine Dendrites & Diamonds, cathedral_lace:Cathedral Geometric Star Lace, bold_chunky:Kid-Tough Bold & Sturdy, custom_sculptor:Custom Sculptor (Use Zone Controls in Tab 4)]

// Master Seed number (change this number to generate brand-new snowflake patterns!)
random_seed = 2026; // [1:1:99999]

// Number of blank snowflakes when Preset Mode = Classic Blank Filigree Snowflakes
blank_pack_quantity = 6; // [1:1:36]

// Fill Plate 1 to maximum capacity when printing Classic Blank Snowflakes (or duplicates of Name 1)
fill_single_plate = false;

/* [3. Font & Filament Colors] */

// Choose any font in MakerWorld's font picker (Bold fonts print clearest on 0.4mm nozzles!)
text_font = "Liberation Sans:style=Bold"; // font

// Fine-tune name letter size multiplier
text_size_scale = 1.00; // [0.75:0.05:1.30]

// Primary snowflake filament color (AMS Slot 1 — e.g. Crisp White)
primary_color = "#F4F7FB"; // color

// Optional 2nd color for Raised Name, Icon & Plaque Border (AMS Slot 2 — used when Color Mode is 2-Color)
accent_color = "#C82333"; // color

/* [4. Advanced Nozzle, Ring & Sculptor Tweaks] */

// Snowflake body thickness (mm; 2.0 mm = 10 layers at 0.20 mm layer height)
thickness = 2.0; // [1.2:0.2:4.0]

// Extra raised height of Name, Icon & Plaque Rim above the snowflake body (mm; makes 1-color pop & enables layer-swap!)
text_proud_height = 0.60; // [0.20:0.10:1.40]

// Solid translucent lit-glow floor thickness inside the name plaque (mm; 0.80 mm = 4 solid layers — holds apostrophes & '0'/'e' centers!)
plaque_floor_thickness = 0.80; // [0.40:0.20:1.60]

// Printer nozzle diameter (enforces minimum wall thickness so thin scrolls never vanish in the slicer!)
nozzle_diameter = 0.40; // [0.20:0.20 mm Fine Nozzle, 0.40:0.40 mm Standard Nozzle, 0.60:0.60 mm High-Flow / Glitter Nozzle, 0.80:0.80 mm Wide Nozzle]

// Base filigree stroke width at 88 mm reference scale (mm)
stroke_width = 1.55; // [1.05:0.05:3.00]

// Scale filigree stroke width proportionally with ornament diameter
scale_stroke_with_size = true;

// Minimum perimeter wall lines enforced on filigree & borders (3 x 0.40mm = 1.20 mm floor)
min_wall_lines = 3; // [2:1:5]

// XY contour compensation (mm; positive thickens filigree for delicate silk/matte PLA)
xy_compensation = 0.00; // [-0.15:0.02:0.35]

// Organic concave fillet radius at branch & scroll junctions (mm)
junction_fillet = 0.26; // [0.00:0.04:0.65]

// Inner hole diameter of standard Top Point / Garland / Shoulder hanging ring (mm)
ring_inner_diameter = 3.8; // [2.2:0.2:8.0]

// Wall width around hanging ring (mm)
ring_wall_width = 1.60; // [1.15:0.05:3.00]

// Plate packing style (Hexagon Honeycomb nests 6-point snowflakes into valleys; Grid aligns rows)
plate_packing_mode = "hex_nest"; // [hex_nest:Hexagon Honeycomb Nesting (Fits Most Per Plate), grid:Aligned Grid (Rows x Columns)]

// Minimum edge-to-edge spacing between snowflakes on the build plate (mm)
batch_spacing = 4.5; // [2.0:0.5:15.0]

// Safe printable margin inside build plate edges (mm)
bed_margin = 5.0; // [2.0:0.5:20.0]

// Custom Bed X width in mm (used when Printer Bed Size = Custom)
custom_bed_x = 256.0; // [80:1:500]

// Custom Bed Y depth in mm (used when Printer Bed Size = Custom)
custom_bed_y = 256.0; // [80:1:500]

// Number of crystal arms (6 = classic real snowflake; 8 = Nordic star)
arm_count = 6; // [5:5-Point Frost Blossom, 6:6-Point Classic Ice Crystal, 8:8-Point Nordic Star, 12:12-Point Cathedral Rose]

// Custom Sculptor Zone 1 — Center Hub (used when Style = Custom Sculptor)
custom_hub_style = 2; // [0:Faceted Star Core, 1:Open Hexagonal Window, 2:Interlaced Star Hexagram, 3:Scalloped Petal Rosette, 4:Double Frost Halo]

// Custom Sculptor Zone 2 — Primary Radial Spine
custom_spine_style = 0; // [0:Crisp Tapered Crystal Spine, 1:Split Hollow Lancet Spine, 2:Diamond-Node Scepter Spine]

// Custom Sculptor Zone 3 — Valley Bridging Web
custom_web_style = 2; // [0:Open Airy Dendrite, 1:Star Lattice Struts, 2:Nested Valley Kite Diamonds, 3:Scalloped Gothic Petal Arch, 4:Circular Filigree Halo Ring]

// Custom Sculptor Zone 4 — Mid Victorian Scrollwork
custom_inner_scroll = 1; // [0:None (Straight Crystal), 1:Heart-Lyre Kissing Scrolls, 2:Outward C-Curl Scrolls, 3:Fountain Valley Scrolls, 4:Opposing S-Scroll Pair]

// Custom Sculptor Zone 5 — Outer Dendrites & Scrolls
custom_outer_motif = 3; // [0:Classic 60-Deg Triple Chevrons, 1:Feathered Pine-Fern Barbs, 2:Wide Royal Lyre Scrolls, 3:Hybrid Scroll + Crystal Chevrons, 4:Diamond-Wing Chevrons]

// Custom Sculptor Zone 6 — Outer Point Finial
custom_tip_style = 1; // [0:Spear / Trident Crystal Tip, 1:Hollow Diamond Kite Finial, 2:Fleur-de-Lis Crown Petal, 3:Split Swallowtail Fork, 4:Starburst Crosslet Finial]

/* [Hidden] */

eps = 0.02;
// Stays false on MakerWorld PMM v0.10.0+ so plates never double-render; pass -D cli_preview=true locally!
cli_preview = false;
single_index_override = -1;
// Hidden CLI helper for local multi-part 2-color Bambu Studio .3mf assembly ("all", "base_only", "accent_only")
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
ams_tower_reserve_y = is_two_color ? 14.0 : 0.0;
bed_safe_x = max(55.0, bed_xy[0] - 2.0 * bed_margin);
bed_safe_y = max(55.0, bed_xy[1] - 2.0 * bed_margin - ams_tower_reserve_y);

// --- Nozzle & Minimum Wall Floor ---
eff_nozzle = nozzle_diameter;
min_printable_w = max(0.80, eff_nozzle * min_wall_lines);

// --- Hanging Loop Geometry Envelope ---
eff_ring_wall =
    (ring_style == "keychain_heavy")
        ? max(min_printable_w + 0.65, ring_wall_width + 0.75 + xy_compensation)
        : max(min_printable_w, ring_wall_width + xy_compensation);
eff_ring_id =
    (ring_style == "keychain_heavy")
        ? max(4.6, ring_inner_diameter + 0.8 - xy_compensation)
        : max(1.8, ring_inner_diameter - xy_compensation);
eff_ring_od = eff_ring_id + 2.0 * eff_ring_wall;

// Wide Gift-Tag Ribbon Slot outer dimensions (`7.2 x 3.2 mm` clear slot inside stadium boss)
ribbon_slot_w = max(6.4, 1.75 * eff_ring_id);
ribbon_slot_h = max(2.8, 0.78 * eff_ring_id);
ribbon_boss_w = ribbon_slot_w + 2.0 * eff_ring_wall;
ribbon_boss_h = ribbon_slot_h + 2.0 * eff_ring_wall;

ring_top_extra =
    (ring_style == "tip_point" || ring_style == "keychain_heavy" || ring_style == "dual_garland")
        ? (eff_ring_od - 0.82 * eff_ring_wall)
        : (ring_style == "gift_ribbon_slot")
            ? (ribbon_boss_h - 0.75 * eff_ring_wall)
            : (ring_style == "valley_collar")
                ? max(0.0, 0.30 * eff_ring_od)
                : 0.0;
ring_bot_extra = (ring_style == "dual_garland") ? ring_top_extra : 0.0;

// --- Size Preset Resolution & Bed-Safe Clamping ---
raw_target_diam =
    (size_preset == "charm_64")  ? 64.0  :
    (size_preset == "tree_88")   ? 88.0  :
    (size_preset == "large_105") ? 105.0 :
    (size_preset == "door_135")  ? 135.0 :
    (size_preset == "giant_200") ? 200.0 : custom_diameter_mm;

max_diam_for_bed = min(bed_safe_x - 1.0, bed_safe_y - ring_top_extra - ring_bot_extra - 1.0);
eff_diam = max(42.0, min(raw_target_diam, max_diam_for_bed));
R_flake = 0.5 * eff_diam;

eff_arms = (style_family == "custom_sculptor") ? arm_count : 6;

// --- Stroke Widths ---
scaled_raw_stroke = scale_stroke_with_size
    ? (stroke_width * pow(eff_diam / 88.0, 0.68))
    : stroke_width;
style_stroke_mult =
    (style_family == "bold_chunky" || size_preset == "charm_64") ? 1.24 :
    (style_family == "cathedral_lace") ? 0.95 : 1.00;
W_base  = max(min_printable_w, scaled_raw_stroke * style_stroke_mult + xy_compensation);
W_fine  = max(min_printable_w, 0.85 * W_base);
W_spine = max(min_printable_w + 0.15, 1.12 * W_base);
eff_fillet = min(junction_fillet, 0.35 * W_fine);

// --- Normalize Bulk Name Slots (Supports Apostrophes `'`, Spaces, `&`, `#`, `.`, `PLAIN`) ---
function normalize_name_entry(s) =
    (s == "PLAIN" || s == "plain" || s == "BLANK" || s == "blank" || s == " ") ? "" : s;

raw_name_slots = [Name_1, Name_2, Name_3, Name_4, Name_5, Name_6, Name_7, Name_8];
entered_names = [ for (w = raw_name_slots) if (len(w) > 0) normalize_name_entry(w) ];
active_name_list = (len(entered_names) > 0) ? entered_names : [""];

// --- Exact Snowflake Envelope & Multi-Plate Packing ---
x_envelope_ratio =
    (eff_arms == 6) ? (2.0 * sin(60.0)) :
    (eff_arms == 5) ? (2.0 * sin(72.0)) : 2.0;

flake_bbox_x = max(
    R_flake * x_envelope_ratio + 2.2 * W_spine,
    (ring_style == "valley_collar") ? (R_flake * x_envelope_ratio + 0.65 * eff_ring_od) : 0.0
);
flake_ymin = -R_flake - ring_bot_extra - 0.5 * W_spine;
flake_ymax = +R_flake + ring_top_extra + 0.5 * W_spine;
flake_bbox_y = flake_ymax - flake_ymin;
flake_cell_y_shift = -0.5 * (ring_top_extra - ring_bot_extra);

use_hex_raw = (plate_packing_mode == "hex_nest") && (eff_arms == 6);
pitch_x = flake_bbox_x + batch_spacing;
hex_pitch_y  = 0.84 * flake_bbox_y + batch_spacing;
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

raw_requested_qty =
    (preset_mode == "custom_names")
        ? (fill_single_plate && len(active_name_list) == 1 ? max(hex_plate_cap, grid_plate_cap) : len(active_name_list))
        : (fill_single_plate ? max(hex_plate_cap, grid_plate_cap) : blank_pack_quantity);

use_hex_pack = use_hex_raw && (
    fill_single_plate
        ? (hex_plate_cap >= grid_plate_cap)
        : !((raw_requested_qty <= grid_plate_cap) && (raw_requested_qty > hex_plate_cap))
);

pitch_y = use_hex_pack ? hex_pitch_y : grid_pitch_y;
max_cols_odd = use_hex_pack ? hex_cols_odd : max_cols_even;
max_rows_bed = use_hex_pack ? hex_rows_bed : grid_rows_bed;

function row_capacity(r) = ((r % 2 == 1) && use_hex_pack) ? max_cols_odd : max_cols_even;
function cumulative_capacity(n_rows) =
    (n_rows <= 0) ? 0 :
    [ for (r = [0 : n_rows - 1]) row_capacity(r) ] * [ for (r = [0 : n_rows - 1]) 1 ];

max_per_plate = max(1, cumulative_capacity(max_rows_bed));
total_qty = max(1, min(raw_requested_qty, 4 * max_per_plate));

// Text string assigned to item `idx` (0-based across plates)
function item_primary_text(idx) =
    (preset_mode == "blank_pack") ? "" :
    active_name_list[idx % len(active_name_list)];

// Seed index assigned to item `idx`
function item_seed_idx(idx) =
    (single_index_override >= 0) ? single_index_override :
    (preset_mode == "custom_names" && !unique_flake_per_name) ? 0 : idx;

$fn = (total_qty > 12) ? 28 : ((total_qty > 4) ? 36 : 48);

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

// ============================================================================
// PROPORTIONAL CHARACTER WIDTH ESTIMATOR (Handles Apostrophes `'`, `i`, `M`, `W`!)
// ============================================================================
// Gives narrow characters (`'`, `.`, ` `, `i`, `l`, `1`) realistic em widths so names like
// "The Miller's" or "York Hospital" render bold and large without clipping the plaque border!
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
// DETERMINISTIC PSEUDO-RANDOM SNOWFLAKE DNA GENERATOR
// ============================================================================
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

function snowflake_dna(idx) =
    (style_family == "custom_sculptor") ? [
        custom_hub_style, custom_spine_style, custom_web_style,
        custom_inner_scroll, custom_outer_motif, custom_tip_style,
        0.20, 0.42, 0.35, 1.00, 0.62, 60.0, 1, 1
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
        pick_range(random_seed, idx, 10, 0.90, 1.14),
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
        pick_range(random_seed, idx, 10, 0.92, 1.14),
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
    // Default "mixed_heirloom"
    [
        pick_int(random_seed, idx, 1, 0, 4),
        pick_int(random_seed, idx, 2, 0, 2),
        pick_from(random_seed, idx, 3, [1, 2, 2, 3, 4]),
        pick_from(random_seed, idx, 4, [1, 1, 2, 3, 4]),
        pick_from(random_seed, idx, 5, [0, 1, 2, 3, 3, 4]),
        pick_int(random_seed, idx, 6, 0, 4),
        pick_range(random_seed, idx, 7, 0.17, 0.24),
        pick_range(random_seed, idx, 8, 0.35, 0.49),
        pick_range(random_seed, idx, 9, 0.29, 0.43),
        pick_range(random_seed, idx, 10, 0.88, 1.14),
        pick_range(random_seed, idx, 11, 0.56, 0.68),
        pick_range(random_seed, idx, 12, 54.0, 65.0),
        pick_int(random_seed, idx, 13, 0, 1),
        pick_int(random_seed, idx, 14, 0, 1)
    ];

// ============================================================================
// FAST 2D GEOMETRIC & VICTORIAN SCROLLWORK PRIMITIVES
// ============================================================================
function vec_len(v) = sqrt(v[0] * v[0] + v[1] * v[1]);
function vec_unit(v) = let(L = vec_len(v)) (L > 1e-6) ? [v[0] / L, v[1] / L] : [1.0, 0.0];
function polar_xy(r, ang_from_y) = [r * sin(ang_from_y), r * cos(ang_from_y)];
function reverse_list(L) = [ for (i = [len(L) - 1 : -1 : 0]) L[i] ];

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

module spear_strut_2d(p_root, p_tip, w_root, w_tip_min = 0.45) {
    wt = max(w_tip_min, 0.32 * w_root);
    strut_2d(p_root, p_tip, w_root, wt);
}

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

function bezier3(p0, p1, p2, p3, t) =
    let(u = 1.0 - t)
    [
        u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
        u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]
    ];

module victorian_scroll_2d(
    p_root, launch_deg, stem_len, coil_r_start, coil_r_end,
    coil_turns, curl_dir, w_start, w_end
) {
    min_air_gap  = max(1.15, 2.6 * eff_nozzle);
    safe_r_end   = max(coil_r_end, 0.5 * w_end + 0.55 * min_air_gap);
    radial_pitch = 0.52 * w_start + 0.52 * w_end + min_air_gap;
    safe_r_start = max(coil_r_start, safe_r_end + coil_turns * radial_pitch);

    dir_v = [sin(launch_deg), cos(launch_deg)];
    nrm_v = [curl_dir * cos(launch_deg), -curl_dir * sin(launch_deg)];

    p_entry  = [p_root[0] + stem_len * dir_v[0], p_root[1] + stem_len * dir_v[1]];
    c_center = [p_entry[0] + safe_r_start * nrm_v[0], p_entry[1] + safe_r_start * nrm_v[1]];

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
    all_hws = [ for (k = [0 : n_tot - 1]) 0.5 * (w_start + (w_end - w_start) * (k / max(1, n_tot - 1))) ];
    polyline_ribbon_2d(all_pts, all_hws, end_bead_d = 1.22 * w_end);
}

module hollow_kite_2d(p_bot, p_right, p_top, p_left, w_frame) {
    strut_2d(p_bot,   p_right, w_frame);
    strut_2d(p_right, p_top,   w_frame);
    strut_2d(p_top,   p_left,  w_frame);
    strut_2d(p_left,  p_bot,   w_frame);
}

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
// 11 BUILT-IN PROCEDURAL MINI ICONS (Zero External SVGs — 100% Crisp at 8-12mm!)
// ============================================================================
module mini_badge_icon_2d(icon_name, sz) {
    r = 0.5 * sz;
    if (icon_name == "paw") {
        // Plump main pad + 4 angled toe beans!
        translate([0, -0.22 * r])
            hull() {
                translate([-0.26 * r, -0.10 * r]) circle(r = 0.30 * r, $fn = 20);
                translate([+0.26 * r, -0.10 * r]) circle(r = 0.30 * r, $fn = 20);
                translate([0, +0.22 * r]) circle(r = 0.28 * r, $fn = 20);
            }
        for ( cfg = [[-0.58, 0.24, 22], [-0.21, 0.56, 8], [0.21, 0.56, -8], [0.58, 0.24, -22]] ) {
            translate([cfg[0] * r, cfg[1] * r])
                rotate([0, 0, cfg[2]])
                    scale([0.78, 1.15])
                        circle(r = 0.21 * r, $fn = 18);
        }
    } else if (icon_name == "bone") {
        // Classic puppy dog bone!
        strut_2d([-0.55 * r, 0], [+0.55 * r, 0], 0.44 * r);
        for (sx = [-1, 1]) {
            for (sy = [-1, 1]) {
                translate([sx * 0.64 * r, sy * 0.24 * r])
                    circle(r = 0.27 * r, $fn = 20);
            }
        }
    } else if (icon_name == "bird") {
        // Cute perched songbird silhouette ("Tweety"!)
        // Plump body
        translate([-0.08 * r, -0.14 * r])
            rotate([0, 0, -14])
                scale([1.22, 0.86])
                    circle(r = 0.42 * r, $fn = 24);
        // Round head
        translate([+0.30 * r, +0.30 * r])
            circle(r = 0.33 * r, $fn = 24);
        // Crisp beak
        polygon(points = [
            [+0.56 * r, +0.40 * r],
            [+0.92 * r, +0.28 * r],
            [+0.56 * r, +0.16 * r]
        ]);
        // Fanned tail feathers
        polygon(points = [
            [-0.36 * r, -0.12 * r],
            [-0.92 * r, +0.24 * r],
            [-0.86 * r, -0.18 * r],
            [-0.32 * r, -0.34 * r]
        ]);
    } else if (icon_name == "cat") {
        // Cute cat head + pointed ears!
        translate([0, -0.12 * r])
            scale([1.08, 0.92])
                circle(r = 0.58 * r, $fn = 28);
        for (sx = [-1, 1]) {
            polygon(points = [
                [sx * 0.14 * r, +0.26 * r],
                [sx * 0.62 * r, +0.82 * r],
                [sx * 0.64 * r, +0.08 * r]
            ]);
        }
    } else if (icon_name == "heart") {
        hull() {
            translate([-0.32 * r, +0.22 * r]) circle(r = 0.38 * r, $fn = 24);
            translate([+0.32 * r, +0.22 * r]) circle(r = 0.38 * r, $fn = 24);
            translate([0, -0.68 * r]) circle(r = 0.10 * r, $fn = 16);
        }
    } else if (icon_name == "medical") {
        // Bold Hospital / Nurse / EMS Cross
        strut_2d([-0.62 * r, 0], [+0.62 * r, 0], 0.48 * r);
        strut_2d([0, -0.62 * r], [0, +0.62 * r], 0.48 * r);
    } else if (icon_name == "lab_hex") {
        // Specialty Chemical / STEM Benzene-Atom Hexagon ("Gelest"!)
        rh = 0.62 * r;
        rw = max(0.22 * r, 0.85 * min_printable_w);
        for (k = [0 : 5]) {
            p1 = polar_xy(rh, k * 60.0);
            p2 = polar_xy(rh, (k + 1) * 60.0);
            strut_2d(p1, p2, rw);
        }
        for (k = [0, 2, 4]) {
            translate(polar_xy(rh, k * 60.0))
                circle(r = 0.24 * r, $fn = 18);
        }
        circle(r = 0.20 * r, $fn = 18);
    } else if (icon_name == "star") {
        pts = [
            for (i = [0 : 9])
                polar_xy((i % 2 == 0) ? (0.88 * r) : (0.38 * r), i * 36.0)
        ];
        polygon(points = pts);
    } else if (icon_name == "tree") {
        // 3-Tier Holiday Evergreen Tree
        polygon(points = [[0, +0.88 * r], [-0.46 * r, +0.28 * r], [+0.46 * r, +0.28 * r]]);
        polygon(points = [[0, +0.48 * r], [-0.64 * r, -0.18 * r], [+0.64 * r, -0.18 * r]]);
        polygon(points = [[0, +0.06 * r], [-0.80 * r, -0.58 * r], [+0.80 * r, -0.58 * r]]);
        translate([0, -0.72 * r]) square([0.34 * r, 0.34 * r], center = true);
    } else if (icon_name == "crown") {
        // Royal 3-Peak Crown
        polygon(points = [
            [-0.72 * r, -0.48 * r], [+0.72 * r, -0.48 * r],
            [+0.82 * r, +0.34 * r], [+0.36 * r, -0.06 * r],
            [0.0,       +0.52 * r], [-0.36 * r, -0.06 * r],
            [-0.82 * r, +0.34 * r]
        ]);
        for (pt = [[-0.82 * r, +0.40 * r], [0, +0.58 * r], [+0.82 * r, +0.40 * r]]) {
            translate(pt) circle(r = 0.16 * r, $fn = 16);
        }
    } else if (icon_name == "trophy") {
        // Championship Cup + Handles + Pedestal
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
// SMART AUTO-SIZING NAME BANNER & CROWNED ICON CREST ENGINE
// ============================================================================
// Computes exact layout metrics `[eff_shape, pw, ph, h1, y1, h2, y2, icon_d, icon_y]`
// for any combination of `name_str`, `Line_2_Text`, and `Badge_Icon`!
function calc_banner_metrics(name_str, R, w_b) =
    let(
        has_l1   = (len(name_str) > 0),
        has_l2   = (len(Line_2_Text) > 0) && has_l1,
        has_icon = (Badge_Icon != "none") && has_l1,
        em1      = max(1.2, est_string_em(name_str)),
        em2      = has_l2 ? max(1.2, est_string_em(Line_2_Text)) : 0.0,

        // Resolve effective plaque shape (`auto` uses hex for short 1-4 char single-line words w/o icon,
        // and sleek chamfered crystal banner for names so long text stays big & bold!)
        resolved_shape =
            (plaque_shape != "auto") ? plaque_shape :
            (em1 <= 2.55 && !has_l2 && !has_icon) ? "center_hex" : "chamfer_plaque",

        border_pad = 2.6 * w_b,
        cham_extra = has_l2 ? (1.8 * w_b) : (1.1 * w_b),
        max_pw = (resolved_shape == "center_hex") ? (0.66 * R) : (1.56 * R),
        min_pw = (resolved_shape == "center_hex") ? (0.50 * R) : (0.60 * R),

        // Generous bold letter height + true Bold-font width padding (1.30x em) so letters NEVER kiss side borders!
        ideal_h1 = R * (has_l2 ? 0.165 : 0.205) * text_size_scale,
        req_pw_at_ideal = em1 * ideal_h1 * 1.32 + 2.0 * (border_pad + cham_extra),
        pw = max(min_pw, min(max_pw, req_pw_at_ideal)),

        inner_avail_w = max(4.0, pw - 2.0 * (border_pad + cham_extra)),
        h1 = min(ideal_h1, inner_avail_w / (em1 * 1.30)),
        h2 = has_l2 ? min(0.62 * h1, inner_avail_w / (em2 * 1.30)) : 0.0,

        line_gap = has_l2 ? (0.26 * h1) : 0.0,
        content_h = h1 + (has_l2 ? (h2 + line_gap) : 0.0),
        ph = (resolved_shape == "center_hex")
            ? max(pw * 0.88, content_h + 2.1 * border_pad)
            : max(0.32 * R, content_h + 2.05 * border_pad),

        y1 = has_l2 ? (+0.5 * (h2 + line_gap)) : 0.0,
        y2 = has_l2 ? (-0.5 * (h1 + line_gap)) : 0.0,

        icon_d = has_icon ? max(5.2 * w_b, 0.23 * R) : 0.0,
        icon_y = has_icon ? (0.5 * ph + 0.34 * icon_d) : 0.0
    )
    [resolved_shape, pw, ph, h1, y1, h2, y2, icon_d, icon_y];

// 2D Base Footprint of Plaque Shape (with `inset` >= 0 for inner dish subtraction!)
module banner_core_footprint_2d(b_shape, pw, ph, inset = 0.0) {
    iw = max(1.0, pw - 2.0 * inset);
    ih = max(1.0, ph - 2.0 * inset);

    if (b_shape == "center_hex") {
        r_hex = 0.5 * max(iw / cos(30.0), ih / cos(30.0));
        // Rotate 30 deg so top & bottom hex edges are level with horizontal text!
        rotate([0, 0, 30.0])
            circle(r = r_hex, $fn = 6);
    } else if (b_shape == "stadium_pill") {
        rad = 0.5 * ih;
        span = max(0.01, 0.5 * iw - rad);
        hull() {
            translate([-span, 0]) circle(r = rad, $fn = 36);
            translate([+span, 0]) circle(r = rad, $fn = 36);
        }
    } else if (b_shape == "scroll_ribbon") {
        // Classic Chamfered Plaque + Decorative Swallowtail Ribbon Tails (in outer footprint)
        cham = min(0.22 * ih, 0.14 * iw);
        hx = 0.5 * iw;
        hy = 0.5 * ih;
        polygon(points = [
            [-hx + cham, +hy], [+hx - cham, +hy],
            [+hx, +hy - cham], [+hx, -hy + cham],
            [+hx - cham, -hy], [-hx + cham, -hy],
            [-hx, -hy + cham], [-hx, +hy - cham]
        ]);
        if (inset <= 0.05) {
            tail_w = 0.16 * ph;
            tail_h = 0.76 * ph;
            for (sx = [-1, 1]) {
                polygon(points = [
                    [sx * (hx - 0.5), +0.5 * tail_h - 0.08 * ph],
                    [sx * (hx + tail_w), +0.5 * tail_h - 0.08 * ph],
                    [sx * (hx + 0.52 * tail_w), -0.08 * ph],
                    [sx * (hx + tail_w), -0.5 * tail_h - 0.08 * ph],
                    [sx * (hx - 0.5), -0.5 * tail_h - 0.08 * ph]
                ]);
            }
        }
    } else {
        // Default: "chamfer_plaque" — Faceted Crystal Octagon-Stadium Plaque!
        cham = min(0.22 * ih, 0.14 * iw);
        hx = 0.5 * iw;
        hy = 0.5 * ih;
        polygon(points = [
            [-hx + cham, +hy], [+hx - cham, +hy],
            [+hx, +hy - cham], [+hx, -hy + cham],
            [+hx - cham, -hy], [-hx + cham, -hy],
            [-hx, -hy + cham], [-hx, +hy - cham]
        ]);
    }
}

module plaque_full_outer_2d(name_str, R, w_b) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, R, w_b);
        b_shape = m[0]; pw = m[1]; ph = m[2]; icon_d = m[7]; icon_y = m[8];
        rim_w = 1.15 * w_b;

        union() {
            banner_core_footprint_2d(b_shape, pw, ph, 0.0);
            if (icon_d > 0) {
                translate([0, icon_y])
                    circle(d = icon_d + 2.2 * rim_w, $fn = 36);
            }
        }
    }
}

module plaque_recess_cavity_2d(name_str, R, w_b) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, R, w_b);
        b_shape = m[0]; pw = m[1]; ph = m[2]; icon_d = m[7]; icon_y = m[8];
        rim_w = 1.15 * w_b;

        difference() {
            union() {
                banner_core_footprint_2d(b_shape, pw, ph, rim_w);
                if (icon_d > 0) {
                    translate([0, icon_y])
                        circle(d = icon_d + 0.35 * rim_w, $fn = 36);
                }
            }
            plaque_raised_graphics_2d(name_str, R, w_b);
        }
    }
}

module plaque_raised_graphics_2d(name_str, R, w_b) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, R, w_b);
        h1 = m[3]; y1 = m[4]; h2 = m[5]; y2 = m[6]; icon_d = m[7]; icon_y = m[8];

        union() {
            translate([0, y1])
                text(
                    text   = name_str,
                    size   = h1,
                    font   = text_font,
                    halign = "center",
                    valign = "center",
                    $fn    = 36
                );
            if (h2 > 0) {
                translate([0, y2])
                    text(
                        text   = Line_2_Text,
                        size   = h2,
                        font   = text_font,
                        halign = "center",
                        valign = "center",
                        $fn    = 32
                    );
            }
            if (icon_d > 0) {
                translate([0, icon_y])
                    mini_badge_icon_2d(Badge_Icon, 0.84 * icon_d);
            }
        }
    }
}

module plaque_raised_rim_and_text_2d(name_str, R, w_b) {
    if (len(name_str) > 0) {
        difference() {
            plaque_full_outer_2d(name_str, R, w_b);
            plaque_recess_cavity_2d(name_str, R, w_b);
        }
    }
}

// ============================================================================
// 6-ZONE PROCEDURAL SNOWFLAKE ARMS & FILIGREE MODULES
// ============================================================================
module zone1_center_hub_2d(n_arms, R, dna, w_b, w_f) {
    hub_style = dna[0];
    r_hub = R * dna[6];
    half_ang = 180.0 / n_arms;

    if (hub_style == 0) {
        r_star = 0.72 * r_hub;
        r_val  = 0.34 * r_hub;
        pts = [ for (i = [0 : 2 * n_arms - 1]) polar_xy((i % 2 == 0) ? r_star : r_val, i * half_ang) ];
        polygon(points = pts);
        dihedral_symmetry_2d(n_arms) {
            spear_strut_2d([0, 0], polar_xy(1.06 * r_hub, half_ang), w_f, 0.65 * w_f);
        }
    } else if (hub_style == 1) {
        r_ring = 0.78 * r_hub;
        dihedral_symmetry_2d(n_arms) {
            strut_2d(polar_xy(r_ring, 0), polar_xy(r_ring, half_ang), w_b);
            strut_2d(polar_xy(r_hub * 1.12, 0), polar_xy(r_hub * 1.04, half_ang), w_f);
        }
    } else if (hub_style == 2) {
        r_inner_v = 0.46 * r_hub;
        dihedral_symmetry_2d(n_arms) {
            strut_2d([0, 0], [0, r_hub], w_b);
            strut_2d([0, r_hub * 1.05], polar_xy(r_inner_v, half_ang), w_f);
            strut_2d([0, 0.56 * r_hub], polar_xy(0.92 * r_hub, half_ang), w_f);
        }
    } else if (hub_style == 3) {
        r_med = 1.22 * r_hub;
        difference() {
            circle(r = r_med + 0.5 * w_b, $fn = 56);
            circle(r = max(0.5, r_med - 0.5 * w_b), $fn = 56);
        }
        r_eye = max(1.6 * w_b, 0.34 * r_med);
        difference() {
            circle(r = r_eye + 0.45 * w_f, $fn = 36);
            circle(r = max(0.5, r_eye - 0.45 * w_f), $fn = 36);
        }
        dihedral_symmetry_2d(n_arms) {
            strut_2d([0, r_eye], [0, r_med], w_f);
            p0 = [0, r_eye + 0.14 * r_med];
            p1 = polar_xy(0.76 * r_med, half_ang * 0.48);
            p2 = polar_xy(0.94 * r_med, half_ang * 0.85);
            p3 = polar_xy(0.74 * r_med, half_ang);
            pts = [ for (i = [0 : 10]) bezier3(p0, p1, p2, p3, i / 10) ];
            hws = [ for (i = [0 : 10]) 0.46 * w_f ];
            polyline_ribbon_2d(pts, hws);
        }
    } else {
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

module zone2_half_spine_2d(R, dna, w_sp, w_f, has_text) {
    hub_style   = dna[0];
    spine_style = dna[1];
    r_hub = R * dna[6];
    r_start =
        has_text ? 0.0 :
        (hub_style == 1) ? (0.76 * r_hub) :
        (hub_style == 3) ? (1.22 * r_hub * 0.34) :
        (hub_style == 4) ? (0.56 * r_hub) : 0.0;
    r_end = R * 0.90;

    if (spine_style == 1 && R >= 32.0) {
        r_split_lo = max(r_start + 2.5, R * 0.24);
        r_split_hi = R * 0.58;
        half_gap = max(0.65 * w_f, R * 0.034);
        strut_2d([0, r_start], [0, r_split_lo], w_sp);
        strut_2d([0, r_split_lo], [half_gap, 0.5 * (r_split_lo + r_split_hi)], 0.86 * w_sp);
        strut_2d([half_gap, 0.5 * (r_split_lo + r_split_hi)], [0, r_split_hi], 0.86 * w_sp);
        strut_2d([0, r_split_hi], [0, r_end], w_sp, 0.84 * w_sp);
    } else if (spine_style == 2) {
        strut_2d([0, r_start], [0, r_end], w_sp, 0.84 * w_sp);
        for (u = [0.34, 0.56]) {
            translate([0, R * u])
                rotate([0, 0, 45])
                    square([1.45 * w_sp, 1.45 * w_sp], center = true);
        }
    } else {
        strut_2d([0, r_start], [0, r_end], w_sp, 0.84 * w_sp);
    }
}

module zone3_half_web_2d(n_arms, R, dna, w_b, w_f) {
    web_style = dna[2];
    r_hub = R * dna[6];
    r_web = R * dna[7];
    half_ang = 180.0 / n_arms;

    if (web_style == 1) {
        p_valley_lo = polar_xy(0.68 * r_web, half_ang);
        p_valley_hi = polar_xy(0.96 * r_web, half_ang);
        strut_2d([0, r_web], p_valley_lo, w_b);
        strut_2d([0, 0.64 * r_web], p_valley_hi, w_f);
        if (dna[12] == 1) {
            translate(p_valley_hi) circle(d = 1.55 * w_f, $fn = 18);
        }
    } else if (web_style == 2) {
        p_bot   = polar_xy(max(r_hub * 0.92, 0.50 * r_web), half_ang);
        p_top   = polar_xy(1.12 * r_web, half_ang);
        p_spine = [0, 0.80 * r_web];
        strut_2d(p_bot, p_spine, w_b);
        strut_2d(p_spine, p_top, w_b);
        if ((1.12 * r_web - 0.50 * r_web) > 4.2 * w_f) {
            p_bot_in   = polar_xy(max(r_hub * 0.92, 0.50 * r_web) + 1.9 * w_f, half_ang);
            p_top_in   = polar_xy(1.12 * r_web - 1.9 * w_f, half_ang);
            p_spine_in = polar_xy(0.80 * r_web, half_ang * 0.38);
            strut_2d(p_bot_in, p_spine_in, 0.90 * w_f);
            strut_2d(p_spine_in, p_top_in, 0.90 * w_f);
        }
    } else if (web_style == 3) {
        p0 = [0, 1.06 * r_web];
        p3 = polar_xy(0.76 * r_web, half_ang);
        p1 = polar_xy(1.04 * r_web, half_ang * 0.38);
        p2 = polar_xy(0.94 * r_web, half_ang * 0.78);
        pts = [ for (i = [0 : 14]) bezier3(p0, p1, p2, p3, i / 14) ];
        hws = [ for (i = [0 : 14]) 0.5 * w_b ];
        polyline_ribbon_2d(pts, hws);
        strut_2d([0, 0.62 * r_web], p3, w_f);
    } else if (web_style == 4) {
        r_halo = 0.92 * r_web;
        n_seg = 12;
        pts = [ for (i = [0 : n_seg]) polar_xy(r_halo, (i / n_seg) * half_ang) ];
        hws = [ for (i = [0 : n_seg]) 0.5 * w_b ];
        polyline_ribbon_2d(pts, hws);
        strut_2d(polar_xy(r_halo - 1.2 * w_f, half_ang), polar_xy(r_halo + 2.2 * w_f, half_ang), w_f, 0.65 * w_f);
    }
}

module zone4_half_inner_scrolls_2d(n_arms, R, dna, w_b, w_f) {
    sc_style = dna[3];
    r_root   = R * (dna[8] + 0.08);
    sc_scale = dna[9] * (6.0 / n_arms);
    half_ang = 180.0 / n_arms;

    if (sc_style == 1) {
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

module zone5_half_outer_motif_2d(n_arms, R, dna, w_b, w_f) {
    out_style = dna[4];
    r_out     = R * dna[10];
    chev_ang  = dna[11];
    sc_scale  = dna[9] * (6.0 / n_arms);

    if (out_style == 0) {
        lengths = [0.27 * R, 0.21 * R, 0.13 * R];
        roots   = [r_out - 0.04 * R, r_out + 0.09 * R, r_out + 0.20 * R];
        for (i = [0 : 2]) {
            p0 = [0, roots[i]];
            p1 = [p0[0] + lengths[i] * sin(chev_ang), p0[1] + lengths[i] * cos(chev_ang)];
            spear_strut_2d(p0, p1, w_b, 0.65 * w_f);
            if (i == 0 && dna[13] == 1) {
                pm = [0.55 * p1[0], p0[1] + 0.55 * (p1[1] - p0[1])];
                ps = [pm[0] + 0.075 * R * sin(chev_ang - 42.0), pm[1] + 0.075 * R * cos(chev_ang - 42.0)];
                spear_strut_2d(pm, ps, w_f, 0.65 * w_f);
            }
        }
    } else if (out_style == 1) {
        for (i = [0 : 3]) {
            u = i / 3.0;
            rr = (r_out - 0.05 * R) + u * 0.25 * R;
            LL = (0.26 - 0.14 * u) * R * (6.0 / n_arms);
            spear_strut_2d([0, rr], [LL * sin(chev_ang), rr + LL * cos(chev_ang)], (i < 2) ? w_b : w_f, 0.65 * w_f);
        }
    } else if (out_style == 2) {
        victorian_scroll_2d(
            p_root       = [0, r_out - 0.02 * R],
            launch_deg   = 52.0,
            stem_len     = R * 0.20 * sc_scale,
            coil_r_start = R * 0.115 * sc_scale,
            coil_r_end   = R * 0.032 * sc_scale,
            coil_turns   = 1.22,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
        p_b0 = [0, r_out + 0.16 * R];
        spear_strut_2d(p_b0, [0.14 * R * sin(54.0), p_b0[1] + 0.14 * R * cos(54.0)], w_b, 0.65 * w_f);
    } else if (out_style == 3) {
        victorian_scroll_2d(
            p_root       = [0, r_out - 0.04 * R],
            launch_deg   = 58.0,
            stem_len     = R * 0.175 * sc_scale,
            coil_r_start = R * 0.102 * sc_scale,
            coil_r_end   = R * 0.029 * sc_scale,
            coil_turns   = 1.20,
            curl_dir     = 1,
            w_start      = w_b,
            w_end        = w_f
        );
        for (i = [0 : 1]) {
            rr = r_out + (0.11 + 0.10 * i) * R;
            LL = (0.19 - 0.06 * i) * R;
            spear_strut_2d([0, rr], [LL * sin(chev_ang), rr + LL * cos(chev_ang)], w_b, 0.65 * w_f);
        }
    } else {
        p0 = [0, r_out - 0.03 * R];
        p_stem = [0.16 * R * sin(chev_ang), p0[1] + 0.16 * R * cos(chev_ang)];
        strut_2d(p0, p_stem, w_b);
        u_dir = [sin(chev_ang), cos(chev_ang)];
        n_dir = [cos(chev_ang), -sin(chev_ang)];
        d_len = 0.11 * R;
        d_wid = max(1.8 * w_f, 0.052 * R);
        p_d_tip = [p_stem[0] + d_len * u_dir[0], p_stem[1] + d_len * u_dir[1]];
        p_d_l   = [p_stem[0] + 0.5 * d_len * u_dir[0] + d_wid * n_dir[0], p_stem[1] + 0.5 * d_len * u_dir[1] + d_wid * n_dir[1]];
        p_d_r   = [p_stem[0] + 0.5 * d_len * u_dir[0] - d_wid * n_dir[0], p_stem[1] + 0.5 * d_len * u_dir[1] - d_wid * n_dir[1]];
        hollow_kite_2d(p_stem, p_d_l, p_d_tip, p_d_r, w_f);
        p_u0 = [0, r_out + 0.11 * R];
        spear_strut_2d(p_u0, [0.14 * R * sin(chev_ang), p_u0[1] + 0.14 * R * cos(chev_ang)], w_b, 0.68 * w_f);
    }
}

module zone6_half_tip_2d(R, dna, w_sp, w_b, w_f) {
    tip_style = dna[5];
    if (tip_style == 1) {
        r_bot = 0.81 * R; r_mid = 0.905 * R; r_top = 1.00 * R;
        w_kite = max(2.2 * w_b, 0.088 * R);
        strut_2d([0, r_bot], [w_kite, r_mid], w_b);
        strut_2d([w_kite, r_mid], [0, r_top], w_b, 0.78 * w_b);
    } else if (tip_style == 2) {
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.72 * w_b);
        p0 = [0, 0.83 * R]; p1 = [0.065 * R, 0.89 * R];
        p2 = [0.095 * R, 0.95 * R]; p3 = [0.042 * R, 0.965 * R];
        pts = [ for (i = [0 : 10]) bezier3(p0, p1, p2, p3, i / 10) ];
        hws = [ for (i = [0 : 10]) 0.5 * (w_b - 0.18 * w_b * (i / 10)) ];
        polyline_ribbon_2d(pts, hws, end_bead_d = 1.15 * w_f);
    } else if (tip_style == 3) {
        strut_2d([0, 0.82 * R], [0, 0.90 * R], w_sp);
        spear_strut_2d([0, 0.88 * R], [0.072 * R, 0.99 * R], w_b, 0.68 * w_f);
        spear_strut_2d([0, 0.90 * R], [0, 0.965 * R], 0.85 * w_b, 0.65 * w_f);
    } else if (tip_style == 4) {
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.70 * w_b);
        strut_2d([0, 0.90 * R], [0.085 * R, 0.90 * R], w_b, 0.72 * w_f);
        translate([0, 0.90 * R]) circle(d = 1.6 * w_b, $fn = 18);
    } else {
        spear_strut_2d([0, 0.82 * R], [0, 1.00 * R], w_sp, 0.70 * w_b);
        spear_strut_2d([0, 0.85 * R], [0.088 * R, 0.945 * R], w_b, 0.68 * w_f);
    }
}

// ============================================================================
// HANGING LOOP & PRESENT GIFT-TAG RIBBON SLOT SYSTEM
// ============================================================================
module ornament_ring_outer_2d(R) {
    if (ring_style == "gift_ribbon_slot") {
        // Wide Stadium Ribbon Slot Boss for tying onto wrapped Christmas presents!
        yc = R + 0.5 * ribbon_boss_h - 0.75 * eff_ring_wall;
        span = 0.5 * (ribbon_boss_w - ribbon_boss_h);
        hull() {
            translate([-span, yc]) circle(d = ribbon_boss_h, $fn = 32);
            translate([+span, yc]) circle(d = ribbon_boss_h, $fn = 32);
        }
        strut_2d([0, R - 0.8 * W_base], [0, yc - 0.25 * ribbon_boss_h], max(1.4 * W_spine, 0.55 * ribbon_boss_h), 0.80 * ribbon_boss_h);
    } else if (ring_style == "valley_collar") {
        rc = [0.52 * eff_ring_od + 0.55 * W_spine, 0.83 * R];
        translate(rc) circle(d = eff_ring_od, $fn = 36);
        strut_2d([0, rc[1] - 0.04 * R], rc, max(eff_ring_wall, W_base));
        strut_2d([0, rc[1] + 0.03 * R], rc, eff_ring_wall);
    } else if (ring_style == "tip_point" || ring_style == "keychain_heavy" || ring_style == "dual_garland") {
        y_ofs = R + 0.5 * eff_ring_od - 0.82 * eff_ring_wall;
        signs = (ring_style == "dual_garland") ? [1.0, -1.0] : [1.0];
        for (sgn = signs) {
            rc = [0.0, sgn * y_ofs];
            translate(rc) circle(d = eff_ring_od, $fn = 36);
            strut_2d(
                [0.0, sgn * (R - 0.75 * W_base)],
                [0.0, rc[1] - sgn * 0.30 * eff_ring_od],
                max(1.22 * W_spine, 0.44 * eff_ring_od),
                0.70 * eff_ring_od
            );
        }
    }
}

module ornament_ring_holes_2d(R) {
    if (ring_style == "gift_ribbon_slot") {
        yc = R + 0.5 * ribbon_boss_h - 0.75 * eff_ring_wall;
        span = max(0.01, 0.5 * (ribbon_slot_w - ribbon_slot_h));
        hull() {
            translate([-span, yc]) circle(d = ribbon_slot_h, $fn = 28);
            translate([+span, yc]) circle(d = ribbon_slot_h, $fn = 28);
        }
    } else if (ring_style == "valley_collar") {
        rc = [0.52 * eff_ring_od + 0.55 * W_spine, 0.83 * R];
        translate(rc) circle(d = eff_ring_id, $fn = 36);
    } else if (ring_style == "tip_point" || ring_style == "keychain_heavy" || ring_style == "dual_garland") {
        y_ofs = R + 0.5 * eff_ring_od - 0.82 * eff_ring_wall;
        signs = (ring_style == "dual_garland") ? [1.0, -1.0] : [1.0];
        for (sgn = signs) {
            translate([0.0, sgn * y_ofs]) circle(d = eff_ring_id, $fn = 36);
        }
    }
}

// ============================================================================
// COMPLETE 2D & 3D PERSONALIZED SNOWFLAKE ASSEMBLY
// ============================================================================
module snowflake_filigree_body_2d(seed_idx, name_str) {
    dna = snowflake_dna(seed_idx);
    has_text = (len(name_str) > 0);

    difference() {
        union() {
            if (eff_fillet > 0.02) {
                offset(r = -eff_fillet, $fn = 14)
                    offset(r = +eff_fillet, $fn = 14)
                        union() {
                            zone1_center_hub_2d(eff_arms, R_flake, dna, W_base, W_fine);
                            dihedral_symmetry_2d(eff_arms) {
                                zone2_half_spine_2d(R_flake, dna, W_spine, W_fine, has_text);
                                zone3_half_web_2d(eff_arms, R_flake, dna, W_base, W_fine);
                                zone4_half_inner_scrolls_2d(eff_arms, R_flake, dna, W_base, W_fine);
                                zone5_half_outer_motif_2d(eff_arms, R_flake, dna, W_base, W_fine);
                                zone6_half_tip_2d(R_flake, dna, W_spine, W_base, W_fine);
                            }
                            ornament_ring_outer_2d(R_flake);
                        }
            } else {
                zone1_center_hub_2d(eff_arms, R_flake, dna, W_base, W_fine);
                dihedral_symmetry_2d(eff_arms) {
                    zone2_half_spine_2d(R_flake, dna, W_spine, W_fine, has_text);
                    zone3_half_web_2d(eff_arms, R_flake, dna, W_base, W_fine);
                    zone4_half_inner_scrolls_2d(eff_arms, R_flake, dna, W_base, W_fine);
                    zone5_half_outer_motif_2d(eff_arms, R_flake, dna, W_base, W_fine);
                    zone6_half_tip_2d(R_flake, dna, W_spine, W_base, W_fine);
                }
                ornament_ring_outer_2d(R_flake);
            }
            // Fuse personalized plaque base cleanly into the snowflake core & radial arms!
            plaque_full_outer_2d(name_str, R_flake, W_base);
        }
        ornament_ring_holes_2d(R_flake);
    }
}

// Base part (`Slot 1 / Primary Color`) for item `item_idx` at local `(dx, dy)`
module snowflake_slot1_base_3d(item_idx, dx = 0.0, dy = 0.0) {
    name_str = item_primary_text(item_idx);
    seed_idx = item_seed_idx(item_idx);
    has_text = (len(name_str) > 0);
    eff_floor_h = min(max(0.40, plaque_floor_thickness), thickness - 0.40);
    eff_top_z   = thickness + text_proud_height;

    translate([dx, dy + flake_cell_y_shift, 0]) {
        if (color_mode == "one_color") {
            union() {
                difference() {
                    linear_extrude(height = thickness, convexity = 12)
                        snowflake_filigree_body_2d(seed_idx, name_str);
                    if (has_text) {
                        translate([0, 0, eff_floor_h])
                            linear_extrude(height = eff_top_z + 1.0, convexity = 10)
                                plaque_recess_cavity_2d(name_str, R_flake, W_base);
                    }
                }
                if (has_text) {
                    linear_extrude(height = eff_top_z, convexity = 12)
                        plaque_raised_rim_and_text_2d(name_str, R_flake, W_base);
                }
            }
        } else {
            // 2-Color Base: full snowflake + 0.80mm plaque floor + pedestal up to `thickness` (0 swaps below `thickness`!)
            union() {
                difference() {
                    linear_extrude(height = thickness, convexity = 12)
                        snowflake_filigree_body_2d(seed_idx, name_str);
                    if (has_text) {
                        translate([0, 0, eff_floor_h])
                            linear_extrude(height = thickness + 1.0, convexity = 10)
                                plaque_recess_cavity_2d(name_str, R_flake, W_base);
                    }
                }
                if (has_text) {
                    linear_extrude(height = thickness, convexity = 12)
                        plaque_raised_rim_and_text_2d(name_str, R_flake, W_base);
                }
            }
        }
    }
}

// Accent part (`Slot 2 / Accent Color`, sitting strictly from `z = thickness .. thickness + text_proud_height`)
module snowflake_slot2_accent_3d(item_idx, dx = 0.0, dy = 0.0) {
    if (color_mode != "one_color") {
        name_str = item_primary_text(item_idx);
        seed_idx = item_seed_idx(item_idx);
        has_text = (len(name_str) > 0);

        translate([dx, dy + flake_cell_y_shift, 0]) {
            union() {
                if (has_text) {
                    translate([0, 0, thickness])
                        linear_extrude(height = text_proud_height, convexity = 12)
                            plaque_raised_rim_and_text_2d(name_str, R_flake, W_base);
                }
                if (color_mode == "two_color_full_crest") {
                    inset_c = max(0.22, min(0.30 * W_base, 0.40));
                    translate([0, 0, thickness])
                        linear_extrude(height = 0.65 * text_proud_height, convexity = 12)
                            difference() {
                                offset(r = -inset_c, $fn = 12)
                                    snowflake_filigree_body_2d(seed_idx, "");
                                if (has_text) {
                                    plaque_full_outer_2d(name_str, R_flake, W_base);
                                }
                                ornament_ring_holes_2d(R_flake);
                            }
                }
            }
        }
    }
}

// ============================================================================
// PRINTER-AWARE HONEYCOMB & GRID PLATE PACKER (Top-Level `color()` Safe!)
// ============================================================================
function plate_row_cols(r, cols_even, cols_odd) =
    ((r % 2 == 1) && use_hex_pack) ? cols_odd : cols_even;

function plate_items_before_row(r, cols_even, cols_odd) =
    (r <= 0) ? 0 :
    [ for (k = [0 : r - 1]) plate_row_cols(k, cols_even, cols_odd) ] * [ for (k = [0 : r - 1]) 1 ];

function find_rows_needed(n_items, cols_even, cols_odd, r_try = 1) =
    (plate_items_before_row(r_try, cols_even, cols_odd) >= n_items || r_try >= max_rows_bed)
        ? r_try
        : find_rows_needed(n_items, cols_even, cols_odd, r_try + 1);

function calc_plate_placements(plate_idx) =
    let(
        n_items   = items_on_plate(plate_idx),
        start_idx = (plate_idx - 1) * max_per_plate
    )
    (n_items <= 0) ? [] :
    (n_items == 1) ? [[0.0, 0.0, start_idx]] :
    let(
        target_cols_even = min(max_cols_even, max(1, ceil(sqrt(n_items * (pitch_y / pitch_x))))),
        cols_even_used =
            (find_rows_needed(n_items, target_cols_even, max(1, min(max_cols_odd, target_cols_even))) <= max_rows_bed)
                ? target_cols_even
                : max_cols_even,
        even_stagger_fits = ((cols_even_used * pitch_x - batch_spacing + 0.5 * pitch_x) <= bed_safe_x + 0.01),
        cols_odd_used = use_hex_pack
            ? (even_stagger_fits ? cols_even_used : max(1, cols_even_used - 1))
            : cols_even_used,
        rows_used = find_rows_needed(n_items, cols_even_used, cols_odd_used),
        raw_pos = [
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
                    [x0 + c * pitch_x, y0, start_idx + prev_cnt + c]
        ],
        xs = [ for (p = raw_pos) p[0] ],
        ys = [ for (p = raw_pos) p[1] ],
        cx_shift = -0.5 * (min(xs) + max(xs)),
        cy_shift = -0.5 * (min(ys) + max(ys))
    )
    [ for (p = raw_pos) [p[0] + cx_shift, p[1] + cy_shift, p[2]] ];

// NOTE: Top-level `color(primary_color)` and `color(accent_color)` are NEVER wrapped inside
// a parent `translate()` so MakerWorld PMM v0.10.0+ lazy-union exports 2 distinct color volumes!
module render_snowflake_plate(plate_idx, x_plate_shift = 0.0) {
    placements = calc_plate_placements(plate_idx);
    if (len(placements) > 0) {
        if (export_part != "accent_only") {
            color(primary_color) {
                for (p = placements) {
                    snowflake_slot1_base_3d(p[2], p[0] + x_plate_shift, p[1]);
                }
            }
        }
        if (color_mode != "one_color" && export_part != "base_only") {
            color(accent_color) {
                for (p = placements) {
                    snowflake_slot2_accent_3d(p[2], p[0] + x_plate_shift, p[1]);
                }
            }
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() {
    render_snowflake_plate(1, 0.0);
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_snowflake_plate(2, 0.0);
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_snowflake_plate(3, 0.0);
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_snowflake_plate(4, 0.0);
    }
}

module mw_assembly_view() {
    active_plates = max(1, ceil(total_qty / max_per_plate));
    plate_stride_x = bed_safe_x + 28.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    if (export_part != "accent_only") {
        color(primary_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    snowflake_slot1_base_3d(p[2], p[0] + x_sh, p[1]);
                }
            }
        }
    }
    if (color_mode != "one_color" && export_part != "base_only") {
        color(accent_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    snowflake_slot2_accent_3d(p[2], p[0] + x_sh, p[1]);
                }
            }
        }
    }
}

if (cli_preview) {
    mw_assembly_view();
}
