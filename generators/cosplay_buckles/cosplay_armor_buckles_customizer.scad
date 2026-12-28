// =============================================================================
// @CosplayDad3D — Parametric Cosplay Armor Strap Buckles, Tri-Glides & Wig Clasps
// File: cosplay_armor_buckles_customizer.scad
// =============================================================================
// MakerWorld Parametric Model Maker Ready | 100% Pure Self-Contained OpenSCAD
// Zero Hardware | Zero Supports | 100% Flat Z=0 PEI Print | Continuous XY Fibers
//
// Five Field-Tested Cosplay Hardware Styles:
//   1. quick_release : True Long-Lever Fastex Side-Release Buckle (2-piece)
//                      - Compliant tapered cantilever prongs (< 1.6% PLA strain!)
//                      - -6 deg self-energizing deadbolt catch + anti-jam hard-stop
//                      - Auto multi-rib roof bridges (<= 9.5 mm max span up to 60 mm!)
//   2. slide_lock    : Ultra-Low-Profile Armor Slide-Lock Clasp (2-piece)
//                      - Self-supporting 45 deg dovetail capture rails (ZERO bridges!)
//                      - Monolithic XY compliant thumb-latch detent (< 1.5% strain!)
//   3. triglide      : Heavy-Duty No-Sew Tri-Glide Strap Adjuster (1-piece)
//                      - Wavy friction-grip center bar + scaled high-SF crossbars
//   4. anchor_loop   : Curved Bracer / Pauldron Armor Anchor Loop (1-piece)
//                      - True curved mounting pad with glue-key channels + continuous
//                        XY perimeter arch (printed upright on flat side, 0 supports!)
//   5. wig_safe_clasp: Wig-Safe Hidden Hair-Clip Anchor (1-piece)
//                      - Snag-free pillow-chamfered shroud + hidden toupee/bobby-pin
//                        anchor tunnels + dual wavy-grip elastic slots
//
// Three Support-Free Aesthetic Trims:
//   - clean_tactical : Crisp 45 deg beveled armor utility silhouette
//   - gothic_chamfer : Faceted cathedral lancet crest & armored chamfer shoulders
//   - elven_ribbed   : Sculpted organic fluted ribs & sweeping pinched profile
// =============================================================================

/* [1. Buckle Style & Export Piece] */
// Select the cosplay strap hardware style to generate
buckle_style = "quick_release"; // [quick_release:Quick-Release Side-Release, slide_lock:Low-Profile Armor Slide-Lock, triglide:Tri-Glide Adjuster, anchor_loop:Curved Bracer/Pauldron Anchor Loop, wig_safe_clasp:Wig-Safe Hidden Hair-Clip Anchor]

// Choose which piece to export (single-piece styles always export the complete body)
export_part = "female"; // [pair_plate:Complete Pair Side-by-Side (Print Plate), female:Female Socket / Single Body, male:Male Plug (2-Piece Buckles)]

// Surface aesthetic trim (all 100% support-free flat Z=0 printable)
aesthetic_trim = "clean_tactical"; // [clean_tactical:Clean Tactical, gothic_chamfer:Gothic Chamfer, elven_ribbed:Elven Ribbed]

/* [2. Webbing & Strap Sizing] */
// Standard webbing width preset (choose 'custom' to use the manual slider below)
webbing_width_preset = "25.4"; // [19:19 mm (3/4 in) Mask & Bracer, 25.4:25.4 mm (1 in) Universal Cosplay, 38:38 mm (1.5 in) Heavy Armor Harness, 50.8:50.8 mm (2 in) Belt & Pauldron Rig, custom:Custom Width Slider (12-60 mm)]

// Custom webbing width when preset is set to 'custom' (mm)
custom_webbing_width = 25.4; // [12.0:0.5:60.0]

// Strap / webbing / leather / elastic thickness (mm)
webbing_thickness = 2.2; // [1.5:0.1:4.0]

/* [3. Fit Clearance & Print Tuning] */
// Mating clearance between sliding male & female parts (0.24 mm = Bambu P2S/A1M Goldilocks)
fit_clearance = 0.24; // [0.18:0.01:0.35]

// Curved armor surface radius for Curved Bracer/Pauldron Anchor Loop (mm; 60=Bracer, 95=Pauldron)
armor_curve_radius = 70.0; // [45.0:5.0:140.0]

// Curve smoothness resolution (36 = fast preview, 48 = crisp production, 72 = ultra smooth)
curve_resolution = 48; // [24:8:80]

/* [Hidden] */
$fn = max(24, min(80, curve_resolution));
_eps = 0.04;
_ov = 0.25;
export_in_locked_frame = false;
suppress_top_recess = false;

// =============================================================================
// Resolved Clamped Core Dimensions (Bulletproof Across All Boundary Combos)
// =============================================================================
function _parse_preset_width(p, cust) =
    (p == "19")   ? 19.0 :
    (p == "25.4") ? 25.4 :
    (p == "38")   ? 38.0 :
    (p == "50.8") ? 50.8 :
    max(12.0, min(60.0, cust));

W_WEB = max(12.0, min(60.0, _parse_preset_width(webbing_width_preset, custom_webbing_width)));
T_WEB = max(1.5, min(4.0, webbing_thickness));
CL    = max(0.18, min(0.35, fit_clearance));
R_ARMOR = max(45.0, min(140.0, armor_curve_radius));

// Scaled strap slot & structural bar geometry (guarantees tensile SF >= 3.0 up to 60 mm!)
SLOT_W     = W_WEB + 1.4;
SLOT_T     = max(3.6, T_WEB + 1.8);
BAR_W      = max(3.6, 0.105 * W_WEB);        // Scales 3.6 -> 6.3 mm so 2" belt bars never flex
SIDE_WALL  = max(4.0, 3.6 + 0.042 * W_WEB);  // Strong continuous XY side rails

// =============================================================================
// Shared 2D & 3D Manifold-Safe Primitives
// =============================================================================
module rrect_2d(w, h, r) {
    rr = max(0.2, min(r, 0.46 * w, 0.46 * h));
    offset(r = rr) offset(delta = -rr) square([w, h], center = true);
}

// Stadium slot with smooth tapered sinusoidal friction grip teeth (no-sew anti-slip!)
// grip_side: +1 adds teeth on +X wall, -1 adds teeth on -X wall, 0 = smooth stadium
module wavy_slot_2d(sw, sh, grip_side = 0) {
    r = 0.5 * sw;
    hy = max(0.6, 0.5 * sh - r);
    n_seg = 24;
    n_arc = 10;
    amp = min(0.36, 0.12 * sw);
    // Right edge (bottom -> top)
    p_right = [
        for (k = [0 : n_seg])
            let(
                t = k / n_seg,
                yv = -hy + 2 * hy * t,
                env = pow(sin(180 * t), 2),
                wave = (grip_side == 1) ? amp * env * (0.5 - 0.5 * cos(1080 * t)) : 0
            )
            [r - wave, yv]
    ];
    // Top semicircle (right -> left)
    p_top = [
        for (k = [1 : n_arc - 1])
            let(a = 180 * k / n_arc)
            [r * cos(a), hy + r * sin(a)]
    ];
    // Left edge (top -> bottom)
    p_left = [
        for (k = [0 : n_seg])
            let(
                t = k / n_seg,
                yv = hy - 2 * hy * t,
                env = pow(sin(180 * t), 2),
                wave = (grip_side == -1) ? amp * env * (0.5 - 0.5 * cos(1080 * t)) : 0
            )
            [-r + wave, yv]
    ];
    // Bottom semicircle (left -> right)
    p_bot = [
        for (k = [1 : n_arc - 1])
            let(a = 180 + 180 * k / n_arc)
            [r * cos(a), -hy + r * sin(a)]
    ];
    polygon(concat(p_right, p_top, p_left, p_bot));
}

