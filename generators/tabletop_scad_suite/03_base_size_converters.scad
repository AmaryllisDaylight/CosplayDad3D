// ============================================================================
// Universal Miniature Base Size Converters & Adapter Rings (PMM v0.10.0+)
// File: 03_base_size_converters.scad
// Native Multi-Plate .3MF (`mw_plate_1`..`mw_plate_4` + `mw_assembly_view`)
// 100% Pure Self-Contained OpenSCAD - Zero External Dependencies - Zero Supports
// ============================================================================

/* [1. Printer Bed & Squad Quantity] */
// Select your printer build plate so converter squads auto-pack & overflow cleanly across plates
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180x180 mm), 220x220:Standard 220x220 mm Bed, 256x256:Bambu P1S / P2S / X1C / A1 (256x256 mm), 340x320:Bambu H2S / H2D Large Bed (340x320 mm)]

// Total number of base converters to generate (automatically overflows onto Plates 2-4 if needed)
quantity = 1; // [1:1:60]

// Automatically fill Plate 1 to maximum capacity for your selected printer bed
fill_single_plate = false;

// Spacing between converters on the build plate (mm)
batch_spacing = 3.0; // [1.5:0.5:15.0]

// Converter filament preview & AMS slot color (.3MF)
converter_color = "#2F353B"; // color

/* [2. Conversion Mode & Sizes] */
// Footprint conversion mode from existing miniature base to target outer base
conversion_mode = "round_to_round"; // [round_to_round:Round to Larger Round, square_to_square:Square to Larger Square, round_to_square:Round to Square, square_to_round:Square to Round]

// Optional quick size upgrade preset (leave on Manual Sliders to set exact values below)
upgrade_preset = "manual"; // [manual:Use Manual Sliders Below, u_20_25:20mm to 25mm, u_25_285:25mm to 28.5mm, u_25_30:25mm to 30mm, u_25_32:25mm to 32mm, u_285_32:28.5mm to 32mm, u_32_40:32mm to 40mm, u_40_50:40mm to 50mm, u_50_60:50mm to 60mm]

// Bottom diameter or width of the existing old miniature base (mm)
old_base_size = 25.0; // [15.0:0.1:130.0]

// Target bottom diameter or width of the new converted base (mm)
new_base_size = 32.0; // [20.0:0.1:160.0]

// Automatically enlarge outer footprint if needed to maintain at least 1.0mm unbroken wall
enforce_minimum_wall = true;

/* [3. Fit & Geometry] */
// Converter construction style
converter_style = "open_ring"; // [open_ring:Open Ring (Flush Bottom - Zero Height Increase), cradle:Solid Bottom Cradle (0.8mm Floor + Magnet Option)]

// Outer height of the converter ring or cradle (mm)
base_height = 3.8; // [2.0:0.1:8.0]

// Inward bevel angle on the outer perimeter wall (degrees)
bevel_angle = 14.0; // [0.0:0.5:25.0]

// Fit clearance added to the inner old-base socket diameter/width (mm)
fit_tolerance = 0.25; // [0.0:0.05:1.0]

// Corner fillet radius on Square inner/outer edges (0 = sharp rank-and-file corners)
square_corner_radius = 0.2; // [0.0:0.1:3.0]

// Optional expansion flex slit on one side of Open Ring for easy clip-on/off
open_ring_flex_slit = false;

/* [4. Cradle Floor & Magnet Options] */
// Floor thickness when converter_style is Solid Bottom Cradle (mm)
cradle_floor_thickness = 0.8; // [0.4:0.1:2.5]

// Optional center magnet pocket on Solid Bottom Cradle
cradle_magnet = "none"; // [none:None, 5x1:5 x 1 mm, 5x2:5 x 2 mm, 6x2:6 x 2 mm, 8x2:8 x 2 mm, 10x2:10 x 2 mm, custom:Custom Magnet]

// Magnet pocket style (Through-Hole keeps thin 0.8mm floor and recesses into hollow old base)
cradle_magnet_mode = "through"; // [through:Through-Hole in Thin Floor (For Hollow Old Bases), blind:Blind Underside Pocket (Auto-Thickens Floor)]

// Custom magnet diameter when cradle_magnet is Custom (mm)
custom_magnet_diameter = 5.0; // [2.0:0.5:15.0]

// Custom magnet depth when cradle_magnet is Custom (mm)
custom_magnet_depth = 2.0; // [0.5:0.1:4.0]

// Curve smoothness resolution (48 = fast preview, 80 = balanced, 128 = ultra smooth)
curve_resolution = 80; // [48:4:128]

