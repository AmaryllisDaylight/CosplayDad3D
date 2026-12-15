// ============================================================================
// CosplayDad3D — Personalized Family, Pet & Keepsake Christmas Tree Studio (.SCAD)
// Built for MakerWorld Parametric Model Maker (PMM v0.10.0+ & Manifold Engine)
// Author: @CosplayDad3D
//
// WHY THIS CHRISTMAS TREE CUSTOMIZER STANDS OUT ON MAKERWORLD:
//   1. Family + Pet Ornaments on the Same Build Plate (Tab 1):
//      Type up to 6 Family / Kid / Coworker names ("Mia", "Maggie", "Kevin",
//      "Heather", "The Miller's") AND up to 4 Pet names ("Rover", "Luna",
//      "Max", "Tweety") — Pet ornaments automatically get their own cute
//      Paw Print, Dog Bone, Cat, Bird, or Bunny badge right on the same plate!
//   2. 6 Hand-Crafted Heirloom Christmas Tree Designs (Not Messy Random RNG!):
//      - Design 1: Victorian Scrollwork Filigree Tree (C-scrolls, lyres & star)
//      - Design 2: Nordic Geometric Lattice Tree (Diamonds & faceted chevrons)
//      - Design 3: Starlight & Snowflake Cutout Tree (Scalloped pine + stars)
//      - Design 4: Scandinavian Herringbone Tree (Modern pine-needle chevron ribs)
//      - Design 5: Evergreen Boughs & Baubles Tree (Curved boughs & ornaments)
//      - Design 6: Radiant Bethlehem Starburst Tree (12-ray lace starburst)
//      Pick one favorite design for a matching set, or choose "Curated Variety
//      Mix" to cycle cleanly through all 6 heirloom designs across your plate!
//   3. 1-Color Default (No AMS Needed!) + Optional 2-Color AMS Contrast:
//      Default 1-Color mode prints bold raised letters & borders over a 0.80 mm
//      translucent lit-glow plaque floor (holds apostrophes ', 'i' dots, paw
//      toe-beans & '0'/'e'/'a' centers 100% solid — zero loose islands — and
//      glows warmly in front of Christmas tree lights!). Optional 2-Color AMS
//      mode colors only the top relief layers for fast, low-waste swaps!
//   4. Smart Alternating Up/Down Tree Zipper Nesting & Multi-Plate Overflow:
//      Nests upright and 180-deg inverted triangles side-by-side to pack up to
//      40% more trees per Bambu A1 Mini, P2S/P1S/X1C/A1, or H2D/H2S plate across
//      `mw_plate_1` .. `mw_plate_4` + `mw_assembly_view`.
// ============================================================================

/* [1. Quick Personalizer — Family Names, Pet Names & Tree Style] */

// Choose Personalized Family & Pet Ornaments (uses Names below) or Blank No-Text Christmas Trees
preset_mode = "custom_names"; // [custom_names:Personalized Family & Pet Trees (Uses Names Below), blank_pack:Classic Blank Christmas Trees (No Text)]

// Pick one signature Christmas tree design, or cycle through all 6 curated designs across your batch!
tree_design = "curated_mix"; // [curated_mix:Curated Variety Mix (Cycles Through All 6 Designs!), victorian_filigree:Design 1 - Victorian Scrollwork Filigree Tree, nordic_lattice:Design 2 - Nordic Geometric Diamond Lattice Tree, starlight_cutout:Design 3 - Starlight & Snowflake Cutout Tree, pine_herringbone:Design 4 - Scandinavian Herringbone Pine-Rib Tree, festive_baubles:Design 5 - Evergreen Boughs & Baubles Tree, bethlehem_burst:Design 6 - Radiant Bethlehem Starburst Tree]

// Family / Person Name #1 (Supports apostrophes like The Miller's, spaces, &, #, - ; type PLAIN for a blank tree)
Name_1 = "Mia";

// Family / Person Name #2 (Leave blank to skip)
Name_2 = "Maggie";

// Family / Person Name #3 (Leave blank to skip)
Name_3 = "Kevin";

// Family / Person Name #4 (Leave blank to skip)
Name_4 = "Heather";

// Family / Person Name #5 (Leave blank to skip)
Name_5 = "";

// Family / Person Name #6 (Leave blank to skip)
Name_6 = "";

// Optional icon crowned above Family / Person Name plaques (Pets use their own Pet Icon below!)
Family_Badge_Icon = "none"; // [none:No Icon (Text Only), star:Festive Star, heart:Heart (Family / Couples), crown:Royal Crown (Kids / Princess), snowflake:Frost Crystal Star, bell:Holiday Bell, tree:Mini Pine Tree, medical:Medical Cross (Hospital / Nurse / EMS), lab_hex:Molecule Hex (Science / Chem / Tech), trophy:Championship Trophy, paw:Paw Print, bone:Dog Bone, cat:Cat Silhouette, bird:Little Songbird]

// Pet Name #1 (Leave blank if no pets — automatically gets Pet 1 Icon below!)
Pet_Name_1 = "Rover";

// Icon crowned on Pet #1's Christmas Tree
Pet_1_Icon = "paw"; // [paw:Paw Print (Dog / Cat), bone:Dog Bone (Puppy / Dog), cat:Cat Silhouette (Kitty), bird:Little Songbird (Pet Bird), bunny:Bunny Rabbit, heart:Heart (Beloved Pet), star:Festive Star, none:No Icon]

// Pet Name #2 (Leave blank to skip — uses Pet 2 Icon below!)
Pet_Name_2 = "";

// Icon crowned on Pet #2's Christmas Tree
Pet_2_Icon = "cat"; // [paw:Paw Print (Dog / Cat), bone:Dog Bone (Puppy / Dog), cat:Cat Silhouette (Kitty), bird:Little Songbird (Pet Bird), bunny:Bunny Rabbit, heart:Heart (Beloved Pet), star:Festive Star, none:No Icon]

// Pet Name #3 (Leave blank to skip — uses Pet 3 & 4 Icon below)
Pet_Name_3 = "";

// Pet Name #4 (Leave blank to skip — uses Pet 3 & 4 Icon below)
Pet_Name_4 = "";

// Icon crowned on Pet #3 & Pet #4
Pet_3_4_Icon = "paw"; // [paw:Paw Print (Dog / Cat), bone:Dog Bone (Puppy / Dog), cat:Cat Silhouette (Kitty), bird:Little Songbird (Pet Bird), bunny:Bunny Rabbit, heart:Heart (Beloved Pet), star:Festive Star, none:No Icon]

// Optional 2nd smaller line under every name (e.g. "2026", "1st Xmas", "The Millers" — leave blank for big single line!)
Line_2_Text = "";

// Select your 3D printer build plate so batch layouts & margins auto-fit
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180 x 180 mm), 220x220:Standard 220 x 220 mm Bed, 256x228:Bambu X1C / P1S Cutter-Safe (256 x 228 mm), 256x256:Bambu P2S / P1S / X1C / A1 Full (256 x 256 mm), 300x320:Bambu H2D / H2C Dual Nozzle (300 x 320 mm), 340x320:Bambu H2S / H2D Large Bed (340 x 320 mm), custom:Custom Bed Size (Set in Tab 4)]

// 1-Color Default (prints cleanly on ANY printer with zero swaps!) or Optional 2-Color AMS Contrast
color_mode = "one_color"; // [one_color:1-Color Raised Relief (Default - No AMS Needed!), two_color_ams:2-Color Optional (Tree Base + Colored Name & Border), two_color_full_crest:2-Color Full Holiday Crest (Colored Name + Tree Trim)]

/* [2. Size, Plaque Placement & Hanging Loop] */

// Kid-friendly size presets (Classic Tree Ornament is 96 mm tall x 75 mm wide)
size_preset = "tree_96"; // [charm_68:Kids Stocking Stuffer / Backpack Charm (68 mm - Fast Print!), tree_96:Standard Christmas Tree Ornament (96 mm), large_115:Large Family / Pet Keepsake (115 mm), door_150:Door / Wreath Sign (150 mm), giant_210:Giant Window Centerpiece (210 mm), custom_size:Custom Tree Height (Use Slider Below)]

// Custom Christmas tree height in mm (only used when Size Preset = Custom Tree Height)
custom_height_mm = 96.0; // [50.0:1.0:295.0]

// Tree width-to-height proportion (0.78 = classic fuller evergreen; 0.66 = tall slender alpine fir)
tree_width_ratio = 0.78; // [0.62:0.02:0.92]

// Where the personalized name banner sits on the Christmas tree
plaque_position = "lower_bough"; // [lower_bough:Lower-Middle Bough (Best Balance of Big Text + Tree Top!), center_heart:Center Heart of Tree, base_pedestal:Bottom Trunk Pedestal (Leaves 100% of Tree Canopy Open!)]

// Name plaque frame shape (Auto uses a neat badge on short names & widens smoothly on longer names!)
plaque_shape = "auto"; // [auto:Smart Auto-Fit Banner (Best for Any Name Length!), chamfer_plaque:Faceted Crystal Plaque, stadium_pill:Smooth Rounded Stadium Pill, scroll_ribbon:Festive Swallowtail Scroll Ribbon]

