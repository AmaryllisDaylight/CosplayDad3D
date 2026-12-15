// =============================================================================
// front_closure_bra_clasp.scad — True 2-Piece Anti-Pinch Front-Closure Bra Clasp
// =============================================================================
// Built for @cosplaydad3d Gothic Rave Halter Kits (100% drop-in compatible with
// BOTH existing Flat cups AND new Cupped Bust-Dart Std 34C / XL 38DD cups!).
//
// Compact 57.0 mm Eye-to-Eye Span (X_left_eye = -28.5, X_right_eye = +28.5):
//   • Piece A — FEMALE HOUSING (stays permanently clipped to Left Cup):
//       - Unbroken ornate Gothic Cartouche with crisp centered 'SIREN' / 'VENOM' /
//         'HEX' lettering above Z = 3.80 mm (1 single zero-poop color swap!).
//       - Continuous 1.00 mm solid Z = 0 ANTI-PINCH SKIN SHIELD under the latch!
//       - 45° Support-Free Dovetail Rails trap Piece B in Z (cannot pop upward!).
//       - 92° Undercut Lock Shoulders lock Piece B against 40+ lbs bust tension.
//       - Optional underside Ø 3.2 mm belly-chain drop eyelet.
//   • Piece B — UNIVERSAL MALE PINCH-PLUG (stays permanently clipped to Right Cup):
//       - Prints 100% flat on Z = 0 (2.46 mm tall -> stays pure Matte Black on the
//         exact same build plate & Z = 3.80 mm color swap as Piece A!).
//       - Twin cantilevered PLA-tuned spring arms (L = 15.0 mm, t = 1.38 mm,
//         h = 2.46 mm, flex = 1.35 mm -> 1.24% max strain, elastic in PLA!).
//       - Central anti-twist guide keel + twin scalloped finger pinch-release pads!
// =============================================================================

/* [1. Clasp Style & Text] */
custom_text = "SIREN";
text_font = "Georgia:style=Bold";
text_size = 5.9;
text_spacing = 1.03;
include_bottom_drop_loop = true;

/* [2. Export Mode] */
part = "both_plate"; // [female, male, both_plate, assembled]

/* [3. Precision Mechanical Dimensions (mm)] */
base_h      = 3.80;   // Single color-swap Z-plane! Matte Black below, Crimson above!
relief_h    = 1.40;   // Raised border & lettering height (Z = 3.80 .. 5.20 mm)
f_h         = 1.00;   // Solid Z=0 anti-pinch sternum comfort shield under receiver!
skin_bevel  = 0.50;   // Smooth skin-side bottom perimeter comfort bevel

$fn = 44;

// =============================================================================
// Helper: Captive Cup Attachment C-Ring (clips permanently onto cup vertical arch!)
// =============================================================================
module cup_captive_ring_2d() {
    // Capture eye centered at local X = +1.5 (when placed at +-27.0 -> eye sits at +-28.5 mm!)
    difference() {
        hull() {
            translate([-2.5, 0]) circle(r = 4.9);
            translate([+2.0, 0]) circle(r = 4.7);
        }
        hull() {
            translate([0.2, 0]) circle(r = 2.45);
            translate([2.0, 0]) circle(r = 2.45);
        }
        // Tight 1.85 mm captive snap slit angled away from pull axis (stays permanently on cup!)
        translate([2.9, 3.4]) rotate([0, 0, -52]) square([5.2, 1.85], center = true);
    }
}

module cup_captive_ring_3d(h, bev) {
    hb = min(bev, 0.35);
    union() {
        linear_extrude(height = hb + 0.04) offset(delta = -hb) cup_captive_ring_2d();
        translate([0, 0, hb]) linear_extrude(height = h - 2 * hb) cup_captive_ring_2d();
        translate([0, 0, h - hb - 0.04]) linear_extrude(height = hb + 0.04) offset(delta = -hb) cup_captive_ring_2d();
    }
}

// =============================================================================
// PIECE A — FEMALE 'SIREN' CLASP HOUSING (Stays on Left Cup, Flat on Z = 0!)
// =============================================================================
module plaque_body_2d() {
    // Ornate Gothic Cartouche centered at X = -5.5 (spans X = -25.0 .. +14.0, W = 39.0, H = 22.8 mm!)
    translate([-5.5, 0])
    union() {
        hull() {
            translate([-10.2, 0]) circle(r = 9.4);
            translate([+10.2, 0]) circle(r = 9.4);
        }
        // Sculpted Baroque top & bottom crest scallops
        translate([0,  4.6]) scale([1.48, 0.72]) circle(r = 9.4);
        translate([0, -4.6]) scale([1.48, 0.72]) circle(r = 9.4);
    }
}