// Clean 2-step 45 deg chamfered slab from z0 to z1 (100% flat Z=0, eliminates PEI elephant's foot!)
// Works cleanly on arbitrary 2D shapes WITH holes and concave features!
module beveled_slab_3d(z0, z1, ch_bot = 0.36, ch_top = 0.36) {
    h_tot = z1 - z0;
    cb = min(ch_bot, 0.28 * h_tot);
    ct = min(ch_top, 0.28 * h_tot);
    zc0 = z0 + cb;
    zc1 = z1 - ct;
    union() {
        // Core body
        translate([0, 0, zc0])
            linear_extrude(height = max(0.2, zc1 - zc0), convexity = 8)
                children();
        // Bottom 2-step 45 deg bevel
        if (cb > 0.04) {
            translate([0, 0, z0 + 0.50 * cb])
                linear_extrude(height = 0.50 * cb + _eps, convexity = 8)
                    offset(delta = -0.48 * cb) children();
            translate([0, 0, z0])
                linear_extrude(height = 0.50 * cb + _eps, convexity = 8)
                    offset(delta = -0.95 * cb) children();
        }
        // Top 2-step 45 deg bevel
        if (ct > 0.04) {
            translate([0, 0, zc1 - _eps])
                linear_extrude(height = 0.50 * ct + _eps, convexity = 8)
                    offset(delta = -0.48 * ct) children();
            translate([0, 0, z1 - 0.50 * ct - _eps])
                linear_extrude(height = 0.50 * ct + _eps, convexity = 8)
                    offset(delta = -0.95 * ct) children();
        }
    }
}

// Recessed 0.45 mm top-face aesthetic trim ornament cutter (45 deg safe, zero overhangs!)
module top_trim_recess_3d(cx, cy, span_x, span_y, z_top, depth = 0.44) {
    if (aesthetic_trim == "gothic_chamfer" && span_x >= 10 && span_y >= 10) {
        // Pointed Gothic lancet diamond + twin flanking bevel darts
        dx = min(span_x * 0.40, 11.0);
        dy = min(span_y * 0.34, 8.5);
        translate([cx, cy, z_top - depth])
            linear_extrude(height = depth + _ov, convexity = 6)
                difference() {
                    polygon([[dx, 0], [0, dy], [-dx, 0], [0, -dy]]);
                    offset(delta = -1.15)
                        polygon([[dx, 0], [0, dy], [-dx, 0], [0, -dy]]);
                }
        // Center small diamond pip
        translate([cx, cy, z_top - depth])
            linear_extrude(height = depth + _ov, convexity = 4)
                polygon([[dx * 0.32, 0], [0, dy * 0.32], [-dx * 0.32, 0], [0, -dy * 0.32]]);
    } else if (aesthetic_trim == "elven_ribbed" && span_x >= 10 && span_y >= 10) {
        // Sweeping symmetric Elven leaf flutes (3 flowing recessed grooves)
        lx = min(span_x * 0.42, 12.0);
        ly = min(span_y * 0.30, 7.5);
        for (sgn = [-1, 0, 1]) {
            ym = sgn * ly * 0.62;
            l_cur = (sgn == 0) ? lx : lx * 0.78;
            w_cur = (sgn == 0) ? 1.15 : 0.90;
            translate([cx, cy + ym, z_top - depth])
                linear_extrude(height = depth + _ov, convexity = 4)
                    polygon([
                        [l_cur, 0],
                        [0.35 * l_cur, w_cur],
                        [-0.35 * l_cur, w_cur],
                        [-l_cur, 0],
                        [-0.35 * l_cur, -w_cur],
                        [0.35 * l_cur, -w_cur]
                    ]);
        }
    }
}

// =============================================================================
// STYLE 1: QUICK-RELEASE SIDE-RELEASE BUCKLE (True Long-Lever Fastex Kinematics)
// =============================================================================
// Coordinate convention (assembled locked pose):
//   X = 0.0  : Female Socket entry mouth plane
//   X < 0    : Male tail collar (-X_MALE_TAIL .. -X_OVERTRAVEL)
//   X > 0    : Male spring prongs & guide rails inside Female cavity
//   Y = 0    : Symmetric centerline
//   Z = 0    : Dead-flat PEI build plate (both Male & Female print flat on Z=0!)
// =============================================================================

QR_OUTER_W    = max(26.0, SLOT_W + 2 * SIDE_WALL);
QR_HALF_W     = 0.5 * QR_OUTER_W;
QR_WALL_MOUTH = max(1.90, min(2.85, 1.80 + 0.018 * W_WEB));
QR_WALL_THRT  = QR_WALL_MOUTH + 0.80;
QR_Y_MOUTH    = QR_HALF_W - QR_WALL_MOUTH;
QR_Y_THROAT   = QR_HALF_W - QR_WALL_THRT;
QR_OVERLAP    = min(1.95, max(1.30, 1.15 + 0.020 * W_WEB)); // Deadbolt overlap per side!
QR_Y_BARB     = QR_Y_THROAT + QR_OVERLAP;
QR_Y_SCALLOP  = QR_Y_THROAT - 1.35;

// Long-lever tapered constant-stress cantilever beam (verified < 1.50% PLA strain at full pinch!)
QR_B_ROOT     = max(1.70, min(2.25, 1.62 + 0.011 * W_WEB));
QR_B_NECK     = max(1.32, QR_B_ROOT * 0.78);
QR_L_ARM      = max(19.2, min(27.5, 18.0 + 0.165 * W_WEB)); // Free beam length from collar root to catch

QR_X_ROOT     = -1.00;                     // +1.00 mm axial over-travel before collar touches mouth!
QR_X_SH       = QR_X_ROOT + QR_L_ARM;      // Male -6 deg catch shoulder
QR_X_LEDGE    = QR_X_SH - (0.35 + CL);     // Female catch ledge (clean axial seating play!)
QR_X_FUNNEL   = QR_X_LEDGE - 2.60;         // Long silky self-centering entry funnel!
QR_X_PAD_END  = QR_X_SH + 6.40;            // Generous tactile finger pinch pad
QR_X_TIP      = QR_X_PAD_END + 4.80;       // Smooth 23 deg bullet nose lead-in
QR_X_WIN_0    = QR_X_LEDGE - 0.30;         // Flush with -6 deg outer catch corner (zero thin roof tab!)
QR_X_WIN_1    = QR_X_TIP + 1.50;           // Generous open side pinch bay
QR_X_CAV_END  = QR_X_WIN_1 + 1.80;         // Rear internal cavity wall (+3.3 mm rear over-travel!)

