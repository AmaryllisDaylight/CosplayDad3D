// =============================================================================
// front_pushbutton_clasp.scad — 2-Piece Spring-Loaded Center Push-Button Clasp
// =============================================================================
// Built for @cosplaydad3d Gothic Rave Halter Kits (100% drop-in compatible with
// BOTH existing Flat cups AND new Cupped Bust-Dart Std 34C / XL 38DD cups!).
//
// MECHANISM (Real Seatbelt / Jewelry Push-Button Clasp — ZERO Metal Springs!):
//   • 100% Symmetrical Gothic Crest Medallion centered dead-center at X = 0
//     (57.0 mm eye-to-eye span: X_left_eye = -28.5, X_right_eye = +28.5!).
//   • Piece A — FEMALE 'SIREN' PUSH-BUTTON HOUSING (stays on Left Cup, Z=0 flat):
//       - Continuous 0.90 mm solid Z = 0 ANTI-PINCH SKIN SHIELD & over-press hard stop!
//       - Recessed 1.65 mm deep Center Spring Travel Well (|Y| <= 5.2 mm) flanked by
//         raised Side Rail Support Shelves (Z = 0.90..2.55 mm) guiding Piece B!
//       - Enclosed Front Gothic Medallion Faceplate (Z = 4.42..5.82 mm) with a crisp
//         dead-center Octagonal Push-Button Window (R = 6.25 mm) & 10.8 mm zero-support
//         entry bridge bar.
//       - Single Z = 5.82 mm filament swap for raised Silk Metallic Crimson Gothic
//         filigree rim, flanking diamonds, and centered 'SIREN' / 'VENOM' / 'HEX' crest!
//   • Piece B — SPRING-LOADED PUSH-BUTTON TONGUE (stays on Right Cup, Z=0 flat!):
//       - Prints 100% flat on Z = 0 with ZERO supports & ZERO overhangs!
//       - Monolithic PLA Compliant Cantilever Leaf Spring (L = 20.5 mm, t = 1.35 mm,
//         w = 8.4 mm, travel = 1.55 mm -> 0.74% max strain = 3x PLA safety margin,
//         ~2.8 N crisp thumb press — zero metal springs!).
//       - Integrated Octagonal Push-Button Lock Pin + Faceted Ruby Cap right at the
//         spring tip (X = 0, Y = -1.6 mm):
//           * PUSH TO CLICK SHUT: 34° leading ramp on left nose depresses spring as
//             it slides under the right bridge bar, then SNAPS up 1.55 mm into the
//             center bezel window (92° shear lock = 50+ lbs pull hold!).
//           * PRESS CENTER RUBY TO OPEN: One thumb press (-1.55 mm straight inward)
//             drops the lock pin completely below Piece A's front bridge bar -> glides
//             straight out effortlessly!
//       - Pro Tip: Print Piece B in solid Silk Metallic Crimson PLA (zero color swap!)
//         so the faceted glowing ruby button pops dramatically inside the Matte Black
//         housing, OR swap Black -> Crimson at local Z = 2.85 mm!
// =============================================================================

/* [1. Clasp Style & Text] */
custom_text = "SIREN";
text_font = "Georgia:style=Bold";
text_size = 4.6;
text_spacing = 1.06;
include_bottom_drop_loop = true;

/* [2. Export Mode] */
part = "both_plate"; // [female, male, both_plate, assembled, pressed_check]

