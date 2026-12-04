// ============================================================================
// Miniature Display Plinths & Flying Base / Flight Stand Suite (PMM v0.10.0+)
// File: 04_display_plinths_and_flight_stands.scad
// Native Multi-Plate & Multi-Color AMS .3MF (`mw_plate_1`..`mw_plate_4`)
// 100% Pure Self-Contained OpenSCAD - Zero External Dependencies - Zero Supports
// ============================================================================

/* [1. Mode, Multi-Plate & AMS Colors] */
// Select utility mode: Display Plinth / Pedestal OR Flying Base & Stem
mode = "plinth"; // [plinth:Display Plinth, flight:Flying Base & Stem]

// Select your printer build plate for multi-part & flight-squadron auto-packing
printer_bed_size = "256x256"; // [180x180:Bambu A1 Mini (180x180 mm), 220x220:Standard 220x220 mm Bed, 256x256:Bambu P1S / P2S / X1C / A1 (256x256 mm), 340x320:Bambu H2S / H2D Large Bed (340x320 mm)]

// Put secondary parts (1-Swap Insert Plate OR Clear Printable Flight Stems) onto Plate 2 automatically
split_secondary_to_plate_2 = true;

// Primary plinth or flying base color (AMS Slot 1)
primary_body_color = "#2F353B"; // color

// Raised nameplate lettering & insert accent color (AMS Slot 2)
nameplate_accent_color = "#D4AF37"; // color

// Printable flight stem color on Plate 2 (e.g. Translucent/Clear filament)
flight_stem_color = "#CFE8F7"; // color

// Fit tolerance for sockets, pegs, magnets, weights, and insert plates (mm)
tolerance = 0.2; // [0.0:0.05:0.6]

// Curve smoothness resolution (48 = fast preview, 80 = balanced, 128 = ultra smooth)
curve_resolution = 80; // [48:4:128]

/* [2. Mode A - Display Plinth] */
// Cross-sectional footprint shape of the display plinth
plinth_shape = "octagon"; // [round:Round, square:Square, octagon:Octagon, hexagon:Hexagon]

// Architectural silhouette profile of the plinth
plinth_profile = "stepped"; // [tapered:Modern Tapered, stepped:Stepped Architectural Tiers, cove:Concave Cove]

// Top display stage width / flat-to-flat diameter (mm)
plinth_top_width = 50.0; // [25.0:1.0:100.0]

// Total height of the display plinth (mm)
plinth_height = 60.0; // [30.0:1.0:100.0]

// Outward flare per side at the bottom footprint for stability (mm)
plinth_bottom_flare = 10.0; // [0.0:0.5:30.0]

// Corner fillet radius for Square plinths (mm)
plinth_square_radius = 1.2; // [0.0:0.2:6.0]

// Optional sunken circular recess on the top stage to cradle a miniature base (0 = flat top)
top_stage_recess_depth = 0.0; // [0.0:0.2:4.0]

// Diameter of the optional top stage recess (mm)
top_stage_recess_diameter = 32.4; // [15.0:0.2:90.0]

// Hollow the interior core with a support-free 45-deg vaulted ceiling to save filament and print time
hollow_plinth_core = true;

/* [3. Mode A - Plinth Nameplate] */
// Add an angled front bevel nameplate on the front (-Y) face
enable_nameplate = true;

// Nameplate construction (Separate Plate prints flat for 1-swap single-extruder or Plate 2 printing)
nameplate_mount = "integrated"; // [integrated:Integrated 2-Color AMS Front Bevel, separate_plate:Recessed Bevel + Separate Flat Plate]

// Custom title text displayed on the front nameplate
nameplate_text = "CHAMPION";

// Raised embossed or recessed engraved lettering
nameplate_text_style = "raised"; // [raised:Raised Text, recessed:Recessed Text]

// Font family for the nameplate text
nameplate_font = "Liberation Sans"; // font

// Font size of the nameplate text (mm)
font_size = 6.5; // [3.0:0.5:15.0]

// Extrusion height or engraving depth of the text (mm)
text_depth = 0.8; // [0.3:0.1:2.0]

// Tilt angle of the front nameplate bevel from vertical (degrees)
nameplate_angle = 28.0; // [15.0:1.0:42.0]

/* [4. Mode B - Flying Base] */
// Number of flying bases & stems to generate (squadron support across multi-plate .3MF)
flight_squad_quantity = 1; // [1:1:12]

// Footprint shape of the flying mount base
flight_base_shape = "round"; // [round:Round, oval:Oval]