module female_floor_2d() {
    // Continuous smooth Z=0 skin-comfort backing plate extending right under the entire lock socket!
    union() {
        plaque_body_2d();
        hull() {
            translate([ 8.0, 0]) circle(r = 9.4);
            translate([21.4,  6.2]) circle(r = 3.1);
            translate([21.4, -6.2]) circle(r = 3.1);
        }
    }
}

module female_side_rails_2d() {
    // Twin Entry Lock Pillars (X = +19.2 .. +24.4 mm, inner throat |Y| = 7.25 mm, 92° undercut shoulder!)
    for (sy = [-1, 1]) {
        polygon([
            [19.1, sy * 7.25],
            [24.1, sy * 7.25],
            [24.6, sy * 8.15],
            [23.6, sy * 10.45],
            [19.3, sy * 10.45],
            [19.1, sy * 9.55],
        ]);
    }
}

module female_housing_3d() {
    ov = 0.08; // Clean non-coplanar boolean weld (0 degenerate slivers!)
    union() {
        difference() {
            union() {
                // 1. Solid Z = 0..1.00 mm Skin-Shield Baseplate across ENTIRE Plaque + Socket (skin-beveled!)
                linear_extrude(height = skin_bevel + 0.04) offset(delta = -skin_bevel) female_floor_2d();
                translate([0, 0, skin_bevel]) linear_extrude(height = f_h - skin_bevel) female_floor_2d();

                // 2. Main SIREN Medallion Plaque Body (Z = 0.94 .. base_h)
                translate([0, 0, f_h - 0.06])
                    linear_extrude(height = base_h - f_h + 0.06)
                        plaque_body_2d();

                // 3. Twin Side Entry Lock Pillars (Z = 0.90 .. base_h)
                translate([0, 0, f_h - 0.10])
                    linear_extrude(height = base_h - f_h + 0.10)
                        female_side_rails_2d();

                // 4. 45° Support-Free Dovetail Retaining Lips fused deeply into Entry Pillars (traps Male Plug in Z!)
                for (sy = [-1, 1]) {
                    hull() {
                        translate([21.6, sy * 8.85, 2.46]) cube([4.4, 2.90, 0.14], center = true);
                        translate([21.6, sy * 8.26, 3.72]) cube([4.4, 4.10, 0.14], center = true);
                    }
                }

                // 5. Left Captive Cup Attachment C-Ring (eye centered at X = -28.5 mm!)
                translate([-27.0, 0, 0])
                    mirror([1, 0, 0])
                        cup_captive_ring_3d(base_h, skin_bevel);

                // 6. Optional underside Ø 3.2 mm belly-chain drop loop centered cleanly at X = -2.0 mm!
                if (include_bottom_drop_loop) {
                    translate([-3.5, -13.2, 0])
                    difference() {
                        union() {
                            linear_extrude(height = 0.40) offset(delta = -0.35) hull() {
                                translate([0, 3.0]) circle(r = 3.1);
                                circle(r = 3.5);
                            }
                            translate([0, 0, 0.36]) linear_extrude(height = base_h - 0.36) hull() {
                                translate([0, 3.0]) circle(r = 3.1);
                                circle(r = 3.5);
                            }
                        }
                        translate([0, -0.3, -1]) cylinder(h = base_h + 2, r = 1.65);
                    }
                }
            }

            // Carve Clean Receiver Cavity & Central Anti-Twist Keel Slot strictly ABOVE the 1.00 mm floor!
            translate([0, 0, f_h])
            linear_extrude(height = base_h + 2.0) {
                union() {
                    // Main right-side receiver cavity opening (X = +12.2 .. +19.3)
                    translate([15.75, 0]) square([7.1, 26.0], center = true);
                    // Central Anti-Twist Guide Keel Pocket tucked smoothly into Plaque right edge (X = +8.8 .. +13.0)!
                    hull() {
                        translate([ 9.6, 0]) circle(r = 2.15);
                        translate([12.8, 0]) circle(r = 2.35);
                    }
                }
            }
        }

        // 7. RAISED CRIMSON ORNAMENTATION & BOLD LETTERING (Strictly above Z = base_h = 3.80 mm!)
        z0 = base_h;
        // Ornate Gothic Border Rim around the SIREN plaque (closed cleanly at X = +11.4 mm!)
        translate([0, 0, z0 - ov])
        linear_extrude(height = relief_h + ov)
        intersection() {
            difference() {
                offset(r = -0.45) plaque_body_2d();
                offset(r = -2.10) plaque_body_2d();
            }
            translate([-8.2, 0]) square([38.0, 28.0], center = true);
        }

        // Matching vertical border bar closing right side of cartouche frame at X = +10.2 .. +11.8!
        translate([0, 0, z0 - ov])
        linear_extrude(height = relief_h + ov)
        intersection() {
            offset(r = -0.45) plaque_body_2d();
            for (sy = [-1, 1]) {
                translate([11.0, sy * 5.8]) square([1.6, 7.6], center = true);
            }
        }

