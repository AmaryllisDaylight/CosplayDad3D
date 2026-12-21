// ============================================================================
// CosplayDad3D — Parametric Polygonal European 4-in-1 Chainmail Studio (.SCAD)
// Built for MakerWorld Parametric Model Maker (OpenSCAD + Manifold Engine)
//
// WHY THIS PRINTS RELIABLY (WHERE ROUND CHAINMAIL FAILS):
//   1. True 1:1 Regular Polygons (8, 7, 6, 5, or 4 sides — NEVER stretched ovals)
//      always sit on a crisp Z=0 FLAT BOTTOM EDGE for rock-solid bed contact.
//   2. Self-supporting 45-degree chamfered wire profile prints 100% support-free.
//   3. Optional 3D-Printed Peel-Away Base Plate (0.20 mm default peel gap) with
//      2 customizable Breakaway Tack Dots right under every ring's flat bottom bar
//      so nozzles never knock rings loose, yet the finished maille peels clean off!
//   4. Built-in "3x3 Tack-Dot Test Swatch" mode lets you test printer grip & peel
//      release in ~6 minutes before committing to a full build plate.
// ============================================================================

/* [1. Output Mode & Printer Preset] */

// Choose what part to generate (Select "3x3 Tack-Dot Test Swatch" for a fast 6-min printer test!)
output_mode = "sheet_solid"; // [sheet_solid:Chainmail Sheet - Solid Edges (Standard), swatch_3x3:3x3 Tack-Dot Test Swatch (Fast 6-Min Calibration), sheet_zip1:Chainmail Sheet - 1-Side Zipper Seam (Sleeves / Strips), sheet_zip2:Chainmail Sheet - 2-Side L-Tile Zipper (Infinite X x Y), joiner_pins:Snap-Fit Split Joiner Pins Batch]

// How to size full chainmail sheets (ignored when Output Mode is 3x3 Swatch or Joiner Pins)
sizing_mode = "bed"; // [bed:Auto-Fit Printer Bed Size, grid:Exact Rows x Columns]

// Bambu Lab build plate size preset (used when Sizing Mode = Auto-Fit Printer Bed Size)
bed_preset = "p_series"; // [a1_mini:Bambu A1 mini (180 x 180 mm), x1_p1_safe:Bambu X1C / P1S Cutter-Safe (256 x 228 mm), p_series:Bambu A1 / P2S / X1C / P1S Full (256 x 256 mm), h2_dual:Bambu H2D / H2C Dual Nozzle (300 x 320 mm), h2c_right:Bambu H2C Right Nozzle (305 x 320 mm), h2d_single:Bambu H2D / H2C Single Nozzle (325 x 320 mm), h2s:Bambu H2S (340 x 320 mm), custom:Custom Bed Size (X x Y mm)]

// Custom Bed X width in mm (only used when Bed Preset = Custom)
custom_bed_x = 256.0; // [60:1:500]

// Custom Bed Y depth in mm (only used when Bed Preset = Custom)
custom_bed_y = 256.0; // [60:1:500]

// Safe printable margin inside build plate edges (mm)
bed_margin = 4.0; // [0:0.5:25]

// Exact Rows when Sizing Mode = Exact Rows x Columns (Zipper modes auto-round up to EVEN)
grid_rows = 6; // [2:1:60]

// Exact Columns when Sizing Mode = Exact Rows x Columns (Zipper modes auto-round up to EVEN)
grid_cols = 6; // [2:1:60]

/* [2. Ring Polygon & Sizing (Flat Bottom on Bed)] */

// Polygon ring shape (always True 1:1 non-oval, always flat-edge-down on the bed)
ring_sides = 8; // [8:8 Sides - Octagonal (Dwarven), 7:7 Sides - Heptagonal (Pointed Gable), 6:6 Sides - Hexagonal (Elven / Honeycomb), 5:5 Sides - Pentagonal (Heraldic Shield), 4:4 Sides - Square (Block Frame)]

// Auto Min/Max helper (includes Articulation Slack so links move & drape freely!)
sizing_assist = "manual"; // [manual:Manual (Use Outer Width & Wire Below), min_od:Auto-Minimize Outer Width (Smallest Moving Ring), max_wire:Auto-Maximize Wire Thickness (Chunkiest Moving Wire)]