// Hanging loop style at the top apex of the Christmas tree
ring_style = "top_ring"; // [top_ring:Classic Top Eyelet Ring (Twine, Hooks & 3mm Ribbon), gift_ribbon_slot:Wide Gift-Tag Ribbon Slot (Tie onto Wrapped Presents!), keychain_heavy:Heavy-Duty Backpack Keyring Loop, none:No Ring (Window Cling / Table Scatter / Sign)]

// Number of blank trees when Preset Mode = Classic Blank Christmas Trees (6 = 1 of each design in Curated Mix!)
blank_pack_quantity = 6; // [1:1:36]

// Fill Plate 1 to maximum safe capacity when printing Blank Trees (or duplicates of a single name)
fill_single_plate = false;

/* [3. Font & Filament Colors] */

// Choose any font in MakerWorld's font picker (Bold fonts print crispest on 0.4mm nozzles!)
text_font = "Liberation Sans:style=Bold"; // font

// Fine-tune name letter size multiplier
text_size_scale = 1.00; // [0.75:0.05:1.30]

// Primary tree filament color (AMS Slot 1 — e.g. Crisp Snow White or Pine Green)
primary_color = "#F6F7F9"; // color

// Optional 2nd color for Raised Name, Pet Icon & Border (AMS Slot 2 — used when Color Mode is 2-Color)
accent_color = "#C62828"; // color

/* [4. Advanced Nozzle, Nesting & Dimensions] */

// Tree body thickness (mm; 2.0 mm = 10 layers at 0.20 mm layer height)
thickness = 2.0; // [1.2:0.2:4.2]

// Extra raised height of Name, Icon & Plaque Rim above tree body (mm; makes 1-color pop & enables layer-swap!)
text_proud_height = 0.60; // [0.20:0.10:1.40]

// Solid translucent lit-glow floor thickness inside the name plaque (mm; 0.80 mm = 4 solid layers — holds apostrophes & '0'/'e' centers!)
plaque_floor_thickness = 0.80; // [0.40:0.20:1.60]

// Printer nozzle diameter (enforces minimum printable wall floor so filigree never drops out!)
nozzle_diameter = 0.40; // [0.20:0.20 mm Fine Nozzle, 0.40:0.40 mm Standard Nozzle, 0.60:0.60 mm High-Flow / Glitter Nozzle, 0.80:0.80 mm Wide Nozzle]

// Base filigree & frame stroke width at 96 mm reference scale (mm)
stroke_width = 1.60; // [1.10:0.05:3.00]

// Scale filigree stroke width proportionally with tree height
scale_stroke_with_size = true;

// Minimum perimeter wall lines enforced on filigree & borders (3 x 0.40mm = 1.20 mm floor)
min_wall_lines = 3; // [2:1:5]

// XY contour compensation (mm; positive thickens struts for delicate silk/matte PLA)
xy_compensation = 0.00; // [-0.15:0.02:0.35]

// Organic concave fillet radius at branch & scroll junctions (mm)
junction_fillet = 0.25; // [0.00:0.04:0.65]

// Inner hole diameter of top hanging ring (mm; 3.8 mm fits hooks, jute twine & cord)
ring_inner_diameter = 3.8; // [2.2:0.2:8.0]

// Wall width around hanging ring (mm)
ring_wall_width = 1.65; // [1.15:0.05:3.00]

// Plate packing mode (Alternating Zipper flips every 2nd tree 180 deg to fit more per plate!)
plate_packing_mode = "tree_zipper"; // [tree_zipper:Alternating Up/Down Tree Zipper (Fits Most Per Plate!), grid:Upright Aligned Grid (Rows x Columns)]

// Minimum edge-to-edge spacing between trees on the build plate (mm)
batch_spacing = 4.5; // [2.0:0.5:15.0]

// Safe printable margin inside build plate edges (mm)
bed_margin = 5.0; // [2.0:0.5:20.0]

// Custom Bed X width in mm (used when Printer Bed Size = Custom)
custom_bed_x = 256.0; // [80:1:500]

// Custom Bed Y depth in mm (used when Printer Bed Size = Custom)
custom_bed_y = 256.0; // [80:1:500]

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

ribbon_slot_w = max(6.4, 1.75 * eff_ring_id);
ribbon_slot_h = max(2.8, 0.78 * eff_ring_id);
ribbon_boss_w = ribbon_slot_w + 2.0 * eff_ring_wall;
ribbon_boss_h = ribbon_slot_h + 2.0 * eff_ring_wall;

ring_top_extra =
    (ring_style == "top_ring" || ring_style == "keychain_heavy")
        ? (eff_ring_od - 0.78 * eff_ring_wall)
        : (ring_style == "gift_ribbon_slot")
            ? (ribbon_boss_h - 0.72 * eff_ring_wall)
            : 0.0;

// --- Size Preset Resolution & Bed-Safe Clamping ---
raw_target_h =
    (size_preset == "charm_68")  ? 68.0  :
    (size_preset == "tree_96")   ? 96.0  :
    (size_preset == "large_115") ? 115.0 :
    (size_preset == "door_150")  ? 150.0 :
    (size_preset == "giant_210") ? 210.0 : custom_height_mm;

max_h_for_bed = min(
    (bed_safe_x - 2.0) / max(0.60, tree_width_ratio),
    bed_safe_y - ring_top_extra - 1.5
);
H_tree = max(48.0, min(raw_target_h, max_h_for_bed));
W_tree = H_tree * tree_width_ratio;
R_half = 0.5 * W_tree;

// Vertical Tree Landmarks (Centered around Y = 0 before ring_top_extra shift)
y_trunk_bot = -0.50 * H_tree;
y_bough_bot = -0.425 * H_tree;
y_apex      = +0.50 * H_tree;
H_canopy    = y_apex - y_bough_bot;

function y_of_u(u) = y_bough_bot + u * H_canopy;
function canopy_hw_u(u) = R_half * pow(max(0.0, 1.0 - u), 0.92);

// --- Stroke Widths ---
scaled_raw_stroke = scale_stroke_with_size
    ? (stroke_width * pow(H_tree / 96.0, 0.68))
    : stroke_width;
size_stroke_mult = (size_preset == "charm_68") ? 1.18 : 1.00;
W_base  = max(min_printable_w, scaled_raw_stroke * size_stroke_mult + xy_compensation);
W_fine  = max(min_printable_w, 0.86 * W_base);
W_spine = max(min_printable_w + 0.18, 1.16 * W_base);
eff_fillet = min(junction_fillet, 0.34 * W_fine);

// --- Normalize Family + Pet Entries into Unified `[text, icon]` List ---
function is_blank_token(s) =
    (s == "PLAIN" || s == "plain" || s == "BLANK" || s == "blank" || s == " ");

function clean_name_text(s) = is_blank_token(s) ? "" : s;

raw_family_slots = [Name_1, Name_2, Name_3, Name_4, Name_5, Name_6];
raw_pet_slots = [
    [Pet_Name_1, Pet_1_Icon],
    [Pet_Name_2, Pet_2_Icon],
    [Pet_Name_3, Pet_3_4_Icon],
    [Pet_Name_4, Pet_3_4_Icon]
];

family_entries = [
    for (w = raw_family_slots)
        if (len(w) > 0) [clean_name_text(w), is_blank_token(w) ? "none" : Family_Badge_Icon]
];
pet_entries = [
    for (pair = raw_pet_slots)
        if (len(pair[0]) > 0) [clean_name_text(pair[0]), is_blank_token(pair[0]) ? "none" : pair[1]]
];

combined_entries = concat(family_entries, pet_entries);
active_entry_list = (len(combined_entries) > 0) ? combined_entries : [["", "none"]];

// Curated 6-design rotation order
curated_design_list = [
    "victorian_filigree",
    "nordic_lattice",
    "starlight_cutout",
    "pine_herringbone",
    "festive_baubles",
    "bethlehem_burst"
];

function item_entry(idx) =
    (preset_mode == "blank_pack") ? ["", "none"] :
    active_entry_list[idx % len(active_entry_list)];

function item_primary_text(idx) = item_entry(idx)[0];
function item_badge_icon(idx)   = item_entry(idx)[1];

function item_tree_design(idx) =
    let(eff_i = (single_index_override >= 0) ? single_index_override : idx)
    (tree_design == "curated_mix")
        ? curated_design_list[eff_i % len(curated_design_list)]
        : tree_design;

// ============================================================================
// PROPORTIONAL CHARACTER WIDTH ESTIMATOR (Handles Apostrophes `'`, `i`, `M`, `W`!)
// ============================================================================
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
// SMART AUTO-SIZING NAME & PET BANNER METRICS
// ============================================================================
function plaque_center_y() =
    (plaque_position == "center_heart")  ? y_of_u(0.42) :
    (plaque_position == "base_pedestal") ? (y_bough_bot - 0.015 * H_tree) :
                                           y_of_u(0.30);