// Quick size preset for flying bases (choose Custom to use manual sliders below)
flight_base_preset = "r60"; // [custom:Custom Manual Sliders, r32:32mm Round, r40:40mm Round, r50:50mm Round, r60:60mm Round, r63_6:63.6mm True 60mm Wargame, ov60x35:60 x 35 mm Oval, ov75x42:75 x 42 mm Oval, ov90x52:90 x 52 mm Oval, ov105x70:105 x 70 mm Oval, ov120x92:120 x 92 mm Oval]

// Custom flying base X diameter or length when preset is Custom (mm)
flight_base_length = 60.0; // [25.0:0.5:170.0]

// Custom flying base Y width for Oval when preset is Custom (mm)
flight_base_width = 35.0; // [25.0:0.5:120.0]

// Height of the flying base rim before the central collar (mm)
flight_base_height = 3.8; // [2.8:0.1:6.0]

// Rim bevel angle on the flying base (degrees)
flight_bevel_angle = 14.0; // [5.0:0.5:25.0]

// Height of the reinforced central stem collar above the base deck (mm)
collar_height = 5.0; // [2.5:0.5:12.0]

// Acrylic rod diameter preset (also sizes the printable stem base socket)
rod_preset = "3mm"; // [3mm:3mm Clear Acrylic Rod, 4mm:4mm Clear Acrylic Rod, 5mm:5mm Clear Acrylic Rod, custom:Custom Rod Diameter]

// Custom rod diameter when rod_preset is Custom (mm)
custom_rod_diameter = 3.2; // [2.0:0.1:10.0]

// Center socket profile (Auto uses anti-spin keyed socket when Printable Stem is enabled)
socket_style = "auto"; // [auto:Auto (Keyed with Stem / Round for Acrylic Rod), round:Force Round Hole (Acrylic Rods), keyed:Force Keyed Anti-Spin Socket]

// Hollow the underside of the flying base (retains solid center collar & weight boss)
hollow_flight_base = true;

// Anti-tip underside coin or washer recess directly beneath the center collar
flight_weight_recess = "nickel"; // [none:None, penny:US Penny (19.05 x 1.55 mm), nickel:US Nickel (21.21 x 1.95 mm), m10_washer:M10 Washer (20 x 2.0 mm)]

/* [5. Mode B - Printable Flight Stem] */
// Generate a support-free printable flight stem placed flat on Z=0
include_printable_stem = true;

// Flight stem profile (Curved adds a dynamic sweeping arc)
stem_style = "curved"; // [straight:Straight Vertical Stem, curved:Gently Curved Dynamic Stem]

// Vertical elevation height of the flight stem above the base collar (mm)
stem_height = 55.0; // [30.0:1.0:120.0]

// Horizontal arc sweep offset for Gently Curved stem style (mm)
stem_curve_sweep = 12.0; // [3.0:1.0:35.0]

// Top miniature attachment style on the printable flight stem
stem_top_mount = "magnet_pad"; // [magnet_pad:Flat Magnet Pad (5x2mm Magnet), peg:Top Mounting Peg]

// Diameter of the top mounting peg when Top Mounting Peg is selected (mm)
top_peg_diameter = 3.0; // [2.0:0.1:6.0]

/* [Hidden] */
eps = 0.02;
cli_preview = false;
$fn = (mode == "flight" && flight_squad_quantity > 4) ? min(curve_resolution, 64) : curve_resolution;

bed_safe_x =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 324.0 : 238.0;
bed_safe_y =
    (printer_bed_size == "180x180") ? 168.0 :
    (printer_bed_size == "220x220") ? 206.0 :
    (printer_bed_size == "340x320") ? 300.0 : 232.0;

// ============================================================================
// MODE A: DISPLAY PLINTH CALCULATIONS & MODULES
// ============================================================================
plinth_bot_width = plinth_top_width + 2 * plinth_bottom_flare;
plate_thick = 1.8;

module plinth_2d(w) {
    sw = max(1.0, w);
    if (plinth_shape == "round") {
        circle(d = sw);
    } else if (plinth_shape == "octagon") {
        rotate([0, 0, 22.5]) circle(d = sw / cos(22.5), $fn = 8);
    } else if (plinth_shape == "hexagon") {
        circle(d = sw / cos(30), $fn = 6);
    } else {
        cr = min(plinth_square_radius, sw * 0.25);
        if (cr > 0.05 && sw > 2 * cr + 0.4) {
            offset(r = cr) square([sw - 2 * cr, sw - 2 * cr], center = true);
        } else {
            square([sw, sw], center = true);
        }
    }
}

module plinth_segment(z0, w0, z1, w1, overlap_bottom = true) {
    za = (overlap_bottom && z0 > eps) ? (z0 - eps * 0.5) : z0;
    if (z1 - za > eps) {
        hull() {
            translate([0, 0, za])
                linear_extrude(height = eps) plinth_2d(w0);
            translate([0, 0, z1 - eps])
                linear_extrude(height = eps) plinth_2d(w1);
        }
    }
}

