// ============================================================================
// Parametric Tabletop Movement Trays Generator (MakerWorld PMM v0.10.0+)
// File: 02_parametric_movement_trays.scad
// Native Multi-Plate .3MF (`mw_plate_1`..`mw_plate_4` + Optional Matching Bases!)
// 100% Pure Self-Contained OpenSCAD - Zero External Dependencies - Zero Supports
// ============================================================================

/* [1. Multi-Plate & Matching Bases] */
// Select your printer build plate so trays & optional bases auto-fit without overflowing
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180x180 mm), 220x220:Standard 220x220 mm Bed, 256x256:Bambu P1S / P2S / X1C / A1 (256x256 mm), 340x320:Bambu H2S / H2D Large Bed (340x320 mm)]

// Number of movement trays to generate (packs onto Plate 1 if room allows, overflows to Plates 2-4)
tray_quantity = 1; // [1:1:4]

// Automatically generate matching beveled miniature bases for every slot on subsequent build plate(s)!
include_matching_bases = false;

// Print optional matching bases upside-down on Plate 2+ for Textured PEI top finish & zero bridging
flip_matching_bases_for_pei = true;

// Movement tray filament preview & AMS slot color (.3MF)
tray_color = "#2F353B"; // color

// Optional matching bases filament preview & AMS slot color (.3MF)
matching_base_color = "#3B4252"; // color

/* [2. Base Slot Geometry] */
// Shape of the miniature bases that fit into the tray
slot_shape = "round"; // [round:Round, oval:Oval, square:Square, rect:Rectangle]

// Optional quick size preset (keep on Manual Sliders to use exact sliders below)
size_preset = "manual"; // [manual:Use Manual Sliders Below, r20:20mm Round/Square, r25:25mm Round/Square, r25_4:25.4mm (1 in RPG), r28_5:28.5mm Round, r30:30mm Round/Square, r32:32mm Round, r40:40mm Round/Square, r50:50mm Round/Square, ov60x35:60 x 35 mm Oval, ov75x42:75 x 42 mm Oval, rc25x50:25 x 50 mm Cavalry Rect, rc30x60:30 x 60 mm Cavalry Rect]

// Exact base diameter (Round), side (Square), or X length (Oval/Rectangle) in mm
base_length = 32.0; // [15.0:0.1:170.0]

// Exact base Y width for Oval and Rectangle bases in mm (ignored for Round/Square)
base_width = 32.0; // [15.0:0.1:120.0]

// Extra clearance added to each pocket diameter/width for smooth drop-in fit (mm)
slot_tolerance = 0.4; // [0.0:0.05:1.5]

// Inner corner fillet for Square and Rectangle pockets (0 = crisp corners)
slot_corner_radius = 0.3; // [0.0:0.1:4.0]

/* [3. Formation & Layout] */
// Formation arrangement mode
layout_mode = "grid"; // [grid:Grid (Rows x Columns), staggered:Staggered Skirmish (Honeycomb), spaced:Spaced / Coherency]

// Number of ranks (rows from back to front along Y)
tray_rows = 2; // [1:1:10]

// Number of files (columns from left to right along X)
tray_cols = 5; // [1:1:12]

// Divider web thickness between adjacent slots in Grid or Staggered mode (0 = flush open bay for Square/Rect)
inner_divider_gap = 1.6; // [0.0:0.2:8.0]

// Edge-to-edge gap between bases in Spaced / Coherency mode (e.g. 5mm spaces 20mm bases to 25mm centers)
coherency_gap = 5.0; // [0.5:0.5:50.0]

// Reduce odd staggered rows by 1 model (e.g. 5-4-5 instead of 5-5)
stagger_short_alternating_row = false;

/* [4. Rim & Usability] */
// Thickness of the solid tray floor beneath the miniatures (mm)
floor_thickness = 1.6; // [0.8:0.1:4.0]

// Thickness of the outer perimeter rim wall (mm)
outer_rim_thickness = 2.4; // [1.2:0.1:6.0]

