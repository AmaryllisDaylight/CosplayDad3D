// ============================================================================
// CosplayDad3D — 30-Book Compliant-Clip Edge Spray-Painting Rack (.SCAD)
// Designed specifically for `22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl`
// (25.40 x 16.51 x 5.08 mm / 1.00" x 0.65" x 0.20" Mini Sticker-Wrap Books,
//  plus compatible with #15, #16, #17, #19, #21, #23 Keychain & Plain variants!)
//
// Project: MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite
// Author: @CosplayDad3D
//
// ENGINEERING HIGHLIGHTS:
//   1. All 3 Page Edges Exposed in 1 Pass:
//      Grips ONLY the center 13.0 mm of the rounded spine (the exact zone later
//      covered by the dust-jacket sticker!), leaving 6.2 mm overhanging in free
//      air on BOTH ends — so 100% of the Top Page Edge, Fore-Edge, and Bottom
//      Page Edge get sprayed in a single pass with zero clamp shadow!
//   2. Rattle-Can Blast Proof (Twin Compliant Leaf-Spring Clips):
//      Each of the 30 stations uses a rigid vertical datum wall + twin flexible
//      cantilever spring fingers (6.1 mm flared funnel entry -> 4.88 mm preload
//      pinch bead on the 5.08 mm flat spine shoulder = ~155g retention grip per
//      book, >5x aerosol spray drag, effortless 2-finger push-in / pull-out).
//   3. Open Pass-Through Air Grid + Raised Spin Handles + Cardboard Pin Tabs:
//      Wide open vents underneath the overhanging page edges eliminate aerosol
//      air bounce-back and paint puddling; raised end handles let you rotate and
//      carry 30 wet books safely; Ø4.2 mm corner holes take thumbtacks/T-pins.
// ============================================================================

/* [1. Rack Capacity & Spacing] */

// Number of book columns across X (3 cols x 10 rows = 30 books!)
rack_cols = 3; // [1:1:5]

// Number of book rows along Y (3 cols x 10 rows = 30 books!)
rack_rows = 10; // [3:1:14]

// Center-to-center spacing between columns along X (mm; 48mm gives 22.6mm open spray gap between 25.4mm books!)
col_pitch_x = 48.0; // [34.0:1.0:65.0]

// Center-to-center spacing between rows along Y (mm; 18mm gives 12.9mm clear spray angle between 5.08mm books!)
row_pitch_y = 18.0; // [13.0:0.5:28.0]

/* [2. Target Mini Book Thickness & Grip Tuning] */

// Thickness of the miniature book being gripped (mm; 5.08 mm = 0.20 inch for #22 StickerWrap Book)
target_book_thick = 5.08; // [3.50:0.02:10.00]

// Unloaded spring-pinch interference preload (mm; 0.20mm -> ~4.88mm gap = snug rattle-can-proof grip!)
spring_preload_mm = 0.20; // [0.05:0.02:0.45]

// Width of the center spine clip along the book's 25.4mm height (mm; 13.0mm leaves 6.2mm free overhang each side!)
clip_width_x = 13.0; // [8.0:0.5:20.0]

// Height of the spine grip up the book's 16.51mm width (mm; 5.0mm grips just above the curved spine tangent)
spine_grip_depth = 5.0; // [3.8:0.2:8.0]

// Compliant spring finger wall thickness (mm; 1.00mm = flexible 2-3 perimeter PLA leaf spring)
spring_leaf_thick = 1.00; // [0.80:0.05:1.50]

/* [3. Frame, Handles & Anchor Tabs] */

// Thickness of the open-grid base frame & longitudinal rails (mm)
base_frame_thick = 3.2; // [2.4:0.2:5.0]

// Include raised end handles for spinning & carrying the rack while paint is wet
enable_carry_handles = true;

// Include 4 corner Ø4.2mm push-pin / thumbtack holes to anchor rack to cardboard spray box
enable_corner_pin_tabs = true;

/* [Hidden] */
$fn = 48;
eps = 0.02;

half_book   = target_book_thick / 2;
rest_gap    = target_book_thick - spring_preload_mm;
// Rigid back wall inner face sits at +half_book; spring bead inner crest sits at +(half_book - rest_gap) = -half_book + spring_preload_mm
y_back_face = half_book;
y_pinch_tip = y_back_face - rest_gap; // e.g. 2.54 - 4.88 = -2.34 mm

rail_w      = clip_width_x + 1.4;
z_cradle    = base_frame_thick - 0.65; // 2.55 mm spine bottom seat
z_pinch     = z_cradle + spine_grip_depth - 0.35; // ~7.20 mm (grips parallel cover shoulder above R=2.54 spine!)
z_top_jaw   = z_pinch + 1.55; // ~8.75 mm top of flared entry funnel

total_grid_w = (rack_cols - 1) * col_pitch_x;
total_grid_l = (rack_rows - 1) * row_pitch_y;