module plinth_outer_body() {
    H = plinth_height;
    wb = plinth_bot_width;
    wt = plinth_top_width;

    if (plinth_profile == "tapered") {
        foot_h = min(3.5, H * 0.08);
        cap_h  = min(2.5, H * 0.06);
        w_neck = wt + min(1.4, (wb - wt) * 0.15);
        union() {
            plinth_segment(0,         wb,     foot_h,    wb,     false);
            plinth_segment(foot_h,    wb,     H - cap_h, w_neck, true);
            plinth_segment(H - cap_h, w_neck, H,         wt,     true);
        }
    } else if (plinth_profile == "stepped") {
        z1 = H * 0.10;
        z2 = H * 0.15;
        z3 = H * 0.22;
        z4 = H * 0.27;
        z5 = H * 0.81;
        z6 = H * 0.85;
        z7 = H * 0.93;

        w_tier2 = wb - (wb - wt) * 0.38;
        crown_rise = z7 - z5;
        max_crown_delta = 2 * crown_rise * tan(36);
        w_shaft_top = max(wt * 0.76, wt - min(7.0, max_crown_delta * 0.85));
        w_shaft_bot = max(w_shaft_top + 1.5, min(w_tier2 - 2.5, wt + (wb - wt) * 0.22));
        w_astragal  = (w_shaft_top + wt) * 0.5;
        w_crown_cap = wt + min(1.6, (z7 - z6) * tan(36));

        union() {
            plinth_segment(0,  wb,          z1, wb,          false);
            plinth_segment(z1, wb,          z2, w_tier2,     true);
            plinth_segment(z2, w_tier2,     z3, w_tier2,     true);
            plinth_segment(z3, w_tier2,     z4, w_shaft_bot, true);
            plinth_segment(z4, w_shaft_bot, z5, w_shaft_top, true);
            plinth_segment(z5, w_shaft_top, z6, w_astragal,  true);
            plinth_segment(z6, w_astragal,  z7, w_crown_cap, true);
            plinth_segment(z7, w_crown_cap, H,  wt,          true);
        }
    } else {
        foot_h = 3.5;
        top_band = 3.0;
        curve_h = max(4.0, H - foot_h - top_band);
        steps = 14;
        union() {
            plinth_segment(0, wb, foot_h, wb, false);
            for (i = [0 : steps - 1]) {
                t0 = i / steps;
                t1 = (i + 1) / steps;
                za = foot_h + t0 * curve_h;
                zb = foot_h + t1 * curve_h;
                wa = wt + (wb - wt) * pow(1.0 - t0, 1.85);
                wb_s = wt + (wb - wt) * pow(1.0 - t1, 1.85);
                plinth_segment(za, wa, zb, wb_s, true);
            }
            plinth_segment(H - top_band, wt, H, wt, true);
        }
    }
}

module plinth_vaulted_cavity() {
    if (hollow_plinth_core) {
        min_wall = 3.2;
        top_thickness = max(4.0, top_stage_recess_depth + 3.0);
        narrowest_w = (plinth_profile == "stepped") ? (plinth_top_width * 0.76) : plinth_top_width;
        cav_top_w = narrowest_w - 2 * min_wall;
        cav_bot_w = min(plinth_bot_width - 2 * (min_wall + 1.5), cav_top_w + 14.0);
        max_apex_z = plinth_height - top_thickness;
        vault_cone_h = cav_top_w * 0.52;
        wall_cyl_z = max_apex_z - vault_cone_h;

        if (cav_top_w > 10.0 && wall_cyl_z > 4.0) {
            union() {
                hull() {
                    translate([0, 0, -eps])
                        linear_extrude(height = eps) plinth_2d(cav_bot_w);
                    translate([0, 0, wall_cyl_z])
                        linear_extrude(height = eps) plinth_2d(cav_top_w);
                }
                hull() {
                    translate([0, 0, wall_cyl_z - eps])
                        linear_extrude(height = eps) plinth_2d(cav_top_w);
                    translate([0, 0, max_apex_z])
                        linear_extrude(height = eps) plinth_2d(min(4.0, cav_top_w * 0.25));
                }
            }
        }
    }
}

plaque_h = min(plinth_height * 0.40, max(13.0, font_size * 2.2));
plaque_w = min(plinth_bot_width * 0.86, max(24.0, len(nameplate_text) * font_size * 0.85 + 11.0));
plaque_foot_z = 3.0;
plaque_cz = plaque_foot_z + (plaque_h * 0.5) * cos(nameplate_angle);
plaque_cy = -(plinth_bot_width * 0.5) - 2.5 + (plaque_h * 0.5) * sin(nameplate_angle);

