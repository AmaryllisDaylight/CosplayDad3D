// ============================================================================
// Universal Tabletop Miniature Bases Generator (MakerWorld PMM v0.10.0+)
// File: 01_universal_miniature_bases.scad
// Native Multi-Plate .3MF (`mw_plate_1`..`mw_plate_4` + `mw_assembly_view`)
// 100% Pure Self-Contained OpenSCAD - Zero External Dependencies - Zero Supports
// ============================================================================

/* [1. Printer Bed & Squad Quantity] */
// Select your printer build plate so squad grids auto-pack & overflow cleanly across plates
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180x180 mm), 220x220:Standard 220x220 mm Bed, 256x256:Bambu P1S / P2S / X1C / A1 (256x256 mm), 340x320:Bambu H2S / H2D Large Bed (340x320 mm)]

// Total number of bases to generate (automatically overflows onto Plates 2-4 if needed)
quantity = 1; // [1:1:60]

// Automatically fill Plate 1 to maximum capacity for your selected printer bed
fill_single_plate = false;

// Print orientation (Auto flips flat-top Beveled/Straight bases upside-down for Textured PEI finish & zero bridging, keeping Lipped upright)
print_orientation = "auto_pei"; // [auto_pei:Auto (Upside-Down PEI Top - Lipped Upright), upright:Always Upright, upside_down:Force Upside-Down]

// Edge-to-edge spacing between bases on the build plate (mm)
batch_spacing = 3.0; // [1.5:0.5:15.0]

// Base filament preview & AMS slot color (.3MF)
base_color = "#2F353B"; // color

/* [2. Shape & Presets] */
// Footprint geometry of the miniature base
base_shape = "round"; // [round:Round, oval:Oval, square:Square, rect:Rectangle, hex:Hex (Flat-to-Flat)]

// Standard round base presets (bottom footprint diameter in mm)
round_preset = "32"; // [custom:Custom Manual Sliders, 15:15mm, 19.05:19.05mm (0.75 in RPG), 20:20mm, 25:25mm, 25.4:25.4mm (1 in RPG), 27:27mm, 28.5:28.5mm, 30:30mm, 32:32mm, 40:40mm, 50:50mm, 50.8:50.8mm (2 in RPG), 60:60mm, 63.6:63.6mm (True 60mm Wargame), 65:65mm, 70:70mm, 76.2:76.2mm (3 in RPG), 80:80mm, 90:90mm, 100:100mm, 101.6:101.6mm (4 in RPG), 130:130mm, 160:160mm]

// Standard oval base presets (bottom footprint X by Y in mm)
oval_preset = "60x35"; // [custom:Custom Manual Sliders, 60x35:60 x 35 mm, 75x42:75 x 42 mm, 90x52:90 x 52 mm, 105x70:105 x 70 mm, 120x92:120 x 92 mm, 170x105:170 x 105 mm]

// Standard square base presets (bottom side length in mm)
square_preset = "25"; // [custom:Custom Manual Sliders, 15:15mm, 20:20mm, 25:25mm, 30:30mm, 40:40mm, 50:50mm, 60:60mm, 100:100mm]

// Standard rectangular base presets (bottom X by Y in mm)
rect_preset = "25x50"; // [custom:Custom Manual Sliders, 20x40:20 x 40 mm, 25x32:25 x 32 mm, 25x50:25 x 50 mm, 30x60:30 x 60 mm, 32x50:32 x 50 mm, 40x60:40 x 60 mm, 50x65:50 x 65 mm, 50x75:50 x 75 mm, 50x100:50 x 100 mm, 60x100:60 x 100 mm]

// Standard hex base presets (measured flat-to-flat at bottom in mm)
hex_preset = "32"; // [custom:Custom Manual Sliders, 30:30mm Flat-to-Flat, 31.75:31.75mm (1.25 in Flat-to-Flat), 32:32mm Flat-to-Flat]

// Manual X length/diameter when preset is set to Custom (mm)
custom_length = 40.0; // [12.0:0.5:200.0]

// Manual Y width when preset is set to Custom for Oval or Rectangle (mm)
custom_width = 40.0; // [12.0:0.5:200.0]

// Swap X and Y orientation for Oval or Rectangle bases (rotates front facing by 90 deg)
swap_xy_orientation = false;