// Returns `[resolved_shape, pw, ph, h1, y1, h2, y2, icon_d, icon_y, yc_plaque]`
function calc_banner_metrics(name_str, icon_str) =
    let(
        has_l1   = (len(name_str) > 0),
        has_l2   = (len(Line_2_Text) > 0) && has_l1,
        has_icon = (icon_str != "none") && has_l1,
        em1      = max(1.3, est_string_em(name_str)),
        em2      = has_l2 ? max(1.3, est_string_em(Line_2_Text)) : 0.0,

        resolved_shape =
            (plaque_shape != "auto") ? plaque_shape : "chamfer_plaque",

        border_pad = 2.4 * W_base,
        cham_extra = has_l2 ? (1.7 * W_base) : (1.1 * W_base),

        // Generous horizontal span adapted to plaque vertical station
        max_pw =
            (plaque_position == "center_heart")  ? (0.88 * W_tree) :
            (plaque_position == "base_pedestal") ? (0.98 * W_tree) :
                                                   (0.95 * W_tree),
        min_pw =
            (plaque_position == "base_pedestal") ? (0.48 * W_tree) : (0.42 * W_tree),

        ideal_h1 = H_tree * (has_l2 ? 0.088 : 0.108) * text_size_scale,
        req_pw_at_ideal = em1 * ideal_h1 * 1.32 + 2.0 * (border_pad + cham_extra),
        pw = max(min_pw, min(max_pw, req_pw_at_ideal)),

        inner_avail_w = max(4.0, pw - 2.0 * (border_pad + cham_extra)),
        h1 = min(ideal_h1, inner_avail_w / (em1 * 1.30)),
        h2 = has_l2 ? min(0.62 * h1, inner_avail_w / (em2 * 1.30)) : 0.0,

        line_gap  = has_l2 ? (0.26 * h1) : 0.0,
        content_h = h1 + (has_l2 ? (h2 + line_gap) : 0.0),
        ph        = max(0.155 * H_tree, content_h + 2.0 * border_pad),

        yc_raw = plaque_center_y(),
        // Keep bottom of base_pedestal flush at or above y_trunk_bot so overall Y height stays exact!
        yc = max(y_trunk_bot + 0.5 * ph, yc_raw),

        y1 = yc + (has_l2 ? (+0.5 * (h2 + line_gap)) : 0.0),
        y2 = yc + (has_l2 ? (-0.5 * (h1 + line_gap)) : 0.0),

        icon_d = has_icon ? max(5.4 * W_base, 0.118 * H_tree) : 0.0,
        icon_y = has_icon ? (yc + 0.5 * ph + 0.34 * icon_d) : yc
    )
    [resolved_shape, pw, ph, h1, y1, h2, y2, icon_d, icon_y, yc];

// --- Exact Bounding Box & Zipper / Grid Multi-Plate Packing ---
max_banner_w_active =
    (preset_mode == "blank_pack") ? 0.0 :
    max([
        for (e = active_entry_list)
            (len(e[0]) > 0)
                ? (calc_banner_metrics(e[0], e[1])[1] + ((plaque_shape == "scroll_ribbon") ? (0.34 * calc_banner_metrics(e[0], e[1])[2]) : 0.0))
                : 0.0
    ]);

tree_ymin = y_trunk_bot - 0.5 * W_base;
tree_ymax = y_apex + ring_top_extra + 0.5 * W_base;
tree_bbox_y = tree_ymax - tree_ymin;
tree_cell_y_shift = -0.5 * (tree_ymin + tree_ymax);
tree_bbox_x = max(W_tree + 1.8 * W_base, max_banner_w_active + 1.0 * W_base);

// Analytical half-width profile `env_hw_at_cell_y(yc)` for collision-free 180-deg Zipper Nesting!
active_has_any_text = (preset_mode == "custom_names") && (max_banner_w_active > 0.1);
sample_plaque_yc = plaque_center_y() + tree_cell_y_shift;
sample_plaque_hh = 0.12 * H_tree + ((Family_Badge_Icon != "none" || len(pet_entries) > 0) ? (0.08 * H_tree) : 0.0);

function env_hw_at_cell_y(yc) =
    let(
        yt = yc - tree_cell_y_shift,
        u  = (yt - y_bough_bot) / H_canopy,
        canopy_hw =
            (yt < y_bough_bot - 1.5 * W_base) ? (0.12 * W_tree + W_base) :
            (yt > y_apex) ? (0.55 * max(eff_ring_od, (ring_style == "gift_ribbon_slot") ? ribbon_boss_w : eff_ring_od) + W_base) :
            (R_half * pow(max(0.0, 1.0 - max(0.0, u)), 0.85) + 2.2 * W_base),
        plaque_hw =
            (active_has_any_text && abs(yc - sample_plaque_yc) <= sample_plaque_hh)
                ? (0.5 * max_banner_w_active + 0.8 * W_base)
                : 0.0
    )
    max(canopy_hw, plaque_hw);

zipper_pair_clearance_x = max([
    for (s = [0 : 28])
        let(yc = -0.5 * tree_bbox_y + (s / 28.0) * tree_bbox_y)
        (env_hw_at_cell_y(yc) + env_hw_at_cell_y(-yc))
]);

grid_pitch_x   = tree_bbox_x + batch_spacing;
zipper_pitch_x = min(grid_pitch_x, zipper_pair_clearance_x + batch_spacing + 1.2);
pitch_y        = tree_bbox_y + batch_spacing;

max_rows_bed    = max(1, floor((bed_safe_y + batch_spacing) / pitch_y));
grid_cols_bed   = max(1, floor((bed_safe_x + batch_spacing) / grid_pitch_x));
// For N columns in zipper mode, leftmost & rightmost outer halves extend `0.5 * tree_bbox_x`
zipper_cols_bed = max(1, floor((bed_safe_x - tree_bbox_x) / zipper_pitch_x) + 1);

grid_plate_cap   = max(1, grid_cols_bed * max_rows_bed);
zipper_plate_cap = max(1, zipper_cols_bed * max_rows_bed);

raw_requested_qty =
    (preset_mode == "custom_names")
        ? (fill_single_plate && len(active_entry_list) == 1
            ? ((plate_packing_mode == "tree_zipper") ? max(zipper_plate_cap, grid_plate_cap) : grid_plate_cap)
            : len(active_entry_list))
        : (fill_single_plate
            ? ((plate_packing_mode == "tree_zipper") ? max(zipper_plate_cap, grid_plate_cap) : grid_plate_cap)
            : blank_pack_quantity);

use_zipper_pack = (plate_packing_mode == "tree_zipper") && (raw_requested_qty > 1) && (
    fill_single_plate
        ? (zipper_plate_cap >= grid_plate_cap)
        : (raw_requested_qty > grid_plate_cap || zipper_cols_bed > grid_cols_bed)
);

pitch_x      = use_zipper_pack ? zipper_pitch_x : grid_pitch_x;
max_cols_bed = use_zipper_pack ? zipper_cols_bed : grid_cols_bed;
max_per_plate = max(1, max_cols_bed * max_rows_bed);
total_qty    = max(1, min(raw_requested_qty, 4 * max_per_plate));

$fn = (total_qty > 12) ? 28 : ((total_qty > 4) ? 36 : 48);

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

// ============================================================================
// FAST 2D GEOMETRIC & VICTORIAN SCROLLWORK PRIMITIVES
// ============================================================================
function vec_len(v) = sqrt(v[0] * v[0] + v[1] * v[1]);
function vec_unit(v) = let(L = vec_len(v)) (L > 1e-6) ? [v[0] / L, v[1] / L] : [1.0, 0.0];
function polar_xy(r, ang_from_y) = [r * sin(ang_from_y), r * cos(ang_from_y)];
function reverse_list(L) = [ for (i = [len(L) - 1 : -1 : 0]) L[i] ];

module mirror_x_2d() {
    children();
    mirror([1, 0, 0]) children();
}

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
    wt = max(w_tip_min, 0.34 * w_root);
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

module bezier_ribbon_2d(p0, p1, p2, p3, w_start, w_end = -1, n_seg = 16, end_bead_d = 0) {
    we = (w_end < 0) ? w_start : w_end;
    pts = [ for (i = [0 : n_seg]) bezier3(p0, p1, p2, p3, i / n_seg) ];
    hws = [ for (i = [0 : n_seg]) 0.5 * (w_start + (we - w_start) * (i / n_seg)) ];
    polyline_ribbon_2d(pts, hws, end_bead_d = end_bead_d);
}

module victorian_scroll_2d(
    p_root, launch_deg, stem_len, coil_r_start, coil_r_end,
    coil_turns, curl_dir, w_start, w_end
) {
    min_air_gap  = max(1.10, 2.5 * eff_nozzle);
    safe_r_end   = max(coil_r_end, 0.5 * w_end + 0.55 * min_air_gap);
    radial_pitch = 0.50 * w_start + 0.50 * w_end + min_air_gap;
    safe_r_start = max(coil_r_start, safe_r_end + coil_turns * radial_pitch);

    dir_v = [sin(launch_deg), cos(launch_deg)];
    nrm_v = [curl_dir * cos(launch_deg), -curl_dir * sin(launch_deg)];

    p_entry  = [p_root[0] + stem_len * dir_v[0], p_root[1] + stem_len * dir_v[1]];
    c_center = [p_entry[0] + safe_r_start * nrm_v[0], p_entry[1] + safe_r_start * nrm_v[1]];

    ang0 = atan2(p_entry[1] - c_center[1], p_entry[0] - c_center[0]);
    total_deg = 360.0 * coil_turns;

    n_stem = 10;
    n_coil = 24;
    p_c1 = [p_root[0] + 0.38 * stem_len * sin(launch_deg * 0.82), p_root[1] + 0.38 * stem_len * cos(launch_deg * 0.82)];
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
    polyline_ribbon_2d(all_pts, all_hws, end_bead_d = 1.20 * w_end);
}