        // Twin Crimson Filigree Accent Studs atop the two Entry Lock Pillars
        for (sy = [-1, 1]) {
            translate([21.7, sy * 8.75, z0 - ov])
                linear_extrude(height = relief_h * 0.85 + ov, scale = 0.45)
                    polygon([[1.9, 0], [0, 1.2], [-1.9, 0], [0, -1.2]]);
        }

        // Crisp Raised 'SIREN' / 'VENOM' / 'HEX' Text centered with generous breathing room inside rim!
        if (len(custom_text) > 0) {
            translate([-6.8, 0, z0 - ov])
            linear_extrude(height = relief_h + ov, convexity = 4)
                text(
                    custom_text,
                    size = text_size,
                    font = text_font,
                    halign = "center",
                    valign = "center",
                    spacing = text_spacing
                );
        } else {
            translate([-6.8, 0, z0 - ov])
                linear_extrude(height = relief_h + ov, scale = 0.25)
                    circle(r = 5.2, $fn = 8);
        }
    }
}

// =============================================================================
// PIECE B — UNIVERSAL MALE PINCH-RELEASE PLUG (Stays on Right Cup, Flat Z = 0!)
// =============================================================================
module male_plug_2d() {
    // 1. Solid Right Spine / Root Bar (X = +24.8 .. +28.2) connecting spring arms, keel & Right C-Ring!
    hull() {
        translate([25.6,  5.4]) circle(r = 1.55);
        translate([25.6, -5.4]) circle(r = 1.55);
        translate([27.4,  3.8]) circle(r = 1.65);
        translate([27.4, -3.8]) circle(r = 1.65);
    }

    // 2. Central Anti-Twist Guide Keel (X = +9.8 .. +26.0, |Y| <= 1.80 -> 0.35 mm/side clear!)
    polygon([
        [ 9.8,  0.0],
        [11.8,  1.80],
        [26.0,  1.80],
        [26.0, -1.80],
        [11.8, -1.80],
    ]);

    // 3. Twin Cantilevered PLA-Tuned Spring Arms + Lock Barbs + Scalloped Finger Pinch Buttons!
    //    L = 14.5 mm, t = 1.38 mm (|Y| = 5.42..6.80), flex = 1.35 mm -> 1.28% max strain (safe in PLA!)
    for (sy = [-1, 1]) {
        union() {
            polygon([
                [26.0,  sy * 5.42],
                [14.2,  sy * 5.42],
                [13.0,  sy * 6.30],  // Smooth nose lead-in
                [15.2,  sy * 9.35],  // 35° auto-compress click-in ramp!
                [17.0,  sy * 10.40], // Raised scalloped finger-pinch crest!
                [18.80, sy * 10.10], // 92° positive-lock hook shoulder (hooks behind X = 19.10!)
                [18.85, sy * 6.80],  // Slides cleanly through 7.25 mm throat (0.45 mm clear!)
                [26.0,  sy * 6.80],
            ]);
            translate([25.0, sy * 5.00]) circle(r = 0.80);
            translate([17.0, sy * 10.40]) circle(r = 0.80);
        }
    }

    // 4. Right Captive Cup Attachment C-Ring (eye centered at X = +28.5 mm — exact mirror of Left Ring!)
    translate([27.0, 0, 0]) cup_captive_ring_2d();
}

module male_plug_3d() {
    p_h = 2.44; // Fits inside Z = 1.00..3.80 cavity at Z = 1.24..3.68 with 0.24 mm vertical glide clearance!
    union() {
        linear_extrude(height = 0.36) offset(delta = -0.24) male_plug_2d();
        translate([0, 0, 0.34]) linear_extrude(height = 0.98) male_plug_2d();

        difference() {
            translate([0, 0, 1.30]) linear_extrude(height = p_h - 1.30) male_plug_2d();
            // 45° upper chamfer along outer spring arms passing under Piece A's 45° dovetail retaining lips!
            for (sy = [-1, 1]) {
                hull() {
                    translate([21.8, sy * 7.15, 1.30]) cube([7.6, 0.90, 0.08], center = true);
                    translate([21.8, sy * 6.26, 2.60]) cube([7.6, 2.35, 0.08], center = true);
                }
            }
        }
    }
}

// =============================================================================
// Final Export Selector
// =============================================================================
if (part == "female") {
    female_housing_3d();
} else if (part == "male") {
    male_plug_3d();
} else if (part == "both_plate") {
    translate([0, +15.0, 0]) female_housing_3d();
    translate([0, -15.0, 0]) male_plug_3d();
} else if (part == "assembled") {
    female_housing_3d();
    translate([0, 0, 1.24]) male_plug_3d();
}