// Corner fillet radius for Square and Rectangle bases (0 = sharp rank-and-file corners)
corner_radius = 0.2; // [0.0:0.1:5.0]

/* [3. Rim & Profile] */
// Total height of the base (mm)
base_height = 3.8; // [2.5:0.1:8.0]

// Outer wall profile style
rim_style = "beveled"; // [beveled:Beveled, lipped:Lipped (Rounded Rim + Dish), straight:Straight]

// Inward taper angle for Beveled rim style (degrees)
bevel_angle = 14.0; // [5.0:0.5:30.0]

// Center dish recess depth for Lipped rim style (mm)
lipped_recess_depth = 1.5; // [0.4:0.1:4.0]

// Outer rim lip thickness for Lipped rim style (mm)
lipped_rim_width = 2.4; // [1.4:0.1:5.0]

/* [4. Underside, Magnets & Weights] */
// Hollow out the underside for fast printing and scenic basing weight reduction
hollow_underside = true;

// Perimeter wall thickness when underside is hollowed (mm)
wall_thickness = 1.8; // [1.2:0.1:4.0]

// Top deck thickness above the hollow cavity (mm)
top_deck_thickness = 1.6; // [1.0:0.1:4.0]

// Fit clearance added to magnet and coin/washer pockets (mm)
tolerance = 0.2; // [0.0:0.05:0.6]

// Underside magnet pocket size (automatically places 2-4 symmetrical pockets on bases >= 50mm)
magnet_pocket = "none"; // [none:None, 5x2:5 x 2 mm, 6x2:6 x 2 mm, 8x2:8 x 2 mm, 10x2:10 x 2 mm, custom:Custom Magnet Size]

// Magnet count behavior (Auto uses 1 pocket <50mm, 2-4 symmetrical pockets >=50mm)
magnet_layout = "auto"; // [auto:Auto (1 Small / 2-4 Large >=50mm), single:Force Single Center, dual:Force 2 Symmetrical, quad:Force 4 Symmetrical]

// Custom magnet diameter when magnet_pocket is Custom (mm)
custom_magnet_diameter = 5.0; // [2.0:0.5:20.0]

// Custom magnet thickness/depth when magnet_pocket is Custom (mm)
custom_magnet_depth = 2.0; // [0.8:0.1:5.0]

// Underside center recess for standard coins or washers to prevent tipping
weight_recess = "none"; // [none:None, penny:US Penny (19.05 x 1.55 mm), nickel:US Nickel (21.21 x 1.95 mm), m10_washer:M10 Washer (20 x 2.0 mm)]

/* [5. Tab Slots & Firing Arcs] */
// Miniature mounting tab slot cut through the top deck
tab_slot_style = "none"; // [none:None, center:Center Straight, diagonal:Diagonal, offset:Offset, dual:Dual Parallel]

// Width of the miniature tab slot (mm)
slot_width = 2.2; // [1.4:0.1:4.0]

// Length of the tab slot as a ratio of the available span
slot_length_ratio = 0.70; // [0.35:0.05:0.90]

// Optional subtle recessed V-notch tick marks on the outer rim (+Y is Front)
firing_arcs = "none"; // [none:None, arc_90:90-deg Front/Flank/Rear, arc_180:180-deg Front/Back, arc_60:60-deg Hex]

// Depth of the recessed firing arc tick marks into the rim (mm)
arc_tick_depth = 0.6; // [0.3:0.1:1.2]

// Curve smoothness resolution (48 = fast preview, 80 = balanced, 128 = ultra smooth)
curve_resolution = 80; // [48:4:128]

/* [Hidden] */
eps = 0.02;
// Local CLI hook (`openscad -D cli_preview=true`); stays false on MakerWorld PMM so plates never double-render
cli_preview = false;
batch_rows = 0;
batch_cols = 0;

// --- Dimension Lookup Functions ---
function get_round_dim(p) =
    p == "15"    ? 15.0  :
    p == "19.05" ? 19.05 :
    p == "20"    ? 20.0  :
    p == "25"    ? 25.0  :
    p == "25.4"  ? 25.4  :
    p == "27"    ? 27.0  :
    p == "28.5"  ? 28.5  :
    p == "30"    ? 30.0  :
    p == "32"    ? 32.0  :
    p == "40"    ? 40.0  :
    p == "50"    ? 50.0  :
    p == "50.8"  ? 50.8  :
    p == "60"    ? 60.0  :
    p == "63.6"  ? 63.6  :
    p == "65"    ? 65.0  :
    p == "70"    ? 70.0  :
    p == "76.2"  ? 76.2  :
    p == "80"    ? 80.0  :
    p == "90"    ? 90.0  :
    p == "100"   ? 100.0 :
    p == "101.6" ? 101.6 :
    p == "130"   ? 130.0 :
    p == "160"   ? 160.0 : custom_length;