module hollow_kite_2d(p_bot, p_right, p_top, p_left, w_frame) {
    strut_2d(p_bot,   p_right, w_frame);
    strut_2d(p_right, p_top,   w_frame);
    strut_2d(p_top,   p_left,  w_frame);
    strut_2d(p_left,  p_bot,   w_frame);
}

module star_n_2d(r_outer, r_inner, n_pts = 5, rot_deg = 0) {
    pts = [
        for (i = [0 : 2 * n_pts - 1])
            polar_xy((i % 2 == 0) ? r_outer : r_inner, rot_deg + i * (180.0 / n_pts))
    ];
    polygon(points = pts);
}

// Simply-connected (`genus 0`) 6-arm crystal snowflake cutout — ZERO floating solid islands!
module cutout_snowflake_2d(r_cut, w_slot) {
    ws = max(1.05, w_slot);
    for (k = [0 : 5]) {
        rotate([0, 0, k * 60.0]) {
            strut_2d([0, 0], [0, r_cut], ws, 0.80 * ws);
            // Keep chevron barbs strictly inside the 30-deg arm bisector so adjacent arms NEVER cross!
            mirror_x_2d() {
                strut_2d([0, 0.50 * r_cut], [0.20 * r_cut * sin(44), 0.50 * r_cut + 0.20 * r_cut * cos(44)], 0.82 * ws, 0.68 * ws);
                strut_2d([0, 0.74 * r_cut], [0.14 * r_cut * sin(44), 0.74 * r_cut + 0.14 * r_cut * cos(44)], 0.78 * ws, 0.65 * ws);
            }
        }
    }
}

// Simply-connected (`genus 0`) 8-ray Bethlehem starburst cutout — ZERO floating islands!
module cutout_bethlehem_star_2d(r_long, r_diag) {
    pts = [
        for (i = [0 : 15])
            let(
                r_use = (i % 4 == 0) ? r_long : ((i % 2 == 0) ? r_diag : (0.24 * r_long))
            )
            polar_xy(r_use, i * 22.5)
    ];
    polygon(points = pts);
}

// ============================================================================
// STURDY TAPERED TREE TRUNK & SCALLOPED BOUGH SILHOUETTE HELPERS
// ============================================================================
module tree_trunk_base_2d(overlap_into_canopy = 2.5) {
    hw_bot = max(1.65 * W_base, 0.072 * W_tree);
    hw_top = max(1.50 * W_base, 0.060 * W_tree);
    y_hi   = y_bough_bot + overlap_into_canopy;
    offset(r = 0.40, $fn = 14)
        offset(r = -0.40, $fn = 14)
            polygon(points = [
                [-hw_bot, y_trunk_bot],
                [+hw_bot, y_trunk_bot],
                [+hw_top, y_hi],
                [-hw_top, y_hi]
            ]);
}

// Smooth curved scalloped evergreen bough tier (`y_lo .. y_hi`, bottom half-width `hw_lo`, top neck `hw_hi`)
module scalloped_bough_tier_2d(y_lo, y_hi, hw_lo, hw_hi, droop = 0.0, sag_in = 0.14) {
    n_s = 14;
    // Right curved pine slope from `[hw_hi, y_hi]` sweeping inward then flaring to `[hw_lo, y_lo]`
    p_top = [hw_hi, y_hi];
    p_bot = [hw_lo, y_lo];
    dy    = y_hi - y_lo;
    dx    = hw_lo - hw_hi;
    p_c1  = [hw_hi + 0.18 * dx, y_hi - 0.42 * dy];
    p_c2  = [hw_hi + (0.52 - sag_in) * dx, y_lo + 0.18 * dy];

    right_edge = [ for (i = [0 : n_s]) bezier3(p_top, p_c1, p_c2, p_bot, i / n_s) ];
    // Gently arched bottom bough hem so bough tips sweep up gracefully!
    bot_hem = [
        for (j = [1 : n_s - 1])
            let(
                u = j / n_s,
                x = hw_lo * (1.0 - 2.0 * u),
                y = y_lo - droop * sin(u * 180.0)
            )
            [x, y]
    ];
    left_edge = [
        for (i = [n_s : -1 : 0])
            let(p = bezier3(p_top, p_c1, p_c2, p_bot, i / n_s))
            [-p[0], p[1]]
    ];
    offset(r = +0.55, $fn = 14)
        offset(r = -0.55, $fn = 14)
            polygon(points = concat(right_edge, bot_hem, left_edge));
}

// ============================================================================
// 6 CURATED HEIRLOOM CHRISTMAS TREE DESIGNS (Modeled from Reference Gallery!)
// ============================================================================

// --- DESIGN 1: Victorian Scrollwork Filigree Tree (Reference Photo #4 Top-Right!) ---
module tree_design_victorian_filigree_2d() {
    y_star = y_of_u(0.925);
    r_star = max(2.2 * W_base, 0.082 * H_canopy);

    union() {
        // Sturdy trunk + central tapered botanical spine up to the star topper
        tree_trunk_base_2d(overlap_into_canopy = 2.2 * W_base);
        strut_2d([0, y_bough_bot], [0, y_star], 1.20 * W_spine, 0.90 * W_spine);

        // Festive 5-point Star Topper below hanging loop
        translate([0, y_star])
            star_n_2d(r_star, 0.44 * r_star, 5, 0);
        strut_2d([0, y_star], [0, y_apex], W_spine, 0.90 * W_spine);

        mirror_x_2d() {
            // TIER 1 (Grand Wide Bottom Scroll Bough — reaches full R_half evergreen width!)
            victorian_scroll_2d(
                p_root       = [0, y_of_u(0.20)],
                launch_deg   = 108.0,
                stem_len     = 0.74 * R_half,
                coil_r_start = 0.225 * R_half,
                coil_r_end   = 0.052 * R_half,
                coil_turns   = 1.22,
                curl_dir     = -1,
                w_start      = 1.10 * W_base,
                w_end        = W_fine
            );
            // Inner lower root C-scroll curling downward & inward beside the trunk (like Photo #4 base!)
            victorian_scroll_2d(
                p_root       = [0.34 * R_half, y_of_u(0.125)],
                launch_deg   = 212.0,
                stem_len     = 0.14 * R_half,
                coil_r_start = 0.145 * R_half,
                coil_r_end   = 0.044 * R_half,
                coil_turns   = 1.08,
                curl_dir     = -1,
                w_start      = W_base,
                w_end        = W_fine
            );
            // Sweeping botanical root arch tying trunk base solidly into Tier 1 scroll stem
            bezier_ribbon_2d(
                [0, y_of_u(0.02)],
                [0.20 * R_half, y_of_u(-0.01)],
                [0.44 * R_half, y_of_u(0.025)],
                [0.64 * R_half, y_of_u(0.075)],
                1.04 * W_base, W_fine
            );

            // TIER 2 (Lower-Middle Wide Scroll Bough + Inner Heart-Lyre Bloom)
            victorian_scroll_2d(
                p_root       = [0, y_of_u(0.44)],
                launch_deg   = 110.0,
                stem_len     = 0.56 * R_half,
                coil_r_start = 0.195 * R_half,
                coil_r_end   = 0.048 * R_half,
                coil_turns   = 1.20,
                curl_dir     = -1,
                w_start      = 1.06 * W_base,
                w_end        = W_fine
            );
            // Inner fountain scroll rising from Tier 1 stem into Tier 2 valley (natural kissing bridge!)
            victorian_scroll_2d(
                p_root       = [0.16 * R_half, y_of_u(0.17)],
                launch_deg   = 32.0,
                stem_len     = 0.25 * R_half,
                coil_r_start = 0.14 * R_half,
                coil_r_end   = 0.042 * R_half,
                coil_turns   = 1.08,
                curl_dir     = 1,
                w_start      = W_fine,
                w_end        = W_fine
            );

            // TIER 3 (Upper-Middle Scroll Bough + Inner Curl)
            victorian_scroll_2d(
                p_root       = [0, y_of_u(0.67)],
                launch_deg   = 112.0,
                stem_len     = 0.39 * R_half,
                coil_r_start = 0.160 * R_half,
                coil_r_end   = 0.042 * R_half,
                coil_turns   = 1.16,
                curl_dir     = -1,
                w_start      = W_base,
                w_end        = W_fine
            );
            // Graceful S-bridge linking Tier 2 bough curve up into Tier 3 bough (organic, not vertical!)
            bezier_ribbon_2d(
                [0.44 * R_half, y_of_u(0.37)],
                [0.28 * R_half, y_of_u(0.45)],
                [0.20 * R_half, y_of_u(0.54)],
                [0.28 * R_half, y_of_u(0.61)],
                W_fine, W_fine
            );

            // TIER 4 (Crown Scroll Pair Beneath Star Topper)
            victorian_scroll_2d(
                p_root       = [0, y_of_u(0.84)],
                launch_deg   = 116.0,
                stem_len     = 0.21 * R_half,
                coil_r_start = 0.120 * R_half,
                coil_r_end   = 0.036 * R_half,
                coil_turns   = 1.08,
                curl_dir     = -1,
                w_start      = W_base,
                w_end        = W_fine
            );
            // Organic inner petal arch linking Tier 1 -> Tier 2 and Tier 3 -> Tier 4 so scroll tips never snag!
            bezier_ribbon_2d(
                [0.58 * R_half, y_of_u(0.14)],
                [0.42 * R_half, y_of_u(0.23)],
                [0.36 * R_half, y_of_u(0.30)],
                [0.48 * R_half, y_of_u(0.36)],
                W_fine, W_fine
            );
            bezier_ribbon_2d(
                [0.30 * R_half, y_of_u(0.60)],
                [0.19 * R_half, y_of_u(0.67)],
                [0.15 * R_half, y_of_u(0.73)],
                [0.20 * R_half, y_of_u(0.79)],
                W_fine, W_fine
            );
        }
    }
}

