// ============================================================================
// @cosplaydad3d — Universal Wall-Projection "Plug Pather" Customizer (.scad)
// ============================================================================
// Fits the Standardized @cosplaydad3d Universal 2-Cavity Optical Dock:
//   • MW_95 Stone Dragon Trophy Wall Bust (Left & Right Shoulder Docks)
//   • MW_95 Standalone 2-Cavity Bench/Wall Optical Test Pod
//   • @cosplaydad3d Cute Baby Nursery Animal Nightlight Wall Sconce Line
//
// Mathematical Principle (Exact 3D Inverse Ray-Cone Projection):
//   Every 2D wall silhouette point (U_wall, V_wall, 0) on the drywall plane
//   (w = 0) is extruded along a straight 3D ray converging to the 3535 Star-LED
//   point emitter apex P_led = (u_led, v_led, w_led) via:
//       linear_extrude(height = w_led, scale = 0.0005)
//   This automatically pre-warps (anamorphically foreshortens) arched names,
//   bat-wings, angel wings, stars, and clouds so they project 100% undistorted
//   across 3 to 5 feet of wall!
// ============================================================================

/* [1. Custom Text & Theme] */
// Custom Baby Name, Gamer Tag, or Short Word (leave blank for pure Wings/Art only)
custom_name = "OLIVER";

// Wall Art Theme
art_theme = "angel_stars"; // [angel_stars:Nursery Angel Wings + Stars + Name, moon_clouds:Crescent Moon + Stars + Name, dragon_wing:Scalloped Dragon Bat-Wing, sunbeams:Radiant Sunbeams + Name]

// Which Dock Side / Orientation? ("top_or_right" for Upward Nursery Dock or Right Shoulder; "left_mirror" for Left Dragon Shoulder)
dock_side = "top_or_right"; // [top_or_right:Upward Nursery Dock or Right Shoulder (+X), left_mirror:Left Shoulder Mirror (-X)]

// Active LED Cavity inside the 2-Cavity Universal Dock
led_cavity = "cavity_a"; // [cavity_a:Cavity A Primary (v=+12.0 w=18.5mm), cavity_b:Cavity B Secondary (v=-12.0 w=13.5mm), centered_pod:Centered Single-LED Dock (v=0 w=18.5mm)]

/* [2. Wall Projection Scale (mm on Wall)] */
// Distance out from Dock to Center of Arched Text on Wall (mm)
text_arch_radius_mm = 260; // [160:10:450]

// Projected Letter Height on the Wall (mm)
wall_letter_height_mm = 64; // [40:2:110]

// Letter Spacing Angle along the Arch (degrees per character)
letter_angle_step_deg = 12.5; // [8.0:0.5:20.0]

// Maximum Outer Wing / Ray Reach on the Wall (mm per side; 600mm = ~2ft/side)
max_wing_reach_mm = 580; // [250:25:800]

/* [3. Universal Cassette Mechanical Constants (Do Not Change for Standard Dock)] */
u_led_mm   = 1.50;
u_in_mm    = 6.00;
u_out_mm   = 15.00;   // 9.00 mm solid optical cassette thickness
v_in_half  = 31.00;   // 62.00 mm inner dovetail width (trapped inside shoulder)
v_out_half = 27.00;   // 54.00 mm outer dovetail width (impossible to insert backwards)
w_height   = 28.75;   // Fits 29.00 mm dock ceiling (0.25 mm Goldilocks Z clearance)
mag_d_mm   = 6.35;    // Ø6x3mm click-home neodymium magnet pocket
mag_h_mm   = 3.25;

/* [Hidden] */
$fn = 64;

v_led_mm = (led_cavity == "cavity_a") ? 12.00 : ((led_cavity == "cavity_b") ? -12.00 : 0.00);
w_led_mm = (led_cavity == "cavity_b") ? 13.50 : 18.50;