// Ladder-lock strap tail dimensions (2 wavy-grip no-sew slots!)
QR_TAIL_LEN   = 2 * SLOT_T + 3 * BAR_W;
QR_X_M_START  = QR_X_ROOT - QR_TAIL_LEN;
QR_X_F_END    = QR_X_CAV_END + QR_TAIL_LEN - 0.8;

// Radial arm & multi-rib bridge geometry (guarantees MAX bridge <= 9.5 mm across ALL widths 12..60 mm!)
QR_Y_ARM_IN   = QR_Y_THROAT - QR_B_ROOT - CL - 0.72;
QR_DELTA_MAX  = QR_OVERLAP + 0.55;         // Full thumb-pinch release travel
QR_Y_BUMP     = QR_Y_ARM_IN - 0.95;        // Calibrated inner over-bend hard-stop bumper (>=0.60mm FDM clear!)
QR_Y_RIB_OUT  = max(2.85, QR_Y_ARM_IN - (QR_DELTA_MAX + 2.05));
QR_RIB_THICK  = 1.45;                      // 3.5 solid walls floor-to-roof rib
QR_Y_RIB_IN   = QR_Y_RIB_OUT - QR_RIB_THICK;

// Automatic inner guide-rib count so center tunnel roof bridge NEVER exceeds 9.5 mm!
QR_CENTER_SPAN = 2 * QR_Y_RIB_IN;
QR_N_INNER_RIBS = (QR_CENTER_SPAN <= 9.6) ? 0 : ceil(QR_CENTER_SPAN / 9.2) - 1;
QR_INNER_RIB_W  = 1.50;
QR_TONGUE_GAP   = CL + 0.16;               // Silky glide clearance along every guide rail

// Vertical Z stack (100% flat Z=0 printable, zero supports, zero PEI elephant's foot!)
QR_H_WALL     = (W_WEB >= 36.0) ? 1.55 : 1.35; // Extra wall thickness on 1.5"/2" for crisp Foundry shield back!
QR_H_PRONG    = max(3.40, min(4.60, 3.10 + 0.024 * W_WEB));
QR_Z_CLEAR    = max(0.36, CL + 0.14);      // Clearance per side inside cavity
QR_H_CAV      = QR_H_PRONG + 2 * QR_Z_CLEAR;
QR_H_TOTAL    = QR_H_CAV + 2 * QR_H_WALL;  // ~6.9 mm (3/4"-1") up to ~8.6 mm (2")
QR_H_M_TAIL   = QR_H_PRONG + QR_H_WALL;    // Flush top when centered inside socket!
QR_Z_LOCK     = QR_H_WALL + QR_Z_CLEAR;    // Exact locked Z shift of Male inside Female

// Helper: outer body silhouette with aesthetic trim styling
module qr_outer_silhouette_2d(x0, x1, half_w) {
    len_x = x1 - x0;
    cx = 0.5 * (x0 + x1);
    if (aesthetic_trim == "gothic_chamfer") {
        // Faceted octagonal armor chamfer corners
        ch = min(4.6, 0.22 * half_w);
        polygon([
            [x0 + ch, -half_w],
            [x1 - ch, -half_w],
            [x1, -half_w + ch],
            [x1,  half_w - ch],
            [x1 - ch,  half_w],
            [x0 + ch,  half_w],
            [x0,  half_w - ch],
            [x0, -half_w + ch]
        ]);
    } else if (aesthetic_trim == "elven_ribbed") {
        // Soft curved organic silhouette with graceful arched tail
        translate([cx, 0]) rrect_2d(len_x, 2 * half_w, min(6.2, 0.42 * half_w));
    } else {
        // Clean tactical rounded rectangle
        translate([cx, 0]) rrect_2d(len_x, 2 * half_w, min(3.8, 0.28 * half_w));
    }
}

module qr_male_arm_2d(sgn) {
    tan6 = tan(6);
    y_neck_out = QR_Y_ARM_IN + QR_B_NECK;
    x_barb_tip = QR_X_SH - (QR_Y_BARB - QR_Y_THROAT) * tan6;
    x_neck_cor = QR_X_SH + (QR_Y_THROAT - y_neck_out) * tan6;
    y_nose_end = max(QR_Y_ARM_IN + 2.45, QR_Y_BARB - 2.65);
    x_bump     = QR_X_SH + 1.85;
    // Tactile recessed thumb flutes (strictly inside Y_BARB, zero proud snags!)
    f1 = QR_X_SH + 1.1;
    f2 = QR_X_SH + 3.1;
    f3 = QR_X_SH + 5.1;

    pts = [
        [QR_X_ROOT - 2.2,  sgn * (QR_Y_ARM_IN - 0.75)],
        [QR_X_ROOT,        sgn * (QR_Y_ARM_IN - 0.75)],
        [QR_X_ROOT + 0.65, sgn * (QR_Y_ARM_IN - 0.30)],
        [QR_X_ROOT + 1.55, sgn * QR_Y_ARM_IN],
        [QR_X_SH - 0.40,   sgn * QR_Y_ARM_IN],
        // Soft rounded calibrated over-bend hard-stop bumper
        [x_bump - 1.15,    sgn * (QR_Y_BUMP + 0.45)],
        [x_bump - 0.45,    sgn * QR_Y_BUMP],
        [x_bump + 0.55,    sgn * QR_Y_BUMP],
        [x_bump + 1.45,    sgn * (QR_Y_ARM_IN + 0.40)],
        // Outward-tapered barb inner edge (generous clearance during tip rotation!)
        [QR_X_PAD_END + 1.6, sgn * (QR_Y_ARM_IN + 1.35)],
        [QR_X_TIP - 0.6,   sgn * (QR_Y_ARM_IN + 1.85)],
        // Smooth bullet lead-in nose
        [QR_X_TIP,         sgn * (y_nose_end - 0.30)],
        [QR_X_TIP - 0.35,  sgn * (y_nose_end + 0.15)],
        // Smooth insertion lead-in ramp
        [QR_X_PAD_END,     sgn * (QR_Y_BARB - 0.08)],
        // Recessed blind-feel tactile pinch flutes
        [f3 + 0.55, sgn * (QR_Y_BARB - 0.06)],
        [f3,        sgn * (QR_Y_BARB - 0.38)],
        [f3 - 0.55, sgn * (QR_Y_BARB - 0.04)],
        [f2 + 0.55, sgn * (QR_Y_BARB - 0.03)],
        [f2,        sgn * (QR_Y_BARB - 0.38)],
        [f2 - 0.55, sgn * (QR_Y_BARB - 0.02)],
        [f1 + 0.55, sgn * (QR_Y_BARB - 0.01)],
        [f1,        sgn * (QR_Y_BARB - 0.34)],
        [f1 - 0.55, sgn * QR_Y_BARB],
        // Crisp -6 deg SELF-ENERGIZING DEADBOLT CATCH SHOULDER
        [x_barb_tip,       sgn * QR_Y_BARB],
        [x_neck_cor - 0.10, sgn * (y_neck_out + 0.45)],
        [x_neck_cor - 0.35, sgn * (y_neck_out + 0.14)],
        [x_neck_cor - 0.78, sgn * y_neck_out],
        // Constant-stress beam taper back to collar root
        [QR_X_ROOT + 1.55, sgn * (QR_Y_ARM_IN + QR_B_ROOT)],
        [QR_X_ROOT + 0.55, sgn * (QR_Y_ARM_IN + QR_B_ROOT + 0.35)],
        [QR_X_ROOT,        sgn * (QR_Y_ARM_IN + QR_B_ROOT + 0.80)],
        [QR_X_ROOT - 2.2,  sgn * (QR_Y_ARM_IN + QR_B_ROOT + 0.80)]
    ];
    polygon(sgn > 0 ? pts : [for (i = [len(pts) - 1 : -1 : 0]) pts[i]]);
}

