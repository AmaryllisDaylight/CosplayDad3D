// ============================================================================
// CosplayDad3D — Parametric Focal & Spacer Bead Studio (.SCAD)
// Built for MakerWorld Parametric Model Maker (PMM & OpenSCAD Manifold Engine)
// Companion to MW_71 (Beadable Keychains, Bookmark Bars & Beadable Pens!)
// Author: @CosplayDad3D
//
// INCLUDES ALL SHAPES FROM THE FOCAL BEAD ASSORTMENT + CUSTOMIZER CONTROLS:
//   * Showcase Mode (`variety_plate`): Prints the full 18-bead assortment on 1 plate!
//   * Focal Beads (print flat on Z=0 with self-supporting teardrop horizontal rod tunnel):
//       1. house_chimney  — Cozy Cottage with Chimney, Door & Gable Heart
//       2. house_cottage  — Symmetrical Cottage with Door & Gable Heart
//       3. star_recessed  — Plump 5-Point Star with Recessed Inner Star
//       4. star_cutout    — Open Cutout Outline 5-Point Star
//       5. smiley_coin    — Happy Smiley Coin Focal Bead (dual-sided!)
//       6. letter_cube    — Rounded Cube Bead (Plain OR Custom Monogram/Name Letters!)
//       7. heart_plump    — Plump Heart Bead (Vertical OR Jaunty Tilted Lobe Hole!)
//       8. boho_rainbow   — 3-Arch Boho Rainbow Bead with Scalloped Base
//       9. paw_print      — Cute 4-Toe Paw Print Bead with Raised Toe Beans
//      10. crescent_moon  — Plump Crescent Moon Focal Bead
//   * Round & Textured Spacer Beads (support-free 45-deg lower collar — zero scarring!):
//      11. spacer_smooth  — Smooth Round Spacer Bead
//      12. spacer_fluted  — Vertical Fluted Melon Spacer Bead
//      13. spacer_spiral  — Twisted Spiral Swirl Spacer Bead
//      14. spacer_daisy   — Flower-Petal / Gear Fluted Spacer Bead
//      15. spacer_rondelle— Plump Donut Rondelle Spacer Bead
// ============================================================================

/* [1. Bead Selection & Plate Layout] */

// Choose a single bead shape (with optional Row x Col batching) OR the full 18-Bead Assortment Plate!
bead_type = "variety_plate"; // [variety_plate:Full 18-Bead Assortment Plate (All Shapes!), house_chimney:Cozy House (With Chimney), house_cottage:Cozy House (No Chimney), star_recessed:5-Point Star (Recessed Center Star), star_cutout:5-Point Star (Open Cutout Center), smiley_coin:Smiley Face Disc Bead, letter_cube:Rounded Cube / Letter Bead, heart_plump:Plump Heart Focal Bead, boho_rainbow:Boho 3-Arch Rainbow Bead, paw_print:Dog / Cat Paw Print Bead, crescent_moon:Crescent Moon Focal Bead, spacer_smooth:Round Smooth Spacer Bead, spacer_fluted:Vertical Fluted Melon Spacer, spacer_spiral:Twisted Spiral Swirl Spacer, spacer_daisy:Daisy / Gear Fluted Spacer, spacer_rondelle:Smooth Rondelle Donut Spacer]

// Rows when batch-printing a single bead type
batch_rows = 1; // [1:1:8]

// Columns when batch-printing a single bead type
batch_cols = 1; // [1:1:8]

// Gap between beads on the build plate (mm)
batch_gap = 4.0; // [2.0:0.5:15.0]

/* [2. Rod / Cord Hole Sizing] */

// Quick hardware preset (3.5mm = Keychain/Bookmark Bars; 2.8mm = Beadable Pens)
rod_preset = "keychain_3.5"; // [keychain_3.5:Beadable Keychain / Bookmark Rod (3.5 mm), pen_2.8:Standard Beadable Pen Rod (2.8 mm), cord_4.2:Paracord / Thick Elastic (4.2 mm), custom:Custom Hole Diameter]

// Custom hole diameter in mm (used when Rod Preset = Custom)
custom_hole_dia = 3.5; // [1.8:0.1:8.0]

// Hole direction for Focal Beads (`vertical_y` threads bottom-to-top along rod; `tilted` angles hearts/stars; `face_z` goes front-to-back)
focal_hole_direction = "vertical_y"; // [vertical_y:Bottom-to-Top Along Rod (Standard Focal Bead), tilted_jaunty:Jaunty Angled Lobe/Point (28 deg Tilt), horizontal_x:Side-to-Side Horizontal, face_z:Front-to-Back Flat Hole]