// ----------------------------------------------------------------------------
// 2D Stencil Helpers (Bridges closed letter islands O, A, B, D, P, Q, R cleanly)
// ----------------------------------------------------------------------------
module stencil_letter_2d(ch, h_mm) {
    bw = h_mm * 0.14; // Solid printable stencil bridge
    difference() {
        text(ch, size = h_mm, font = "Arial Rounded MT Bold:style=Bold", halign = "center", valign = "center");
        // True Aerospace/Nursery Stencil Bridges: zero enclosed loops on ANY character A-Z / 0-9!
        if (ch == "O" || ch == "Q" || ch == "0" || ch == "8") {
            square([bw, h_mm * 1.4], center = true);
        } else if (ch == "A" || ch == "4") {
            translate([0, -h_mm * 0.20]) square([bw, h_mm * 0.95], center = true);
        } else if (ch == "B" || ch == "D" || ch == "P" || ch == "R") {
            // Vertical stencil split right inside the left vertical stem -> "| )" / "| 3" with 0 closed islands!
            translate([-h_mm * 0.14, 0]) square([bw, h_mm * 1.4], center = true);
        } else if (ch == "6" || ch == "9" || ch == "e" || ch == "a" || ch == "b" || ch == "d" || ch == "g" || ch == "o" || ch == "p" || ch == "q") {
            square([bw, h_mm * 1.4], center = true);
        }
    }
}

module star_2d(r_outer, r_inner, pts = 5) {
    polygon([
        for (i = [0 : 2 * pts - 1])
            let(ang = i * 180 / pts, r = (i % 2 == 0) ? r_outer : r_inner)
            [r * cos(ang), r * sin(ang)]
    ]);
}

module arched_name_2d(txt, r_arch, h_let, step_deg) {
    n = len(txt);
    if (n > 0) {
        start_deg = (n - 1) * step_deg * 0.5;
        for (i = [0 : n - 1]) {
            ang = start_deg - i * step_deg;
            // Place letter along arc centered on (+U_wall) axis!
            // At ang = 0 -> (r_arch, 0); positive ang -> +V_wall; negative ang -> -V_wall
            translate([r_arch * cos(ang), r_arch * sin(ang)])
                rotate([0, 0, ang - 90])
                    stencil_letter_2d(txt[i], h_let);
        }
    }
}

// Scalloped Dragon Bat-Wing 2D Wall Light Pattern (4 glowing membrane sails between dark bone spars!)
module dragon_batwing_wall_2d(reach) {
    // 5 finger-bone angles (degrees from +U outward horizontal axis; +V is UP toward ceiling!)
    bones = [42, 21, 1, -19, -39];
    reaches = [reach * 0.88, reach * 1.00, reach * 0.86, reach * 0.68, reach * 0.48];
    r_inner = 68;

    for (s = [0 : 3]) {
        a_hi = bones[s] - 2.3;     // Leave 4.6-deg crisp dark shadow finger-bone spar!
        a_lo = bones[s + 1] + 2.3;
        r_hi = reaches[s];
        r_lo = reaches[s + 1];
        // Build scalloped bat-wing membrane polygon with inward parabolic arch between bone tips!
        steps = 18;
        pts_outer = [
            for (k = [0 : steps])
                let(
                    t = k / steps,
                    ang = a_hi * (1 - t) + a_lo * t,
                    // Deep bat-wing scallop dip (22% inward curve at midpoint t=0.5!)
                    scallop = 1.0 - 0.22 * (4 * t * (1 - t)),
                    rad = (r_hi * (1 - t) + r_lo * t) * scallop
                )
                [rad * cos(ang), rad * sin(ang)]
        ];
        pts_inner = [
            for (k = [steps : -1 : 0])
                let(
                    t = k / steps,
                    ang = a_hi * (1 - t) + a_lo * t
                )
                [r_inner * cos(ang), r_inner * sin(ang)]
        ];
        polygon(concat(pts_outer, pts_inner));
    }
    // Upper Wing-Thumb Claw spur!
    hull() {
        translate([95 * cos(47), 95 * sin(47)]) circle(r = 4, $fn = 16);
        translate([reach * 0.36 * cos(51), reach * 0.36 * sin(51)]) circle(r = 1.5, $fn = 16);
    }
}