// Outer ring width / diameter (mm) — ignored if Sizing Assist = Auto-Minimize Outer Width
outer_diameter = 14.8; // [8.5:0.1:55.0]

// Wire thickness (mm) — ignored if Sizing Assist = Auto-Maximize Wire Thickness
wire_thickness = 2.20; // [1.20:0.05:6.00]

// Minimum 3D print clearance between links (mm) — locked >= 0.40 mm so links never fuse or bind!
min_clearance = 0.50; // [0.40:0.05:1.20]

// Extra articulation wiggle room (mm) added by Auto-Minimize / Auto-Maximize so printed links drape smoothly
articulation_slack = 0.80; // [0.40:0.10:2.50]

// Flat bottom bed-contact cut depth on every ring (mm)
bottom_flat_cut = 0.30; // [0.10:0.05:1.20]

/* [3. Peel-Away Base Plate & Tack Dots] */

// Print a sacrificial 2-layer peel-away sheet under the weave for rock-solid bed adhesion
include_base_plate = true;

// Thickness of the peel-away base sheet (mm; 0.40 mm = 2 layers at 0.20 mm layer height)
base_plate_thickness = 0.40; // [0.20:0.05:1.20]

// Vertical peel gap between base sheet and rings (mm; default 0.20 mm = 1 standard layer)
base_peel_gap = 0.20; // [0.10:0.05:0.60]

// Length of EACH of the 2 breakaway tack dots along the ring's flat bottom bar (increase for stronger hold!)
tack_dot_length = 1.60; // [0.60:0.10:5.00]

// Width of EACH of the 2 breakaway tack dots across the ring's flat bottom bar (1.00+ mm = 2+ solid walls!)
tack_dot_width = 1.00; // [0.50:0.10:3.00]

/* [4. Borders, Zipper Slot & Joiner Pins] */

// Border style for standard Solid Sheet mode (Zipper modes always use Weave-Ready Standard Edges)
edge_mode = "standard"; // [standard:Standard Weave-Ready Sheet Edges, closed:Closed Flush Border (Solid Sheet Only)]

// Snap-throat gap width (mm) on V-funnel Zipper Edge rings (0.85 mm tilted; flat Free Joiners auto-tighten -0.10 mm!)
zipper_slot_gap = 0.85; // [0.40:0.05:1.40]

// Add self-supporting outer V-funnel snap lead-in (2.70 mm outer rim mouth + >=1.0 mm retention jaw!)
zipper_v_funnel = true;

// Number of loose flat-printed Split Joiner Pins when Output Mode = Snap-Fit Split Joiner Pins
joiner_count = 16; // [1:1:100]

/* [Hidden] */

$fn = 8;
EPS = 0.002;

// Clamp clearance floor strictly >= 0.40 mm so rings always articulate after printing
eff_clr = max(0.40, min_clearance);
eff_slack = max(0.40, articulation_slack);

// Verified European 4-in-1 closed-form lookup tables per polygon side count (8, 7, 6, 5, 4)
function tilt_for_sides(s) =
    (s == 8) ? 36.0 :
    (s == 7) ? 36.0 :
    (s == 6) ? 35.0 :
    (s == 5) ? 31.0 : 38.0;

function dy_ratio_for_sides(s) =
    (s == 8) ? 0.272 :
    (s == 7) ? 0.270 :
    (s == 6) ? 0.258 :
    (s == 5) ? 0.292 : 0.288;

function min_od_A(s) =
    (s == 8) ? 4.50 :
    (s == 7) ? 6.00 :
    (s == 6) ? 7.05 :
    (s == 5) ? 9.90 : 4.35;

function min_od_B(s) =
    (s == 8) ? 8.10 :
    (s == 7) ? 8.20 :
    (s == 6) ? 8.30 :
    (s == 5) ? 8.60 : 8.80;

// Minimum outer width (including articulation room so links move freely!)
function calc_articulated_min_od(s, wd, clr, slack) =
    ceil((min_od_A(s) * wd + min_od_B(s) * clr + slack) * 10.0) / 10.0;

// Hard static minimum outer width (below this, neighbor wires pinch/bind)
function calc_hard_min_od(s, wd, clr) =
    ceil((min_od_A(s) * wd + min_od_B(s) * clr + 0.25) * 10.0) / 10.0;