module plaque_face_2d(extra = 0.0) {
    pw = max(2.0, plaque_w + 2 * extra);
    ph = max(2.0, plaque_h + 2 * extra);
    ch = min(2.2, ph * 0.2);
    offset(delta = 0) polygon([
        [-pw/2 + ch, -ph/2],
        [ pw/2 - ch, -ph/2],
        [ pw/2,      -ph/2 + ch],
        [ pw/2,       ph/2 - ch],
        [ pw/2 - ch,  ph/2],
        [-pw/2 + ch,  ph/2],
        [-pw/2,       ph/2 - ch],
        [-pw/2,      -ph/2 + ch]
    ]);
}

module nameplate_text_2d(text_scale = 1.0) {
    text(
        nameplate_text,
        size   = font_size * text_scale,
        font   = nameplate_font,
        halign = "center",
        valign = "center"
    );
}

module nameplate_boss_solid() {
    backing_depth = plinth_bot_width * 0.48;
    intersection() {
        translate([-plinth_bot_width, -plinth_bot_width, 0])
            cube([plinth_bot_width * 2, plinth_bot_width * 1.1, plinth_height - 1.0]);

        hull() {
            translate([0, plaque_cy, plaque_cz])
                rotate([90 - nameplate_angle, 0, 0])
                    union() {
                        translate([0, 0, -eps])
                            linear_extrude(height = eps) plaque_face_2d(0.0);
                        translate([0, 0, -backing_depth])
                            linear_extrude(height = eps) plaque_face_2d(2.0);
                    }
            front_foot_y = plaque_cy - (plaque_h * 0.5) * sin(nameplate_angle);
            translate([0, front_foot_y + backing_depth * 0.35, 0])
                linear_extrude(height = eps)
                    square([plaque_w, backing_depth * 0.7], center = true);
        }
    }
}

// Main Plinth Column + Native 2-Color AMS Raised Text
module render_plinth_main_column() {
    color(primary_body_color)
        difference() {
            union() {
                difference() {
                    union() {
                        plinth_outer_body();
                        if (enable_nameplate && len(nameplate_text) > 0) {
                            nameplate_boss_solid();
                        }
                    }
                    plinth_vaulted_cavity();
                }

                if (enable_nameplate && (nameplate_mount == "separate_plate" || nameplate_text_style == "recessed")) {
                    intersection() {
                        union() {
                            plinth_outer_body();
                            nameplate_boss_solid();
                        }
                        translate([0, plaque_cy, plaque_cz])
                            rotate([90 - nameplate_angle, 0, 0])
                                translate([0, 0, -(plate_thick + 2.8)])
                                    linear_extrude(height = plate_thick + 2.8)
                                        plaque_face_2d(0.2);
                    }
                }
            }

            if (enable_nameplate && nameplate_mount == "integrated" &&
                nameplate_text_style == "recessed" && len(nameplate_text) > 0) {
                translate([0, plaque_cy, plaque_cz])
                    rotate([90 - nameplate_angle, 0, 0])
                        translate([0, 0, -text_depth])
                            linear_extrude(height = text_depth + eps * 2)
                                nameplate_text_2d(1.0);
            }

            if (enable_nameplate && nameplate_mount == "separate_plate") {
                translate([0, plaque_cy, plaque_cz])
                    rotate([90 - nameplate_angle, 0, 0])
                        translate([0, 0, -(plate_thick + 0.15)])
                            linear_extrude(height = plate_thick + 8.0)
                                plaque_face_2d(-1.4 + tolerance * 0.5);
            }

            if (top_stage_recess_depth > 0.05) {
                safe_rec_d = min(top_stage_recess_diameter, plinth_top_width - 3.0);
                if (safe_rec_d > 5.0) {
                    translate([0, 0, plinth_height - top_stage_recess_depth])
                        cylinder(d1 = safe_rec_d - 0.4, d2 = safe_rec_d + 0.2, h = top_stage_recess_depth + eps * 2);
                }
            }
        }

    // Separate AMS color object for raised lettering so Bambu Studio assigns AMS Slot 2 automatically!
    if (enable_nameplate && nameplate_mount == "integrated" &&
        nameplate_text_style == "raised" && len(nameplate_text) > 0) {
        color(nameplate_accent_color)
            translate([0, plaque_cy, plaque_cz])
                rotate([90 - nameplate_angle, 0, 0])
                    translate([0, 0, -eps])
                        linear_extrude(height = text_depth + eps)
                            nameplate_text_2d(1.0);
    }
}