module nursery_angel_stars_wall_2d(reach, r_arch) {
    arched_name_2d(custom_name, r_arch, wall_letter_height_mm, letter_angle_step_deg);
    half_text_span = max(36, len(custom_name) * letter_angle_step_deg * 0.5 + 10);
    // Soft feathered angel-wing light blades flanking cleanly outside the arched name!
    for (side = [-1, 1]) {
        for (f = [0 : 2]) {
            ang = side * min(62, half_text_span + 6 + f * 7.5);
            len_f = reach * (0.76 - f * 0.12);
            hull() {
                translate([135 * cos(ang), 135 * sin(ang)]) circle(r = 5.5, $fn = 20);
                translate([len_f * cos(ang), len_f * sin(ang)]) circle(r = 9.0 - f * 1.5, $fn = 20);
            }
        }
    }
    // Twinkling 5-point nursery stars spaced cleanly outside the text band
    star_coords = [
        [r_arch + 95, 0, 20],
        [r_arch + 82, 125, 16],
        [r_arch + 82, -125, 16],
        [r_arch - 85, 80, 13],
        [r_arch - 85, -80, 13]
    ];
    for (sc = star_coords) {
        translate([sc[0], sc[1]]) star_2d(sc[2], sc[2] * 0.42, 5);
    }
}

module moon_clouds_wall_2d(reach, r_arch) {
    arched_name_2d(custom_name, r_arch, wall_letter_height_mm, letter_angle_step_deg);
    // Crescent Moon above the arched name
    translate([r_arch + 98, 0]) difference() {
        circle(r = 38, $fn = 48);
        translate([14, 8]) circle(r = 33, $fn = 48);
    }
    // Stars flanking the crescent moon
    for (sy = [-165, -95, 95, 165]) {
        translate([r_arch + 62 - abs(sy) * 0.18, sy]) star_2d(16, 6.8, 5);
    }
}

module sunbeams_wall_2d(reach, r_arch) {
    arched_name_2d(custom_name, r_arch, wall_letter_height_mm, letter_angle_step_deg);
    for (ang = [-46 : 11.5 : 46]) {
        hull() {
            translate([(r_arch + 58) * cos(ang), (r_arch + 58) * sin(ang)]) circle(r = 5, $fn = 16);
            translate([reach * 0.85 * cos(ang), reach * 0.85 * sin(ang)]) circle(r = 12, $fn = 16);
        }
    }
}

module selected_wall_art_2d() {
    // Center mural inside Cavity A/B's 116-deg unclipped optical window (-11 deg for Cavity A, +11 deg for Cavity B)
    aim_shift_deg = (led_cavity == "cavity_a") ? -11.0 : ((led_cavity == "cavity_b") ? 11.0 : 0.0);
    if (art_theme == "dragon_wing") {
        dragon_batwing_wall_2d(max_wing_reach_mm);
        if (len(custom_name) > 0)
            rotate([0, 0, aim_shift_deg])
                arched_name_2d(custom_name, text_arch_radius_mm, wall_letter_height_mm * 0.75, letter_angle_step_deg);
    } else if (art_theme == "moon_clouds") {
        rotate([0, 0, aim_shift_deg]) moon_clouds_wall_2d(max_wing_reach_mm, text_arch_radius_mm);
    } else if (art_theme == "sunbeams") {
        rotate([0, 0, aim_shift_deg]) sunbeams_wall_2d(max_wing_reach_mm, text_arch_radius_mm);
    } else {
        rotate([0, 0, aim_shift_deg]) nursery_angel_stars_wall_2d(max_wing_reach_mm, text_arch_radius_mm);
    }
}