// Maximum wire thickness (including articulation room) for a given outer width
function calc_articulated_max_wire(s, od, clr, slack) =
    floor(((od - min_od_B(s) * clr - slack) / min_od_A(s)) * 20.0) / 20.0;

eff_od = (sizing_assist == "min_od")
    ? calc_articulated_min_od(ring_sides, wire_thickness, eff_clr, eff_slack)
    : outer_diameter;

eff_wd = (sizing_assist == "max_wire")
    ? calc_articulated_max_wire(ring_sides, eff_od, eff_clr, eff_slack)
    : wire_thickness;

eff_flat_cut = min(bottom_flat_cut, 0.72 * eff_wd);
hard_min_od = calc_hard_min_od(ring_sides, max(1.0, eff_wd), eff_clr);
rec_auto_od = calc_articulated_min_od(ring_sides, max(1.0, wire_thickness), eff_clr, eff_slack);

geometry_valid = (eff_wd >= 1.00) && (eff_od >= hard_min_od - 0.001);

// Bed preset dimensions [bed_x, bed_y]
function bed_dims(preset, cx, cy) =
    (preset == "a1_mini")    ? [180.0, 180.0] :
    (preset == "x1_p1_safe") ? [256.0, 228.0] :
    (preset == "p_series")   ? [256.0, 256.0] :
    (preset == "h2_dual")    ? [300.0, 320.0] :
    (preset == "h2c_right")  ? [305.0, 320.0] :
    (preset == "h2d_single") ? [325.0, 320.0] :
    (preset == "h2s")        ? [340.0, 320.0] : [cx, cy];

// True 1:1 non-oval equilateral N-gon vertex calculation (flat bottom edge i=0 -> i=1)
tilt_deg = tilt_for_sides(ring_sides);
r_w = eff_wd / 2.0;
r_u = (eff_od - eff_wd) / 2.0;

poly_angles = [ for (i = [0 : ring_sides - 1]) -90.0 - (180.0 / ring_sides) + i * (360.0 / ring_sides) ];
cu_list = [ for (a = poly_angles) cos(a) ];
cv_list = [ for (a = poly_angles) sin(a) ];
cu_min = min(cu_list);
cu_max = max(cu_list);
cv_min = min(cv_list);
cv_max = max(cv_list);

u_scale = (2.0 * r_u) / (cu_max - cu_min);
pts_u = [ for (c = cu_list) (c - 0.5 * (cu_min + cu_max)) * u_scale ];
pts_v = [ for (c = cv_list) (c - 0.5 * (cv_min + cv_max)) * u_scale ];

centers_3d = [
    for (i = [0 : ring_sides - 1])
        [ pts_u[i], pts_v[i] * cos(tilt_deg), pts_v[i] * sin(tilt_deg) ]
];

z_min_raw = pts_v[0] * sin(tilt_deg) - r_w;
z_shift = -z_min_raw - eff_flat_cut;

// Exact link bounding box extents
ext_x = eff_od;
ext_y = (pts_v[ring_sides - 1] == pts_v[0] ? 0 : 0) + ((max(pts_v) - min(pts_v)) * cos(tilt_deg) + eff_wd);
ext_z = max([ for (p = centers_3d) p[2] ]) + r_w + z_shift;

// Exact flat Z=0 bottom bar location & length on master_even (and negated Y on master_odd)
bar_y_even = pts_v[0] * cos(tilt_deg);
bar_len_flat = abs(pts_u[1] - pts_u[0]) + 0.68 * r_w;
bar_wid_flat = min(eff_wd, 2.0 * sqrt(max(0.04, r_w * r_w - (r_w - eff_flat_cut) * (r_w - eff_flat_cut))) + 0.35 * r_w);

// Unit-cell pitches for European 4-in-1
dx_step = 0.5 * (eff_od + max(eff_clr + 0.14, 0.045 * eff_od));
dy_step = dy_ratio_for_sides(ring_sides) * eff_od;
pitch_x = 2.0 * dx_step;
pitch_y = dy_step;

// Mode flags
is_swatch = (output_mode == "swatch_3x3");
is_zipper = (output_mode == "sheet_zip1") || (output_mode == "sheet_zip2");
is_zip_2side = (output_mode == "sheet_zip2");
eff_edge_closed = (!is_swatch) && (!is_zipper) && (edge_mode == "closed");
plate_border = include_base_plate ? 1.8 : 0.0;