// Separate Flat Nameplate Insert (Centered at Origin on Z = 0)
module render_separate_nameplate_insert() {
    rotate([0, 0, 90]) {
        color(primary_body_color)
            difference() {
                linear_extrude(height = plate_thick)
                    plaque_face_2d(-1.4 - tolerance * 0.5);
                if (nameplate_text_style == "recessed" && len(nameplate_text) > 0) {
                    translate([0, 0, plate_thick - text_depth])
                        linear_extrude(height = text_depth + eps * 2)
                            nameplate_text_2d(0.84);
                }
            }
        if (nameplate_text_style == "raised" && len(nameplate_text) > 0) {
            color(nameplate_accent_color)
                translate([0, 0, plate_thick - eps])
                    linear_extrude(height = text_depth + eps)
                        nameplate_text_2d(0.84);
        }
    }
}

// ============================================================================
// MODE B: FLYING MOUNT BASE & SUPPORT-FREE PRINTABLE STEM
// ============================================================================
fb_dims =
    flight_base_preset == "r32"      ? [32.0,  32.0] :
    flight_base_preset == "r40"      ? [40.0,  40.0] :
    flight_base_preset == "r50"      ? [50.0,  50.0] :
    flight_base_preset == "r60"      ? [60.0,  60.0] :
    flight_base_preset == "r63_6"    ? [63.6,  63.6] :
    flight_base_preset == "ov60x35"  ? [60.0,  35.0] :
    flight_base_preset == "ov75x42"  ? [75.0,  42.0] :
    flight_base_preset == "ov90x52"  ? [90.0,  52.0] :
    flight_base_preset == "ov105x70" ? [105.0, 70.0] :
    flight_base_preset == "ov120x92" ? [120.0, 92.0] :
    (flight_base_shape == "round")
        ? [flight_base_length, flight_base_length]
        : [flight_base_length, flight_base_width];

is_preset_oval = (
    flight_base_preset == "ov60x35"  ||
    flight_base_preset == "ov75x42"  ||
    flight_base_preset == "ov90x52"  ||
    flight_base_preset == "ov105x70" ||
    flight_base_preset == "ov120x92"
);
is_preset_round = (
    flight_base_preset == "r32" ||
    flight_base_preset == "r40" ||
    flight_base_preset == "r50" ||
    flight_base_preset == "r60" ||
    flight_base_preset == "r63_6"
);

eff_fb_oval = is_preset_oval ? true : (is_preset_round ? false : (flight_base_shape == "oval"));
fb_x = fb_dims[0];
fb_y = eff_fb_oval ? fb_dims[1] : fb_dims[0];

rod_nom_d =
    rod_preset == "3mm" ? 3.0 :
    rod_preset == "4mm" ? 4.0 :
    rod_preset == "5mm" ? 5.0 : custom_rod_diameter;

use_keyed_socket =
    (socket_style == "keyed") ? true :
    (socket_style == "round") ? false : include_printable_stem;

fw_spec =
    flight_weight_recess == "penny"      ? [19.05, 1.55] :
    flight_weight_recess == "nickel"     ? [21.21, 1.95] :
    flight_weight_recess == "m10_washer" ? [20.00, 2.00] : [0.0, 0.0];

fw_fits   = (fw_spec[0] > 0) && ((fw_spec[0] + tolerance + 3.0) < min(fb_x, fb_y));
fw_hole_d = fw_fits ? (fw_spec[0] + tolerance) : 0.0;
fw_hole_h = fw_fits ? (fw_spec[1] + 0.15) : 0.0;

socket_floor_z = fw_fits ? (fw_hole_h + 1.0) : 1.0;
total_collar_top_z = flight_base_height + collar_height;
socket_depth = max(3.5, total_collar_top_z - socket_floor_z);

peg_width_x = max(3.6, rod_nom_d + 0.8);
peg_thick_z = max(3.6, rod_nom_d + 0.6);

// Multi-plate squadron packing calculations for Mode B
fb_gap = 4.0;
fb_pitch_x = fb_x + fb_gap;
fb_pitch_y = fb_y + fb_gap;
max_fb_cols = max(1, floor((bed_safe_x + fb_gap) / fb_pitch_x));
max_fb_rows = max(1, floor((bed_safe_y + fb_gap) / fb_pitch_y));
max_fb_per_plate = max_fb_cols * max_fb_rows;
fb_plates_used = ceil(flight_squad_quantity / max_fb_per_plate);

stem_footprint_w = (stem_style == "curved" ? stem_curve_sweep : 0.0) + 12.0;
stem_footprint_l = stem_height + 16.0;
stem_gap = 5.0;
max_stem_cols = max(1, floor((bed_safe_x + stem_gap) / (stem_footprint_w + stem_gap)));
max_stem_rows = max(1, floor((bed_safe_y + stem_gap) / (stem_footprint_l + stem_gap)));
max_stems_per_plate = max_stem_cols * max_stem_rows;