// Height of the retaining rim wall above the tray floor (mm)
rim_height = 3.5; // [1.5:0.1:8.0]

// Subtle inward bevel on the outer tray perimeter for a clean tabletop look (degrees)
outer_bevel_angle = 10.0; // [0.0:1.0:25.0]

// Rim access style for placing and removing miniatures
rim_style = "full"; // [full:Full Rim, open_back:Open Back (Slide-In U-Tray), finger_cutouts:Finger Cutouts]

// Tray outer silhouette style for Round and Oval formations
outer_contour_style = "sleek_hull"; // [sleek_hull:Sleek Hull Perimeter, contoured:Form-Fitting Scalloped Perimeter]

/* [5. Underside Magnets] */
// Add an underside magnet pocket centered beneath every miniature slot
slot_magnets = false;

// Add underside magnet pockets at the 4 tray corners for magnetic transport cases
corner_magnets = false;

// Magnet size for underside pockets
magnet_size = "5x2"; // [5x1:5 x 1 mm (Thin), 6x1:6 x 1 mm (Thin), 5x2:5 x 2 mm, 6x2:6 x 2 mm, 8x2:8 x 2 mm, 10x2:10 x 2 mm, custom:Custom Magnet]

// Fit tolerance added to magnet pocket diameter (mm)
magnet_tolerance = 0.2; // [0.0:0.05:0.6]

// Custom magnet diameter when magnet_size is Custom (mm)
custom_magnet_diameter = 5.0; // [2.0:0.5:15.0]

// Custom magnet thickness when magnet_size is Custom (mm)
custom_magnet_depth = 2.0; // [0.5:0.1:4.0]

// Curve smoothness resolution (48 = fast preview, 80 = balanced, 128 = ultra smooth)
curve_resolution = 80; // [48:4:128]

/* [Hidden] */
eps = 0.02;
cli_preview = false;
$fn = (tray_quantity > 1 || include_matching_bases) ? min(curve_resolution, 64) : curve_resolution;

// --- Resolve Base Dimensions ---
preset_dims =
    size_preset == "r20"     ? [20.0, 20.0] :
    size_preset == "r25"     ? [25.0, 25.0] :
    size_preset == "r25_4"   ? [25.4, 25.4] :
    size_preset == "r28_5"   ? [28.5, 28.5] :
    size_preset == "r30"     ? [30.0, 30.0] :
    size_preset == "r32"     ? [32.0, 32.0] :
    size_preset == "r40"     ? [40.0, 40.0] :
    size_preset == "r50"     ? [50.0, 50.0] :
    size_preset == "ov60x35" ? [60.0, 35.0] :
    size_preset == "ov75x42" ? [75.0, 42.0] :
    size_preset == "rc25x50" ? [25.0, 50.0] :
    size_preset == "rc30x60" ? [30.0, 60.0] :
    (slot_shape == "round" || slot_shape == "square")
        ? [base_length, base_length]
        : [base_length, base_width];

bx = preset_dims[0];
by = (slot_shape == "round" || slot_shape == "square") ? preset_dims[0] : preset_dims[1];

is_rect_type = (slot_shape == "square" || slot_shape == "rect");
flush_open_bay = is_rect_type && (layout_mode == "grid") && (inner_divider_gap < 0.05);

pocket_x = bx + slot_tolerance;
pocket_y = by + slot_tolerance;

// --- Magnet Sizing & Safe Floor Thickness ---
mag_dims =
    magnet_size == "5x1"    ? [5.0,  1.0] :
    magnet_size == "6x1"    ? [6.0,  1.0] :
    magnet_size == "5x2"    ? [5.0,  2.0] :
    magnet_size == "6x2"    ? [6.0,  2.0] :
    magnet_size == "8x2"    ? [8.0,  2.0] :
    magnet_size == "10x2"   ? [10.0, 2.0] : [custom_magnet_diameter, custom_magnet_depth];