// --- DESIGN 2: Nordic Geometric Diamond & Chevron Lattice Tree (Reference Photo #2 & #3!) ---
module tree_design_nordic_lattice_2d() {
    wf = 1.12 * W_base;
    wi = 0.94 * W_base;

    // 4 stepped evergreen frame tiers: `[u_bot, u_top, hw_bot, hw_top]`
    tiers = [
        [0.00, 0.28, 1.00 * R_half, 0.65 * R_half],
        [0.28, 0.55, 0.77 * R_half, 0.44 * R_half],
        [0.55, 0.79, 0.54 * R_half, 0.24 * R_half],
        [0.79, 1.00, 0.31 * R_half, 0.00]
    ];

    union() {
        tree_trunk_base_2d(overlap_into_canopy = 1.8 * W_base);

        // Stepped Evergreen Perimeter & Horizontal Tie-Beams
        for (t = tiers) {
            yb = y_of_u(t[0]); yt = y_of_u(t[1]);
            xb = t[2];         xt = t[3];
            strut_2d([-xb, yb], [+xb, yb], wf);
            if (xt > 0.1) {
                strut_2d([-xt, yt], [+xt, yt], wi);
            }
            mirror_x_2d() {
                strut_2d([xb, yb], [xt, yt], wf);
            }
        }

        // TIER 1 Lattice (u = 0.00 .. 0.28): Central Faceted Diamond + Flanking V-Trusses + Nested Chevrons
        y1b = y_of_u(0.00); y1m = y_of_u(0.14); y1t = y_of_u(0.28);
        hollow_kite_2d([0, y1b], [0.28 * R_half, y1m], [0, y1t], [-0.28 * R_half, y1m], wi);
        // Inner mini-diamond inside central kite when scale permits
        if (0.28 * R_half > 3.6 * wi) {
            hollow_kite_2d(
                [0, y1b + 2.0 * wi],
                [0.28 * R_half - 2.0 * wi, y1m],
                [0, y1t - 2.0 * wi],
                [-(0.28 * R_half - 2.0 * wi), y1m],
                W_fine
            );
        }
        mirror_x_2d() {
            strut_2d([0.28 * R_half, y1m], [0.65 * R_half, y1t], wi);
            strut_2d([0.28 * R_half, y1m], [0.62 * R_half, y1b], wi);
            strut_2d([0.62 * R_half, y1b], [0.65 * R_half, y1t], wi);
            strut_2d([0.62 * R_half, y1b], [0.83 * R_half, y1m], W_fine);
        }

        // TIER 2 Lattice (u = 0.28 .. 0.55): Dual Symmetrical Diamonds + Central X-Star
        y2b = y_of_u(0.28); y2m = y_of_u(0.415); y2t = y_of_u(0.55);
        strut_2d([0, y2b], [0, y2t], wi);
        mirror_x_2d() {
            hollow_kite_2d([0.31 * R_half, y2b], [0.56 * R_half, y2m], [0.24 * R_half, y2t], [0.0, y2m], wi);
            strut_2d([0.31 * R_half, y2b], [0.77 * R_half, y2b], wf);
            strut_2d([0.56 * R_half, y2m], [0.44 * R_half, y2t], W_fine);
        }

        // TIER 3 Lattice (u = 0.55 .. 0.79): Central Diamond + Side Truss Chevrons
        y3b = y_of_u(0.55); y3m = y_of_u(0.67); y3t = y_of_u(0.79);
        hollow_kite_2d([0, y3b], [0.22 * R_half, y3m], [0, y3t], [-0.22 * R_half, y3m], wi);
        mirror_x_2d() {
            strut_2d([0.22 * R_half, y3m], [0.54 * R_half, y3b], W_fine);
            strut_2d([0.22 * R_half, y3m], [0.24 * R_half, y3t], W_fine);
        }

        // TIER 4 Spire (u = 0.79 .. 1.00): Crisp Apex Chevron + Central Spine
        y4b = y_of_u(0.79); y4m = y_of_u(0.88);
        strut_2d([0, y4b], [0, y_apex], wi);
        mirror_x_2d() {
            strut_2d([0, y4m], [0.18 * R_half, y4b], W_fine);
        }
    }
}

// --- DESIGN 3: Starlight & Snowflake Cutout Silhouette Tree (Reference Photo #1, #10, #11!) ---
module tree_design_starlight_cutout_2d() {
    difference() {
        union() {
            tree_trunk_base_2d(overlap_into_canopy = 4.0);
            // 4 lush overlapping scalloped evergreen bough tiers
            scalloped_bough_tier_2d(y_of_u(0.02), y_of_u(0.36), 1.00 * R_half, 0.50 * R_half, droop = 0.025 * H_canopy, sag_in = 0.16);
            scalloped_bough_tier_2d(y_of_u(0.27), y_of_u(0.60), 0.80 * R_half, 0.36 * R_half, droop = 0.022 * H_canopy, sag_in = 0.15);
            scalloped_bough_tier_2d(y_of_u(0.51), y_of_u(0.81), 0.58 * R_half, 0.21 * R_half, droop = 0.018 * H_canopy, sag_in = 0.14);
            scalloped_bough_tier_2d(y_of_u(0.73), y_of_u(1.00), 0.36 * R_half, 0.015 * R_half, droop = 0.012 * H_canopy, sag_in = 0.12);
        }

        // Crisp Celestial Starbursts, 6-Point Snowflakes & Twinkling Stars (100% Genus-0 Cutouts!)
        // 1. Central Radiant 8-Ray Bethlehem Starburst at heart of tree (u = 0.45)
        translate([0, y_of_u(0.45)])
            cutout_bethlehem_star_2d(0.24 * R_half, 0.145 * R_half);

        // 2. Pair of Crisp 6-Arm Crystal Snowflakes in wide lower boughs (u = 0.16)
        mirror_x_2d() {
            translate([0.44 * R_half, y_of_u(0.155)])
                cutout_snowflake_2d(0.205 * R_half, max(1.15, 0.038 * R_half));
        }

        // 3. Lower-center 5-Point Star between the snowflakes (u = 0.13)
        translate([0, y_of_u(0.135)])
            star_n_2d(0.135 * R_half, 0.058 * R_half, 5, 0);

        // 4. Pair of 5-Point Stars in upper-middle boughs (u = 0.63)
        mirror_x_2d() {
            translate([0.24 * R_half, y_of_u(0.625)])
                star_n_2d(0.125 * R_half, 0.054 * R_half, 5, 14);
        }

        // 5. Spire Star near top apex (u = 0.81)
        translate([0, y_of_u(0.81)])
            star_n_2d(0.115 * R_half, 0.050 * R_half, 5, 0);

        // 6. Symmetrical Twinkling Starlight Pinholes (clamped >= 2.2 mm so they print crisp!)
        dot_d = max(2.2, 0.068 * R_half);
        for (pt = [
            [0.72 * R_half, y_of_u(0.08)],
            [0.21 * R_half, y_of_u(0.29)],
            [0.50 * R_half, y_of_u(0.35)],
            [0.34 * R_half, y_of_u(0.48)],
            [0.14 * R_half, y_of_u(0.72)]
        ]) {
            mirror_x_2d()
                translate(pt) circle(d = dot_d, $fn = 20);
        }
    }
}

// --- DESIGN 4: Scandinavian Herringbone & Pine-Rib Tree (Reference Photo #6 & #9!) ---
module tree_design_pine_herringbone_2d() {
    wf = 1.18 * W_base;
    wr = 0.98 * W_base;

    // Two-tier modern Nordic frame (subtle mid-step shoulder at u = 0.36 like classic Scandi ornaments!)
    u_step   = 0.36;
    hw_bot   = 1.00 * R_half;
    hw_stepI = 0.62 * R_half;
    hw_stepO = 0.74 * R_half;

    union() {
        tree_trunk_base_2d(overlap_into_canopy = 2.2 * W_base);

        // Bold Central Trunk Spine from base all the way to apex
        strut_2d([0, y_bough_bot], [0, y_apex], 1.28 * W_spine, 0.95 * W_spine);

        // Outer Frame Baseline + Stepped Nordic Frame
        strut_2d([-hw_bot, y_bough_bot], [+hw_bot, y_bough_bot], wf);
        mirror_x_2d() {
            strut_2d([hw_bot, y_bough_bot], [hw_stepI, y_of_u(u_step)], wf);
            strut_2d([hw_stepI, y_of_u(u_step)], [hw_stepO, y_of_u(u_step)], wf);
            strut_2d([hw_stepO, y_of_u(u_step)], [0, y_apex], wf, 0.96 * wf);
        }