// Add engraved reverse-side detail on Z=0 so spinning beads look detailed on BOTH sides!
dual_sided_detail = true;

/* [3. Focal Bead Size & Cube Letters] */

// Overall size (width/height) of flat Focal Beads (mm)
focal_size = 24.0; // [14.0:0.5:45.0]

// Thickness of flat Focal Beads (mm; auto-enforces safe wall around rod hole)
focal_thickness = 8.2; // [5.5:0.2:14.0]

// Optional letter/character on Rounded Cube Bead (leave "" for clean plain cube like photo!)
cube_letter = "";

// Cube bead width/height/depth (mm)
cube_size = 13.5; // [9.0:0.5:24.0]

// Font for Cube Letter Bead
cube_font = "Liberation Sans:style=Bold"; // [Liberation Sans:style=Bold:Bold Sans-Serif, Liberation Serif:style=Bold:Classic Bold Serif]

/* [4. Round & Textured Spacer Bead Options] */

// Outer diameter of Round / Fluted / Spiral Spacer Beads (mm)
spacer_diameter = 14.5; // [8.0:0.5:25.0]

// Height of Spacer Beads along the rod (mm)
spacer_height = 13.0; // [6.0:0.5:24.0]

// Number of flutes/ribs on Fluted, Spiral & Daisy Spacer Beads
spacer_rib_count = 16; // [8:1:28]

// Spiral twist angle on `spacer_spiral` (degrees)
spiral_twist_deg = 95; // [35:5:200]

/* [Hidden] */
$fn = 64;
eps = 0.02;

hole_d = (rod_preset == "keychain_3.5") ? 3.5
       : (rod_preset == "pen_2.8")      ? 2.8
       : (rod_preset == "cord_4.2")     ? 4.2
       : custom_hole_dia;

// Guarantee at least 2.1mm wall above & below horizontal rod tunnel!
eff_thick = max(focal_thickness, hole_d + 4.2);

// ============================================================================
// SELF-SUPPORTING ROD TUNNEL CUTTERS
// ============================================================================

// Horizontal tunnel centered at (0, 0, z_mid) running along Y (or rotated by `az_deg` around Z)
// Has a 45-deg micro-teardrop peak (+Z) so FDM bridges cleanly with ZERO sag inside the bore!
module horizontal_teardrop_bore(length_l, dia, z_mid, az_deg = 0) {
    r = dia / 2;
    translate([0, 0, z_mid])
        rotate([0, 0, az_deg])
            rotate([-90, 0, 0])
                translate([0, 0, -length_l / 2]) {
                    cylinder(h = length_l, r = r, $fn = 56);
                    // Self-supporting 45-deg teardrop crown toward +Z (which is -Y in rotated frame)
                    hull() {
                        cylinder(h = length_l, r = r * 0.707, $fn = 36);
                        translate([0, -r * 1.12, 0])
                            cylinder(h = length_l, r = 0.22, $fn = 20);
                    }
                }
}

// Applies user-selected `focal_hole_direction` cut to any flat focal bead centered at XY=(0,0), Z=0..th
module apply_focal_bore(th, span = 60.0, dir_override = "") {
    mode = (len(dir_override) > 0) ? dir_override : focal_hole_direction;
    if (mode == "vertical_y") {
        horizontal_teardrop_bore(span, hole_d, th / 2, 0);
    } else if (mode == "tilted_jaunty") {
        horizontal_teardrop_bore(span, hole_d, th / 2, 28);
    } else if (mode == "horizontal_x") {
        horizontal_teardrop_bore(span, hole_d, th / 2, 90);
    } else {
        translate([0, 0, -1])
            cylinder(h = th + 2, d = hole_d, $fn = 56);
    }
}

// Extrudes ANY concave or convex 2D shape from Z=0..th with true 45-deg top & bottom edge chamfers!
module chamfered_extrude_2d(th, chamf = 0.50) {
    ch = min(chamf, th * 0.20);
    r_fillet = ch * 2.2;
    minkowski() {
        translate([0, 0, ch])
            linear_extrude(height = th - 2 * ch, convexity = 8)
                offset(r = -ch, $fn = 24)
                    offset(r = -r_fillet, $fn = 24)
                        offset(r = r_fillet, $fn = 24)
                            children();
        union() {
            translate([0, 0, -ch])
                cylinder(h = ch, r1 = 0, r2 = ch, $fn = 20);
            cylinder(h = ch, r1 = ch, r2 = 0, $fn = 20);
        }
    }
}