mag_hole_d = mag_dims[0] + magnet_tolerance;
mag_hole_h = mag_dims[1] + 0.1;

effective_floor = slot_magnets ? max(floor_thickness, mag_hole_h + 0.6) : floor_thickness;
total_height = effective_floor + rim_height;

corner_boss_h = min(total_height, max(effective_floor, mag_hole_h + 0.8));
corner_boss_d = mag_hole_d + 3.2;

// --- Center-to-Center Pitch Calculations ---
eff_gap = (layout_mode == "spaced")
    ? max(0.0, coherency_gap - slot_tolerance)
    : ((layout_mode == "staggered") ? max(1.2, inner_divider_gap) : inner_divider_gap);

pitch_x = flush_open_bay ? bx : (
    (layout_mode == "spaced") ? (bx + coherency_gap) : (pocket_x + eff_gap)
);

pitch_y = flush_open_bay ? by : (
    (layout_mode == "spaced")    ? (by + coherency_gap) :
    (layout_mode == "staggered") ? ((pocket_y + eff_gap) * 0.8660254) :
                                   (pocket_y + eff_gap)
);

function cols_in_row(r) =
    (layout_mode == "staggered" && stagger_short_alternating_row && (r % 2 == 1) && tray_cols > 1)
    ? (tray_cols - 1) : tray_cols;

function row_x_shift(r) =
    (layout_mode == "staggered" && tray_rows > 1 && (r % 2 == 1))
    ? (pitch_x * 0.5)
    : 0.0;

max_x_span = (layout_mode == "staggered" && tray_rows > 1 && !stagger_short_alternating_row)
    ? ((tray_cols - 1) * pitch_x + pitch_x * 0.5)
    : ((tray_cols - 1) * pitch_x);
max_y_span = (tray_rows - 1) * pitch_y;

origin_x = -max_x_span / 2;
origin_y = -max_y_span / 2;

function slot_center(r, c) = [
    origin_x + c * pitch_x + (
        (layout_mode == "staggered" && stagger_short_alternating_row && (r % 2 == 1) && tray_cols > 1)
        ? (pitch_x * 0.5)
        : row_x_shift(r)
    ),
    origin_y + r * pitch_y
];

min_cx = origin_x;
max_cx = origin_x + max_x_span;
min_cy = origin_y;
max_cy = origin_y + max_y_span;

back_left_pt   = slot_center(0, 0);
back_right_pt  = slot_center(0, cols_in_row(0) - 1);
front_left_pt  = slot_center(tray_rows - 1, 0);
front_right_pt = slot_center(tray_rows - 1, cols_in_row(tray_rows - 1) - 1);

side_lug_offset = pocket_x / 2 + outer_rim_thickness * 0.35 + mag_hole_d * 0.35;
corner_y_shift  = (tray_rows == 1 && pocket_y < corner_boss_d * 1.8)
    ? 0.0
    : max(0.0, pocket_y / 2 - corner_boss_d * 0.35);

corner_mag_positions = (tray_rows == 1 && corner_y_shift == 0.0) ? [
    [back_left_pt[0]  - side_lug_offset, 0.0],
    [back_right_pt[0] + side_lug_offset, 0.0]
] : [
    [back_left_pt[0]   - side_lug_offset, back_left_pt[1]   - corner_y_shift],
    [back_right_pt[0]  + side_lug_offset, back_right_pt[1]  - corner_y_shift],
    [front_left_pt[0]  - side_lug_offset, front_left_pt[1]  + corner_y_shift],
    [front_right_pt[0] + side_lug_offset, front_right_pt[1] + corner_y_shift]
];

// --- Printer Bed Envelope, Multi-Tray Packing & Matching Base Counts ---
bed_safe_x =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 324.0 : 238.0;
bed_safe_y =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 300.0 : 232.0;

tray_outer_w = (flush_open_bay ? (tray_cols * bx + slot_tolerance) : (max_x_span + pocket_x))
    + 2 * outer_rim_thickness + (corner_magnets ? corner_boss_d : 0.0);