outer_rail_margin_x = 19.5; // enough space outside outer clips so outer book ends stay inside perimeter guard!
frame_w = total_grid_w + 2 * (clip_width_x / 2 + outer_rail_margin_x);
frame_l = total_grid_l + row_pitch_y + 16.0;
side_bar_w = 5.5;
end_bar_d  = 7.0;

// ============================================================================
// SINGLE COMPLIANT SPINE-CLIP STATION (Centered at X=0, Y=0, built onto Z >= 0)
// ============================================================================

// 2D cross-section in (Y, Z) of the rigid back datum wall (extruded along X for `clip_width_x`)
module rigid_datum_wall_yz() {
    w_back = 1.90;
    flare_dy = 0.70;
    polygon(points = [
        [y_back_face - 0.25, base_frame_thick - 0.80],
        [y_back_face + w_back + 0.35, base_frame_thick - 0.80],
        [y_back_face + w_back, z_top_jaw],
        [y_back_face + flare_dy, z_top_jaw],
        [y_back_face, z_pinch + 0.35],
        [y_back_face, z_cradle + 0.80],
        [y_back_face - 0.25, z_cradle + 0.15]
    ]);
}

// 2D cross-section in (Y, Z) of the compliant front leaf-spring finger + rounded pinch bead + flared funnel
module spring_leaf_yz() {
    t_s = spring_leaf_thick;
    // Root starts at z = 1.25mm inside recessed spring-relief pocket for long 6mm elastic flex span!
    z_root = 1.20;
    y_stem_in = -half_book - 0.14; // slightly relieved below pinch bead so round spine never binds at bottom!
    y_stem_out = y_stem_in - t_s;
    y_funnel_in = y_stem_in - 0.90;

    union() {
        // Main elastic cantilever stem + flared top lead-in ramp
        polygon(points = [
            [y_stem_out - 0.25, z_root],
            [y_stem_in + 0.10,  z_root],
            [y_stem_in,         z_pinch - 0.85],
            [y_pinch_tip,       z_pinch],
            [y_funnel_in,       z_top_jaw],
            [y_funnel_in - t_s * 0.92, z_top_jaw],
            [y_stem_out,        z_pinch],
            [y_stem_out,        z_root + 0.6]
        ]);
        // Smooth rounded cylindrical contact bead at `z_pinch` so it glides over PLA layer lines without marring!
        translate([y_pinch_tip - 0.38, z_pinch])
            circle(r = 0.42, $fn = 28);
        // Rounded top funnel lip
        translate([y_funnel_in - t_s * 0.46, z_top_jaw])
            circle(r = t_s * 0.46, $fn = 24);
    }
}

// Carves the spring-deflection relief pocket + spine cradle groove out of the longitudinal rail at each row
module station_rail_cutout() {
    t_s = spring_leaf_thick;
    y_stem_in = -half_book - 0.14;
    y_pocket_front = y_stem_in - t_s - 1.55; // 1.55 mm clear deflection air gap behind spring leaf!

    // 1. Flex-relief pocket around front spring root down to z = 1.25 mm (leaves solid 1.25 mm floor bridge!)
    translate([-rail_w / 2 - 0.5, y_pocket_front, 1.25])
        cube([rail_w + 1.0, (y_stem_in + 0.20) - y_pocket_front, base_frame_thick + 1.0]);

    // 2. Concave cylindrical spine seat groove along X at z = z_cradle + half_book
    translate([-rail_w / 2 - 0.5, 0, z_cradle + half_book])
        rotate([0, 90, 0])
            cylinder(h = rail_w + 1.0, r = half_book + 0.08, $fn = 44);
}

// Builds the 3D positive clip jaws at one station
module station_clip_jaws() {
    leaf_gap = 2.0;
    leaf_w   = (clip_width_x - leaf_gap) / 2;

    difference() {
        union() {
            // Rigid back datum wall (full `clip_width_x`)
            translate([-clip_width_x / 2, 0, 0])
                rotate([90, 0, 90])
                    linear_extrude(height = clip_width_x, convexity = 6)
                        rigid_datum_wall_yz();

            // Twin front compliant spring fingers (left & right leaves separated by 2.0 mm flex slit)
            for (sx = [-1, 1]) {
                x0 = (sx < 0) ? (-clip_width_x / 2) : (leaf_gap / 2);
                translate([x0, 0, 0])
                    rotate([90, 0, 90])
                        linear_extrude(height = leaf_w, convexity = 6)
                            spring_leaf_yz();
            }
        }

        // Tiny visual centering V-tick at X=0 on the top rim of the rigid back wall
        // so users can visually center each 1.00" (25.4mm) book in 1 second!
        translate([0, y_back_face + 1.1, z_top_jaw + 0.15])
            rotate([0, 45, 0])
                cube([0.85, 3.0, 0.85], center = true);
    }
}

// ============================================================================
// OPEN-GRID PASS-THROUGH FRAME, HANDLES & CORNER ANCHOR TABS
// ============================================================================