function get_oval_dims(p) =
    p == "60x35"   ? [60.0,  35.0]  :
    p == "75x42"   ? [75.0,  42.0]  :
    p == "90x52"   ? [90.0,  52.0]  :
    p == "105x70"  ? [105.0, 70.0]  :
    p == "120x92"  ? [120.0, 92.0]  :
    p == "170x105" ? [170.0, 105.0] : [custom_length, custom_width];

function get_square_dim(p) =
    p == "15"  ? 15.0  :
    p == "20"  ? 20.0  :
    p == "25"  ? 25.0  :
    p == "30"  ? 30.0  :
    p == "40"  ? 40.0  :
    p == "50"  ? 50.0  :
    p == "60"  ? 60.0  :
    p == "100" ? 100.0 : custom_length;

function get_rect_dims(p) =
    p == "20x40"  ? [20.0, 40.0]  :
    p == "25x32"  ? [25.0, 32.0]  :
    p == "25x50"  ? [25.0, 50.0]  :
    p == "30x60"  ? [30.0, 60.0]  :
    p == "32x50"  ? [32.0, 50.0]  :
    p == "40x60"  ? [40.0, 60.0]  :
    p == "50x65"  ? [50.0, 65.0]  :
    p == "50x75"  ? [50.0, 75.0]  :
    p == "50x100" ? [50.0, 100.0] :
    p == "60x100" ? [60.0, 100.0] : [custom_length, custom_width];

function get_hex_dim(p) =
    p == "30"    ? 30.0  :
    p == "31.75" ? 31.75 :
    p == "32"    ? 32.0  : custom_length;

raw_dims =
    base_shape == "round"  ? [get_round_dim(round_preset), get_round_dim(round_preset)] :
    base_shape == "oval"   ? get_oval_dims(oval_preset) :
    base_shape == "square" ? [get_square_dim(square_preset), get_square_dim(square_preset)] :
    base_shape == "rect"   ? get_rect_dims(rect_preset) :
                             [get_hex_dim(hex_preset), get_hex_dim(hex_preset)];

dim_x = (swap_xy_orientation && (base_shape == "oval" || base_shape == "rect")) ? raw_dims[1] : raw_dims[0];
dim_y = (swap_xy_orientation && (base_shape == "oval" || base_shape == "rect")) ? raw_dims[0] : raw_dims[1];

bbox_x = (base_shape == "hex") ? (dim_x / cos(30)) : dim_x;
bbox_y = dim_y;
min_dim = min(dim_x, dim_y);
max_dim = max(dim_x, dim_y);

// --- Printer-Aware Safe Bed Envelope & Multi-Plate Capacity ---
bed_safe_x =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 324.0 : 238.0;
bed_safe_y =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 300.0 : 232.0;

pitch_x = bbox_x + batch_spacing;
pitch_y = bbox_y + batch_spacing;
max_cols_bed = max(1, floor((bed_safe_x + batch_spacing) / pitch_x));
max_rows_bed = max(1, floor((bed_safe_y + batch_spacing) / pitch_y));
max_per_plate = max_cols_bed * max_rows_bed;

requested_qty = (batch_rows > 0 && batch_cols > 0)
    ? (batch_rows * batch_cols)
    : (fill_single_plate ? max_per_plate : quantity);
total_qty = min(requested_qty, 4 * max_per_plate);

// Keep curve resolution crisp yet fast on large multi-plate army batches
$fn = (total_qty > 24) ? min(curve_resolution, 56) : ((total_qty > 10) ? min(curve_resolution, 64) : curve_resolution);

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

// --- Profile & Cavity Calculations ---
bevel_top_inset = (rim_style == "beveled")
    ? min(base_height * tan(bevel_angle), min_dim * 0.30)
    : 0.0;

lipped_curve_inset = min(lipped_rim_width * 0.65, base_height * 0.75, min_dim * 0.22);
effective_lip_width = max(lipped_rim_width, lipped_curve_inset + 0.6);