tray_outer_l = (flush_open_bay ? (tray_rows * by + slot_tolerance) : (max_y_span + pocket_y))
    + 2 * outer_rim_thickness;

// Auto-rotate tray 90 deg on build plate ONLY if it exceeds bed X while fitting along bed Y
rotate_tray_90 = (tray_outer_w > bed_safe_x) && (tray_outer_l <= bed_safe_x) && (tray_outer_w <= bed_safe_y);
eff_tray_w = rotate_tray_90 ? tray_outer_l : tray_outer_w;
eff_tray_l = rotate_tray_90 ? tray_outer_w : tray_outer_l;

tray_gap = 6.0;
trays_per_plate_x = max(1, floor((bed_safe_x + tray_gap) / (eff_tray_w + tray_gap)));
trays_per_plate_y = max(1, floor((bed_safe_y + tray_gap) / (eff_tray_l + tray_gap)));
trays_per_plate   = trays_per_plate_x * trays_per_plate_y;
tray_plates_used  = ceil(tray_quantity / trays_per_plate);

function trays_on_plate(p_idx) =
    (p_idx <= tray_plates_used)
    ? max(0, min(trays_per_plate, tray_quantity - (p_idx - 1) * trays_per_plate))
    : 0;

// Count slots per tray & matching base multi-plate distribution
even_rows_cnt = ceil(tray_rows / 2);
odd_rows_cnt  = floor(tray_rows / 2);
slots_per_tray = even_rows_cnt * cols_in_row(0) + odd_rows_cnt * cols_in_row(1);

base_gap = 3.0;
base_pitch_x = bx + base_gap;
base_pitch_y = by + base_gap;
max_base_cols = max(1, floor((bed_safe_x + base_gap) / base_pitch_x));
max_base_rows = max(1, floor((bed_safe_y + base_gap) / base_pitch_y));
max_bases_per_plate = max_base_cols * max_base_rows;

avail_base_plates = max(0, 4 - tray_plates_used);
total_matching_bases = include_matching_bases
    ? min(slots_per_tray * tray_quantity, avail_base_plates * max_bases_per_plate)
    : 0;

function matching_bases_on_plate(p_idx) =
    (include_matching_bases && p_idx > tray_plates_used)
    ? max(0, min(max_bases_per_plate, total_matching_bases - (p_idx - tray_plates_used - 1) * max_bases_per_plate))
    : 0;

// --- 2D Single Pocket Shape ---
module single_pocket_2d(extra_offset = 0.0) {
    px = pocket_x + 2 * extra_offset;
    py = pocket_y + 2 * extra_offset;
    if (px > 0.4 && py > 0.4) {
        if (slot_shape == "round") {
            circle(d = px);
        } else if (slot_shape == "oval") {
            if (abs(extra_offset) < 0.001) {
                scale([1.0, pocket_y / pocket_x]) circle(d = pocket_x);
            } else {
                offset(r = extra_offset) scale([1.0, pocket_y / pocket_x]) circle(d = pocket_x);
            }
        } else {
            cr = max(0.0, slot_corner_radius + extra_offset);
            if (cr > 0.05 && px > 2 * cr + 0.2 && py > 2 * cr + 0.2) {
                offset(r = cr) square([px - 2 * cr, py - 2 * cr], center = true);
            } else {
                square([px, py], center = true);
            }
        }
    }
}

module all_pockets_2d() {
    if (flush_open_bay) {
        bay_w = tray_cols * bx + slot_tolerance;
        bay_l = tray_rows * by + slot_tolerance;
        cr = slot_corner_radius;
        if (cr > 0.05) {
            offset(r = cr) square([bay_w - 2 * cr, bay_l - 2 * cr], center = true);
        } else {
            square([bay_w, bay_l], center = true);
        }
    } else {
        for (r = [0 : tray_rows - 1]) {
            for (c = [0 : cols_in_row(r) - 1]) {
                translate(slot_center(r, c)) single_pocket_2d(0.0);
            }
        }
    }
}