// Tiny 2D heart helper for house gable window & paw pad
module mini_heart_2d(sz) {
    r = sz * 0.28;
    hull() {
        translate([-r * 0.88, sz * 0.16]) circle(r = r, $fn = 36);
        translate([ r * 0.88, sz * 0.16]) circle(r = r, $fn = 36);
        translate([0, -sz * 0.38]) circle(r = sz * 0.06, $fn = 20);
    }
}

// ============================================================================
// 1 & 2. COZY LITTLE HOUSE FOCAL BEADS (WITH & WITHOUT CHIMNEY)
// ============================================================================

module house_silhouette_2d(sz, with_chimney = true) {
    w = sz * 0.92;
    wall_h = sz * 0.46;
    peak_y = sz * 0.50;
    base_y = -sz * 0.46;

    offset(r = 0.85)
        offset(delta = -0.85)
            union() {
                // Main cottage body + roof gable
                polygon(points = [
                    [-w / 2, base_y],
                    [ w / 2, base_y],
                    [ w / 2, base_y + wall_h],
                    [ 0,     peak_y],
                    [-w / 2, base_y + wall_h]
                ]);
                // Optional left roof chimney
                if (with_chimney) {
                    translate([-w * 0.36, base_y + wall_h * 0.85])
                        square([w * 0.16, sz * 0.38]);
                }
            }
}

module house_focal_bead(sz = focal_size, th = eff_thick, with_chimney = true) {
    base_y = -sz * 0.46;
    door_w = sz * 0.28;
    door_h = sz * 0.31;
    cut_d  = 0.60;

    difference() {
        chamfered_extrude_2d(th, 0.50)
            house_silhouette_2d(sz, with_chimney);

        // Recessed front door + cute heart gable window on top (+Z) face
        translate([0, 0, th - cut_d])
            linear_extrude(height = cut_d + 0.2) {
                offset(r = 0.4)
                    offset(delta = -0.4)
                        translate([-door_w / 2, base_y + sz * 0.08])
                            square([door_w, door_h]);
                translate([0, sz * 0.17])
                    mini_heart_2d(sz * 0.24);
            }

        // Optional reverse-side engraving on Z=0 so spinning beads look finished on both sides
        if (dual_sided_detail) {
            translate([0, 0, -0.2])
                linear_extrude(height = 0.65) {
                    offset(r = 0.4)
                        offset(delta = -0.4)
                            translate([-door_w / 2, base_y + sz * 0.08])
                                square([door_w, door_h]);
                    translate([0, sz * 0.17])
                        mini_heart_2d(sz * 0.24);
                }
        }

        // Beadable rod channel
        apply_focal_bore(th, sz * 2.2);
    }
}

// ============================================================================
// 3 & 4. PLUMP 5-POINT STAR FOCAL BEADS (RECESSED STAR & OPEN CUTOUT)
// ============================================================================

module plump_star_2d(r_out, inner_ratio = 0.48, tip_round = 0.95) {
    r_in = r_out * inner_ratio;
    pts = [
        for (i = [0 : 9])
            let (
                ang = 90 + i * 36,
                rad = (i % 2 == 0) ? r_out : r_in
            )
            [rad * cos(ang), rad * sin(ang)]
    ];
    offset(r = tip_round)
        offset(delta = -tip_round * 0.55)
            polygon(points = pts);
}

module star_focal_bead(sz = focal_size, th = eff_thick, open_cutout = false, hole_dir = "") {
    r_out = sz * 0.54;
    difference() {
        chamfered_extrude_2d(th, 0.48)
            plump_star_2d(r_out, 0.48, 0.95);

        if (open_cutout) {
            // Complete through-cutout inner star (chrome rod shines right across the open star!)
            translate([0, 0, -1])
                linear_extrude(height = th + 2)
                    plump_star_2d(r_out * 0.44, 0.50, 0.45);
        } else {
            // Recessed inner star pocket on top (+Z) and optionally bottom (Z=0)
            translate([0, 0, th - 0.75])
                linear_extrude(height = 1.0)
                    plump_star_2d(r_out * 0.46, 0.50, 0.45);
            if (dual_sided_detail) {
                translate([0, 0, -0.25])
                    linear_extrude(height = 0.80)
                        plump_star_2d(r_out * 0.46, 0.50, 0.45);
            }
        }

        apply_focal_bore(th, sz * 2.4, hole_dir);
    }
}