min_floor_reserve = hollow_underside ? (top_deck_thickness + 0.6) : 1.0;
actual_dish_depth = (rim_style == "lipped")
    ? min(lipped_recess_depth, max(0.3, base_height - min_floor_reserve))
    : 0.0;

top_surface_z = base_height - actual_dish_depth;
cavity_height = hollow_underside ? max(0.0, top_surface_z - top_deck_thickness) : 0.0;

// --- Magnet Specifications ---
mag_spec =
    magnet_pocket == "5x2"    ? [5.0,  2.0] :
    magnet_pocket == "6x2"    ? [6.0,  2.0] :
    magnet_pocket == "8x2"    ? [8.0,  2.0] :
    magnet_pocket == "10x2"   ? [10.0, 2.0] :
    magnet_pocket == "custom" ? [custom_magnet_diameter, custom_magnet_depth] : [0.0, 0.0];

mag_hole_d = (mag_spec[0] > 0) ? (mag_spec[0] + tolerance) : 0.0;
mag_hole_h = (mag_spec[1] > 0) ? min(mag_spec[1] + 0.1, top_surface_z - 0.6) : 0.0;
mag_boss_wall = 1.6;
mag_boss_d = mag_hole_d + 2 * mag_boss_wall;

// --- Anti-Tip Weight Specifications ---
weight_spec =
    weight_recess == "penny"      ? [19.05, 1.55] :
    weight_recess == "nickel"     ? [21.21, 1.95] :
    weight_recess == "m10_washer" ? [20.00, 2.00] : [0.0, 0.0];

weight_fits = (weight_spec[0] > 0) && ((weight_spec[0] + tolerance + 2.4) < min_dim);
weight_hole_d = weight_fits ? (weight_spec[0] + tolerance) : 0.0;
weight_hole_h = weight_fits ? min(weight_spec[1] + 0.15, top_surface_z - 0.6) : 0.0;
weight_boss_d = weight_hole_d + 3.2;

auto_mag_count =
    (max_dim < 50.0) ? (
        ((tab_slot_style == "center" || tab_slot_style == "diagonal" || weight_fits) &&
         (min_dim >= mag_boss_d * 2 + slot_width + 4.5)) ? 2 : 1
    ) :
    (min_dim >= 65.0 || (max_dim >= 90.0 && min_dim >= 50.0)) ? 4 : 2;

effective_mag_count =
    (magnet_pocket == "none")   ? 0 :
    (magnet_layout == "single") ? 1 :
    (magnet_layout == "dual")   ? 2 :
    (magnet_layout == "quad")   ? 4 : auto_mag_count;

min_clear_r = weight_fits ? (weight_hole_d / 2 + mag_boss_d / 2 + 1.2) : (mag_boss_d * 0.75);
max_safe_rx = max(0.0, dim_x / 2 - wall_thickness - bevel_top_inset - mag_boss_d / 2 - 0.8);
max_safe_ry = max(0.0, dim_y / 2 - wall_thickness - bevel_top_inset - mag_boss_d / 2 - 0.8);

dual_along_x = (dim_x >= dim_y);
dual_dist = dual_along_x
    ? min(max_safe_rx, max(min_clear_r, dim_x * 0.25))
    : min(max_safe_ry, max(min_clear_r, dim_y * 0.25));

quad_rx = min(max_safe_rx * 0.72, max(min_clear_r * 0.72, dim_x * 0.22));
quad_ry = min(max_safe_ry * 0.72, max(min_clear_r * 0.72, dim_y * 0.22));

magnet_positions =
    (effective_mag_count == 1) ? [[0, 0]] :
    (effective_mag_count == 2) ? (
        (tab_slot_style == "center" && max_dim < 50.0 && abs(dim_x - dim_y) < 1.0)
            ? [[0,  min(max_safe_ry, max(slot_width / 2 + mag_boss_d / 2 + 1.0, dim_y * 0.24))],
               [0, -min(max_safe_ry, max(slot_width / 2 + mag_boss_d / 2 + 1.0, dim_y * 0.24))]]
            : (dual_along_x ? [[-dual_dist, 0], [dual_dist, 0]] : [[0, -dual_dist], [0, dual_dist]])
    ) :
    (effective_mag_count == 4) ? [
        [-quad_rx, -quad_ry],
        [ quad_rx, -quad_ry],
        [-quad_rx,  quad_ry],
        [ quad_rx,  quad_ry]
    ] : [];