module tray_outer_2d(inward_inset = 0.0) {
    wall = outer_rim_thickness - inward_inset;
    if (is_rect_type && layout_mode != "staggered") {
        inner_span_x = flush_open_bay ? (tray_cols * bx + slot_tolerance) : (max_x_span + pocket_x);
        inner_span_y = flush_open_bay ? (tray_rows * by + slot_tolerance) : (max_y_span + pocket_y);
        outer_w = inner_span_x + 2 * wall;
        outer_l = inner_span_y + 2 * wall;
        cr = max(0.0, slot_corner_radius + 0.6 - inward_inset);
        if (cr > 0.05) {
            offset(r = cr) square([outer_w - 2 * cr, outer_l - 2 * cr], center = true);
        } else {
            square([outer_w, outer_l], center = true);
        }
    } else if (outer_contour_style == "contoured" && !is_rect_type) {
        offset(r = -2.0) offset(r = 2.0) {
            for (r = [0 : tray_rows - 1]) {
                for (c = [0 : cols_in_row(r) - 1]) {
                    translate(slot_center(r, c)) single_pocket_2d(wall);
                }
            }
            hull() {
                for (r = [0 : tray_rows - 1]) {
                    for (c = [0 : cols_in_row(r) - 1]) {
                        translate(slot_center(r, c))
                            single_pocket_2d(-min(pocket_x, pocket_y) * 0.22);
                    }
                }
            }
        }
    } else {
        hull() {
            for (r = [0 : tray_rows - 1]) {
                for (c = [0 : cols_in_row(r) - 1]) {
                    translate(slot_center(r, c)) single_pocket_2d(wall);
                }
            }
        }
    }
}

module open_back_cutout_2d() {
    rear_exit_y = min_cy - pocket_y / 2 - outer_rim_thickness - 5.0;
    if (flush_open_bay) {
        bay_w = tray_cols * bx + slot_tolerance;
        bay_l = tray_rows * by + slot_tolerance;
        hull() {
            square([bay_w, bay_l], center = true);
            translate([0, rear_exit_y]) square([bay_w, 2.0], center = true);
        }
    } else if (layout_mode == "grid") {
        for (c = [0 : tray_cols - 1]) {
            front_pt = slot_center(tray_rows - 1, c);
            hull() {
                translate(front_pt) single_pocket_2d(0.0);
                translate([front_pt[0], rear_exit_y]) single_pocket_2d(0.0);
            }
        }
    } else {
        for (c = [0 : cols_in_row(0) - 1]) {
            pt0 = slot_center(0, c);
            hull() {
                translate(pt0) single_pocket_2d(0.0);
                translate([pt0[0], rear_exit_y]) single_pocket_2d(0.0);
            }
        }
    }
}

module finger_cutouts_3d() {
    notch_d = min(20.0, max(10.0, min(pocket_x, pocket_y) * 0.52));
    cut_z = effective_floor + 0.2;
    cut_h = rim_height + 2.0;

    for (c = [0 : cols_in_row(0) - 1]) {
        pt = slot_center(0, c);
        translate([pt[0], pt[1] - pocket_y / 2 - outer_rim_thickness * 0.45, cut_z])
            cylinder(d = notch_d, h = cut_h);
    }

    top_r = tray_rows - 1;
    for (c = [0 : cols_in_row(top_r) - 1]) {
        pt = slot_center(top_r, c);
        translate([pt[0], pt[1] + pocket_y / 2 + outer_rim_thickness * 0.45, cut_z])
            cylinder(d = notch_d, h = cut_h);
    }

    for (r = [0 : tray_rows - 1]) {
        pt_left = slot_center(r, 0);
        pt_right = slot_center(r, cols_in_row(r) - 1);
        translate([pt_left[0] - pocket_x / 2 - outer_rim_thickness * 0.45, pt_left[1], cut_z])
            cylinder(d = notch_d, h = cut_h);
        translate([pt_right[0] + pocket_x / 2 + outer_rim_thickness * 0.45, pt_right[1], cut_z])
            cylinder(d = notch_d, h = cut_h);
    }
}