// ============================================================================
// 5. SMILEY FACE DISC BEAD
// ============================================================================

module smiley_face_2d(r_disc) {
    // Two oval eyes
    for (sx = [-1, 1]) {
        translate([sx * r_disc * 0.34, r_disc * 0.24])
            scale([0.85, 1.15])
                circle(r = r_disc * 0.115, $fn = 32);
    }
    // Happy curved smile arc with rounded end caps
    smile_r = r_disc * 0.54;
    stroke  = r_disc * 0.11;
    offset(r = stroke / 2)
        intersection() {
            difference() {
                circle(r = smile_r + 0.05, $fn = 64);
                circle(r = smile_r - 0.05, $fn = 64);
            }
            translate([-r_disc, -r_disc, 0])
                square([2 * r_disc, r_disc * 0.88]);
        }
}

module smiley_coin_bead(sz = focal_size * 0.72, th = eff_thick) {
    r_d = sz / 2;
    difference() {
        chamfered_extrude_2d(th, 0.60)
            circle(r = r_d, $fn = 80);

        translate([0, 0, th - 0.65])
            linear_extrude(height = 0.90)
                smiley_face_2d(r_d);

        if (dual_sided_detail) {
            translate([0, 0, -0.25])
                linear_extrude(height = 0.75)
                    smiley_face_2d(r_d);
        }

        apply_focal_bore(th, sz * 2.2);
    }
}

// ============================================================================
// 6. ROUNDED CUBE / OPTIONAL MONOGRAM LETTER BEAD
// ============================================================================

module rounded_cube_bead(cs = cube_size, letter_str = cube_letter) {
    r_edge = min(1.4, cs * 0.12);
    difference() {
        // Smooth chamfered/rounded cube sitting flat on Z = 0..cs
        hull() {
            translate([0, 0, 0])
                linear_extrude(height = 0.05)
                    offset(r = r_edge * 0.55)
                        square([cs - 2 * r_edge, cs - 2 * r_edge], center = true);
            for (dz = [r_edge * 0.65, cs - r_edge * 0.65])
                translate([0, 0, dz])
                    linear_extrude(height = 0.05)
                        offset(r = r_edge)
                            square([cs - 2 * r_edge, cs - 2 * r_edge], center = true);
            translate([0, 0, cs - 0.05])
                linear_extrude(height = 0.05)
                    offset(r = r_edge * 0.55)
                        square([cs - 2 * r_edge, cs - 2 * r_edge], center = true);
        }

        // Vertical Z-axis through-hole (matches cube in Row 3 of reference photo!)
        translate([0, 0, -1])
            cylinder(h = cs + 2, d = hole_d, $fn = 56);
        // Top & bottom hole chamfers
        translate([0, 0, -0.05])
            cylinder(h = 0.65, d1 = hole_d + 0.9, d2 = hole_d, $fn = 56);
        translate([0, 0, cs - 0.60])
            cylinder(h = 0.65, d1 = hole_d, d2 = hole_d + 0.9, $fn = 56);

        // Optional engraved monogram letter on all 4 vertical sides when `cube_letter != ""`
        if (len(letter_str) > 0) {
            for (ang = [0, 90, 180, 270]) {
                rotate([0, 0, ang])
                    translate([0, -cs / 2 + 0.55, cs / 2])
                        rotate([90, 0, 0])
                            linear_extrude(height = 1.0, convexity = 6)
                                text(
                                    text = letter_str,
                                    size = cs * 0.54,
                                    font = cube_font,
                                    halign = "center",
                                    valign = "center"
                                );
            }
        }
    }
}

// ============================================================================
// 7. PLUMP FOCAL HEART BEAD (VERTICAL OR JAUNTY TILTED LOBE HOLE!)
// ============================================================================