/* [Hidden] */
eps = 0.02;
cli_preview = false;
batch_rows = 0;
batch_cols = 0;

// --- Resolve Preset or Manual Sizes ---
preset_pair =
    upgrade_preset == "u_20_25"  ? [20.0, 25.0] :
    upgrade_preset == "u_25_285" ? [25.0, 28.5] :
    upgrade_preset == "u_25_30"  ? [25.0, 30.0] :
    upgrade_preset == "u_25_32"  ? [25.0, 32.0] :
    upgrade_preset == "u_285_32" ? [28.5, 32.0] :
    upgrade_preset == "u_32_40"  ? [32.0, 40.0] :
    upgrade_preset == "u_40_50"  ? [40.0, 50.0] :
    upgrade_preset == "u_50_60"  ? [50.0, 60.0] : [old_base_size, new_base_size];

raw_old_size = preset_pair[0];
raw_new_size = preset_pair[1];

old_is_round = (conversion_mode == "round_to_round" || conversion_mode == "round_to_square");
new_is_round = (conversion_mode == "round_to_round" || conversion_mode == "square_to_round");
is_cradle = (converter_style == "cradle");

// --- Magnet & Floor Calculations ---
mag_spec =
    cradle_magnet == "5x1"    ? [5.0,  1.0] :
    cradle_magnet == "5x2"    ? [5.0,  2.0] :
    cradle_magnet == "6x2"    ? [6.0,  2.0] :
    cradle_magnet == "8x2"    ? [8.0,  2.0] :
    cradle_magnet == "10x2"   ? [10.0, 2.0] :
    cradle_magnet == "custom" ? [custom_magnet_diameter, custom_magnet_depth] : [0.0, 0.0];

mag_hole_d = (mag_spec[0] > 0) ? (mag_spec[0] + fit_tolerance) : 0.0;
mag_hole_h = (mag_spec[1] > 0) ? (mag_spec[1] + 0.1) : 0.0;

effective_floor = is_cradle ? (
    (cradle_magnet != "none" && cradle_magnet_mode == "blind")
    ? max(cradle_floor_thickness, mag_hole_h + 0.6)
    : cradle_floor_thickness
) : 0.0;

total_height = is_cradle ? max(base_height, effective_floor + 2.2) : base_height;

inner_bot_size = raw_old_size + fit_tolerance;
inner_top_size = is_cradle
    ? (raw_old_size + fit_tolerance)
    : max(4.0, inner_bot_size - 2 * total_height * tan(bevel_angle));

inner_max_top_extent = (!old_is_round && new_is_round) ? (inner_top_size * sqrt(2)) : inner_top_size;
inner_max_bot_extent = (!old_is_round && new_is_round) ? (inner_bot_size * sqrt(2)) : inner_bot_size;

min_wall = 1.0;
outer_top_bevel_loss = 2 * total_height * tan(bevel_angle);
min_required_new_size = max(
    inner_max_bot_extent + 2 * min_wall,
    inner_max_top_extent + 2 * min_wall + outer_top_bevel_loss
);

effective_new_size = enforce_minimum_wall
    ? max(raw_new_size, min_required_new_size)
    : max(raw_new_size, raw_old_size + 1.2);

outer_top_size = max(4.0, effective_new_size - outer_top_bevel_loss);

// --- Printer-Aware Safe Bed Envelope & Multi-Plate Capacity ---
bed_safe_x =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 324.0 : 238.0;
bed_safe_y =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 300.0 : 232.0;

pitch = effective_new_size + batch_spacing;
max_cols_bed = max(1, floor((bed_safe_x + batch_spacing) / pitch));
max_rows_bed = max(1, floor((bed_safe_y + batch_spacing) / pitch));
max_per_plate = max_cols_bed * max_rows_bed;

requested_qty = (batch_rows > 0 && batch_cols > 0)
    ? (batch_rows * batch_cols)
    : (fill_single_plate ? max_per_plate : quantity);
total_qty = min(requested_qty, 4 * max_per_plate);

$fn = (total_qty > 24) ? min(curve_resolution, 56) : ((total_qty > 10) ? min(curve_resolution, 64) : curve_resolution);

function items_on_plate(p_idx) =
    max(0, min(max_per_plate, total_qty - (p_idx - 1) * max_per_plate));

// --- 2D Shape Helper ---
module shape_2d(is_round, span, c_rad = 0.0) {
    if (span > 0.4) {
        if (is_round) {
            circle(d = span);
        } else {
            cr = min(c_rad, span * 0.25);
            if (cr > 0.05 && span > 2 * cr + 0.2) {
                offset(r = cr) square([span - 2 * cr, span - 2 * cr], center = true);
            } else {
                square([span, span], center = true);
            }
        }
    }
}