module tray_solid_body() {
    top_bevel_inset = min(total_height * tan(outer_bevel_angle), outer_rim_thickness * 0.55);

    union() {
        if (outer_contour_style == "contoured" && !is_rect_type) {
            // Extrude directly so concave scalloped perimeter cutouts are preserved
            linear_extrude(height = total_height)
                tray_outer_2d(0.0);
        } else if (top_bevel_inset > 0.05) {
            hull() {
                linear_extrude(height = eps)
                    tray_outer_2d(0.0);
                translate([0, 0, total_height - eps])
                    linear_extrude(height = eps)
                        tray_outer_2d(top_bevel_inset);
            }
        } else {
            linear_extrude(height = total_height)
                tray_outer_2d(0.0);
        }

        if (corner_magnets) {
            for (cpt = corner_mag_positions) {
                hull() {
                    translate([cpt[0], cpt[1], 0])
                        cylinder(d = corner_boss_d, h = corner_boss_h);
                    translate([cpt[0] - sign(cpt[0]) * (corner_boss_d * 0.55), cpt[1], 0])
                        cylinder(d = corner_boss_d * 0.85, h = corner_boss_h);
                }
            }
        }
    }
}

module single_movement_tray() {
    color(tray_color)
        rotate([0, 0, rotate_tray_90 ? 90 : 0])
            difference() {
                tray_solid_body();

                translate([0, 0, effective_floor])
                    linear_extrude(height = rim_height + eps * 4)
                        all_pockets_2d();

                if (rim_style == "open_back") {
                    translate([0, 0, effective_floor])
                        linear_extrude(height = rim_height + eps * 4)
                            open_back_cutout_2d();
                }

                if (rim_style == "finger_cutouts") {
                    finger_cutouts_3d();
                }

                if (slot_magnets) {
                    for (r = [0 : tray_rows - 1]) {
                        for (c = [0 : cols_in_row(r) - 1]) {
                            pt = slot_center(r, c);
                            translate([pt[0], pt[1], -eps])
                                cylinder(d = mag_hole_d, h = mag_hole_h + eps);
                        }
                    }
                }

                if (corner_magnets) {
                    for (cpt = corner_mag_positions) {
                        translate([cpt[0], cpt[1], -eps])
                            cylinder(d = mag_hole_d, h = mag_hole_h + eps);
                    }
                }
            }
}

// --- Matching Beveled Hollow Miniature Base (Generated on Plate 2+ when include_matching_bases = true) ---
module matching_base_2d(inset = 0.0) {
    wx = bx - 2 * inset;
    wy = by - 2 * inset;
    if (wx > 0.5 && wy > 0.5) {
        if (slot_shape == "round") {
            circle(d = wx);
        } else if (slot_shape == "oval") {
            if (abs(inset) < 0.001) {
                scale([1.0, by / bx]) circle(d = bx);
            } else {
                offset(r = -inset) scale([1.0, by / bx]) circle(d = bx);
            }
        } else {
            cr = max(0.0, slot_corner_radius - inset);
            if (cr > 0.05 && wx > 2 * cr + 0.2 && wy > 2 * cr + 0.2) {
                offset(r = cr) square([wx - 2 * cr, wy - 2 * cr], center = true);
            } else {
                square([wx, wy], center = true);
            }
        }
    }
}