module plump_heart_2d(sz) {
    lobe_r = sz * 0.275;
    lobe_x = sz * 0.215;
    lobe_y = sz * 0.155;
    tip_y  = -sz * 0.44;
    offset(r = 0.45)
        offset(delta = -0.45)
            union() {
                hull() {
                    translate([-lobe_x, lobe_y]) circle(r = lobe_r, $fn = 64);
                    translate([ lobe_x, lobe_y]) circle(r = lobe_r, $fn = 64);
                    translate([0, tip_y]) circle(r = sz * 0.055, $fn = 32);
                }
                for (sx = [-1, 1])
                    translate([sx * lobe_x, lobe_y])
                        circle(r = lobe_r, $fn = 64);
            }
}

module heart_focal_bead(sz = focal_size * 0.90, th = eff_thick, hole_dir = "") {
    difference() {
        chamfered_extrude_2d(th, 0.60)
            plump_heart_2d(sz);

        if (hole_dir == "tilted_jaunty") {
            // Passes cleanly through lower-right wall & upper-left lobe just like Heart #4 in photo!
            translate([sz * 0.04, -sz * 0.02, 0])
                horizontal_teardrop_bore(sz * 2.2, hole_d, th / 2, 34);
        } else {
            apply_focal_bore(th, sz * 2.2, hole_dir);
        }
    }
}

// ============================================================================
// 8. BOHO 3-ARCH RAINBOW FOCAL BEAD (WITH SCALLOPED CLOUD BASE!)
// ============================================================================

module boho_rainbow_silhouette_2d(sz) {
    w = sz * 0.86;
    r_arch = w / 2;
    leg_h  = sz * 0.42;
    base_y = -sz * 0.42;

    hull() {
        translate([-r_arch + 1.2, base_y + 1.2])
            circle(r = 1.2, $fn = 32);
        translate([ r_arch - 1.2, base_y + 1.2])
            circle(r = 1.2, $fn = 32);
        translate([0, base_y + 1.0 + leg_h])
            circle(r = r_arch, $fn = 80);
    }
}

module boho_rainbow_grooves_2d(sz) {
    w = sz * 0.86;
    r_outer = w / 2;
    leg_h   = sz * 0.42;
    base_y  = -sz * 0.42;
    arch_cy = base_y + 1.0 + leg_h;
    groove_w = 0.85;

    // 3 concentric U-arch rainbow grooves extending cleanly out the bottom legs (matches Row 4 photo!)
    union() {
        for (frac = [0.74, 0.50, 0.26]) {
            rg = r_outer * frac;
            difference() {
                union() {
                    translate([-rg - groove_w / 2, base_y - 2.0])
                        square([2 * rg + groove_w, leg_h + 3.0]);
                    translate([0, arch_cy])
                        circle(r = rg + groove_w / 2, $fn = 64);
                }
                if (rg - groove_w / 2 > 0.3) {
                    union() {
                        translate([-(rg - groove_w / 2), base_y - 3.0])
                            square([2 * (rg - groove_w / 2), leg_h + 4.0]);
                        translate([0, arch_cy])
                            circle(r = rg - groove_w / 2, $fn = 64);
                    }
                }
            }
        }
    }
}

module boho_rainbow_bead(sz = focal_size * 0.92, th = eff_thick) {
    difference() {
        chamfered_extrude_2d(th, 0.52)
            boho_rainbow_silhouette_2d(sz);

        // Top rainbow grooves
        translate([0, 0, th - 0.70])
            linear_extrude(height = 0.95)
                boho_rainbow_grooves_2d(sz);

        // Reverse-side rainbow grooves on Z=0
        if (dual_sided_detail) {
            translate([0, 0, -0.25])
                linear_extrude(height = 0.80)
                    boho_rainbow_grooves_2d(sz);
        }

        apply_focal_bore(th, sz * 2.2);
    }
}

// ============================================================================
// 9. CUTE PAW PRINT FOCAL BEAD (SCALLOPED BASE + RAISED PADS & TOE BEANS!)
// ============================================================================

module paw_pads_2d(sz) {
    union() {
        // Plump kidney/heart-lobed main palm pad
        hull() {
            translate([-sz * 0.12, -sz * 0.19]) circle(r = sz * 0.135, $fn = 40);
            translate([ sz * 0.12, -sz * 0.19]) circle(r = sz * 0.135, $fn = 40);
            translate([0, -sz * 0.03]) circle(r = sz * 0.145, $fn = 40);
        }
        // 4 oval toe beans fanned cleanly in an arc
        toe_specs = [
            [-sz * 0.27,  sz * 0.08,  24],
            [-sz * 0.10,  sz * 0.23,   8],
            [ sz * 0.10,  sz * 0.23,  -8],
            [ sz * 0.27,  sz * 0.08, -24]
        ];
        for (ts = toe_specs) {
            translate([ts[0], ts[1]])
                rotate([0, 0, ts[2]])
                    scale([0.78, 1.18])
                        circle(r = sz * 0.095, $fn = 36);
        }
    }
}