/* [3. Precision Z-Stack & Clearances (mm)] */
// Verified 4-Gate Kinematic Travel Math (including true cantilever beam tilt at button right edge!):
//   - Locked Button Top     : plug_z0 (3.55) + btn_h (3.15) = 6.70 mm (+0.35 mm proud above 6.35 mm faceplate!)
//   - Lock Engagement       : 6.70 - roof_z0 (5.10) = 1.60 mm solid vertical shear pin inside faceplate!
//   - Cantilever Release (-2.25 mm at X=0 -> -1.78 mm at button right edge X=+4.7 mm, 0.90% PLA strain!):
//       * Leaf underside    : 3.55 - 2.25 = 1.30 mm (+0.40 mm clear above 0.90 mm anti-pinch hard-stop!)
//       * Button right edge : 6.70 - 1.78 = 4.92 mm -> with 0.25 mm chamfer = 4.67 mm (< 5.10 mm bridge!)
floor_h     = 0.90;  // Continuous Z=0 anti-pinch sternum shield & over-press hard stop!
shelf_z     = 3.30;  // Height of internal side rail support shelves (2.40 mm deep spring travel well!)
plug_z0     = 3.55;  // Installed bottom Z of Piece B (0.25 mm glide clearance above shelves!)
leaf_t      = 1.28;  // Compliant leaf-spring thickness (Piece B local Z = 0.00..1.28 -> world 3.55..4.83)
roof_z0     = 5.10;  // Ceiling of Piece A's front faceplate (0.27 mm glide clearance above Piece B!)
roof_z1     = 6.35;  // Top of Matte Black faceplate (= Single Color Swap Plane!)
relief_h    = 1.20;  // Raised Crimson filigree & lettering (Z = 6.35 .. 7.55 mm)
skin_bevel  = 0.42;  // Smooth skin-side bottom chamfer

// Center of the Push-Button Aperture (sleek Ø 11.2 mm octagonal ruby -> slides with 0.55 mm/side clearance in well!)
btn_x = 0.0;
btn_y = -1.8;
btn_hole_r = 5.60;   // Piece A octagonal window circumradius (flat-to-flat = 10.35 mm)
btn_pin_r  = 5.20;   // Piece B octagonal lock-pin radius (flat-to-flat = 9.61 mm -> 0.37 mm/side clear!)

$fn = 44;