module keyed_tenon_2d(clearance = 0.0) {
    w = peg_width_x + 2 * clearance;
    t = peg_thick_z + 2 * clearance;
    cb = min(0.7, t * 0.18);
    ct = min(1.3, w * 0.30);
    polygon([
        [-w/2 + ct, -t/2],
        [ w/2 - ct, -t/2],
        [ w/2,      -t/2 + ct],
        [ w/2,       t/2 - cb],
        [ w/2 - cb,  t/2],
        [-w/2 + cb,  t/2],
        [-w/2,       t/2 - cb],
        [-w/2,      -t/2 + ct]
    ]);
}

module flight_footprint_2d(inset = 0.0) {
    wx = fb_x - 2 * inset;
    wy = fb_y - 2 * inset;
    if (wx > 1.0 && wy > 1.0) {
        if (eff_fb_oval) {
            if (abs(inset) < 0.001) {
                scale([1.0, fb_y / fb_x]) circle(d = fb_x);
            } else {
                offset(r = -inset) scale([1.0, fb_y / fb_x]) circle(d = fb_x);
            }
        } else {
            circle(d = wx);
        }
    }
}

module flying_mount_base() {
    top_inset = min(flight_base_height * tan(flight_bevel_angle), min(fb_x, fb_y) * 0.28);
    collar_span = use_keyed_socket ? max(peg_width_x, peg_thick_z) : rod_nom_d;
    collar_top_d = collar_span + tolerance + 4.4;
    collar_bot_d = collar_top_d + collar_height * 1.1;
    center_boss_d = max(collar_bot_d, fw_fits ? (fw_hole_d + 3.4) : 0.0);
    cav_h = hollow_flight_base ? max(0.0, flight_base_height - 1.6) : 0.0;

    color(primary_body_color)
        difference() {
            union() {
                difference() {
                    hull() {
                        linear_extrude(height = eps) flight_footprint_2d(0.0);
                        translate([0, 0, flight_base_height - eps])
                            linear_extrude(height = eps) flight_footprint_2d(top_inset);
                    }
                    if (hollow_flight_base && cav_h > 0.2) {
                        hull() {
                            translate([0, 0, -eps])
                                linear_extrude(height = eps) flight_footprint_2d(1.8);
                            translate([0, 0, cav_h - eps])
                                linear_extrude(height = eps)
                                    flight_footprint_2d(1.8 + cav_h * tan(flight_bevel_angle));
                        }
                    }
                }

                if (hollow_flight_base) {
                    intersection() {
                        hull() {
                            linear_extrude(height = eps) flight_footprint_2d(0.0);
                            translate([0, 0, flight_base_height - eps])
                                linear_extrude(height = eps) flight_footprint_2d(top_inset);
                        }
                        cylinder(d = center_boss_d, h = flight_base_height);
                    }
                }

                translate([0, 0, flight_base_height - 0.4])
                    cylinder(d1 = collar_bot_d, d2 = collar_top_d, h = collar_height + 0.4);
            }

            translate([0, 0, socket_floor_z]) {
                if (use_keyed_socket) {
                    linear_extrude(height = socket_depth + eps * 3)
                        keyed_tenon_2d(tolerance * 0.55);
                } else {
                    cylinder(d = rod_nom_d + tolerance, h = socket_depth + eps * 3);
                }
            }

            if (fw_fits && fw_hole_d > 0) {
                translate([0, 0, -eps])
                    cylinder(d = fw_hole_d, h = fw_hole_h + eps);
            }
        }
}

module flat_bed_oct_slice(cx, cy, width_xy, height_z, yaw_deg = 0.0) {
    ch_bot = min(0.8, height_z * 0.22);
    ch_top = min(1.3, height_z * 0.30, width_xy * 0.30);
    translate([cx, cy, 0])
        rotate([0, 0, yaw_deg])
            hull() {
                linear_extrude(height = eps)
                    square([max(0.6, width_xy - 2 * ch_bot), eps * 4], center = true);
                translate([0, 0, ch_bot])
                    linear_extrude(height = max(eps, height_z - ch_bot - ch_top))
                        square([width_xy, eps * 4], center = true);
                translate([0, 0, height_z - eps])
                    linear_extrude(height = eps)
                        square([max(0.6, width_xy - 2 * ch_top), eps * 4], center = true);
            }
}

function stem_curve_x(t) =
    (stem_style == "curved") ? (0.5 * stem_curve_sweep * (1.0 - cos(t * 180))) : 0.0;

function stem_tangent_yaw(t) =
    (stem_style == "curved")
    ? (-atan2((0.5 * stem_curve_sweep * 3.14159 * sin(t * 180)), stem_height))
    : 0.0;