module paw_silhouette_2d(sz) {
    // Smooth organic scalloped outline wrapping around the main pad + 4 toes!
    offset(r = 0.50)
        offset(delta = -0.50)
            union() {
                offset(r = sz * 0.095)
                    hull()
                        paw_pads_2d(sz * 0.82);
                offset(r = sz * 0.088)
                    paw_pads_2d(sz);
            }
}

module paw_print_bead(sz = focal_size * 0.98, th = eff_thick) {
    pad_relief = 0.70;
    body_th = th - pad_relief;

    difference() {
        union() {
            chamfered_extrude_2d(body_th, 0.50)
                paw_silhouette_2d(sz);

            // Raised individually beveled toe beans & palm pad on top face!
            minkowski() {
                translate([0, 0, body_th - 0.20])
                    linear_extrude(height = pad_relief - 0.15, convexity = 8)
                        offset(delta = -0.35)
                            paw_pads_2d(sz);
                cylinder(h = 0.35, r1 = 0.35, r2 = 0, $fn = 16);
            }
        }

        // Subtle engraved paw pads on bottom Z=0 face when dual_sided_detail is enabled
        if (dual_sided_detail) {
            translate([0, 0, -0.2])
                linear_extrude(height = 0.65)
                    difference() {
                        offset(r = 0.45) paw_pads_2d(sz);
                        offset(delta = -0.35) paw_pads_2d(sz);
                    }
        }

        apply_focal_bore(body_th + pad_relief * 0.3, sz * 2.2);
    }
}

// ============================================================================
// 10. BONUS BOOKISH CRESCENT MOON FOCAL BEAD
// ============================================================================

module crescent_moon_2d(sz) {
    r_m = sz * 0.50;
    offset(r = 1.25)
        offset(delta = -0.75)
            difference() {
                circle(r = r_m, $fn = 72);
                translate([r_m * 0.62, 0])
                    circle(r = r_m * 0.72, $fn = 72);
            }
}

module crescent_moon_bead(sz = focal_size * 0.96, th = eff_thick) {
    difference() {
        chamfered_extrude_2d(th, 0.55)
            crescent_moon_2d(sz);
        // Centered cleanly inside the plump crescent spine (100% enclosed, >3mm walls!)
        translate([-sz * 0.27, 0, 0])
            apply_focal_bore(th, sz * 2.2);
    }
}

// ============================================================================
// 11–15. ROUND, FLUTED, SPIRAL, DAISY & RONDELLE SPACER BEADS
// Engineered with 48-deg self-supporting lower base transition so the underside
// prints silky-smooth on FDM with ZERO overhang scarring!
// ============================================================================

// Generates a 2D flower/fluted cross-section for Fluted, Spiral & Daisy beads
module fluted_star_2d(r_base, lobe_amp, n_lobes, sharp_grooves = false) {
    pts = [
        for (i = [0 : n_lobes * 8 - 1])
            let (
                ang = i * 360 / (n_lobes * 8),
                wave = sharp_grooves
                    ? abs(cos(ang * n_lobes / 2))
                    : (0.5 + 0.5 * cos(ang * n_lobes)),
                rad = r_base + lobe_amp * wave
            )
            [rad * cos(ang), rad * sin(ang)]
    ];
    polygon(points = pts);
}