// --- Helper: Ray-to-Perimeter Distance at Angle theta (degrees) ---
function hex_polar_r(flat_to_flat, theta) =
    let(a = ((theta - 30) % 60 + 60) % 60 - 30)
    (flat_to_flat / 2) / cos(a);

function rect_polar_r(w, l, theta) =
    let(
        ca = abs(cos(theta)),
        sa = abs(sin(theta)),
        rx = (ca > 0.0001) ? (w / 2) / ca : 1e6,
        ry = (sa > 0.0001) ? (l / 2) / sa : 1e6
    )
    min(rx, ry);

function oval_polar_r(w, l, theta) =
    let(
        a = w / 2,
        b = l / 2,
        ct = cos(theta),
        st = sin(theta)
    )
    (a * b) / sqrt((b * ct) * (b * ct) + (a * st) * (a * st));

function footprint_polar_r(theta) =
    base_shape == "round" ? (dim_x / 2) :
    base_shape == "oval"  ? oval_polar_r(dim_x, dim_y, theta) :
    base_shape == "hex"   ? hex_polar_r(dim_x, theta) :
                            rect_polar_r(dim_x, dim_y, theta);

// --- 2D Base Footprint Module ---
module base_footprint_2d(inset = 0.0) {
    w = dim_x - 2 * inset;
    l = dim_y - 2 * inset;
    if (w > 0.4 && l > 0.4) {
        if (base_shape == "round") {
            circle(d = w);
        } else if (base_shape == "oval") {
            if (abs(inset) < 0.001) {
                scale([1.0, dim_y / dim_x]) circle(d = dim_x);
            } else {
                offset(r = -inset) scale([1.0, dim_y / dim_x]) circle(d = dim_x);
            }
        } else if (base_shape == "hex") {
            circle(d = w / cos(30), $fn = 6);
        } else {
            cr = max(0.0, corner_radius - inset);
            if (cr > 0.05 && w > 2 * cr + 0.2 && l > 2 * cr + 0.2) {
                offset(r = cr) square([w - 2 * cr, l - 2 * cr], center = true);
            } else {
                square([w, l], center = true);
            }
        }
    }
}

// --- 3D Outer Solid Envelope ---
module outer_base_envelope() {
    if (rim_style == "straight") {
        linear_extrude(height = base_height)
            base_footprint_2d(0.0);
    } else if (rim_style == "beveled") {
        hull() {
            linear_extrude(height = eps)
                base_footprint_2d(0.0);
            translate([0, 0, base_height - eps])
                linear_extrude(height = eps)
                    base_footprint_2d(bevel_top_inset);
        }
    } else {
        lip_steps = 10;
        union() {
            for (i = [0 : lip_steps - 1]) {
                a0 = (i / lip_steps) * 90;
                a1 = ((i + 1) / lip_steps) * 90;
                z0 = (i == 0) ? 0.0 : (base_height * sin(a0) - eps * 0.5);
                z1 = (i == lip_steps - 1) ? base_height : (base_height * sin(a1));
                in0 = lipped_curve_inset * (1 - cos(a0));
                in1 = lipped_curve_inset * (1 - cos(a1));
                if (z1 - z0 > eps) {
                    hull() {
                        translate([0, 0, z0])
                            linear_extrude(height = eps)
                                base_footprint_2d(in0);
                        translate([0, 0, z1 - eps])
                            linear_extrude(height = eps)
                                base_footprint_2d(in1);
                    }
                }
            }
        }
    }
}

module lipped_center_dish() {
    if (rim_style == "lipped" && actual_dish_depth > 0.05) {
        dish_bottom_z = base_height - actual_dish_depth;
        dish_bottom_inset = effective_lip_width + actual_dish_depth * 0.65;
        if (min_dim - 2 * dish_bottom_inset > 2.0) {
            hull() {
                translate([0, 0, dish_bottom_z])
                    linear_extrude(height = eps)
                        base_footprint_2d(dish_bottom_inset);
                translate([0, 0, base_height])
                    linear_extrude(height = eps * 2)
                        base_footprint_2d(effective_lip_width);
            }
        }
    }
}