        // Angled Herringbone Pine-Needle Ribs bridging Central Spine -> Outer Frame!
        // Lower tier ribs (meeting lower frame slope)
        for (k = [0 : 2]) {
            u_spine = 0.16 + k * 0.115;
            u_edge  = max(0.01, u_spine - 0.145);
            x_edge  = hw_bot + (hw_stepI - hw_bot) * (u_edge / u_step);
            p_sp    = [0, y_of_u(u_spine)];
            p_ed    = [x_edge, y_of_u(u_edge)];
            mirror_x_2d() {
                strut_2d(p_sp, p_ed, wr);
                // Crisp upward frost-needle twig at midpoint of bottom 2 ribs (like Photo #6!)
                if (k <= 1 && R_half >= 26.0) {
                    pm = [0.50 * p_ed[0], 0.50 * (p_sp[1] + p_ed[1])];
                    strut_2d(pm, [pm[0] + 0.04 * R_half, pm[1] + 0.095 * H_canopy], W_fine);
                }
            }
        }

        // Upper tier ribs (meeting upper frame slope from u_step .. 1.0)
        for (m = [0 : 3]) {
            u_spine = 0.52 + m * 0.115;
            u_edge  = max(u_step + 0.02, u_spine - 0.135);
            x_edge  = hw_stepO * (1.0 - (u_edge - u_step) / (1.0 - u_step));
            mirror_x_2d() {
                strut_2d([0, y_of_u(u_spine)], [x_edge, y_of_u(u_edge)], wr, 0.92 * wr);
            }
        }
    }
}

// --- DESIGN 5: Classic Evergreen Boughs & Holiday Baubles Tree (Reference Photo #7 & #12!) ---
module cutout_bauble_ornament_2d(r_ball) {
    circle(r = r_ball, $fn = 28);
    // Cute classic ornament cap + mini pointer at top of bauble!
    polygon(points = [
        [-0.42 * r_ball, +0.82 * r_ball],
        [+0.42 * r_ball, +0.82 * r_ball],
        [0.0,            +1.42 * r_ball]
    ]);
}

module tree_design_festive_baubles_2d() {
    difference() {
        union() {
            tree_trunk_base_2d(overlap_into_canopy = 4.0);
            // 4 lush sweeping folk-art scalloped evergreen boughs
            scalloped_bough_tier_2d(y_of_u(0.03), y_of_u(0.37), 1.00 * R_half, 0.50 * R_half, droop = 0.032 * H_canopy, sag_in = 0.18);
            scalloped_bough_tier_2d(y_of_u(0.27), y_of_u(0.60), 0.81 * R_half, 0.36 * R_half, droop = 0.026 * H_canopy, sag_in = 0.17);
            scalloped_bough_tier_2d(y_of_u(0.51), y_of_u(0.81), 0.59 * R_half, 0.21 * R_half, droop = 0.020 * H_canopy, sag_in = 0.15);
            scalloped_bough_tier_2d(y_of_u(0.73), y_of_u(1.00), 0.37 * R_half, 0.015 * R_half, droop = 0.014 * H_canopy, sag_in = 0.13);
        }

        // Top Star Cutout (u = 0.82)
        translate([0, y_of_u(0.82)])
            star_n_2d(0.115 * R_half, 0.050 * R_half, 5, 0);

        // Sweeping Curved Bough Garland Ribbons (Photo #7 & #12 folk-art arch strokes!)
        w_gar = max(1.35, 0.055 * R_half);
        mirror_x_2d() {
            bezier_ribbon_2d(
                [0.07 * R_half, y_of_u(0.68)],
                [0.16 * R_half, y_of_u(0.62)],
                [0.25 * R_half, y_of_u(0.58)],
                [0.36 * R_half, y_of_u(0.56)],
                1.05 * w_gar, 0.72 * w_gar, 12
            );
            bezier_ribbon_2d(
                [0.08 * R_half, y_of_u(0.45)],
                [0.22 * R_half, y_of_u(0.38)],
                [0.36 * R_half, y_of_u(0.33)],
                [0.53 * R_half, y_of_u(0.31)],
                1.15 * w_gar, 0.75 * w_gar, 12
            );
            bezier_ribbon_2d(
                [0.09 * R_half, y_of_u(0.22)],
                [0.26 * R_half, y_of_u(0.14)],
                [0.46 * R_half, y_of_u(0.09)],
                [0.68 * R_half, y_of_u(0.07)],
                1.20 * w_gar, 0.78 * w_gar, 12
            );
        }

        // Festive Hanging Ornament Bauble Cutouts!
        r_b_lg = max(1.45, 0.082 * R_half);
        r_b_md = max(1.35, 0.070 * R_half);
        r_b_sm = max(1.25, 0.058 * R_half);

        // Center-line baubles
        translate([0, y_of_u(0.55)]) cutout_bauble_ornament_2d(r_b_md);
        translate([0, y_of_u(0.31)]) cutout_bauble_ornament_2d(r_b_lg);
        translate([0, y_of_u(0.07)]) cutout_bauble_ornament_2d(r_b_md);

        // Symmetrical side baubles
        mirror_x_2d() {
            translate([0.40 * R_half, y_of_u(0.16)]) cutout_bauble_ornament_2d(r_b_lg);
            translate([0.28 * R_half, y_of_u(0.43)]) cutout_bauble_ornament_2d(r_b_md);
            translate([0.17 * R_half, y_of_u(0.69)]) cutout_bauble_ornament_2d(r_b_sm);
        }
    }
}

// --- DESIGN 6: Radiant Bethlehem Starburst Lace Tree (Reference Photo #8 Middle-Right!) ---
module tree_design_bethlehem_burst_2d() {
    difference() {
        union() {
            tree_trunk_base_2d(overlap_into_canopy = 4.0);
            // 5-tier spiky feathered evergreen silhouette matching Photo #8!
            scalloped_bough_tier_2d(y_of_u(0.01), y_of_u(0.30), 1.00 * R_half, 0.56 * R_half, droop = 0.016 * H_canopy, sag_in = 0.13);
            scalloped_bough_tier_2d(y_of_u(0.21), y_of_u(0.49), 0.84 * R_half, 0.44 * R_half, droop = 0.015 * H_canopy, sag_in = 0.13);
            scalloped_bough_tier_2d(y_of_u(0.40), y_of_u(0.67), 0.67 * R_half, 0.31 * R_half, droop = 0.014 * H_canopy, sag_in = 0.12);
            scalloped_bough_tier_2d(y_of_u(0.58), y_of_u(0.84), 0.49 * R_half, 0.18 * R_half, droop = 0.012 * H_canopy, sag_in = 0.11);
            scalloped_bough_tier_2d(y_of_u(0.76), y_of_u(1.00), 0.31 * R_half, 0.015 * R_half, droop = 0.008 * H_canopy, sag_in = 0.10);
        }

        // Radiant Kaleidoscope Bethlehem Mandala centered at u = 0.36!
        yc_burst = y_of_u(0.36);
        translate([0, yc_burst]) {
            // Central 12-ray burst eye
            star_n_2d(0.20 * R_half, 0.082 * R_half, 12, 0);

            // Ring 1: 12 radiating diamond-flame petals
            for (k = [0 : 11]) {
                ang = k * 30.0;
                ray_scale =
                    (k == 0) ? 1.42 :
                    (k == 1 || k == 11) ? 0.98 :
                    (k == 5 || k == 7)  ? 1.24 :
                    (k == 6)            ? 1.10 : 0.92;
                r_in  = 0.24 * R_half;
                r_out = min(0.58 * R_half, 0.44 * R_half * ray_scale);
                r_mid = 0.52 * (r_in + r_out);
                w_pet = max(1.15, 0.056 * R_half);
                rotate([0, 0, ang])
                    polygon(points = [
                        [0, r_in],
                        [+w_pet, r_mid],
                        [0, r_out],
                        [-w_pet, r_mid]
                    ]);
            }
        }

        // Upper Spire 8-Ray Bethlehem Star (u = 0.72) + Top Diamond (u = 0.86) for full-height lace!
        translate([0, y_of_u(0.71)])
            cutout_bethlehem_star_2d(0.17 * R_half, 0.095 * R_half);
        translate([0, y_of_u(0.86)])
            star_n_2d(0.085 * R_half, 0.038 * R_half, 4, 0);

        // Symmetrical outer bough lace flame cutouts in lower & mid pine tips!
        mirror_x_2d() {
            for (cfg = [
                [0.58 * R_half, y_of_u(0.10), -54, 0.135 * R_half, 0.054 * R_half],
                [0.36 * R_half, y_of_u(0.11), -32, 0.110 * R_half, 0.046 * R_half],
                [0.44 * R_half, y_of_u(0.30), -56, 0.115 * R_half, 0.048 * R_half],
                [0.29 * R_half, y_of_u(0.53), -48, 0.105 * R_half, 0.044 * R_half]
            ]) {
                translate([cfg[0], cfg[1]])
                    rotate([0, 0, cfg[2]])
                        polygon(points = [
                            [0, -cfg[3]],
                            [+cfg[4], 0],
                            [0, +cfg[3]],
                            [-cfg[4], 0]
                        ]);
            }
        }
    }
}

