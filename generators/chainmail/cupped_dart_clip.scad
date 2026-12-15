// =============================================================================
// cupped_dart_clip.scad — Printable Flat-Lying Gothic Snap-Lock Bust-Dart Clip
// =============================================================================
// Connects the two opposing Vertical Dart Arches along the bottom-center bust
// dart of our Cupped Triangle Halter Cups in 3 seconds with ZERO metal hardware!
//
// How it locks:
//   - Left End  : Captive C-Hook (open 1.85 mm side mouth slips onto Left Arch)
//   - Right End : Quick-Snap J-Hook with Retention Nub (clicks onto Right Arch!)
//   - Center    : Sleek Gothic Diamond Bar (smooth 0.50 mm skin bevel + underside
//                 Ø 3.0 mm eyelet for hanging a crimson ruby teardrop charm!)
//   - Manifold  : Genus = 1 (strictly 1 closed drop eyelet; both C & J mouths open!)
// =============================================================================

$fn = 48;

hub_c2c = 27.0;          // 27.0 = Standard Fit | 23.0 = Deep Push-Up
clip_thick = 3.20;       // Fits smoothly inside the 4.40 mm vertical dart arch window!
clip_height = 8.40;      // Sleek low-profile Gothic bar width
include_drop_eye = true; // Underside Ø 3.0 mm eyelet for center ruby teardrop charm!

arch_span = hub_c2c - 15.0;  // Distance between opposing vertical dart arch centers!
half_span = arch_span / 2.0;
pin_r = 1.85;                // Clear capture radius around 2.2 mm vertical arch bar (3.7 mm eye)
hook_outer = 4.10;

module clip_2d_profile() {
    difference() {
        union() {
            // Sleek Gothic diamond center spine
            hull() {
                translate([-(half_span + 0.5), 0]) circle(r = 2.9);
                translate([0,  clip_height * 0.48]) circle(r = 1.5);
                translate([0, -clip_height * 0.48]) circle(r = 1.5);
                translate([+(half_span + 0.5), 0]) circle(r = 2.9);
            }
            // Left & Right hook outer rings
            translate([-half_span, 0]) circle(r = hook_outer);
            translate([+half_span, 0]) circle(r = hook_outer);

            // Optional underside drop eyelet tab (stays strictly centered at X=0!)
            if (include_drop_eye) {
                hull() {
                    translate([0, -clip_height * 0.30]) circle(r = 2.4);
                    translate([0, -(clip_height * 0.5 + 3.4)]) circle(r = 3.0);
                }
            }
        }

        // Left C-Hook capture eye + generous outer-breaking side entry mouth (breaks cleanly out to -X / -Y!)
        translate([-half_span, 0]) {
            circle(r = pin_r);
            rotate([0, 0, -145]) translate([hook_outer * 0.75, 0]) square([hook_outer * 1.8, 1.95], center = true);
        }

        // Right Quick-Snap J-Hook capture eye + outer-breaking snap-entry throat (breaks cleanly out to +X / -Y!)
        translate([+half_span, 0]) {
            circle(r = pin_r);
            rotate([0, 0, -42]) translate([hook_outer * 0.75, 0]) square([hook_outer * 1.8, 2.25], center = true);
        }

        // Underside jewel jump-ring hole (Ø 3.0 mm -> ONLY closed loop -> Genus = 1!)
        if (include_drop_eye) {
            translate([0, -(clip_height * 0.5 + 3.4)]) circle(r = 1.50);
        }
    }

    // Retention bump hulled directly into Right J-hook outer lip (single watertight island!)
    hull() {
        translate([+half_span + 2.65, -1.65]) circle(r = 0.62);
        translate([+half_span + 3.35, -0.55]) circle(r = 0.68);
    }
}

module gothic_dart_clip() {
    union() {
        // Clean 3-layer skin-beveled extrusion (NO hull across concave hooks -> preserves open mouths!)
        linear_extrude(height = 0.45) offset(delta = -0.30) clip_2d_profile();
        translate([0, 0, 0.40]) linear_extrude(height = clip_thick - 0.80) clip_2d_profile();
        translate([0, 0, clip_thick - 0.45]) linear_extrude(height = 0.45) offset(delta = -0.30) clip_2d_profile();

        // Raised crimson Gothic diamond jewel crest (Z = 3.20 .. 4.65 mm)
        translate([0, 0, clip_thick - 0.05])
            linear_extrude(height = 1.45, scale = 0.42)
                polygon([[0, 2.8], [2.4, 0], [0, -2.8], [-2.4, 0]]);
    }
}

gothic_dart_clip();