module underside_hollow_cavity() {
    if (hollow_underside && cavity_height > 0.15) {
        bot_inset = wall_thickness;
        top_inset = wall_thickness + (
            (rim_style == "beveled") ? (cavity_height * tan(bevel_angle)) :
            (rim_style == "lipped")  ? (lipped_curve_inset * 0.5) : 0.0
        );
        if (min_dim - 2 * top_inset > 3.0) {
            hull() {
                translate([0, 0, -eps])
                    linear_extrude(height = eps)
                        base_footprint_2d(bot_inset);
                translate([0, 0, cavity_height - eps])
                    linear_extrude(height = eps)
                        base_footprint_2d(top_inset);
            }
        }
    }
}

module single_slot_bar_2d(len, wid) {
    actual_len = max(wid + 0.5, len);
    hull() {
        translate([-(actual_len - wid) / 2, 0]) circle(d = wid);
        translate([ (actual_len - wid) / 2, 0]) circle(d = wid);
    }
}

module tab_slots_2d(extra_wall = 0.0) {
    top_margin = max(bevel_top_inset, (rim_style == "lipped") ? effective_lip_width : 0.0) + 2.2;
    avail_x = max(4.0, dim_x - 2 * top_margin);
    w = slot_width + 2 * extra_wall;

    if (tab_slot_style == "center") {
        s_len = min(dim_x * slot_length_ratio, avail_x) + 2 * extra_wall;
        single_slot_bar_2d(s_len, w);
    } else if (tab_slot_style == "diagonal") {
        diag_angle = atan2(dim_y, dim_x);
        diag_r = footprint_polar_r(diag_angle) - top_margin - 0.5;
        s_len = max(w + 1.0, 2 * diag_r * slot_length_ratio) + 2 * extra_wall;
        rotate([0, 0, diag_angle])
            single_slot_bar_2d(s_len, w);
    } else if (tab_slot_style == "offset") {
        y_off = dim_y * 0.18;
        half_chord = (base_shape == "round" || base_shape == "oval")
            ? ((dim_x / 2) * sqrt(max(0.05, 1.0 - pow(y_off / (dim_y / 2), 2))) - top_margin)
            : (avail_x / 2);
        s_len = max(w + 1.0, 2 * half_chord * slot_length_ratio) + 2 * extra_wall;
        translate([0, y_off])
            single_slot_bar_2d(s_len, w);
    } else if (tab_slot_style == "dual") {
        y_off = dim_y * 0.20;
        half_chord = (base_shape == "round" || base_shape == "oval")
            ? ((dim_x / 2) * sqrt(max(0.05, 1.0 - pow(y_off / (dim_y / 2), 2))) - top_margin)
            : (avail_x / 2);
        s_len = max(w + 1.0, 2 * half_chord * slot_length_ratio) + 2 * extra_wall;
        translate([0,  y_off]) single_slot_bar_2d(s_len, w);
        translate([0, -y_off]) single_slot_bar_2d(s_len, w);
    }
}

module internal_reinforcing_bosses() {
    if (hollow_underside && cavity_height > 0.15) {
        intersection() {
            outer_base_envelope();
            union() {
                if (effective_mag_count > 0 && mag_hole_d > 0) {
                    for (pt = magnet_positions) {
                        translate([pt[0], pt[1], 0])
                            cylinder(d = mag_boss_d, h = top_surface_z);
                    }
                }
                if (weight_fits && weight_hole_d > 0) {
                    cylinder(d = weight_boss_d, h = top_surface_z);
                }
                if (tab_slot_style != "none") {
                    linear_extrude(height = top_surface_z)
                        tab_slots_2d(wall_thickness * 0.85);
                }
            }
        }
    }
}

module firing_arc_notches() {
    angles =
        (firing_arcs == "arc_90")  ? [45, 135, 225, 315] :
        (firing_arcs == "arc_180") ? [0, 180] :
        (firing_arcs == "arc_60")  ? [0, 60, 120, 180, 240, 300] : [];

    flip_for_pei =
        (print_orientation == "upside_down") ? true :
        (print_orientation == "upright")     ? false :
                                               (rim_style != "lipped");