module dispatch_raw_tree_design_2d(design_id) {
    if (design_id == "victorian_filigree") {
        tree_design_victorian_filigree_2d();
    } else if (design_id == "nordic_lattice") {
        tree_design_nordic_lattice_2d();
    } else if (design_id == "starlight_cutout") {
        tree_design_starlight_cutout_2d();
    } else if (design_id == "pine_herringbone") {
        tree_design_pine_herringbone_2d();
    } else if (design_id == "festive_baubles") {
        tree_design_festive_baubles_2d();
    } else {
        tree_design_bethlehem_burst_2d();
    }
}

// ============================================================================
// BUILT-IN PROCEDURAL FAMILY & PET MINI ICONS (Zero External SVGs!)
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
        for (cfg = [[-0.58, 0.24, 22], [-0.21, 0.56, 8], [0.21, 0.56, -8], [0.58, 0.24, -22]]) {
            translate([cfg[0] * r, cfg[1] * r])
                rotate([0, 0, cfg[2]])
                    scale([0.78, 1.15])
                        circle(r = 0.21 * r, $fn = 18);
        }
    } else if (icon_name == "bone") {
        strut_2d([-0.55 * r, 0], [+0.55 * r, 0], 0.44 * r);
        for (sx = [-1, 1]) {
            for (sy = [-1, 1]) {
                translate([sx * 0.64 * r, sy * 0.24 * r])
                    circle(r = 0.27 * r, $fn = 20);
            }
        }
    } else if (icon_name == "cat") {
        translate([0, -0.12 * r])
            scale([1.08, 0.92])
                circle(r = 0.58 * r, $fn = 28);
        for (sx = [-1, 1]) {
            polygon(points = [
                [sx * 0.14 * r, +0.26 * r],
                [sx * 0.62 * r, +0.84 * r],
                [sx * 0.64 * r, +0.08 * r]
            ]);
        }
    } else if (icon_name == "bird") {
        translate([-0.08 * r, -0.14 * r])
            rotate([0, 0, -14])
                scale([1.22, 0.86])
                    circle(r = 0.42 * r, $fn = 24);
        translate([+0.30 * r, +0.30 * r])
            circle(r = 0.33 * r, $fn = 24);
        polygon(points = [
            [+0.56 * r, +0.40 * r],
            [+0.92 * r, +0.28 * r],
            [+0.56 * r, +0.16 * r]
        ]);
        polygon(points = [
            [-0.36 * r, -0.12 * r],
            [-0.92 * r, +0.24 * r],
            [-0.86 * r, -0.18 * r],
            [-0.32 * r, -0.34 * r]
        ]);
    } else if (icon_name == "bunny") {
        // Cute pet bunny head + long upright ears!
        translate([0, -0.28 * r])
            scale([1.05, 0.92])
                circle(r = 0.50 * r, $fn = 26);
        for (sx = [-1, 1]) {
            translate([sx * 0.26 * r, +0.34 * r])
                rotate([0, 0, -sx * 10])
                    scale([0.52, 1.32])
                        circle(r = 0.36 * r, $fn = 22);
        }
    } else if (icon_name == "heart") {
        hull() {
            translate([-0.32 * r, +0.22 * r]) circle(r = 0.38 * r, $fn = 24);
            translate([+0.32 * r, +0.22 * r]) circle(r = 0.38 * r, $fn = 24);
            translate([0, -0.68 * r]) circle(r = 0.10 * r, $fn = 16);
        }
    } else if (icon_name == "star") {
        star_n_2d(0.88 * r, 0.38 * r, 5, 0);
    } else if (icon_name == "crown") {
        polygon(points = [
            [-0.72 * r, -0.48 * r], [+0.72 * r, -0.48 * r],
            [+0.82 * r, +0.34 * r], [+0.36 * r, -0.06 * r],
            [0.0,       +0.52 * r], [-0.36 * r, -0.06 * r],
            [-0.82 * r, +0.34 * r]
        ]);
        for (pt = [[-0.82 * r, +0.40 * r], [0, +0.58 * r], [+0.82 * r, +0.40 * r]]) {
            translate(pt) circle(r = 0.16 * r, $fn = 16);
        }
    } else if (icon_name == "snowflake") {
        for (k = [0 : 5]) {
            rotate([0, 0, k * 60.0]) {
                strut_2d([0, 0], [0, 0.86 * r], max(0.22 * r, 0.75 * min_printable_w));
                mirror_x_2d()
                    strut_2d([0, 0.48 * r], [0.30 * r, 0.72 * r], max(0.18 * r, 0.70 * min_printable_w));
            }
        }
    } else if (icon_name == "bell") {
        // Classic Holiday Jingle / Church Bell + Clapper
        hull() {
            translate([0, +0.42 * r]) circle(r = 0.36 * r, $fn = 22);
            translate([0, -0.26 * r]) square([1.22 * r, 0.24 * r], center = true);
        }
        translate([0, -0.34 * r]) square([1.48 * r, 0.22 * r], center = true);
        translate([0, -0.58 * r]) circle(r = 0.22 * r, $fn = 18);
    } else if (icon_name == "tree") {
        polygon(points = [[0, +0.88 * r], [-0.46 * r, +0.28 * r], [+0.46 * r, +0.28 * r]]);
        polygon(points = [[0, +0.48 * r], [-0.64 * r, -0.18 * r], [+0.64 * r, -0.18 * r]]);
        polygon(points = [[0, +0.06 * r], [-0.80 * r, -0.58 * r], [+0.80 * r, -0.58 * r]]);
        translate([0, -0.72 * r]) square([0.34 * r, 0.34 * r], center = true);
    } else if (icon_name == "medical") {
        strut_2d([-0.62 * r, 0], [+0.62 * r, 0], 0.48 * r);
        strut_2d([0, -0.62 * r], [0, +0.62 * r], 0.48 * r);
    } else if (icon_name == "lab_hex") {
        rh = 0.62 * r;
        rw = max(0.22 * r, 0.85 * min_printable_w);
        for (k = [0 : 5]) {
            strut_2d(polar_xy(rh, k * 60.0), polar_xy(rh, (k + 1) * 60.0), rw);
        }
        for (k = [0, 2, 4]) {
            translate(polar_xy(rh, k * 60.0)) circle(r = 0.24 * r, $fn = 18);
        }
        circle(r = 0.20 * r, $fn = 18);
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
// PERSONALIZED NAME & PET BANNER 2D MODULES
// ============================================================================
module banner_core_footprint_2d(b_shape, pw, ph, yc, inset = 0.0) {
    iw = max(1.0, pw - 2.0 * inset);
    ih = max(1.0, ph - 2.0 * inset);

    translate([0, yc]) {
        if (b_shape == "stadium_pill") {
            rad  = 0.5 * ih;
            span = max(0.01, 0.5 * iw - rad);
            hull() {
                translate([-span, 0]) circle(r = rad, $fn = 36);
                translate([+span, 0]) circle(r = rad, $fn = 36);
            }
        } else if (b_shape == "scroll_ribbon") {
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
}

module plaque_full_outer_2d(name_str, icon_str) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, icon_str);
        b_shape = m[0]; pw = m[1]; ph = m[2];
        icon_d  = m[7]; icon_y = m[8]; yc = m[9];
        rim_w   = 1.15 * W_base;

        union() {
            banner_core_footprint_2d(b_shape, pw, ph, yc, 0.0);
            if (icon_d > 0) {
                translate([0, icon_y])
                    circle(d = icon_d + 2.0 * rim_w, $fn = 32);
            }
        }
    }
}

module plaque_raised_graphics_2d(name_str, icon_str) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, icon_str);
        h1 = m[3]; y1 = m[4]; h2 = m[5]; y2 = m[6];
        icon_d = m[7]; icon_y = m[8];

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
                    mini_badge_icon_2d(icon_str, 0.84 * icon_d);
            }
        }
    }
}

module plaque_dish_blank_2d(name_str, icon_str) {
    if (len(name_str) > 0) {
        m = calc_banner_metrics(name_str, icon_str);
        b_shape = m[0]; pw = m[1]; ph = m[2];
        icon_d  = m[7]; icon_y = m[8]; yc = m[9];
        rim_w   = 1.15 * W_base;

        // Pure uniform inset of outer plaque (except optional swallowtail tails) -> zero micro-sliver vertices!
        offset(delta = -rim_w)
            union() {
                banner_core_footprint_2d((b_shape == "scroll_ribbon") ? "chamfer_plaque" : b_shape, pw, ph, yc, 0.0);
                if (icon_d > 0) {
                    translate([0, icon_y])
                        circle(d = icon_d + 2.0 * rim_w, $fn = 32);
                }
            }
    }
}

module plaque_rim_and_text_2d(name_str, icon_str) {
    if (len(name_str) > 0) {
        union() {
            difference() {
                plaque_full_outer_2d(name_str, icon_str);
                plaque_dish_blank_2d(name_str, icon_str);
            }
            plaque_raised_graphics_2d(name_str, icon_str);
        }
    }
}