// ----------------------------------------------------------------------------
// 3D Ray-Cone Light Tunnel Converging from Wall (w = 0) to LED Point (u_led, v_led, w_led)
// ----------------------------------------------------------------------------
module ray_cone_3d() {
    translate([u_led_mm, v_led_mm, 0])
        linear_extrude(height = w_led_mm, scale = 0.0005, convexity = 12)
            translate([-u_led_mm, -v_led_mm])
                selected_wall_art_2d();
}

// ----------------------------------------------------------------------------
// Solid Trapezoid-Keyed Universal Plug-Pather Cassette Body
// ----------------------------------------------------------------------------
module plug_pather_blank() {
    // Keyed Trapezoid in (u, v), extruded along w = [0 .. w_height]
    // Wider at u_in (trapped inside dock) and narrower at u_out (cannot fall sideways or flip!)
    linear_extrude(height = w_height, convexity = 4)
        polygon([
            [u_in_mm,  -v_in_half],
            [u_out_mm, -v_out_half],
            [u_out_mm,  v_out_half],
            [u_in_mm,   v_in_half]
        ]);
}

// Print Orientation Option:
//   "flat_fast_11min" -> Lays flat on wide u_in face at Z=0 (9mm tall, 11-min print, pure XY optical precision, 0 supports!)
//   "assembled_pose"  -> In-dock (u, v, w) orientation for CAD assembly inspection
print_orientation = "flat_fast_11min"; // [flat_fast_11min:Print-Ready Flat on Bed (9mm tall - Zero Supports - XY Optical Precision), assembled_pose:In-Dock CAD Inspection Pose]

module teardrop_mag_pocket_along_w(d_mm, depth_mm) {
    // Axis along -w (from w_height down to w_height - depth_mm).
    // When rotated onto u_in at Z_print=0, +u becomes +Z_print, so a 45-deg peak toward +u makes it 100% support-free!
    r = d_mm * 0.5;
    translate([0, 0, -depth_mm])
        linear_extrude(height = depth_mm + 0.1)
            hull() {
                circle(r = r, $fn = 48);
                translate([r * 0.42, 0]) circle(r = r * 0.58, $fn = 32);
            }
}

module universal_plug_pather() {
    do_mirror = (dock_side == "left_mirror");
    if (print_orientation == "flat_fast_11min") {
        // Map +u -> +Z_print so u = u_in_mm sits flat at Z_print = 0.000 mm (Z in [0.000 .. +9.000 mm])!
        translate([w_height * 0.5, 0, -u_in_mm])
            rotate([0, -90, 0])
                if (do_mirror) mirror([0, 1, 0]) _build_cassette();
                else _build_cassette();
    } else {
        if (do_mirror) mirror([0, 1, 0]) _build_cassette();
        else _build_cassette();
    }
}

module _build_cassette() {
    u_mid = 0.5 * (u_in_mm + u_out_mm);
    difference() {
        plug_pather_blank();

        // 1. Subtract Exact 3D Point-Source Ray-Cone Light Tunnels!
        ray_cone_3d();

        // 2. Top Ø6x3mm Teardrop Click-Home Magnet Socket at w = w_height (in solid room-glare hood w > 19.5mm!)
        translate([u_mid - 0.3, 0, w_height])
            teardrop_mag_pocket_along_w(mag_d_mm, mag_h_mm);

        // 3. Rear Wall-Side (w = 0) Thumbnail Pull Notch on Outer Face for 1-second swapping
        translate([u_out_mm + 0.5, 0, 0])
            rotate([0, -45, 0])
                cube([4.2, 14.0, 4.2], center = true);

        // 4. Subtle Lead-In Top Chamfer on Dovetail Ears (w = w_height) for smooth insertion
        for (sv = [-1, 1]) {
            translate([u_mid, sv * (v_in_half + 0.4), w_height])
                rotate([45, 0, 0])
                    cube([16.0, 2.2, 2.2], center = true);
        }
    }
}

universal_plug_pather();