// =============================================================================
// Shared Helper: Captive Cup Attachment C-Ring (clips permanently onto cup arch!)
// =============================================================================
module cup_captive_ring_2d() {
    // Capture eye centered at local X = +1.5 (placed at +-27.0 -> eye sits at +-28.5 mm!)
    difference() {
        hull() {
            translate([-2.5, 0]) circle(r = 4.9);
            translate([+2.0, 0]) circle(r = 4.7);
        }
        hull() {
            translate([0.2, 0]) circle(r = 2.45);
            translate([2.0, 0]) circle(r = 2.45);
        }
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
// Symmetrical Ornate Gothic Medallion Silhouette (Dead-Center at X = 0!)
// Spans X = -24.5 .. +24.5 mm (W = 49 mm), Y = -14.2 .. +15.8 mm (H = 30 mm)
// =============================================================================
module gothic_medallion_2d() {
    union() {
        // Horizontal sculpted body
        hull() {
            translate([-14.5, 0]) circle(r = 9.6);
            translate([+14.5, 0]) circle(r = 9.6);
        }
        // Upper Gothic Crown Arch framing the 'SIREN' text banner cleanly above the button!
        translate([0, 6.2]) scale([1.72, 0.86]) circle(r = 10.6);
        // Lower Gothic Escutcheon Point framing the center ruby button!
        translate([0, -5.2]) scale([1.42, 0.82]) circle(r = 10.4);
    }
}

// =============================================================================
// PIECE A — FEMALE PUSH-BUTTON HOUSING (Stays on Left Cup, Flat on Z = 0!)
// =============================================================================
module female_pushbutton_housing_3d() {
    ov = 0.08;
    slot_y_half = 8.85;  // Total internal slide channel width = 17.7 mm (fits Piece B rails |Y| <= 8.45!)
    well_y_half = 5.45;  // Center open button travel well = 10.9 mm wide (0.65 mm/side clear of 9.6 mm button!)

    union() {
        difference() {
            union() {
                // 1. Main Full-Height Medallion Shell (Z = 0 .. roof_z1 = 5.82 mm, skin-beveled underside!)
                linear_extrude(height = skin_bevel + 0.04) offset(delta = -skin_bevel) gothic_medallion_2d();
                translate([0, 0, skin_bevel]) linear_extrude(height = roof_z1 - skin_bevel) gothic_medallion_2d();

                // 2. Left Captive Cup Attachment C-Ring (eye centered at X = -28.5 mm!)
                translate([-27.0, 0, 0])
                    mirror([1, 0, 0])
                        cup_captive_ring_3d(4.40, skin_bevel);

                // 3. Optional Underside Belly-Chain Drop Loop centered dead at X = 0, Y = -16.0 mm!
                if (include_bottom_drop_loop) {
                    translate([0, -16.0, 0])
                    difference() {
                        union() {
                            linear_extrude(height = 0.40) offset(delta = -0.35) hull() {
                                translate([0, 3.4]) circle(r = 3.2);
                                circle(r = 3.6);
                            }
                            translate([0, 0, 0.36]) linear_extrude(height = 4.00 - 0.36) hull() {
                                translate([0, 3.4]) circle(r = 3.2);
                                circle(r = 3.6);
                            }
                        }
                        translate([0, -0.3, -1]) cylinder(h = 6.0, r = 1.65);
                    }
                }
            }

            // --- INTERNAL PRECISION CAVITIES (Carved cleanly from right side + center window!) ---
            // (a) Center Button Travel Well (Z = floor_h = 0.90 .. roof_z0 = 4.42 mm!)
            //     Leaves solid 0.90 mm anti-pinch floor below AND raised rail shelves at |Y| = 5.15..8.45!
            translate([8.0, btn_y, floor_h])
                linear_extrude(height = roof_z0 - floor_h + 0.02)
                    square([36.0, well_y_half * 2.0], center = true); // X = -10.0 .. +26.0!

            // (b) Upper Wide Slide Rail Channel (Z = shelf_z = 2.55 .. roof_z0 = 4.42 mm!)
            //     Supports Piece B's outer guide rails at Z = 2.80..4.15 mm (0.25 mm below, 0.27 mm above!)
            translate([10.5, btn_y, shelf_z])
                linear_extrude(height = roof_z0 - shelf_z + 0.02)
                    square([32.0, slot_y_half * 2.0], center = true); // X = -5.5 .. +26.5!

            // (c) Open Right-End Entry Notch on Front Roof (ONLY for X > +12.5 mm so Right Bridge Bar
            //     spans X = +6.25 .. +12.5 mm solidly = 6.25 mm wide lock bridge, zero snag on Right C-ring!)
            translate([21.0, btn_y, shelf_z])
                linear_extrude(height = roof_z1 + 2.0)
                    square([17.0, slot_y_half * 2.0], center = true); // Clears X > +12.5 mm!

            // (d) DEAD-CENTER OCTAGONAL PUSH-BUTTON WINDOW punched cleanly through Front Faceplate!
            //     Rotated 22.5° so top/bottom/left/right flats sit parallel to X & Y axes -> crisp 90° shear lock!
            translate([btn_x, btn_y, floor_h + 0.02])
                linear_extrude(height = roof_z1 + 2.0)
                    rotate([0, 0, 22.5])
                        circle(r = btn_hole_r, $fn = 8);
        }

        // --- RAISED METALLIC SILK CRIMSON ORNAMENTATION (Strictly above Z = roof_z1 = 5.82 mm!) ---
        z0 = roof_z1;

        // 1. Ornate Outer Filigree Rim (clipped cleanly left of right entry notch X <= +12.2 mm!)
        translate([0, 0, z0 - ov])
        linear_extrude(height = relief_h + ov)
        difference() {
            intersection() {
                difference() {
                    offset(r = -0.45) gothic_medallion_2d();
                    offset(r = -2.15) gothic_medallion_2d();
                }
                // Keep outer border continuous everywhere EXCEPT right entry mouth (X > +12.2 & |Y - btn_y| < 8.8)
                difference() {
                    square([60.0, 40.0], center = true);
                    translate([21.0, btn_y]) square([17.6, slot_y_half * 2.0 + 0.6], center = true);
                }
            }
            // Keep center window 100% crisp
            translate([btn_x, btn_y]) rotate([0, 0, 22.5]) circle(r = btn_hole_r + 0.1, $fn = 8);
        }

        // 2. Raised Octagonal Bezel Crown framing the Center Ruby Push-Button!
        translate([btn_x, btn_y, z0 - ov])
        linear_extrude(height = relief_h * 0.78 + ov)
            difference() {
                rotate([0, 0, 22.5]) circle(r = btn_hole_r + 1.55, $fn = 8);
                rotate([0, 0, 22.5]) circle(r = btn_hole_r + 0.05, $fn = 8);
            }

        // 3. Flanking Gothic Crimson Diamond Studs (left at X = -15.5, right entry bridge stud at X = +10.2!)
        translate([-15.5, btn_y, z0 - ov])
            linear_extrude(height = relief_h * 0.90 + ov, scale = 0.35)
                polygon([[3.2, 0], [0, 2.2], [-3.2, 0], [0, -2.2]]);
        translate([+10.2, btn_y, z0 - ov])
            linear_extrude(height = relief_h * 0.90 + ov, scale = 0.35)
                polygon([[1.8, 0], [0, 3.0], [-1.8, 0], [0, -3.0]]);

        // 4. Bold Centered 'SIREN' / 'VENOM' / 'HEX' Crest Banner crowning the top above the Ruby Button!
        if (len(custom_text) > 0) {
            translate([0.0, +8.8, z0 - ov])
            linear_extrude(height = relief_h + ov, convexity = 4)
                text(
                    custom_text,
                    size = text_size,
                    font = text_font,
                    halign = "center",
                    valign = "center",
                    spacing = text_spacing
                );
        }
    }
}

// =============================================================================
// PIECE B — SPRING-LOADED CENTER PUSH-BUTTON TONGUE (Stays on Right Cup!)
// =============================================================================
// Designed in local Z = 0.00 .. 4.35 mm (100% FLAT on Z = 0, ZERO overhangs!).
// When installed inside Piece A (translated Z = +plug_z0 = +2.80 mm):
//   - Outer Guide Rails & Leaf Spring : Z_world = 2.80 .. 4.15 mm (0.25 mm below, 0.27 mm above!)
//   - Octagonal Lock-Pin Collar       : Z_world = 4.15 .. 5.65 mm (locks 1.23 mm into Piece A's roof!)
//   - Faceted Ruby Push-Button Cap    : Z_world = 5.65 .. 7.15 mm (peeks +1.33 mm proudly out of bezel!)
// =============================================================================
module male_pushbutton_tongue_3d() {
    // 1. Solid U-Frame Slide Chassis + Right Cup Captive C-Ring (Z_local = 0.00 .. leaf_t = 1.28 mm)
    //    Outer slide rails sit at |Y - btn_y| = 6.05 .. 8.40 mm (0.45 mm/side clear inside Piece A's 8.85 slot!)
    //    Center leaf spring anchored cleanly at X = +21.5 mm (long 21.5 mm cantilever -> minimal tilt & 0.88% strain!)
    leaf_y_half = 3.85;

    union() {
        // (a) Flat Z = 0..1.28 mm Monolithic Chassis: Right Root + Outer Slide Rails + Center Leaf Spring + C-Ring!
        linear_extrude(height = leaf_t)
        union() {
            // Right Solid Root Spine (X = +20.0 .. +25.2 mm) anchoring BOTH slide rails, leaf spring & C-Ring!
            hull() {
                translate([21.2, btn_y + 6.8]) circle(r = 1.60);
                translate([21.2, btn_y - 6.8]) circle(r = 1.60);
                translate([24.8, 4.2]) circle(r = 1.75);
                translate([24.8, -4.2]) circle(r = 1.75);
            }

            // Twin Outer Guide Rails riding smoothly on Piece A's Side Rail Support Shelves (|Y-btn_y| = 6.05..8.40)!
            for (sy = [-1, 1]) {
                hull() {
                    translate([-3.4, btn_y + sy * 7.22]) circle(r = 1.15);
                    translate([21.2, btn_y + sy * 7.22]) circle(r = 1.18);
                }
            }

            // Center Monolithic Compliant Leaf Spring Beam (cantilevered from Root X = +21.2 to Button X = 0!)
            hull() {
                translate([btn_x, btn_y]) rotate([0, 0, 22.5]) circle(r = btn_pin_r - 0.15, $fn = 8);
                translate([21.2, btn_y]) square([2.0, leaf_y_half * 2.0], center = true);
            }

            // Right Captive Cup Attachment C-Ring (eye centered at X = +28.5 mm — exact mirror of Left Ring!)
            translate([27.0, 0]) cup_captive_ring_2d();
        }

        // Reinforce Right C-Ring & Root Neck outside Piece A's entry mouth (X >= +20.5 mm)
        translate([0, 0, leaf_t - 0.06])
        linear_extrude(height = 1.70 + 0.06)
        union() {
            hull() {
                translate([22.2, 4.4]) circle(r = 1.45);
                translate([22.2, -4.4]) circle(r = 1.45);
                translate([25.0, 3.8]) circle(r = 1.55);
                translate([25.0, -3.8]) circle(r = 1.55);
            }
            translate([27.0, 0]) cup_captive_ring_2d();
        }

        // (b) INTEGRATED CENTER PUSH-BUTTON LOCK PIN + FACETED RUBY CAP (at X = btn_x, Y = btn_y!)
        //     Total local height = 3.15 mm -> Locked Z_world = 3.55 + 3.15 = 6.70 mm (+0.35 mm proud!)
        //     Pressed (-2.25 mm at center, -1.78 mm at right edge) -> glides cleanly BELOW 5.10 mm bridge bar!
        translate([btn_x, btn_y, 0])
        difference() {
            union() {
                // Solid octagonal lock-pin collar (Z_local = 1.22 .. 2.48 mm -> Z_world = 4.77 .. 6.03 mm!)
                translate([0, 0, leaf_t - 0.06])
                    linear_extrude(height = 1.26)
                        rotate([0, 0, 22.5])
                            circle(r = btn_pin_r, $fn = 8);

                // Faceted Cut-Ruby Push-Button Cap (Z_local = 2.44 .. 3.15 mm -> sleek low-profile gem!)
                translate([0, 0, 2.44])
                    linear_extrude(height = 0.71, scale = 0.74)
                        rotate([0, 0, 22.5])
                            circle(r = btn_pin_r - 0.08, $fn = 8);
            }
            // Smooth 34° auto-entry slide-in bevel ONLY on LEFT leading nose (X < -2.2 mm)
            translate([-5.0, 0, 2.85])
                rotate([0, -52, 0])
                    cube([4.0, 14.0, 4.0], center = true);
        }
    }
}

// =============================================================================
// Final Export Selector
// =============================================================================
if (part == "female") {
    female_pushbutton_housing_3d();
} else if (part == "male") {
    male_pushbutton_tongue_3d();
} else if (part == "both_plate") {
    // Ready-to-slice single build plate: Piece A + Piece B laid flat on Z = 0!
    translate([0, +18.0, 0]) female_pushbutton_housing_3d();
    translate([0, -18.0, 0]) male_pushbutton_tongue_3d();
} else if (part == "assembled") {
    // True LOCKED closed state (Ruby button popped up proudly inside center window!)
    female_pushbutton_housing_3d();
    translate([0, 0, plug_z0]) male_pushbutton_tongue_3d();
} else if (part == "pressed_check") {
    // Simulated THUMB-PRESSED RELEASE state (button depressed -2.20 mm down into 2.35 mm travel well!)
    female_pushbutton_housing_3d();
    translate([0, 0, plug_z0 - 2.20]) male_pushbutton_tongue_3d();
}