module printable_flight_stem() {
    peg_len   = max(3.2, socket_depth - 0.35);
    shaft_w0  = max(5.2, peg_width_x + 1.0);
    shaft_w1  = max(4.2, shaft_w0 - 1.0);
    shaft_z   = peg_thick_z;

    mag_d     = 5.0 + tolerance;
    mag_depth = 2.1;
    pad_z     = max(shaft_z, mag_d + 3.0);
    pad_w     = max(8.6, mag_d + 3.2);
    pad_len   = 4.6;

    steps = 20;
    y_start = -stem_height * 0.5;

    color(flight_stem_color)
        difference() {
            union() {
                hull() {
                    translate([stem_curve_x(0), y_start - peg_len, peg_thick_z * 0.5])
                        rotate([-90, 0, 0])
                            linear_extrude(height = peg_len + 0.4)
                                keyed_tenon_2d(0.0);
                }

                for (i = [0 : steps - 1]) {
                    t0 = i / steps;
                    t1 = (i + 1) / steps;
                    y0 = y_start + t0 * stem_height;
                    y1 = y_start + t1 * stem_height;
                    x0 = stem_curve_x(t0);
                    x1 = stem_curve_x(t1);
                    w0 = shaft_w0 + (shaft_w1 - shaft_w0) * t0;
                    w1 = shaft_w0 + (shaft_w1 - shaft_w0) * t1;

                    ramp_t0 = max(0.0, (t0 - 0.82) / 0.18);
                    ramp_t1 = max(0.0, (t1 - 0.82) / 0.18);
                    z0 = (stem_top_mount == "magnet_pad") ? (shaft_z + (pad_z - shaft_z) * ramp_t0) : shaft_z;
                    z1 = (stem_top_mount == "magnet_pad") ? (shaft_z + (pad_z - shaft_z) * ramp_t1) : shaft_z;
                    wx0 = (stem_top_mount == "magnet_pad") ? (w0 + (pad_w - w0) * ramp_t0) : w0;
                    wx1 = (stem_top_mount == "magnet_pad") ? (w1 + (pad_w - w1) * ramp_t1) : w1;

                    hull() {
                        flat_bed_oct_slice(x0, y0, wx0, z0, stem_tangent_yaw(t0));
                        flat_bed_oct_slice(x1, y1, wx1, z1, stem_tangent_yaw(t1));
                    }
                }

                top_x = stem_curve_x(1.0);
                top_y = y_start + stem_height;
                if (stem_top_mount == "magnet_pad") {
                    hull() {
                        flat_bed_oct_slice(top_x, top_y - 0.2, pad_w, pad_z, 0);
                        flat_bed_oct_slice(top_x, top_y + pad_len, pad_w, pad_z, 0);
                    }
                } else {
                    peg_flat_h = top_peg_diameter * cos(22.5);
                    peg_top_len = 4.2;
                    hull() {
                        flat_bed_oct_slice(top_x, top_y - 0.2, shaft_w1, shaft_z, 0);
                        flat_bed_oct_slice(top_x, top_y + 1.8, peg_flat_h, peg_flat_h, 0);
                    }
                    hull() {
                        flat_bed_oct_slice(top_x, top_y + 1.6, peg_flat_h, peg_flat_h, 0);
                        flat_bed_oct_slice(top_x, top_y + 1.8 + peg_top_len, peg_flat_h, peg_flat_h, 0);
                    }
                }
            }

            if (stem_top_mount == "magnet_pad") {
                top_x = stem_curve_x(1.0);
                top_y = y_start + stem_height + pad_len;
                translate([top_x, top_y - mag_depth, pad_z * 0.5])
                    rotate([-90, 0, 0])
                        linear_extrude(height = mag_depth + eps * 3)
                            union() {
                                circle(d = mag_d);
                                polygon([
                                    [-mag_d * 0.5 * cos(45), -mag_d * 0.5 * sin(45)],
                                    [ mag_d * 0.5 * cos(45), -mag_d * 0.5 * sin(45)],
                                    [ 0,                     -mag_d * 0.5 * sqrt(2)]
                                ]);
                            }
            }
        }
}

// --- Squadron Batch Layout Helpers for Mode B ---
module render_flight_bases_batch(n_bases) {
    if (n_bases > 0) {
        cols_u = (n_bases == 3 && 3 <= max_fb_cols) ? 3 :
                 min(max_fb_cols, max(ceil(n_bases / max_fb_rows), ceil(sqrt(n_bases * (fb_pitch_y / fb_pitch_x)))));
        rows_u = ceil(n_bases / cols_u);
        y0 = -((rows_u - 1) * fb_pitch_y) / 2;
        for (r = [0 : rows_u - 1]) {
            rcnt = min(cols_u, n_bases - r * cols_u);
            x0 = -((rcnt - 1) * fb_pitch_x) / 2;
            for (c = [0 : rcnt - 1]) {
                translate([x0 + c * fb_pitch_x, y0 + r * fb_pitch_y, 0])
                    flying_mount_base();
            }
        }
    }
}