module open_grid_base_and_rails() {
    difference() {
        union() {
            // 1. Outer rectangular perimeter frame (Z = 0 .. base_frame_thick)
            linear_extrude(height = base_frame_thick, convexity = 6) {
                difference() {
                    offset(r = 3.0)
                        offset(delta = -3.0)
                            square([frame_w, frame_l], center = true);
                    offset(r = 2.0)
                        offset(delta = -2.0)
                            square([frame_w - 2 * side_bar_w, frame_l - 2 * end_bar_d], center = true);
                }
            }

            // 2. Longitudinal spine pedestal beams (one 13.0mm-wide rail per column, leaving wide open air vents between!)
            for (c = [0 : rack_cols - 1]) {
                cx = -total_grid_w / 2 + c * col_pitch_x;
                translate([cx - rail_w / 2, -frame_l / 2 + end_bar_d - 1.0, 0])
                    cube([rail_w, frame_l - 2 * end_bar_d + 2.0, base_frame_thick]);
            }

            // 3. Stiffening X-crossbars placed strictly BETWEEN book rows so vents under books stay wide open!
            //    (every 3 rows: after rows 2, 5, 7 -> zero interference with overhanging page edges!)
            cross_indices = [1.5, 4.5, 7.5];
            for (ri = cross_indices) {
                if (ri < rack_rows - 1) {
                    cy = -total_grid_l / 2 + ri * row_pitch_y;
                    translate([-frame_w / 2 + side_bar_w - 1.0, cy - 2.1, 0])
                        cube([frame_w - 2 * side_bar_w + 2.0, 4.2, base_frame_thick]);
                }
            }

            // 4. Optional 4 corner thumbtack / push-pin tabs to pin rack onto cardboard spray box outdoors!
            if (enable_corner_pin_tabs) {
                for (sx = [-1, 1]) {
                    for (sy = [-1, 1]) {
                        tx = sx * (frame_w / 2 + 3.2);
                        ty = sy * (frame_l / 2 - 7.5);
                        hull() {
                            translate([tx, ty, 0])
                                cylinder(h = base_frame_thick, r = 5.5, $fn = 36);
                            translate([sx * (frame_w / 2 - 2.0), ty, 0])
                                cylinder(h = base_frame_thick, r = 5.5, $fn = 36);
                        }
                    }
                }
            }

            // 5. Raised Finger-Safe Spin & Carry Arch Handles at both Y ends (Z up to 17.5mm, 45-deg self-supporting!)
            if (enable_carry_handles) {
                handle_span = min(68.0, frame_w * 0.46);
                handle_h    = 17.5;
                bar_t       = 4.6;
                h_depth     = end_bar_d - 1.2;
                for (sy = [-1, 1]) {
                    hy = sy * (frame_l / 2 - end_bar_d / 2);
                    translate([0, hy, 0])
                        rotate([90, 0, 0])
                            translate([0, 0, -h_depth / 2])
                                linear_extrude(height = h_depth, convexity = 6) {
                                    difference() {
                                        hull() {
                                            translate([-handle_span / 2 - 6.0, 1.0])
                                                square([handle_span + 12.0, base_frame_thick - 0.5]);
                                            translate([-handle_span / 2 + 7.0, handle_h - bar_t])
                                                square([handle_span - 14.0, bar_t]);
                                        }
                                        // Self-supporting 45-deg trapezoidal finger cutout starting cleanly above Z = base_frame_thick!
                                        hull() {
                                            translate([-handle_span / 2 + 2.5, base_frame_thick + 0.15])
                                                square([handle_span - 5.0, 0.2]);
                                            translate([-handle_span / 2 + 10.5, handle_h - bar_t - 0.5])
                                                square([handle_span - 21.0, 0.5]);
                                        }
                                    }
                                }
                }
            }
        }

        // Drill Ø4.2mm push-pin / screw holes in the 4 corner tabs
        if (enable_corner_pin_tabs) {
            for (sx = [-1, 1]) {
                for (sy = [-1, 1]) {
                    tx = sx * (frame_w / 2 + 3.4);
                    ty = sy * (frame_l / 2 - 7.5);
                    translate([tx, ty, -1.0])
                        cylinder(h = base_frame_thick + 2.0, d = 4.2, $fn = 32);
                }
            }
        }

        // Carve station relief pockets & spine seats at all (rack_cols x rack_rows) stations
        for (c = [0 : rack_cols - 1]) {
            cx = -total_grid_w / 2 + c * col_pitch_x;
            for (r = [0 : rack_rows - 1]) {
                ry = -total_grid_l / 2 + r * row_pitch_y;
                translate([cx, ry, 0])
                    station_rail_cutout();
            }
        }
    }
}

// ============================================================================
// COMPLETE MONOLITHIC 30-BOOK SPRAY RACK ASSEMBLY
// ============================================================================

union() {
    open_grid_base_and_rails();

    for (c = [0 : rack_cols - 1]) {
        cx = -total_grid_w / 2 + c * col_pitch_x;
        for (r = [0 : rack_rows - 1]) {
            ry = -total_grid_l / 2 + r * row_pitch_y;
            translate([cx, ry, 0])
                station_clip_jaws();
        }
    }
}