module spacer_bead(
    style = "spacer_smooth",
    dia = spacer_diameter,
    h = spacer_height,
    ribs = spacer_rib_count,
    twist_deg = spiral_twist_deg
) {
    r_max = dia / 2;
    // Flat print-bed seating collar wide enough for rock-solid adhesion & <= 48-deg lower overhang!
    r_flat = max(hole_d / 2 + 1.5, r_max * 0.58);

    difference() {
        if (style == "spacer_smooth") {
            // Smooth spherical profile with clean self-supporting lower/upper tangent cones
            rotate_extrude($fn = 80) {
                intersection() {
                    square([r_max + 1, h]);
                    hull() {
                        square([r_flat, 0.6]);
                        translate([0, h - 0.6])
                            square([r_flat, 0.6]);
                        translate([0, h / 2])
                            scale([1.0, (h * 0.55) / r_max])
                                circle(r = r_max, $fn = 72);
                    }
                }
            }
        } else if (style == "spacer_rondelle") {
            h_ron = h * 0.78;
            rotate_extrude($fn = 80) {
                intersection() {
                    square([r_max + 2, h_ron]);
                    hull() {
                        square([r_flat, h_ron]);
                        translate([max(0.5, r_max - h_ron * 0.36), h_ron / 2])
                            circle(r = h_ron * 0.36, $fn = 56);
                    }
                }
            }
        } else if (style == "spacer_fluted") {
            // Vertical fluted melon bead: smooth barrel envelope intersected with fluted extrusion!
            intersection() {
                rotate_extrude($fn = 56) {
                    intersection() {
                        square([r_max + 2, h]);
                        hull() {
                            square([r_flat, 0.6]);
                            translate([0, h - 0.6]) square([r_flat, 0.6]);
                            translate([0, h / 2])
                                scale([1.0, (h * 0.56) / r_max])
                                    circle(r = r_max, $fn = 48);
                        }
                    }
                }
                linear_extrude(height = h, convexity = 8)
                    fluted_star_2d(r_max * 0.80, r_max * 0.30, ribs, true);
            }
        } else if (style == "spacer_spiral") {
            // Twisted helical swirl melon bead!
            intersection() {
                rotate_extrude($fn = 56) {
                    intersection() {
                        square([r_max + 2, h]);
                        hull() {
                            square([r_flat, 0.6]);
                            translate([0, h - 0.6]) square([r_flat, 0.6]);
                            translate([0, h / 2])
                                scale([1.0, (h * 0.56) / r_max])
                                    circle(r = r_max, $fn = 48);
                        }
                    }
                }
                linear_extrude(height = h, twist = twist_deg, slices = 28, convexity = 10)
                    fluted_star_2d(r_max * 0.80, r_max * 0.30, ribs, false);
            }
        } else if (style == "spacer_daisy") {
            // Deep flower-petal / cogwheel spacer bead (Row 6 #4 in photo!)
            h_cog = h * 0.82;
            intersection() {
                rotate_extrude($fn = 72) {
                    hull() {
                        square([r_flat, h_cog]);
                        translate([r_max - h_cog * 0.34, h_cog / 2])
                            circle(r = h_cog * 0.34, $fn = 48);
                    }
                }
                linear_extrude(height = h_cog, convexity = 8)
                    fluted_star_2d(r_max * 0.74, r_max * 0.26, max(10, ribs - 2), false);
            }
        }

        // Vertical Z-axis through-hole + clean top/bottom lead-in chamfers
        eff_h = (style == "spacer_rondelle") ? h * 0.78 : (style == "spacer_daisy") ? h * 0.82 : h;
        translate([0, 0, -1])
            cylinder(h = eff_h + 2, d = hole_d, $fn = 56);
        translate([0, 0, -0.05])
            cylinder(h = 0.65, d1 = hole_d + 1.0, d2 = hole_d, $fn = 56);
        translate([0, 0, eff_h - 0.60])
            cylinder(h = 0.65, d1 = hole_d, d2 = hole_d + 1.0, $fn = 56);
    }
}

// ============================================================================
// FULL 18-BEAD STUDIO ASSORTMENT PLATE (Matches Reference Photo Layout!)
// ============================================================================

module render_full_assortment_plate() {
    // Row 6 (Top, Y = +64): 2 Houses (With Chimney & Without Chimney)
    translate([-15.0, 64.0, 0]) house_focal_bead(25.0, eff_thick, true);
    translate([ 15.0, 64.0, 0]) house_focal_bead(25.0, eff_thick, false);

    // Row 5 (Y = +35): 4 Stars (Recessed Vertical, Open Cutout Vertical, Recessed Tilted, Open Cutout Tilted)
    translate([-45.0, 35.0, 0]) star_focal_bead(25.5, eff_thick, false, "vertical_y");
    translate([-15.0, 35.0, 0]) star_focal_bead(25.5, eff_thick, true,  "vertical_y");
    translate([ 15.0, 35.0, 0]) star_focal_bead(25.5, eff_thick, false, "tilted_jaunty");
    translate([ 45.0, 35.0, 0]) star_focal_bead(25.5, eff_thick, true,  "tilted_jaunty");