module render_flight_stems_batch(n_stems) {
    if (n_stems > 0) {
        s_px = stem_footprint_w + stem_gap;
        s_py = stem_footprint_l + stem_gap;
        cols_s = min(max_stem_cols, n_stems);
        rows_s = ceil(n_stems / cols_s);
        y0 = -((rows_s - 1) * s_py) / 2;
        curve_center_comp = (stem_style == "curved") ? (-0.5 * stem_curve_sweep) : 0.0;
        for (r = [0 : rows_s - 1]) {
            rcnt = min(cols_s, n_stems - r * cols_s);
            x0 = -((rcnt - 1) * s_px) / 2;
            for (c = [0 : rcnt - 1]) {
                translate([x0 + c * s_px + curve_center_comp, y0 + r * s_py, 0])
                    printable_flight_stem();
            }
        }
    }
}

function flight_bases_on_plate(p_idx) =
    (p_idx <= fb_plates_used)
    ? max(0, min(max_fb_per_plate, flight_squad_quantity - (p_idx - 1) * max_fb_per_plate))
    : 0;

function flight_stems_on_plate(p_idx) =
    (include_printable_stem && p_idx > fb_plates_used)
    ? max(0, min(max_stems_per_plate, flight_squad_quantity - (p_idx - fb_plates_used - 1) * max_stems_per_plate))
    : 0;

module dispatch_flight_plate(p_idx) {
    if (!split_secondary_to_plate_2 && flight_squad_quantity == 1) {
        if (p_idx == 1) {
            flying_mount_base();
            if (include_printable_stem) {
                translate([fb_x * 0.5 + 14.0, 0, 0]) printable_flight_stem();
            }
        }
    } else {
        nb = flight_bases_on_plate(p_idx);
        ns = flight_stems_on_plate(p_idx);
        if (nb > 0) {
            render_flight_bases_batch(nb);
        } else if (ns > 0) {
            render_flight_stems_batch(ns);
        }
    }
}

// ============================================================================
// MAKERWORLD PMM v0.10.0+ MULTI-PLATE DISPATCHER (`mw_plate_1`..`mw_plate_4`)
// ============================================================================
module mw_plate_1() {
    if (mode == "plinth") {
        render_plinth_main_column();
        if (enable_nameplate && nameplate_mount == "separate_plate" && !split_secondary_to_plate_2) {
            plate_x_off = plinth_bot_width * 0.5 + plaque_h * 0.6 + 10.0;
            translate([plate_x_off, 0, 0]) render_separate_nameplate_insert();
        }
    } else {
        dispatch_flight_plate(1);
    }
}

module mw_plate_2() {
    if (mode == "plinth") {
        if (enable_nameplate && nameplate_mount == "separate_plate" && split_secondary_to_plate_2) {
            render_separate_nameplate_insert();
        }
    } else {
        dispatch_flight_plate(2);
    }
}

module mw_plate_3() {
    if (mode == "flight") {
        dispatch_flight_plate(3);
    }
}

module mw_plate_4() {
    if (mode == "flight") {
        dispatch_flight_plate(4);
    }
}

// Live 3D Customizer Preview (Shows Plinth + Insert OR Bases + Stems side-by-side)
module mw_assembly_view() {
    if (mode == "plinth") {
        render_plinth_main_column();
        if (enable_nameplate && nameplate_mount == "separate_plate") {
            plate_x_off = plinth_bot_width * 0.5 + plaque_h * 0.6 + 10.0;
            translate([plate_x_off, 0, 0]) render_separate_nameplate_insert();
        }
    } else if (flight_squad_quantity == 1) {
        flying_mount_base();
        if (include_printable_stem) {
            translate([fb_x * 0.5 + 14.0, 0, 0]) printable_flight_stem();
        }
    } else {
        stem_plates = include_printable_stem ? ceil(flight_squad_quantity / max_stems_per_plate) : 0;
        total_p = min(4, fb_plates_used + stem_plates);
        stride_x = bed_safe_x + 25.0;
        x_shift = -0.5 * (total_p - 1) * stride_x;
        for (p = [1 : total_p]) {
            translate([x_shift + (p - 1) * stride_x, 0, 0])
                dispatch_flight_plate(p);
        }
    }
}

// Silent on MakerWorld PMM v0.10.0+ so plates never double-render; active when local CLI passes -D cli_preview=true
if (cli_preview) {
    mw_assembly_view();
}