module matching_base_upright() {
    mb_h = 3.8;
    mb_bevel = mb_h * tan(14.0);
    mb_cav_h = 2.2;
    color(matching_base_color)
        difference() {
            union() {
                difference() {
                    hull() {
                        linear_extrude(height = eps) matching_base_2d(0.0);
                        translate([0, 0, mb_h - eps])
                            linear_extrude(height = eps) matching_base_2d(mb_bevel);
                    }
                    hull() {
                        translate([0, 0, -eps])
                            linear_extrude(height = eps) matching_base_2d(1.8);
                        translate([0, 0, mb_cav_h - eps])
                            linear_extrude(height = eps) matching_base_2d(1.8 + mb_cav_h * tan(14.0));
                    }
                }
                if (slot_magnets) {
                    intersection() {
                        hull() {
                            linear_extrude(height = eps) matching_base_2d(0.0);
                            translate([0, 0, mb_h - eps])
                                linear_extrude(height = eps) matching_base_2d(mb_bevel);
                        }
                        cylinder(d = mag_hole_d + 3.2, h = mb_h);
                    }
                }
            }
            if (slot_magnets) {
                translate([0, 0, -eps])
                    cylinder(d = mag_hole_d, h = min(mag_hole_h, mb_h - 0.8) + eps);
            }
        }
}

module single_matching_base() {
    mb_h = 3.8;
    if (flip_matching_bases_for_pei) {
        translate([0, 0, mb_h])
            rotate([180, 0, 0])
                matching_base_upright();
    } else {
        matching_base_upright();
    }
}

module render_tray_batch_on_plate(n_trays) {
    if (n_trays > 0) {
        cols_t = min(trays_per_plate_x, n_trays);
        rows_t = ceil(n_trays / cols_t);
        t_px = eff_tray_w + tray_gap;
        t_py = eff_tray_l + tray_gap;
        y0 = -((rows_t - 1) * t_py) / 2;
        for (r = [0 : rows_t - 1]) {
            rcnt = min(cols_t, n_trays - r * cols_t);
            x0 = -((rcnt - 1) * t_px) / 2;
            for (c = [0 : rcnt - 1]) {
                translate([x0 + c * t_px, y0 + r * t_py, 0])
                    single_movement_tray();
            }
        }
    }
}

module render_matching_bases_on_plate(n_bases) {
    if (n_bases > 0) {
        cols_b =
            ((n_bases % 5 == 0) && (5 <= max_base_cols) && ((n_bases / 5) <= max_base_rows)) ? 5 :
            min(max_base_cols, max(ceil(n_bases / max_base_rows), ceil(sqrt(n_bases * (base_pitch_y / base_pitch_x)))));
        rows_b = ceil(n_bases / cols_b);
        y0 = -((rows_b - 1) * base_pitch_y) / 2;
        for (r = [0 : rows_b - 1]) {
            rcnt = min(cols_b, n_bases - r * cols_b);
            x0 = -((rcnt - 1) * base_pitch_x) / 2;
            for (c = [0 : rcnt - 1]) {
                translate([x0 + c * base_pitch_x, y0 + r * base_pitch_y, 0])
                    single_matching_base();
            }
        }
    }
}

module dispatch_plate_index(p_idx) {
    nt = trays_on_plate(p_idx);
    nb = matching_bases_on_plate(p_idx);
    if (nt > 0) {
        render_tray_batch_on_plate(nt);
    } else if (nb > 0) {
        render_matching_bases_on_plate(nb);
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() { dispatch_plate_index(1); }
module mw_plate_2() { dispatch_plate_index(2); }
module mw_plate_3() { dispatch_plate_index(3); }
module mw_plate_4() { dispatch_plate_index(4); }

module mw_assembly_view() {
    base_plates_used = (total_matching_bases > 0) ? ceil(total_matching_bases / max_bases_per_plate) : 0;
    active_plates = min(4, tray_plates_used + base_plates_used);
    stride_x = bed_safe_x + 25.0;
    x_shift = -0.5 * (active_plates - 1) * stride_x;

    for (p = [1 : active_plates]) {
        translate([x_shift + (p - 1) * stride_x, 0, 0])
            dispatch_plate_index(p);
    }
}

// Silent on MakerWorld PMM v0.10.0+ so plates never double-render; active when local CLI passes -D cli_preview=true
if (cli_preview) {
    mw_assembly_view();
}