b_xy = bed_dims(bed_preset, custom_bed_x, custom_bed_y);
usable_x = max(ext_x + 2.0, b_xy[0] - 2.0 * bed_margin - 2.0 * plate_border);
usable_y = max(ext_y + 2.0, b_xy[1] - 2.0 * bed_margin - 2.0 * plate_border);

raw_cols = is_swatch ? 3 : (
    (sizing_mode == "bed")
        ? (eff_edge_closed
            ? max(2, floor((usable_x - ext_x) / pitch_x) + 1)
            : max(2, floor((usable_x - ext_x - dx_step) / pitch_x) + 1))
        : max(2, grid_cols)
);

raw_rows = is_swatch ? 3 : (
    (sizing_mode == "bed")
        ? (eff_edge_closed
            ? max(3, floor((usable_y - ext_y) / pitch_y) + 1)
            : max(2, floor((usable_y - ext_y) / pitch_y) + 1))
        : max(2, grid_rows)
);

// Enforce odd rows on Closed Borderbed fit, and EVEN rows x cols on Zipper modes for seamless tiling!
eff_rows = is_zipper
    ? ((sizing_mode == "bed") ? max(2, raw_rows - (raw_rows % 2)) : (raw_rows + (raw_rows % 2)))
    : ((eff_edge_closed && sizing_mode == "bed" && (raw_rows % 2 == 0)) ? max(3, raw_rows - 1) : raw_rows);

eff_cols = is_zipper
    ? ((sizing_mode == "bed") ? max(2, raw_cols - (raw_cols % 2)) : (raw_cols + (raw_cols % 2)))
    : raw_cols;

// ----------------------------------------------------------------------------
// Fast Native Manifold Chamfered Octagonal Wire Bead (Self-Supporting 45 deg)
// ----------------------------------------------------------------------------
module chamfered_oct_bead(rw) {
    c225 = cos(22.5);
    cap_bot = 0.34 * rw;
    cap_top = 0.24 * rw;
    mid_h = cap_bot + cap_top;
    mid_z = 0.5 * (cap_top - cap_bot);
    tiny_h = 0.02 * rw;

    hull() {
        translate([0, 0, mid_z])
            rotate([0, 0, 22.5])
                cylinder(h = mid_h, r = rw / c225, center = true, $fn = 8);
        translate([0, 0, -rw + 0.5 * tiny_h])
            rotate([0, 0, 22.5])
                cylinder(h = tiny_h, r = cap_bot / c225, center = true, $fn = 8);
        translate([0, 0, rw - 0.5 * tiny_h])
            rotate([0, 0, 22.5])
                cylinder(h = tiny_h, r = cap_top / c225, center = true, $fn = 8);
    }
}

// ----------------------------------------------------------------------------
// Cached Watertight Master Links (Rendered ONCE, Instanced Across Full Plate!)
// ----------------------------------------------------------------------------
module master_solid_even() {
    render(convexity = 4)
    difference() {
        translate([0, 0, z_shift])
        union() {
            for (i = [0 : ring_sides - 1]) {
                j = (i + 1) % ring_sides;
                hull() {
                    translate(centers_3d[i]) chamfered_oct_bead(r_w);
                    translate(centers_3d[j]) chamfered_oct_bead(r_w);
                }
            }
        }
        // Clean flat Z=0 bed-adhesion facet cut
        translate([0, 0, -25.0])
            cube([eff_od * 3.0, eff_od * 3.0, 50.0], center = true);
    }
}

// Pre-cut captive Zipper Edge master ring (46-deg FULL-SPAN self-supporting gable -> <=45 deg overhang!)
zip_even_is_even_ngon = ((ring_sides % 2) == 0);
zip_k_tr = floor(ring_sides / 2);
zip_k_tl = zip_k_tr + 1;
zip_u_span = zip_even_is_even_ngon ? abs(centers_3d[zip_k_tr][0]) : 0.0;
zip_z_rise = zip_u_span * tan(46.0);
zip_apex_pt = zip_even_is_even_ngon
    ? [0.0, 0.5 * (centers_3d[zip_k_tr][1] + centers_3d[zip_k_tl][1]), centers_3d[zip_k_tr][2] + zip_z_rise]
    : [0.0, 0.0, 0.0];