module outer_converter_body() {
    hull() {
        linear_extrude(height = eps)
            shape_2d(new_is_round, effective_new_size, square_corner_radius);
        translate([0, 0, total_height - eps])
            linear_extrude(height = eps)
                shape_2d(new_is_round, outer_top_size, max(0.0, square_corner_radius - 0.1));
    }
}

module inner_converter_cavity() {
    if (is_cradle) {
        lead_in_h = min(0.5, (total_height - effective_floor) * 0.25);
        union() {
            translate([0, 0, effective_floor])
                linear_extrude(height = total_height - effective_floor + eps * 2)
                    shape_2d(old_is_round, inner_bot_size, square_corner_radius);
            hull() {
                translate([0, 0, total_height - lead_in_h])
                    linear_extrude(height = eps)
                        shape_2d(old_is_round, inner_bot_size, square_corner_radius);
                translate([0, 0, total_height + eps])
                    linear_extrude(height = eps)
                        shape_2d(old_is_round, inner_bot_size + 0.5, square_corner_radius);
            }
        }
    } else {
        hull() {
            translate([0, 0, -eps])
                linear_extrude(height = eps)
                    shape_2d(old_is_round, inner_bot_size, square_corner_radius);
            translate([0, 0, total_height])
                linear_extrude(height = eps * 2)
                    shape_2d(old_is_round, inner_top_size, max(0.0, square_corner_radius - 0.1));
        }
    }
}

module single_converter() {
    color(converter_color)
        difference() {
            outer_converter_body();
            inner_converter_cavity();

            if (is_cradle && cradle_magnet != "none" && mag_hole_d > 0) {
                if (cradle_magnet_mode == "through") {
                    translate([0, 0, -eps])
                        cylinder(d = mag_hole_d, h = effective_floor + eps * 3);
                } else {
                    translate([0, 0, -eps])
                        cylinder(d = mag_hole_d, h = mag_hole_h + eps);
                }
            }

            if (!is_cradle && open_ring_flex_slit) {
                slit_w = 0.8;
                translate([-slit_w / 2, 0, -eps])
                    cube([slit_w, effective_new_size, total_height + eps * 3]);
            }
        }
}

module render_converter_plate_batch(n_items) {
    if (n_items > 0) {
        cols_used =
            (batch_cols > 0 && batch_rows > 0 && n_items == batch_cols * batch_rows) ? min(max_cols_bed, batch_cols) :
            ((n_items % 5 == 0) && (5 <= max_cols_bed) && ((n_items / 5) <= max_rows_bed)) ? 5 :
            ((n_items == 6) && (3 <= max_cols_bed) && (2 <= max_rows_bed)) ? 3 :
            min(max_cols_bed, max(ceil(n_items / max_rows_bed), ceil(sqrt(n_items))));

        rows_used = ceil(n_items / cols_used);
        y_start = -((rows_used - 1) * pitch) / 2;

        for (r = [0 : rows_used - 1]) {
            row_cnt = min(cols_used, n_items - r * cols_used);
            x_start = -((row_cnt - 1) * pitch) / 2;
            for (c = [0 : row_cnt - 1]) {
                translate([x_start + c * pitch, y_start + r * pitch, 0])
                    single_converter();
            }
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() {
    render_converter_plate_batch(items_on_plate(1));
}

module mw_plate_2() {
    if (items_on_plate(2) > 0) {
        render_converter_plate_batch(items_on_plate(2));
    }
}

module mw_plate_3() {
    if (items_on_plate(3) > 0) {
        render_converter_plate_batch(items_on_plate(3));
    }
}

module mw_plate_4() {
    if (items_on_plate(4) > 0) {
        render_converter_plate_batch(items_on_plate(4));
    }
}

module mw_assembly_view() {
    active_plates = ceil(total_qty / max_per_plate);
    plate_stride_x = bed_safe_x + 25.0;
    origin_shift_x = -0.5 * (active_plates - 1) * plate_stride_x;

    for (p = [1 : active_plates]) {
        translate([origin_shift_x + (p - 1) * plate_stride_x, 0, 0])
            render_converter_plate_batch(items_on_plate(p));
    }
}

// Silent on MakerWorld PMM v0.10.0+ so plates never double-render; active when local CLI passes -D cli_preview=true
if (cli_preview) {
    mw_assembly_view();
}
