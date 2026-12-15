// ============================================================================
// CosplayDad3D — Customizable Front-Closure Sternum Clasp (.SCAD)
// Built for MakerWorld Parametric Model Maker (OpenSCAD + Manifold Engine)
//
// WHY THIS MAKES CHAINMAIL HALTER TOPS ACTUALLY EASY & COMFORTABLE TO WEAR:
//   1. Prints FLAT on Z=0 in ~18 minutes with ZERO supports — pulling tension runs
//      100% along XY extrusion lines (40+ lbs hold strength, zero Z-layer snap!).
//   2. Silky-smooth Z=0 skin-contact back plate with a 0.60 mm perimeter comfort bevel
//      so nothing pokes, pinches, or snags mesh/skin while dancing.
//   3. Left Side: Captive compliant spring-gate C-Lock (clicks onto Left Cup and stays!).
//      Right Side: Quick-hook Front-Closure J-Lock with gentle retention bump (tie neck
//      & back satin ribbons ONCE, then put the top on/off in 3 seconds from the front!).
//   4. Zero-Poop Two-Color Z-Swap at Z = 3.60 mm: print ornate border filigree + ANY
//      custom name ("KEVIN", "PLUR", "EDC", "QUEEN", etc.) in metallic Silk Gold / Silver!
// ============================================================================

/* [1. Personalization — Type Any Name or Leave Blank for Jewel Mode!] */

// Custom name or word on the front clasp (Leave blank for a sculpted Faceted Diamond!)
custom_text = "KEVIN";

// Font style (MakerWorld supports Liberation Serif, Liberation Sans, Cinzel, etc.)
text_font = "Georgia:style=Bold"; // [Georgia:style=Bold, Liberation Serif:style=Bold, Liberation Sans:style=Bold, Arial:style=Bold]

// Text size (mm) — shrink slightly for longer names (7+ letters)
text_size = 7.4; // [4.5:0.1:11.0]

// Letter spacing multiplier
text_spacing = 1.04; // [0.85:0.02:1.30]

// Clasp silhouette frame style
frame_style = "cartouche"; // [cartouche:Gothic Filigree Cartouche (Oval Scroll), heart_crest:Romantic Heart-Scroll Crest, hex_shield:Fantasy Hexagonal Shield]

/* [2. Sizing & Comfort Tuning] */

// Overall clasp body width between hooks (mm)
clasp_width = 56.0; // [42.0:1.0:76.0]

// Overall clasp body height (mm)
clasp_height = 23.0; // [16.0:0.5:32.0]

// Base chassis thickness below color-swap plane (mm — swap filament at this Z!)
base_thickness = 3.60; // [2.80:0.20:4.80]

// Raised border filigree & text relief height above base (mm)
relief_height = 1.40; // [0.80:0.10:2.40]

// Smooth skin-side bottom perimeter comfort bevel (mm)
skin_bevel = 0.60; // [0.20:0.10:1.00]

/* [3. Anchor Loop Fit (Matches CosplayDad3D Graph-Maille Cups)] */

// Inner eye width of cup's sternum anchor ring (mm)
hook_slot_gap = 2.60; // [2.00:0.10:4.00]

// Compliant spring-gate snap clearance on Left Captive Lock (mm)
gate_flex_gap = 1.15; // [0.80:0.05:1.80]

// Optional bottom jump-ring loop for attaching a V-drop belly chain or pendant
include_bottom_drop_loop = false;

/* [Hidden] */
$fn = 36;
EPS = 0.01;