zip_centers = zip_even_is_even_ngon
    ? concat(
        [ for (i = [0 : zip_k_tr]) centers_3d[i] ],
        [ zip_apex_pt ],
        (zip_k_tl <= ring_sides - 1) ? [ for (i = [zip_k_tl : ring_sides - 1]) centers_3d[i] ] : []
      )
    : centers_3d;

zip_n_loop = len(zip_centers);
zip_top_z = max([ for (p = zip_centers) p[2] ]);
zip_top_idx = [ for (i = [0 : zip_n_loop - 1]) if (abs(zip_centers[i][2] - zip_top_z) < 0.001) i ][0];
eff_zip_gap = max(0.25, min(zipper_slot_gap, 0.55 * r_u));
eff_join_gap = max(0.35, eff_zip_gap - 0.10);
eff_funnel_rim_w = min(max(eff_wd + 0.50, eff_zip_gap + 1.80), 0.80 * abs(pts_u[1] - pts_u[0]));

module master_zipper_even() {
    v0 = -0.05 * r_w;
    v_rim = r_w;
    v1 = r_w + 0.60;
    hw0 = 0.5 * eff_zip_gap;
    hw_rim = 0.5 * eff_funnel_rim_w;
    hw1 = hw0 + (hw_rim - hw0) * ((v1 - v0) / max(0.10, v_rim - v0));
    render(convexity = 6)
    difference() {
        translate([0, 0, z_shift])
        union() {
            for (i = [0 : zip_n_loop - 1]) {
                j = (i + 1) % zip_n_loop;
                hull() {
                    translate(zip_centers[i]) chamfered_oct_bead(r_w);
                    translate(zip_centers[j]) chamfered_oct_bead(r_w);
                }
            }
        }
        // Z=0 flat bottom cut (identical bed bar to solid ring)
        translate([0, 0, -25.0])
            cube([eff_od * 3.0, eff_od * 3.0, 50.0], center = true);
        if (zipper_v_funnel) {
            // Crisp straight snap-throat
            translate([0.0, zip_centers[zip_top_idx][1], zip_centers[zip_top_idx][2] + z_shift])
                cube([eff_zip_gap, eff_wd * 3.4, eff_wd * 3.8], center = true);
            // Self-supporting upward-opening outer V-funnel (true 2.70 mm mouth at outer rim!)
            translate([0.0, zip_centers[zip_top_idx][1], zip_centers[zip_top_idx][2] + z_shift])
                rotate([tilt_deg, 0, 0])
                    linear_extrude(height = eff_wd * 4.4, center = true)
                        polygon([
                            [-hw0, v0],
                            [+hw0, v0],
                            [+hw1, v1],
                            [-hw1, v1]
                        ]);
        } else {
            // Legacy 16-deg skewed snap-slot at top crest
            translate([0.0, zip_centers[zip_top_idx][1], zip_centers[zip_top_idx][2] + z_shift])
                rotate([0, 0, 16.0])
                    cube([eff_zip_gap, eff_wd * 3.4, eff_wd * 3.8], center = true);
        }
    }
}

// Flat-lying N-sided Snap-Fit Open Split Joiner Ring (for connecting separate sheets)
module master_split_joiner() {
    flat_centers = [ for (i = [0 : ring_sides - 1]) [ pts_u[i], pts_v[i], 0.0 ] ];
    slot_g = eff_join_gap;
    y_bar = pts_v[0];
    y_rim = y_bar - r_w;
    y_neck = y_bar + 0.05 * r_w;
    y_outer = y_rim - 0.60;
    hw0 = 0.5 * slot_g;
    hw_rim = 0.5 * eff_funnel_rim_w;
    hw1 = hw0 + (hw_rim - hw0) * ((y_neck - y_outer) / max(0.10, y_neck - y_rim));
    render(convexity = 6)
    difference() {
        translate([0, 0, r_w - eff_flat_cut])
        union() {
            for (i = [0 : ring_sides - 1]) {
                j = (i + 1) % ring_sides;
                hull() {
                    translate(flat_centers[i]) chamfered_oct_bead(r_w);
                    translate(flat_centers[j]) chamfered_oct_bead(r_w);
                }
            }
        }
        translate([0, 0, -25.0])
            cube([eff_od * 3.0, eff_od * 3.0, 50.0], center = true);
        if (zipper_v_funnel) {
            translate([0, y_bar, r_w])
                cube([slot_g, eff_wd * 3.0, eff_wd * 3.4], center = true);
            translate([0, 0, r_w])
                linear_extrude(height = eff_wd * 3.4, center = true)
                    polygon([
                        [-hw0, y_neck],
                        [+hw0, y_neck],
                        [+hw1, y_outer],
                        [-hw1, y_outer]
                    ]);
            // Subtle concave inner retention pocket behind the throat
            translate([0, y_bar + r_w + 0.18, r_w])
                cylinder(h = eff_wd * 3.4, r = hw0 + 0.22, center = true, $fn = 20);
        } else {
            translate([0, -0.5 * eff_od, r_w])
                rotate([0, 0, 16.0])
                    cube([slot_g, eff_wd * 2.8, eff_wd * 3.0], center = true);
        }
    }
}