    if (len(angles) > 0 && arc_tick_depth > 0.05) {
        // Keep the first 0.4-0.6mm touching the Z=0 build plate an unbroken perimeter ring
        z_cut_min = flip_for_pei ? (-eps * 2) : 0.6;
        z_cut_max = flip_for_pei ? (base_height - 0.4) : (base_height + eps * 2);

        intersection() {
            translate([-bbox_x, -bbox_y, z_cut_min])
                cube([bbox_x * 2, bbox_y * 2, z_cut_max - z_cut_min]);

            union() {
                for (ang = angles) {
                    r_edge = footprint_polar_r(ang);
                    slope_ang = (rim_style == "beveled") ? bevel_angle : ((rim_style == "lipped") ? 10.0 : 0.0);
                    notch_span = arc_tick_depth * 4.0 + 2.0;
                    rotate([0, 0, ang])
                        translate([r_edge, 0, 0])
                            rotate([0, -slope_ang, 0])
                                translate([-arc_tick_depth, 0, -1.0])
                                    rotate([0, 0, -45])
                                        cube([notch_span, notch_span, base_height + 4.0]);
                }
            }
        }
    }
}

module single_miniature_base() {
    color(base_color)
        difference() {
            union() {
                difference() {
                    outer_base_envelope();
                    lipped_center_dish();
                    underside_hollow_cavity();
                }
                internal_reinforcing_bosses();
            }

            if (effective_mag_count > 0 && mag_hole_d > 0 && mag_hole_h > 0) {
                for (pt = magnet_positions) {
                    translate([pt[0], pt[1], -eps])
                        cylinder(d = mag_hole_d, h = mag_hole_h + eps);
                }
            }

            if (weight_fits && weight_hole_d > 0 && weight_hole_h > 0) {
                translate([0, 0, -eps])
                    cylinder(d = weight_hole_d, h = weight_hole_h + eps);
            }

            if (tab_slot_style != "none") {
                translate([0, 0, -eps])
                    linear_extrude(height = base_height + eps * 2)
                        tab_slots_2d(0.0);
            }

            firing_arc_notches();
        }
}

// Orient flat-top bases upside-down onto Z = 0 for Textured PEI finish, while keeping Lipped rings upright!
module printable_miniature_base() {
    flip_for_pei =
        (print_orientation == "upside_down") ? true :
        (print_orientation == "upright")     ? false :
                                               (rim_style != "lipped");

    if (flip_for_pei) {
        translate([0, 0, base_height])
            rotate([180, 0, 0])
                single_miniature_base();
    } else {
        single_miniature_base();
    }
}

// --- Smart Printer-Aware Squad Plate Packer (Respects Bed Boundaries & Centers Partial Rows) ---
module render_base_plate_batch(n_items) {
    if (n_items > 0) {
        // Prefer classic 5-wide or 3-wide squad formations when they fit cleanly on the bed
        cols_used =
            (batch_cols > 0 && batch_rows > 0 && n_items == batch_cols * batch_rows) ? min(max_cols_bed, batch_cols) :
            ((n_items % 5 == 0) && (5 <= max_cols_bed) && ((n_items / 5) <= max_rows_bed)) ? 5 :
            ((n_items == 6) && (3 <= max_cols_bed) && (2 <= max_rows_bed)) ? 3 :
            min(max_cols_bed, max(ceil(n_items / max_rows_bed), ceil(sqrt(n_items * (pitch_y / pitch_x)))));

        rows_used = ceil(n_items / cols_used);
        y_start = -((rows_used - 1) * pitch_y) / 2;

        for (r = [0 : rows_used - 1]) {
            row_cnt = min(cols_used, n_items - r * cols_used);
            x_start = -((row_cnt - 1) * pitch_x) / 2;
            for (c = [0 : row_cnt - 1]) {
                translate([x_start + c * pitch_x, y_start + r * pitch_y, 0])
                    printable_miniature_base();
            }
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() {
    render_base_plate_batch(items_on_plate(1));
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_base_plate_batch(items_on_plate(2));
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_base_plate_batch(items_on_plate(3));
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_base_plate_batch(items_on_plate(4));
    }
}

// Live 3D Customizer Preview (Displays all active plates side-by-side)
module mw_assembly_view() {
    active_plates = ceil(total_qty / max_per_plate);
    plate_stride_x = bed_safe_x + 25.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    for (p = [1 : active_plates]) {
        translate([origin_shift_x + (p - 1) * plate_stride_x, 0, 0])
            render_base_plate_batch(items_on_plate(p));
    }
}

// Silent on MakerWorld PMM v0.10.0+ so plates never double-render; active when local CLI passes -D cli_preview=true
if (cli_preview) {
    mw_assembly_view();
}