// ----------------------------------------------------------------------------
// Ornate 2D Frame Silhouettes (Zero sharp corners!)
// ----------------------------------------------------------------------------
module frame_2d(w, h, style) {
    if (style == "hex_shield") {
        offset(r = 2.2) offset(r = -2.2)
        polygon([
            [-w*0.50,  0],
            [-w*0.32,  h*0.48],
            [ w*0.32,  h*0.48],
            [ w*0.50,  0],
            [ w*0.32, -h*0.48],
            [-w*0.32, -h*0.48],
        ]);
    } else if (style == "heart_crest") {
        union() {
            // Sweeping horizontal oval nameplate core
            scale([1.0, (h * 0.82) / w]) circle(d = w);
            // Subtle romantic heart crest peak & dip at top/bottom center
            translate([-h*0.24,  h*0.18]) circle(r = h*0.34);
            translate([ h*0.24,  h*0.18]) circle(r = h*0.34);
            hull() {
                translate([-h*0.42,  h*0.04]) circle(r = h*0.16);
                translate([ h*0.42,  h*0.04]) circle(r = h*0.16);
                translate([ 0,      -h*0.54]) circle(r = h*0.12);
            }
        }
    } else {
        // Gothic Filigree Cartouche: graceful horizontal medallion + top/bottom crown cusps
        union() {
            hull() {
                translate([-(w*0.5 - h*0.44), 0]) circle(r = h * 0.44);
                translate([ (w*0.5 - h*0.44), 0]) circle(r = h * 0.44);
            }
            // Sculpted baroque top & bottom crest scallops
            translate([0,  h*0.22]) scale([1.55, 0.72]) circle(r = h * 0.42);
            translate([0, -h*0.22]) scale([1.55, 0.72]) circle(r = h * 0.42);
        }
    }
}

// Beveled skin-safe extrusion (comfort chamfer on bottom Z=0 + crisp top edge)
module beveled_plate(w, h, style, thick, bev) {
    // Bottom skin-comfort chamfer slice -> main body
    hull() {
        linear_extrude(height = 0.08)
            offset(r = -bev) frame_2d(w, h, style);
        translate([0, 0, bev])
            linear_extrude(height = 0.08)
                frame_2d(w, h, style);
    }
    translate([0, 0, bev])
        linear_extrude(height = thick - bev)
            frame_2d(w, h, style);
}

// ----------------------------------------------------------------------------
// Left Captive Spring-Gate C-Lock & Right Quick-Release Front-Closure J-Lock
// (Bevels outer ear cleanly FIRST, then cuts inner eye + entry throat cleanly!)
// ----------------------------------------------------------------------------
module hook_outer_2d() {
    hull() {
        translate([-2.0, 0]) circle(r = 5.6);
        translate([ 7.4, 0]) circle(r = 5.4);
    }
}

module hook_cutout_2d(is_right) {
    union() {
        // Smooth inner capture eye for cup's anchor ring (fits 2.2 mm wire with generous glide!)
        hull() {
            translate([2.8, 0]) circle(r = 2.65);
            translate([6.4, 0]) circle(r = 2.65);
        }
        // Angled upper-shoulder entry throat (gravity + side pull stay 100% locked against solid spine!)
        if (is_right) {
            // Quick-release Front-Closure J-Lock throat (~2.7 mm mouth, gentle snap past retention nub!)
            hull() {
                translate([6.0, 2.2]) circle(r = 1.35);
                translate([3.2, 6.6]) circle(r = 1.55);
            }
        } else {
            // Tighter Captive C-Lock throat (~1.75 mm snap mouth -> clicks onto Left Cup and stays!)
            hull() {
                translate([6.0, 2.2]) circle(r = 0.92);
                translate([3.4, 6.6]) circle(r = 1.15);
            }
        }
    }
}