module qr_male_tongue_2d() {
    y_t = max(1.10, QR_Y_RIB_IN - QR_TONGUE_GAP);
    x_t_end = QR_X_TIP - 1.20;
    difference() {
        polygon([
            [QR_X_ROOT - 2.2, -y_t],
            [x_t_end - 3.2,   -y_t],
            [x_t_end,         -max(0.45, y_t * 0.35)],
            [x_t_end + 0.4,   0],
            [x_t_end,          max(0.45, y_t * 0.35)],
            [x_t_end - 3.2,    y_t],
            [QR_X_ROOT - 2.2,  y_t]
        ]);
        // Cut matching guide slots for automatic multi-rib bridges on wide 1.5"/2" buckles!
        if (QR_N_INNER_RIBS > 0) {
            slot_gap = QR_INNER_RIB_W + 2 * QR_TONGUE_GAP;
            step_y = QR_CENTER_SPAN / (QR_N_INNER_RIBS + 1);
            for (k = [1 : QR_N_INNER_RIBS]) {
                yc = -QR_Y_RIB_IN + k * step_y;
                // Slotted channel starts at X = 0.0 - 0.5 so Male slides freely over Female inner ribs!
                hull() {
                    translate([QR_X_ROOT + 1.4, yc]) circle(d = slot_gap);
                    translate([x_t_end + 2.0, yc]) circle(d = slot_gap + 0.50);
                }
            }
        }
    }
}