// ============================================================================
// TOP APEX HANGING EYELET & PRESENT GIFT-TAG RIBBON SLOT
// ============================================================================
module ornament_ring_outer_2d() {
    if (ring_style == "gift_ribbon_slot") {
        yc   = y_apex + 0.5 * ribbon_boss_h - 0.72 * eff_ring_wall;
        span = 0.5 * (ribbon_boss_w - ribbon_boss_h);
        hull() {
            translate([-span, yc]) circle(d = ribbon_boss_h, $fn = 32);
            translate([+span, yc]) circle(d = ribbon_boss_h, $fn = 32);
        }
        strut_2d(
            [0, y_apex - 1.2 * W_base],
            [0, yc - 0.22 * ribbon_boss_h],
            max(1.5 * W_spine, 0.58 * ribbon_boss_h),
            0.82 * ribbon_boss_h
        );
    } else if (ring_style == "top_ring" || ring_style == "keychain_heavy") {
        yc = y_apex + 0.5 * eff_ring_od - 0.78 * eff_ring_wall;
        translate([0, yc]) circle(d = eff_ring_od, $fn = 36);
        strut_2d(
            [0, y_apex - 1.1 * W_base],
            [0, yc - 0.28 * eff_ring_od],
            max(1.35 * W_spine, 0.48 * eff_ring_od),
            0.72 * eff_ring_od
        );
    }
}

module ornament_ring_holes_2d() {
    if (ring_style == "gift_ribbon_slot") {
        yc   = y_apex + 0.5 * ribbon_boss_h - 0.72 * eff_ring_wall;
        span = max(0.01, 0.5 * (ribbon_slot_w - ribbon_slot_h));
        hull() {
            translate([-span, yc]) circle(d = ribbon_slot_h, $fn = 28);
            translate([+span, yc]) circle(d = ribbon_slot_h, $fn = 28);
        }
    } else if (ring_style == "top_ring" || ring_style == "keychain_heavy") {
        yc = y_apex + 0.5 * eff_ring_od - 0.78 * eff_ring_wall;
        translate([0, yc]) circle(d = eff_ring_id, $fn = 36);
    }
}

// ============================================================================
// COMPLETE 2D & 3D PERSONALIZED CHRISTMAS TREE ASSEMBLY
// ============================================================================
module tree_only_with_ring_2d(design_id, name_str) {
    is_openwork =
        (design_id == "victorian_filigree" || design_id == "nordic_lattice" || design_id == "pine_herringbone");

    difference() {
        union() {
            if (is_openwork && eff_fillet > 0.02) {
                offset(r = -eff_fillet, $fn = 10)
                    offset(r = +eff_fillet, $fn = 10)
                        union() {
                            dispatch_raw_tree_design_2d(design_id);
                            ornament_ring_outer_2d();
                        }
            } else {
                dispatch_raw_tree_design_2d(design_id);
                ornament_ring_outer_2d();
            }
            if (len(name_str) > 0 && plaque_position == "base_pedestal") {
                strut_2d([0, y_trunk_bot + 1.0], [0, y_of_u(0.18)], 1.4 * W_spine);
            }
        }
        ornament_ring_holes_2d();
    }
}

module tree_slot1_base_3d(item_idx, dx = 0.0, dy = 0.0, rot_deg = 0.0) {
    name_str  = item_primary_text(item_idx);
    icon_str  = item_badge_icon(item_idx);
    design_id = item_tree_design(item_idx);
    has_text  = (len(name_str) > 0);
    eff_floor_h = min(max(0.40, plaque_floor_thickness), thickness - 0.40);
    eff_top_z   = (color_mode == "one_color") ? (thickness + text_proud_height) : thickness;
    rim_mid_in  = 0.50 * (1.15 * W_base);

    translate([dx, dy, 0])
        rotate([0, 0, rot_deg])
            translate([0, tree_cell_y_shift, 0]) {
                if (!has_text) {
                    linear_extrude(height = thickness, convexity = 14)
                        tree_only_with_ring_2d(design_id, "");
                } else {
                    // Zero-coplanar-wall 3D assembly:
                    // 1) Tree body (0..thickness) trimmed cleanly inside mid-rim wall
                    // 2) Lit-glow plaque floor (0..eff_floor_h) anchored inside mid-rim wall
                    // 3) Unbroken plaque rim + raised text/icon prism (0..eff_top_z)
                    union() {
                        linear_extrude(height = thickness, convexity = 14)
                            difference() {
                                tree_only_with_ring_2d(design_id, name_str);
                                offset(delta = -rim_mid_in)
                                    plaque_full_outer_2d(name_str, icon_str);
                            }
                        linear_extrude(height = eff_floor_h, convexity = 10)
                            offset(delta = -0.35 * (1.15 * W_base))
                                plaque_full_outer_2d(name_str, icon_str);
                        linear_extrude(height = eff_top_z, convexity = 12)
                            plaque_rim_and_text_2d(name_str, icon_str);
                    }
                }
            }
}

module tree_slot2_accent_3d(item_idx, dx = 0.0, dy = 0.0, rot_deg = 0.0) {
    if (color_mode != "one_color") {
        name_str  = item_primary_text(item_idx);
        icon_str  = item_badge_icon(item_idx);
        design_id = item_tree_design(item_idx);
        has_text  = (len(name_str) > 0);

        translate([dx, dy, 0])
            rotate([0, 0, rot_deg])
                translate([0, tree_cell_y_shift, 0]) {
                    union() {
                        if (has_text) {
                            translate([0, 0, thickness])
                                linear_extrude(height = text_proud_height, convexity = 12)
                                    plaque_rim_and_text_2d(name_str, icon_str);
                        }
                        if (color_mode == "two_color_full_crest") {
                            inset_c = max(0.22, min(0.30 * W_base, 0.42));
                            translate([0, 0, thickness])
                                linear_extrude(height = 0.65 * text_proud_height, convexity = 14)
                                    difference() {
                                        offset(r = -inset_c, $fn = 12)
                                            tree_only_with_ring_2d(design_id, "");
                                        if (has_text) {
                                            plaque_full_outer_2d(name_str, icon_str);
                                        }
                                        ornament_ring_holes_2d();
                                    }
                        }
                    }
                }
    }
}

// ============================================================================
// PRINTER-AWARE ALTERNATING TREE ZIPPER & GRID PLATE PACKER
// ============================================================================
// Returns list of `[cx, cy, item_idx, rot_deg]`
function calc_plate_placements(plate_idx) =
    let(
        n_items   = items_on_plate(plate_idx),
        start_idx = (plate_idx - 1) * max_per_plate
    )
    (n_items <= 0) ? [] :
    (n_items == 1) ? [[0.0, 0.0, start_idx, 0.0]] :
    let(
        target_cols = min(
            max_cols_bed,
            max(1, ceil(sqrt(n_items * (pitch_y / pitch_x))))
        ),
        cols_used = (ceil(n_items / target_cols) <= max_rows_bed) ? target_cols : max_cols_bed,
        rows_used = min(max_rows_bed, ceil(n_items / cols_used)),
        raw_pos = [
            for (r = [0 : rows_used - 1])
                let(
                    prev_cnt = r * cols_used,
                    rem_cnt  = max(0, n_items - prev_cnt),
                    row_cnt  = min(cols_used, rem_cnt),
                    x0       = -0.5 * (row_cnt - 1) * pitch_x,
                    y0       = (0.5 * (rows_used - 1) - r) * pitch_y
                )
                for (c = [0 : row_cnt - 1])
                    let(
                        rot_d = (use_zipper_pack && (c % 2 == 1)) ? 180.0 : 0.0
                    )
                    [x0 + c * pitch_x, y0, start_idx + prev_cnt + c, rot_d]
        ],
        xs = [ for (p = raw_pos) p[0] ],
        ys = [ for (p = raw_pos) p[1] ],
        cx_shift = -0.5 * (min(xs) + max(xs)),
        cy_shift = -0.5 * (min(ys) + max(ys))
    )
    [ for (p = raw_pos) [p[0] + cx_shift, p[1] + cy_shift, p[2], p[3]] ];

// NOTE: Top-level `color(primary_color)` and `color(accent_color)` are NEVER wrapped inside
// a parent `translate()` so MakerWorld PMM v0.10.0+ lazy-union exports 2 distinct color volumes!
module render_tree_plate(plate_idx, x_plate_shift = 0.0) {
    placements = calc_plate_placements(plate_idx);
    if (len(placements) > 0) {
        if (export_part != "accent_only") {
            color(primary_color) {
                for (p = placements) {
                    tree_slot1_base_3d(p[2], p[0] + x_plate_shift, p[1], p[3]);
                }
            }
        }
        if (color_mode != "one_color" && export_part != "base_only") {
            color(accent_color) {
                for (p = placements) {
                    tree_slot2_accent_3d(p[2], p[0] + x_plate_shift, p[1], p[3]);
                }
            }
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() {
    render_tree_plate(1, 0.0);
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_tree_plate(2, 0.0);
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_tree_plate(3, 0.0);
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_tree_plate(4, 0.0);
    }
}

module mw_assembly_view() {
    active_plates  = max(1, ceil(total_qty / max_per_plate));
    plate_stride_x = bed_safe_x + 28.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    if (export_part != "accent_only") {
        color(primary_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    tree_slot1_base_3d(p[2], p[0] + x_sh, p[1], p[3]);
                }
            }
        }
    }
    if (color_mode != "one_color" && export_part != "base_only") {
        color(accent_color) {
            for (p_idx = [1 : active_plates]) {
                x_sh = origin_shift_x + (p_idx - 1) * plate_stride_x;
                for (p = calc_plate_placements(p_idx)) {
                    tree_slot2_accent_3d(p[2], p[0] + x_sh, p[1], p[3]);
                }
            }
        }
    }
}

if (cli_preview) {
    mw_assembly_view();
}