// ----------------------------------------------------------------------------
// Breakaway Tack-Dot Pair Module (2 Customizable Dots Under Every Ring's Flat Bar)
// ----------------------------------------------------------------------------
p_len = max(0.45, min(tack_dot_length, bar_len_flat + 0.60));
p_wid = max(0.45, min(tack_dot_width, max(bar_wid_flat + 1.40, 3.50)));
p_off = max(0.0, 0.46 * bar_len_flat - 0.5 * p_len);
z_lift_sheet = include_base_plate
    ? ((base_peel_gap > 0.02) ? (base_plate_thickness + base_peel_gap) : (base_plate_thickness + 0.005))
    : 0.0;
z_pad_bot = 0.40 * base_plate_thickness;
z_pad_top = z_lift_sheet - 0.005;
pad_h = max(0.05, z_pad_top - z_pad_bot);

module tack_dot_pair(is_odd_row) {
    y_bar = is_odd_row ? (-bar_y_even) : bar_y_even;
    z_mid_pad = z_pad_bot + 0.5 * pad_h;
    if (p_off <= 0.02) {
        full_l = min(bar_len_flat + 0.60, max(p_len, 0.92 * bar_len_flat));
        translate([0.0, y_bar, z_mid_pad])
            cube([full_l, p_wid, pad_h], center = true);
    } else {
        for (sx = [-1.0, 1.0]) {
            translate([sx * p_off, y_bar, z_mid_pad])
                cube([p_len, p_wid, pad_h], center = true);
        }
    }
}

// ----------------------------------------------------------------------------
// Row/Col Helper Functions for Standard, Closed-Border & Zipper Layouts
// ----------------------------------------------------------------------------
function row_col_start(r, rows, cols, closed_b) =
    (closed_b && (rows % 2 == 0) && (r == rows - 1) && (cols >= 3)) ? 1 : 0;

function row_col_end(r, rows, cols, closed_b) =
    closed_b
        ? ((r % 2 == 0)
            ? (cols - 2)
            : (((rows % 2 == 0) && (r == rows - 1) && (cols >= 3)) ? (cols - 2) : (cols - 1)))
        : (cols - 1);

function link_is_odd_orient(r, closed_b) =
    closed_b ? ((r % 2) == 0) : ((r % 2) == 1);

function link_pos_x(r, c, closed_b) =
    closed_b
        ? (((r % 2) == 0) ? ((c + 0.5) * pitch_x) : (c * pitch_x))
        : (c * pitch_x + (((r % 2) == 1) ? dx_step : 0.0));

function link_is_zipper(r, c, rows, cols) =
    is_zipper && (
        (r == rows - 1) ||
        (is_zip_2side && (c == cols - 1) && ((r % 2) == 1))
    );

// Compute exact sheet XY center so model sits centered at [0, 0] on the build plate
raw_span_x = eff_edge_closed
    ? ((eff_cols - 1) * pitch_x)
    : ((eff_cols - 1) * pitch_x + ((eff_rows > 1) ? dx_step : 0.0));
raw_span_y = (eff_rows - 1) * pitch_y;

cx_sheet = 0.5 * raw_span_x;
cy_sheet = 0.5 * raw_span_y;

links_min_x = -cx_sheet - 0.5 * ext_x;
links_max_x =  cx_sheet + 0.5 * ext_x;
links_min_y = -cy_sheet - 0.5 * ext_y;
links_max_y =  cy_sheet + 0.5 * ext_y;