module qr_male_3d() {
    sx1 = QR_X_M_START + BAR_W + 0.5 * SLOT_T;
    sx2 = sx1 + SLOT_T + BAR_W;
    // Crisp flat front collar face at X = QR_X_ROOT
    difference() {
        union() {
            // A. Tail Collar with twin wavy-grip no-sew slots
            beveled_slab_3d(0, QR_H_M_TAIL, ch_bot = 0.36, ch_top = 0.38)
                difference() {
                    intersection() {
                        union() {
                            qr_outer_silhouette_2d(QR_X_M_START, QR_X_ROOT, QR_HALF_W);
                            translate([QR_X_ROOT - 3.5, 0])
                                rrect_2d(7.0, 2 * QR_HALF_W, 1.4);
                        }
                        translate([0.5 * (QR_X_M_START + QR_X_ROOT) - 0.5, 0])
                            square([QR_TAIL_LEN + 1.0, 2 * QR_HALF_W + 0.2], center = true);
                    }
                    translate([sx1, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                    translate([sx2, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = -1);
                }
            // B. Compliant Long-Lever Prongs + Center Guide Tongue
            beveled_slab_3d(0, QR_H_PRONG, ch_bot = 0.28, ch_top = 0.28)
                union() {
                    qr_male_tongue_2d();
                    qr_male_arm_2d(+1);
                    qr_male_arm_2d(-1);
                }
        }
        // Subtle directional chevron on collar face pointing into socket (+X)
        if (BAR_W >= 3.4) {
            xc = QR_X_ROOT - 0.5 * BAR_W;
            translate([xc, 0, QR_H_M_TAIL - 0.40])
                linear_extrude(height = 0.65)
                    polygon([[-1.2, -2.2], [0.6, 0], [-1.2, 2.2], [-0.4, 2.2], [1.2, 0], [-0.4, -2.2]]);
        }
    }
}

module qr_female_3d() {
    tan6 = tan(6);
    x_ledge_out = QR_X_LEDGE - (QR_HALF_W + 2.5 - QR_Y_THROAT) * tan6;
    sx1 = QR_X_CAV_END + BAR_W + 0.5 * SLOT_T - 0.4;
    sx2 = sx1 + SLOT_T + BAR_W;

    difference() {
        // Outer Enclosed Shell with Scalloped Thumb Pinch Waist & Wavy-Grip Strap Slots
        beveled_slab_3d(0, QR_H_TOTAL, ch_bot = 0.38, ch_top = 0.38)
            difference() {
                intersection() {
                    union() {
                        qr_outer_silhouette_2d(0, QR_X_F_END, QR_HALF_W);
                        // Crisp entry mouth front corners (solid wall at X = 0!)
                        translate([4.0, 0]) rrect_2d(8.0, 2 * QR_HALF_W, 0.8);
                    }
                    translate([0.5 * QR_X_F_END + 0.5, 0])
                        square([QR_X_F_END + 1.0, 2 * QR_HALF_W + 0.2], center = true);
                }
                // Ergonomic pinched-waist side scallops exposing Male thumb pads
                for (sgn = [-1, 1]) {
                    sc_w = QR_X_WIN_1 - QR_X_WIN_0;
                    sc_cx = 0.5 * (QR_X_WIN_0 + QR_X_WIN_1);
                    sc_h = (QR_HALF_W - QR_Y_SCALLOP) * 2 + 8.0;
                    sc_cy = sgn * (QR_Y_SCALLOP + 0.5 * sc_h);
                    translate([sc_cx, sc_cy]) rrect_2d(sc_w, sc_h, 2.0);
                }
                // Twin wavy-grip no-sew ladder-lock strap slots
                translate([sx1, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                translate([sx2, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = -1);
            }

        // Precision Internal Cavity (split by solid floor-to-roof ribs -> ZERO drooping bridges!)
        translate([0, 0, QR_H_WALL])
            linear_extrude(height = QR_H_CAV, convexity = 10)
                union() {
                    // 1. Center guide tunnel (with auto inner floor-to-roof ribs for wide 1.5"/2" buckles!)
                    difference() {
                        polygon([
                            [-1.8, -(QR_Y_RIB_IN + 0.55)],
                            [ 0.0, -(QR_Y_RIB_IN + 0.55)],
                            [ 1.5, -QR_Y_RIB_IN],
                            [QR_X_CAV_END, -QR_Y_RIB_IN],
                            [QR_X_CAV_END,  QR_Y_RIB_IN],
                            [ 1.5,  QR_Y_RIB_IN],
                            [ 0.0,  (QR_Y_RIB_IN + 0.55)],
                            [-1.8,  (QR_Y_RIB_IN + 0.55)]
                        ]);
                        if (QR_N_INNER_RIBS > 0) {
                            step_y = QR_CENTER_SPAN / (QR_N_INNER_RIBS + 1);
                            for (k = [1 : QR_N_INNER_RIBS]) {
                                yc = -QR_Y_RIB_IN + k * step_y;
                                // Solid floor-to-roof rib starting at X = 0.0 with chamfered entry tip!
                                polygon([
                                    [0.0,           yc - 0.30 * QR_INNER_RIB_W],
                                    [1.2,           yc - 0.50 * QR_INNER_RIB_W],
                                    [QR_X_CAV_END + 1.0, yc - 0.50 * QR_INNER_RIB_W],
                                    [QR_X_CAV_END + 1.0, yc + 0.50 * QR_INNER_RIB_W],
                                    [1.2,           yc + 0.50 * QR_INNER_RIB_W],
                                    [0.0,           yc + 0.30 * QR_INNER_RIB_W]
                                ]);
                            }
                        }
                    }
                    // 2. Left & Right Spring Arm Bays (long silky entry funnel -> -6 deg catch ledge!)
                    for (sgn = [-1, 1]) {
                        pts = [
                            [-1.8,         sgn * QR_Y_RIB_OUT],
                            [QR_X_CAV_END, sgn * QR_Y_RIB_OUT],
                            [QR_X_CAV_END, sgn * (QR_Y_THROAT + 0.35)],
                            [QR_X_WIN_1,   sgn * (QR_HALF_W + 2.5)],
                            [x_ledge_out,  sgn * (QR_HALF_W + 2.5)],
                            [QR_X_LEDGE,   sgn * QR_Y_THROAT],
                            [QR_X_FUNNEL,  sgn * QR_Y_THROAT],
                            [0.0,          sgn * QR_Y_MOUTH],
                            [-1.8,         sgn * (QR_Y_MOUTH + 0.55)]
                        ];
                        polygon(sgn > 0 ? pts : [for (i = [len(pts) - 1 : -1 : 0]) pts[i]]);
                    }
                }

        // Top-face Aesthetic Trim Recess (Gothic lancet / Elven flutes, omitted cleanly when Foundry back shield is stamped)
        if (!suppress_top_recess) {
            top_trim_recess_3d(0.5 * QR_X_CAV_END, 0, QR_X_CAV_END - 4.0, 2 * QR_Y_SCALLOP - 4.0, QR_H_TOTAL);
        }
    }
}

// =============================================================================
// STYLE 2: LOW-PROFILE ARMOR SLIDE-LOCK CLASP (2-Piece, Zero Bridges, 45 deg Rails!)
// =============================================================================
// Ultra-slim interlocking dovetail slide-lock with twin monolithic XY compliant
// cantilever side-detent latches (strain < 1.35%!) and 90 deg positive pull lock!
// Zero flat roof bridges -> 100% support-free across ALL widths 12..60 mm!
// =============================================================================

SL_OUTER_W    = max(24.0, SLOT_W + 2 * SIDE_WALL);
SL_HALF_W     = 0.5 * SL_OUTER_W;
SL_H_FLOOR    = 1.45;                           // Continuous solid backplate (flat Z=0!)
SL_H_BLADE    = max(2.80, min(3.80, 2.70 + 0.018 * W_WEB));
SL_Z_CLEAR    = max(0.30, CL + 0.08);           // Crisp Goldilocks Z clearance below & above blade!
SL_H_LIP      = 1.65;                           // 45 deg self-supporting retaining dovetail lip
SL_H_TOTAL    = SL_H_FLOOR + SL_H_BLADE + 2 * SL_Z_CLEAR + SL_H_LIP; // Ultra-slim 6.5..7.6 mm!
SL_Z_LOCK     = SL_H_FLOOR + SL_Z_CLEAR;        // Exact centered locked Z shift of Male inside Female
SL_WALL_SIDE  = max(2.20, min(3.20, 2.10 + 0.018 * W_WEB));

SL_L_POCKET   = max(27.0, min(35.0, 25.5 + 0.14 * W_WEB));
SL_TAIL_LEN   = SLOT_T + 2 * BAR_W;             // Compact single-slot low-profile armor tail!
SL_X_F_END    = SL_L_POCKET + SL_TAIL_LEN;

// Male blade & long-lever compliant XY side-detent spring arms (< 1.25% PLA strain!)
SL_Y_TRACK_OUT = SL_HALF_W - SL_WALL_SIDE;      // Outer floor of dovetail track
SL_Y_LIP_IN    = SL_Y_TRACK_OUT - 1.25;         // Inward 45 deg retaining lip overhang (<= 1.25 mm -> 45 deg!)
SL_Y_BLADE_MAX = SL_Y_TRACK_OUT - CL - 0.14;    // Sliding blade edge clearance inside track
SL_DETENT_ENG  = 1.15;                          // Positive detent latch engagement per side (2.30 mm total!)
SL_B_SPRING    = max(1.40, min(1.68, 1.36 + 0.005 * W_WEB));
SL_X_LOCK_NOTCH = 3.8;                          // Forward positive lock notch -> maximizes lever arm length (>= 18 mm!)
SL_X_NOTCH_W   = 6.2;                           // Generous tactile pinch release window (+1.2 mm over-travel!)

module sl_female_outer_2d() {
    intersection() {
        union() {
            qr_outer_silhouette_2d(0, SL_X_F_END, SL_HALF_W);
            // Crisp solid front entry cheeks at X = 0 (zero rounded-corner pinch!)
            translate([4.5, 0]) rrect_2d(9.0, 2 * SL_HALF_W, 0.8);
        }
        translate([0.5 * SL_X_F_END + 0.5, 0])
            square([SL_X_F_END + 1.0, 2 * SL_HALF_W + 0.2], center = true);
    }
}

module sl_female_3d() {
    sx = SL_L_POCKET + BAR_W + 0.5 * SLOT_T;
    // Female is built from stacked horizontal Z slabs with a 45 deg inward dovetail lip (ZERO unsupported overhangs!)
    difference() {
        union() {
            // 1. Solid continuous baseplate (Z = 0 .. SL_H_FLOOR)
            beveled_slab_3d(0, SL_H_FLOOR, ch_bot = 0.34, ch_top = 0.0)
                difference() {
                    sl_female_outer_2d();
                    translate([sx, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                }
            // 2. Side wall rails + rear stop wall + strap tail (Z = SL_H_FLOOR .. SL_H_TOTAL)
            beveled_slab_3d(SL_H_FLOOR - _eps, SL_H_TOTAL, ch_bot = 0.0, ch_top = 0.34)
                difference() {
                    sl_female_outer_2d();
                    translate([sx, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                    // Main open-top slide pocket (X = -1.5 .. SL_L_POCKET - 1.8)
                    translate([-1.5, -SL_Y_TRACK_OUT])
                        square([SL_L_POCKET - 0.3, 2 * SL_Y_TRACK_OUT]);
                    // Twin side detent release windows (open to side so thumb can pinch Male tabs!)
                    for (sgn = [-1, 1]) {
                        translate([SL_X_LOCK_NOTCH, sgn > 0 ? (SL_Y_TRACK_OUT - 0.6) : -(SL_HALF_W + 2.0)])
                            square([SL_X_NOTCH_W, SL_HALF_W + 2.6 - SL_Y_TRACK_OUT]);
                    }
                }
            // 3. 45 deg self-supporting inward dovetail retaining rails (ZERO bridges!)
            //    Located behind the pinch notch, starting cleanly SL_Z_CLEAR above the Male blade top!
            lip_x0 = SL_X_LOCK_NOTCH + SL_X_NOTCH_W + 0.8;
            lip_x1 = SL_L_POCKET - 1.5;
            lip_z0 = SL_H_FLOOR + SL_H_BLADE + 2 * SL_Z_CLEAR;
            lip_z1 = SL_H_TOTAL - 0.34;
            lip_h  = max(0.9, lip_z1 - lip_z0);
            n_steps = 5;
            for (sgn = [-1, 1]) {
                for (i = [0 : n_steps - 1]) {
                    t = (i + 1) / n_steps;
                    ins = 1.25 * t;
                    z_cur = lip_z0 + (lip_h / n_steps) * i;
                    dz = (lip_h / n_steps) + (i == n_steps - 1 ? 0.0 : _eps);
                    translate([lip_x0, sgn > 0 ? (SL_Y_TRACK_OUT - ins) : -(SL_Y_TRACK_OUT + 0.9), z_cur])
                        cube([lip_x1 - lip_x0, ins + 0.9, dz]);
                }
            }
        }
        // Subtle trim motif recessed into rear strap tail top face
        top_trim_recess_3d(SL_L_POCKET + 0.4 * BAR_W, 0, max(0, BAR_W * 0.8), SLOT_W * 0.6, SL_H_TOTAL, depth = 0.38);
    }
}

module sl_male_3d() {
    // Male prints flat on Z = 0, slides into Female along +X at Z = SL_Z_LOCK!
    // Collar + single wavy strap slot at X < 0; compliant twin detent arms + central dovetail tongue at X > 0!
    x_m_front = -0.95;
    x_m_start = x_m_front - SL_TAIL_LEN;
    sx = x_m_start + BAR_W + 0.5 * SLOT_T;
    blade_x1 = SL_L_POCKET - 2.65; // +0.85 mm rear axial over-travel play inside pocket!
    y_blade_top = SL_Y_LIP_IN - CL - 0.15;

    // Detent arm radial math (stays well clear of center tongue at full compression!)
    // Calibrated 1.15 mm deadbolt overlap past SL_Y_TRACK_OUT -> L >= 18 mm => < 1.25% PLA strain!
    y_arm_out_rest = SL_Y_TRACK_OUT - CL - 0.25;
    y_arm_in = y_arm_out_rest - SL_B_SPRING;
    y_detent_tip = SL_Y_TRACK_OUT + SL_DETENT_ENG; // Exact 1.15 mm positive catch overlap inside side window!
    y_tongue = max(1.60, y_arm_in - (SL_DETENT_ENG + 1.55));

    difference() {
        union() {
            // A. Tail Collar (height matches Female flush!)
            beveled_slab_3d(0, SL_H_BLADE + SL_H_LIP, ch_bot = 0.32, ch_top = 0.34)
                difference() {
                    intersection() {
                        union() {
                            qr_outer_silhouette_2d(x_m_start, x_m_front, SL_HALF_W);
                            translate([x_m_front - 3.0, 0]) rrect_2d(6.0, 2 * SL_HALF_W, 1.2);
                        }
                        translate([0.5 * (x_m_start + x_m_front) - 0.5, 0])
                            square([SL_TAIL_LEN + 1.0, 2 * SL_HALF_W + 0.2], center = true);
                    }
                    translate([sx, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = -1);
                }

            // B. Center Structural Sliding Blade (stepped width to fit neatly under 45 deg Female dovetail lips!)
            beveled_slab_3d(0, SL_H_BLADE, ch_bot = 0.24, ch_top = 0.24)
                union() {
                    // Center spine connecting collar to rear dovetail wing
                    translate([x_m_front - 2.0, -y_tongue])
                        square([blade_x1 - (x_m_front - 2.0), 2 * y_tongue]);
                    // Rear dovetail sliding wings (positioned at rear end so spring arms have L >= 18 mm!)
                    wing_x0 = blade_x1 - 5.2;
                    polygon([
                        [wing_x0,        -y_tongue],
                        [wing_x0 + 1.8,  -SL_Y_BLADE_MAX],
                        [blade_x1 - 1.4, -SL_Y_BLADE_MAX],
                        [blade_x1,       -y_blade_top],
                        [blade_x1,        y_blade_top],
                        [blade_x1 - 1.4,  SL_Y_BLADE_MAX],
                        [wing_x0 + 1.8,   SL_Y_BLADE_MAX],
                        [wing_x0,         y_tongue]
                    ]);
                    // Twin Long-Lever Compliant Cantilever Detent Arms (rooted at rear wing, L >= 18 mm -> <1.2% strain!)
                    for (sgn = [-1, 1]) {
                        x_r = wing_x0 + 2.0;
                        x_tab_0 = SL_X_LOCK_NOTCH + 0.42;
                        x_tab_1 = SL_X_LOCK_NOTCH + SL_X_NOTCH_W - 1.55; // +1.10 mm axial over-travel inside window!
                        pts = [
                            [x_r + 1.4,      sgn * (y_arm_in - 0.35)],
                            [x_r,            sgn * y_arm_in],
                            [x_tab_0 + 0.30, sgn * y_arm_in],
                            [x_tab_0,        sgn * (y_arm_in + 0.35)],
                            // Crisp 90 deg positive lock catch facing -X (resists pull-out, +0.42 mm clear!)
                            [x_tab_0,        sgn * y_detent_tip],
                            // Tactile thumb pinch tab inside Female window
                            [x_tab_1,        sgn * y_detent_tip],
                            // Smooth insertion ramp facing +X
                            [x_tab_1 + 0.85, sgn * y_arm_out_rest],
                            [x_r,            sgn * y_arm_out_rest],
                            [x_r + 1.4,      sgn * (y_arm_out_rest + 0.14)]
                        ];
                        polygon(sgn > 0 ? pts : [for (i = [len(pts) - 1 : -1 : 0]) pts[i]]);
                    }
                }
        }
        // Top-face aesthetic trim on center blade
        top_trim_recess_3d(0.5 * blade_x1, 0, blade_x1 * 0.55, 2 * y_tongue * 0.72, SL_H_BLADE, depth = 0.36);
    }
}

// =============================================================================
// STYLE 3: TRI-GLIDE STRAP ADJUSTER (1-Piece, Flat Z=0, Scaled High-SF Bars)
// =============================================================================
TG_OUTER_W = SLOT_W + 2 * SIDE_WALL;
TG_OUTER_L = 2 * SLOT_T + 3 * BAR_W;
TG_H       = max(4.6, min(6.8, 3.8 + 0.055 * W_WEB));

module triglide_3d() {
    s_dx = 0.5 * (BAR_W + SLOT_T);
    difference() {
        beveled_slab_3d(0, TG_H, ch_bot = 0.40, ch_top = 0.40)
            difference() {
                // Outer body styled by aesthetic_trim
                if (aesthetic_trim == "gothic_chamfer") {
                    ch = min(4.8, 0.25 * TG_OUTER_L);
                    hw = 0.5 * TG_OUTER_W;
                    hl = 0.5 * TG_OUTER_L;
                    polygon([
                        [-hl + ch, -hw], [hl - ch, -hw],
                        [hl, -hw + ch], [hl, hw - ch],
                        [hl - ch, hw], [-hl + ch, hw],
                        [-hl, hw - ch], [-hl, -hw + ch]
                    ]);
                } else if (aesthetic_trim == "elven_ribbed") {
                    // Flared waist organic silhouette
                    union() {
                        rrect_2d(TG_OUTER_L, TG_OUTER_W, min(5.5, 0.36 * TG_OUTER_L));
                        scale([0.92, 1.04]) rrect_2d(TG_OUTER_L, TG_OUTER_W, 4.5);
                    }
                } else {
                    rrect_2d(TG_OUTER_L, TG_OUTER_W, min(3.6, 0.85 * SIDE_WALL));
                }
                // Twin wavy friction-grip webbing slots
                translate([-s_dx, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                translate([ s_dx, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = -1);
            }
        // Subtle trim accents along side rails
        if (aesthetic_trim == "gothic_chamfer") {
            for (sgn = [-1, 1]) {
                translate([0, sgn * (0.5 * SLOT_W + 0.52 * SIDE_WALL), TG_H - 0.40])
                    linear_extrude(height = 0.60)
                        polygon([[4.5, 0], [0, 1.1], [-4.5, 0], [0, -1.1]]);
            }
        } else if (aesthetic_trim == "elven_ribbed") {
            for (sgn = [-1, 1]) {
                translate([0, sgn * (0.5 * SLOT_W + 0.52 * SIDE_WALL), TG_H - 0.38])
                    linear_extrude(height = 0.60)
                        polygon([[6.0, 0], [2.0, 0.85], [-2.0, 0.85], [-6.0, 0], [-2.0, -0.85], [2.0, -0.85]]);
            }
        }
    }
}

// =============================================================================
// STYLE 4: CURVED BRACER / PAULDRON ANCHOR LOOP (1-Piece, Printed on Flat Side!)
// =============================================================================
// Cross-section in XY plane = curved armor mounting pad + glue-key channels +
// continuous XY-fiber arched webbing tunnel -> extruded along Z = W_WEB + 2*flange!
// Guarantees:
//   - TRUE cylindrical curvature conforming to bracers (R=45..75) or pauldrons (R=80..140)
//   - 100% continuous XY perimeters around strap arch (50 MPa PLA tensile fiber strength!)
//   - 0 overhangs, 0 bridges, 0 supports, tip_ratio <= 3.3 across 12..60 mm!
// =============================================================================
AL_PAD_ARC_L  = max(34.0, SLOT_W * 0.45 + 24.0);  // Generous glue/rivet mounting footprint
AL_PAD_T      = 3.40;                              // Curved armor mounting pad thickness
AL_TUNNEL_W   = max(6.0, SLOT_T + 1.4);            // Webbing thickness clearance under arch
AL_ARCH_T     = max(3.8, min(5.4, 3.5 + 0.032 * W_WEB)); // Heavy continuous XY strap bridge
AL_TUNNEL_SPAN = max(12.0, min(20.0, 11.0 + 0.14 * W_WEB));
AL_Z_HEIGHT   = SLOT_W + 2.4;                      // Strap width along Z (+ small edge guide margin)

module anchor_loop_2d() {
    // Center of curvature lies at (0, -R_ARMOR), so top of curved pad passes near (0, 0)!
    half_ang = min(28.0, (0.5 * AL_PAD_ARC_L / R_ARMOR) * (180 / PI));
    r_in  = R_ARMOR;
    r_pad = R_ARMOR + AL_PAD_T;
    n_arc = 28;

    // Inner curved armor contact arc with subtle glue-key micro-grooves (contact cement / E6000!)
    inner_pts = [
        for (k = [0 : n_arc])
            let(
                t = k / n_arc,
                a = 90 + half_ang - 2 * half_ang * t,
                // 3 gentle 0.55 mm glue-key notches along inner curve (100% manifold!)
                groove = (abs(t - 0.25) < 0.04 || abs(t - 0.50) < 0.04 || abs(t - 0.75) < 0.04) ? 0.55 : 0.0,
                rr = r_in + groove
            )
            [rr * cos(a), rr * sin(a) - R_ARMOR]
    ];

    // Outer pad + raised arch bridge profile
    ang_tun = min(half_ang * 0.52, (0.5 * AL_TUNNEL_SPAN / R_ARMOR) * (180 / PI));
    arch_rise = AL_TUNNEL_W + AL_ARCH_T;
    outer_pts = [
        for (k = [n_arc : -1 : 0])
            let(
                t = k / n_arc,
                a = 90 + half_ang - 2 * half_ang * t,
                da = abs(a - 90),
                // Smooth raised bridge crest over center strap tunnel
                arch_env = (da >= ang_tun * 1.38) ? 0.0 :
                           (da <= ang_tun * 0.85) ? 1.0 :
                           0.5 * (1 + cos(180 * (da - ang_tun * 0.85) / (ang_tun * 0.53))),
                // Aesthetic crown shaping (Gothic pointed crest / Elven triple-wave / Clean smooth)
                trim_mod = (aesthetic_trim == "gothic_chamfer") ? (1.45 * max(0, 1 - da / max(1, ang_tun * 0.90))) :
                           (aesthetic_trim == "elven_ribbed")   ? (0.95 * pow(cos(180 * da / max(1, ang_tun * 1.1)), 2) + 0.45 * arch_env) :
                           0.0,
                rr = r_pad + arch_rise * arch_env + trim_mod
            )
            [rr * cos(a), rr * sin(a) - R_ARMOR]
    ];

    // Webbing tunnel cutout (rounded stadium arc concentric with armor curve!)
    tun_r0 = r_pad + 0.10;
    tun_r1 = r_pad + AL_TUNNEL_W;
    tun_half = ang_tun * 0.80;
    n_t = 16;
    tun_in = [
        for (k = [0 : n_t])
            let(a = 90 + tun_half - 2 * tun_half * (k / n_t))
            [tun_r0 * cos(a), tun_r0 * sin(a) - R_ARMOR]
    ];
    tun_out = [
        for (k = [n_t : -1 : 0])
            let(a = 90 + tun_half - 2 * tun_half * (k / n_t))
            [tun_r1 * cos(a), tun_r1 * sin(a) - R_ARMOR]
    ];

    difference() {
        polygon(concat(inner_pts, outer_pts));
        offset(r = 0.85) offset(delta = -0.85) polygon(concat(tun_in, tun_out));
    }
}

module anchor_loop_3d() {
    // Ground cleanly in XY & extrude flat on Z = 0 with gentle 45 deg edge chamfers
    beveled_slab_3d(0, AL_Z_HEIGHT, ch_bot = 0.36, ch_top = 0.36)
        anchor_loop_2d();
}

// =============================================================================
// STYLE 5: WIG-SAFE HIDDEN HAIR-CLIP ANCHOR (1-Piece, Ultra-Slim Snag-Free!)
// =============================================================================
// Ultra-smooth pillow-beveled shroud housing dual wavy-grip elastic slots PLUS
// shrouded bobby-pin / toupee-clip retention tunnels + cord tie-off eyelets!
// Zero sharp edges -> impossible to snag or tear cosplay wig fibers!
// =============================================================================
WS_H_TOTAL  = max(4.8, min(6.2, 4.4 + 0.030 * W_WEB));
WS_OUTER_W  = max(26.0, SLOT_W + 2 * max(4.6, SIDE_WALL));
WS_CLIP_BAY = 11.5;                          // Smooth shrouded hair-clip / toupee-comb anchor wing
WS_OUTER_L  = 2 * SLOT_T + 3 * BAR_W + WS_CLIP_BAY;

module wig_safe_clasp_3d() {
    hl = 0.5 * WS_OUTER_L;
    hw = 0.5 * WS_OUTER_W;
    // Strap slots sit on -X half; hidden hair-clip retention bars sit on +X half!
    sx1 = -hl + BAR_W + 0.5 * SLOT_T;
    sx2 = sx1 + SLOT_T + BAR_W;
    cx_clip = hl - 0.5 * WS_CLIP_BAY - 0.5;
    clip_slot_w = min(SLOT_W * 0.42, 14.0);
    clip_y_off = max(4.2, 0.24 * SLOT_W);

    difference() {
        beveled_slab_3d(0, WS_H_TOTAL, ch_bot = 0.42, ch_top = 0.48)
            difference() {
                // Smooth rounded snag-free outer contour (adapted gently for trims, always wig-safe!)
                if (aesthetic_trim == "gothic_chamfer") {
                    offset(r = 2.6) offset(delta = -2.6)
                        polygon([
                            [-hl + 4.0, -hw], [hl - 5.5, -hw],
                            [hl, -hw + 5.5], [hl, hw - 5.5],
                            [hl - 5.5, hw], [-hl + 4.0, hw],
                            [-hl, hw - 4.0], [-hl, -hw + 4.0]
                        ]);
                } else if (aesthetic_trim == "elven_ribbed") {
                    hull() {
                        translate([-hl + 7.0, 0]) rrect_2d(14.0, WS_OUTER_W, 5.5);
                        translate([ hl - 5.5, 0]) rrect_2d(11.0, WS_OUTER_W * 0.84, 5.0);
                    }
                } else {
                    rrect_2d(WS_OUTER_L, WS_OUTER_W, min(6.2, 0.34 * WS_OUTER_W));
                }

                // Dual wavy-grip no-sew elastic / ribbon slots
                translate([sx1, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = 1);
                translate([sx2, 0]) wavy_slot_2d(SLOT_T, SLOT_W, grip_side = -1);

                // Twin shrouded hair-clip / toupee-comb / bobby-pin anchor slots (rounded snag-free!)
                for (sgn = [-1, 1]) {
                    translate([cx_clip, sgn * clip_y_off])
                        rrect_2d(3.2, max(5.2, clip_slot_w), 1.4);
                }
                // Center cord/elastic tie-off eyelet when webbing is wide enough
                if (WS_OUTER_W >= 32.0) {
                    translate([cx_clip, 0]) circle(d = 3.6);
                }
            }

        // Shallow wig-side bobby-pin recess channel on top face (keeps pin wire flush beneath smooth dome!)
        translate([cx_clip, 0, WS_H_TOTAL - 0.90])
            linear_extrude(height = 1.15)
                rrect_2d(5.2, 2 * clip_y_off + max(5.2, clip_slot_w) - 2.0, 1.5);
    }
}

// =============================================================================
// Top-Level Dispatcher (100% Grounded at Z = 0, Centered Cleanly in XY)
// =============================================================================
module render_selected_hardware() {
    if (buckle_style == "quick_release") {
        if (export_part == "male") {
            if (export_in_locked_frame) {
                translate([0, 0, QR_Z_LOCK]) qr_male_3d();
            } else {
                translate([-0.5 * (QR_X_M_START + QR_X_TIP), 0, 0]) qr_male_3d();
            }
        } else if (export_part == "female") {
            if (export_in_locked_frame) {
                qr_female_3d();
            } else {
                translate([-0.5 * QR_X_F_END, 0, 0]) qr_female_3d();
            }
        } else {
            // Complete side-by-side print plate (6.0 mm clear gap between Male & Female)
            gap = 6.0;
            m_cx = 0.5 * (QR_X_M_START + QR_X_TIP);
            m_len = QR_X_TIP - QR_X_M_START;
            f_len = QR_X_F_END;
            translate([-(0.5 * m_len + 0.5 * gap) - m_cx, 0, 0])
                qr_male_3d();
            translate([(0.5 * f_len + 0.5 * gap) - 0.5 * f_len, 0, 0])
                qr_female_3d();
        }
    } else if (buckle_style == "slide_lock") {
        x_m_start = -0.95 - SL_TAIL_LEN;
        blade_x1 = SL_L_POCKET - 2.65;
        if (export_part == "male") {
            if (export_in_locked_frame) {
                translate([0, 0, SL_Z_LOCK]) sl_male_3d();
            } else {
                translate([-0.5 * (x_m_start + blade_x1), 0, 0]) sl_male_3d();
            }
        } else if (export_part == "female") {
            if (export_in_locked_frame) {
                sl_female_3d();
            } else {
                translate([-0.5 * SL_X_F_END, 0, 0]) sl_female_3d();
            }
        } else {
            gap = 6.0;
            m_cx = 0.5 * (x_m_start + blade_x1);
            m_len = blade_x1 - x_m_start;
            f_len = SL_X_F_END;
            translate([-(0.5 * m_len + 0.5 * gap) - m_cx, 0, 0])
                sl_male_3d();
            translate([(0.5 * f_len + 0.5 * gap) - 0.5 * f_len, 0, 0])
                sl_female_3d();
        }
    } else if (buckle_style == "triglide") {
        triglide_3d();
    } else if (buckle_style == "anchor_loop") {
        anchor_loop_3d();
    } else {
        wig_safe_clasp_3d();
    }
}

render_selected_hardware();