    // Row 4 (Y = +8): Smiley Disc, Rounded Cube, Large Vertical Heart, Small Jaunty Tilted Heart
    translate([-44.0,  8.0, 0]) smiley_coin_bead(16.5, eff_thick);
    translate([-18.0,  8.0, 0]) rounded_cube_bead(13.5, cube_letter);
    translate([ 12.0,  8.0, 0]) heart_focal_bead(22.5, eff_thick, "vertical_y");
    translate([ 40.0,  8.0, 0]) heart_focal_bead(18.5, eff_thick, "tilted_jaunty");

    // Row 3 (Y = -20): Boho 3-Arch Rainbow & 4-Toe Paw Print
    translate([-18.0, -20.0, 0]) boho_rainbow_bead(22.5, eff_thick);
    translate([ 18.0, -20.0, 0]) paw_print_bead(24.0, eff_thick);

    // Row 2 (Y = -46): 5 Large Spacer Beads (3 Smooth, 1 Subtle Spiral, 1 Deep Fluted Melon — exact 5-count!)
    translate([-42.0, -46.0, 0]) spacer_bead("spacer_smooth", 15.5, 14.0, 18, 0);
    translate([-21.0, -46.0, 0]) spacer_bead("spacer_smooth", 15.0, 13.5, 18, 0);
    translate([  0.0, -46.0, 0]) spacer_bead("spacer_smooth", 15.0, 13.5, 18, 0);
    translate([ 21.0, -46.0, 0]) spacer_bead("spacer_spiral", 15.0, 13.5, 20, 65);
    translate([ 42.0, -46.0, 0]) spacer_bead("spacer_fluted", 15.5, 13.5, 18, 0);

    // Row 1 (Bottom, Y = -68): 5 Small Spacer Beads (2 Smooth, 1 Spiral Swirl, 1 Daisy Gear, 1 Rondelle — exact 5-count!)
    translate([-36.0, -68.0, 0]) spacer_bead("spacer_smooth",   12.2, 11.0, 16, 0);
    translate([-18.0, -68.0, 0]) spacer_bead("spacer_smooth",   12.2, 11.0, 16, 0);
    translate([  0.0, -68.0, 0]) spacer_bead("spacer_spiral",   12.5, 10.8, 14, 105);
    translate([ 18.0, -68.0, 0]) spacer_bead("spacer_daisy",    12.8, 11.0, 16, 0);
    translate([ 36.0, -68.0, 0]) spacer_bead("spacer_rondelle", 12.5, 11.2, 16, 0);
}

// ============================================================================
// SINGLE / BATCH DISPATCHER
// ============================================================================

module render_single_bead() {
    if (bead_type == "house_chimney")        house_focal_bead(focal_size, eff_thick, true);
    else if (bead_type == "house_cottage")   house_focal_bead(focal_size, eff_thick, false);
    else if (bead_type == "star_recessed")   star_focal_bead(focal_size, eff_thick, false, "");
    else if (bead_type == "star_cutout")     star_focal_bead(focal_size, eff_thick, true, "");
    else if (bead_type == "smiley_coin")     smiley_coin_bead(focal_size * 0.72, eff_thick);
    else if (bead_type == "letter_cube")     rounded_cube_bead(cube_size, cube_letter);
    else if (bead_type == "heart_plump")     heart_focal_bead(focal_size * 0.92, eff_thick, "");
    else if (bead_type == "boho_rainbow")    boho_rainbow_bead(focal_size * 0.92, eff_thick);
    else if (bead_type == "paw_print")       paw_print_bead(focal_size * 0.98, eff_thick);
    else if (bead_type == "crescent_moon")   crescent_moon_bead(focal_size * 0.92, eff_thick);
    else                                     spacer_bead(bead_type, spacer_diameter, spacer_height, spacer_rib_count, spiral_twist_deg);
}

item_span = (
    bead_type == "spacer_smooth" ||
    bead_type == "spacer_fluted" ||
    bead_type == "spacer_spiral" ||
    bead_type == "spacer_daisy"  ||
    bead_type == "spacer_rondelle"
) ? spacer_diameter : (bead_type == "letter_cube") ? cube_size : focal_size * 1.08;

pitch = item_span + batch_gap;

if (bead_type == "variety_plate") {
    render_full_assortment_plate();
} else {
    for (r = [0 : batch_rows - 1]) {
        for (c = [0 : batch_cols - 1]) {
            translate([c * pitch, r * pitch, 0])
                render_single_bead();
        }
    }
}