// ----------------------------------------------------------------------------
// Main Scene Builders
// ----------------------------------------------------------------------------
module build_chainmail_sheet() {
    // 1. Optional Peel-Away Base Plate + Dual Yaw-Aligned Breakaway Tack Dots
    if (include_base_plate) {
        plate_w = (links_max_x - links_min_x) + 2.0 * plate_border;
        plate_d = (links_max_y - links_min_y) + 2.0 * plate_border;
        union() {
            translate([links_min_x - plate_border, links_min_y - plate_border, 0.0])
                cube([plate_w, plate_d, base_plate_thickness], center = false);

            if (base_peel_gap > 0.02) {
                for (r = [0 : eff_rows - 1]) {
                    c0 = row_col_start(r, eff_rows, eff_cols, eff_edge_closed);
                    c1 = row_col_end(r, eff_rows, eff_cols, eff_edge_closed);
                    if (c1 >= c0) {
                        odd_o = link_is_odd_orient(r, eff_edge_closed);
                        for (c = [c0 : c1]) {
                            px = link_pos_x(r, c, eff_edge_closed) - cx_sheet;
                            py = r * pitch_y - cy_sheet;
                            translate([px, py, 0.0])
                                tack_dot_pair(odd_o);
                        }
                    }
                }
            }
        }
    }

    // 2. Interlocked Polygonal Rings (Disjoint Watertight Shells at Z = z_lift_sheet)
    for (r = [0 : eff_rows - 1]) {
        c0 = row_col_start(r, eff_rows, eff_cols, eff_edge_closed);
        c1 = row_col_end(r, eff_rows, eff_cols, eff_edge_closed);
        if (c1 >= c0) {
            odd_o = link_is_odd_orient(r, eff_edge_closed);
            rot_z = odd_o ? 180.0 : 0.0;
            for (c = [c0 : c1]) {
                px = link_pos_x(r, c, eff_edge_closed) - cx_sheet;
                py = r * pitch_y - cy_sheet;
                use_zip = link_is_zipper(r, c, eff_rows, eff_cols);
                translate([px, py, z_lift_sheet])
                    rotate([0, 0, rot_z]) {
                        if (use_zip)
                            master_zipper_even();
                        else
                            master_solid_even();
                    }
            }
        }
    }
}

module build_joiner_pins_grid() {
    n_cols = ceil(sqrt(joiner_count));
    n_rows = ceil(joiner_count / n_cols);
    step_j = eff_od + 2.5;
    x0 = 0.5 * (min(joiner_count, n_cols) - 1) * step_j;
    y0 = 0.5 * (n_rows - 1) * step_j;

    for (idx = [0 : joiner_count - 1]) {
        r = floor(idx / n_cols);
        c = idx % n_cols;
        translate([c * step_j - x0, r * step_j - y0, 0.0])
            master_split_joiner();
    }
}

module build_constraint_warning() {
    color("#ef4444")
    linear_extrude(height = 1.6) {
        translate([0, 16, 0])
            text("RING TOO SMALL FOR WIRE / POLYGON!", size = 5.5, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([0, 4, 0])
            text(str(ring_sides, "-Sided Ring at ", wire_thickness, " mm Wire & ", eff_clr, " mm Clearance"), size = 4.4, halign = "center", valign = "center");
        translate([0, -8, 0])
            text(str("Set Outer Width >= ", rec_auto_od, " mm (Recommended)"), size = 5.0, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([0, -20, 0])
            text("OR change Sizing Assist -> Auto-Minimize Outer Width", size = 4.2, halign = "center", valign = "center");
    }
}

// ----------------------------------------------------------------------------
// Console Summary & Top-Level Entrypoint
// ----------------------------------------------------------------------------
echo(str(
    "[CosplayDad3D Maille] Mode=", output_mode,
    " | Sides=", ring_sides,
    " | OD=", eff_od, "mm",
    " | Wire=", eff_wd, "mm",
    " | MinClr=", eff_clr, "mm",
    " | Grid=", eff_rows, "x", eff_cols,
    " | PeelBase=", include_base_plate, " (gap=", base_peel_gap, "mm, dots=", tack_dot_length, "x", tack_dot_width, "mm)"
));

if (!geometry_valid) {
    build_constraint_warning();
} else if (output_mode == "joiner_pins") {
    build_joiner_pins_grid();
} else {
    build_chainmail_sheet();
}