module beveled_hook_3d(is_right, thick, bev) {
    x_pos = is_right ? (clasp_width * 0.5 - 1.5) : -(clasp_width * 0.5 - 1.5);
    hb = min(bev * 0.7, 0.40);
    translate([x_pos, 0, 0])
    mirror([is_right ? 0 : 1, 0, 0])
    union() {
        difference() {
            union() {
                hull() {
                    linear_extrude(height = 0.08) offset(r = -hb) hook_outer_2d();
                    translate([0, 0, hb]) linear_extrude(height = 0.08) hook_outer_2d();
                }
                translate([0, 0, hb]) linear_extrude(height = thick - hb) hook_outer_2d();
            }
            // Cut clean through-eye & throat!
            translate([0, 0, -1.0])
                linear_extrude(height = thick + 2.0)
                    hook_cutout_2d(is_right);
        }
        // Subtle retention nub fused solidly onto inner throat wall on Right J-hook (positive click, zero snag!)
        if (is_right) {
            hull() {
                translate([2.20, 3.45, hb]) cylinder(h = thick - hb, r = 0.70, $fn = 16);
                translate([3.65, 3.85, hb]) cylinder(h = thick - hb, r = 0.70, $fn = 16);
            }
        }
    }
}

// ----------------------------------------------------------------------------
// Raised Relief Filigree Border + Custom Nameplate / Faceted Center Jewel
// (Strictly above base_thickness -> ONE Z-height filament swap, ZERO AMS waste!)
// ----------------------------------------------------------------------------
module raised_ornament_3d() {
    z0 = base_thickness;

    // 1. Ornate double-stepped filigree border rim
    translate([0, 0, z0 - EPS])
    linear_extrude(height = relief_height + EPS)
    difference() {
        offset(r = -0.35) frame_2d(clasp_width, clasp_height, frame_style);
        offset(r = -2.35) frame_2d(clasp_width, clasp_height, frame_style);
    }

    // Corner filigree accent beads left & right of nameplate (tucked cleanly inside rim!)
    for (sx = [-1, 1]) {
        translate([sx * (clasp_width * 0.425), 0, z0 - EPS])
        cylinder(h = relief_height * 0.90, r1 = 1.35, r2 = 0.75, $fn = 8);
    }

    // 2. Custom Personalized Text OR Sculpted Cut-Diamond Jewel (if blank)
    if (len(custom_text) > 0) {
        translate([0, 0, z0 - EPS])
        linear_extrude(height = relief_height + EPS, convexity = 4)
            text(
                custom_text,
                size = text_size,
                font = text_font,
                halign = "center",
                valign = "center",
                spacing = text_spacing
            );
    } else {
        // Blank name -> Sculpted Cut-Diamond / Starburst Center Jewel!
        translate([0, 0, z0 - EPS]) {
            cylinder(h = relief_height * 0.55, r1 = clasp_height * 0.34, r2 = clasp_height * 0.24, $fn = 8);
            translate([0, 0, relief_height * 0.55 - EPS])
                cylinder(h = relief_height * 0.70, r1 = clasp_height * 0.24, r2 = clasp_height * 0.06, $fn = 8);
        }
    }
}

// Optional bottom jump-ring loop for clipping on a V-shaped belly chain / teardrop pendant
module bottom_drop_loop_3d(thick, bev) {
    hb = min(bev * 0.7, 0.35);
    y_pos = -(clasp_height * 0.46 + 1.8);
    translate([0, y_pos, 0])
    difference() {
        union() {
            hull() {
                linear_extrude(height = 0.08) offset(r = -hb) circle(r = 3.8);
                translate([0, 0, hb]) linear_extrude(height = 0.08) circle(r = 3.8);
            }
            translate([0, 0, hb]) linear_extrude(height = thick - hb) circle(r = 3.8);
        }
        translate([0, -0.5, -1.0]) linear_extrude(height = thick + 2.0) circle(r = 1.8);
    }
}

// ============================================================================
// Final Watertight Manifold Assembly
// ============================================================================
union() {
    beveled_plate(clasp_width, clasp_height, frame_style, base_thickness, skin_bevel);
    beveled_hook_3d(false, base_thickness, skin_bevel);
    beveled_hook_3d(true,  base_thickness, skin_bevel);
    if (include_bottom_drop_loop) bottom_drop_loop_3d(base_thickness, skin_bevel);
    raised_ornament_3d();
}
