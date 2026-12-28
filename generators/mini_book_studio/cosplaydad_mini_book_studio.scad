// ============================================================================
// CosplayDad3D — Parametric Mini Book Keychain, Beadable Book & Bookshelf Studio
// Built for MakerWorld Parametric Model Maker (PMM & OpenSCAD Manifold Engine)
// Project: MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite
// Author: @CosplayDad3D
//
// ALL-IN-ONE MODES (`part_mode`):
//   1. keychain_book       — Single Mini Book Keychain with reinforced FDM lug
//   2. plain_book          — Plain Mini Shelf Book (no loop, no hole) for TBR shelves
//   3. modular_pair        — 2-Piece Modular Book (Cover Shell + Slip-Fit Page Insert)
//                            with optional Ø3.5mm Beadable Keychain/Bookmark Rod Hole
//   4. modular_cover_only  — Outer Hardcover Shell only (batch-print covers in 1 color)
//   5. modular_pages_only  — Inner Cream Page Block only (zero AMS purge waste!)
//   6. book_stack          — Staggered 2- or 3-Book Pile Bead / Hanging Ornament
//   7. finial_bead         — Fluted / Spherical Beadable Rod Stopper Bead (Ø3.5mm hole)
//   8. mini_bookshelf      — Watertight 3-Tier Arched Mini Bookshelf (+ Ribbon Bow)
// ============================================================================

/* [1. What to Generate] */

// Choose which model or kit piece to generate
part_mode = "keychain_book"; // [keychain_book:Single Book Keychain (Classic Hardcover), plain_book:Plain Mini Book (No Loop - Fits Bookshelf), sticker_keychain_book:Sticker-Wrap Smooth Book Keychain (1x0.65x0.2in + Slim Loop), sticker_plain_book:Sticker-Wrap Smooth Mini Book (1x0.65x0.2in - No Loop), modular_pair:2-Piece Modular Book (Cover + Slip-Fit Pages), modular_cover_only:Modular Outer Cover Shell Only, modular_pages_only:Modular Inner Page Block Only, book_stack:Staggered Book Stack (Bead or Ornament), finial_bead:Beadable Rod Stopper / Finial Bead, mini_bookshelf:Arched Mini TBR Bookshelf]

// Number of rows for batch printing (applies to Books & Stopper Beads)
batch_rows = 1; // [1:1:6]

// Number of columns for batch printing (applies to Books & Stopper Beads)
batch_cols = 1; // [1:1:8]

// Spacing between items when batch printing (mm)
batch_gap = 4.0; // [2.0:0.5:15.0]

/* [2. Mini Book Dimensions & Details] */

// Book width from spine to fore-edge (mm)
book_width = 20.0; // [12.0:0.5:50.0]

// Book height from bottom to top cover edge (mm)
book_height = 32.0; // [18.0:0.5:75.0]

// Total book thickness across covers + pages (mm)
book_thick = 8.0; // [4.5:0.5:20.0]

// Front & back hardcover board thickness (mm)
cover_thick = 1.35; // [1.00:0.05:2.50]

// Cover overhang lip past the recessed page block on top, bottom & fore-edge (mm)
cover_overhang = 1.30; // [0.60:0.10:2.50]

// Fore-edge cover corner rounding radius (mm)
corner_radius = 1.40; // [0.40:0.20:4.00]

// Decorative raised leather-binding bands on spine (top & bottom pairs frame spine text)
spine_bands = 4; // [0:None (Smooth Spine), 2:2 Bands (Top & Bottom), 4:4 Classic Raised Hubs]

// Add realistic micro page-riffle grooves along the 3 exposed page edges
enable_page_grooves = true;

// Decorative recessed blind-deboss frame on the front cover
cover_frame_style = "classic_inset"; // [none:Smooth Plain Cover, classic_inset:Classic Hardcover Inset Frame, arched_window:Romantasy Arched Cover Frame]

/* [2B. Sticker-Wrap Dust-Jacket Book Size (Default: 1.00" x 0.65" x 0.20")] */

// Sticker-Wrap Book width from spine to fore-edge (mm; 16.51 mm = 0.65 inch)
sticker_book_width = 16.51; // [10.00:0.10:40.00]

// Sticker-Wrap Book height from bottom to top edge (mm; 25.40 mm = 1.00 inch)
sticker_book_height = 25.40; // [15.00:0.10:60.00]

// Sticker-Wrap Book total thickness (mm; 5.08 mm = 0.20 inch)
sticker_book_thick = 5.08; // [3.20:0.10:15.00]

// Sticker-Wrap keychain loop style (`center_page_arch` = U-loop coming out of middle of pages!)
sticker_loop_position = "center_page_arch"; // [center_page_arch:Center-of-Pages U-Loop (Out of Middle of Book!), slim_top:Dainty Slim Bottom-Flush Top Loop, slim_spine:Dainty Slim Upper-Spine Loop]

// Smooth solid page walls on Sticker-Wrap books (strongest root for center-page loop & matches classic look!)
sticker_smooth_pages = true;

// Export mode for Sticker-Wrap books (`complete` = single-color 1-piece; `cover_only` / `pages_only` = 2-color AMS split!)
sticker_color_part = "complete"; // [complete:Single-Color Complete Book, cover_only:2-Color AMS - Outer Cover Only, pages_only:2-Color AMS - Inner Pages Only]

// Inner hole width of the dainty keychain loop (mm; 2.6mm fits jump rings & split rings)
slim_loop_hole_dia = 2.6; // [1.8:0.1:4.5]

// Slim keychain loop wire width (mm; 1.20mm = 3 continuous Arachne walls!)
slim_loop_wall = 1.20; // [0.90:0.05:2.00]

// Slim keychain loop Z-thickness (mm; 1.35mm centered in page block)
slim_loop_thick = 1.35; // [1.00:0.05:2.60]

/* [3. Keychain Loop & Beadable Rod Hole] */

// Keychain attachment style (used in `keychain_book` and `book_stack` ornament mode)
keychain_style = "top_tab"; // [center_page_arch:Center-of-Pages U-Loop (Middle of Book), dainty_slim_top:Dainty Slim Top Loop, dainty_slim_spine:Dainty Slim Spine Loop, top_tab:Heavy-Duty Top Lug, spine_shoulder:Heavy-Duty Spine Bail, corner_hole:Through-Hole in Upper Spine Corner]

// Keychain ring hole inner diameter (mm; 4.2mm fits standard split rings & jump rings)
keyring_hole_dia = 4.2; // [2.5:0.2:7.0]

// Keychain lug wall width around hole (mm; >= 1.8mm prevents snapping on FDM!)
keyring_wall = 1.9; // [1.4:0.1:3.2]

// Keychain lug thickness (mm)
keyring_lug_thick = 3.2; // [2.2:0.2:5.0]

// Drill center through-hole for metal Beadable Keychain / Bookmark Rods (in modular & stack modes)
enable_bead_hole = true;

// Beadable rod through-hole diameter (mm; 3.5mm clears standard 2.0-2.5mm rods + 3mm threaded ends)
bead_hole_dia = 3.5; // [2.0:0.1:6.0]

// Slip-fit clearance per side between Modular Outer Cover and Inner Page Block (mm)
modular_slip_clearance = 0.16; // [0.08:0.02:0.35]

/* [4. Custom Spine & Front Cover Text] */

// Custom title along the book spine (leave blank "" for no spine text)
spine_title = "";

// Spine text style (Raised curved relief or Debossed engraved text)
spine_text_mode = "raised"; // [raised:Raised Curved Relief (0.65mm), debossed:Engraved / Debossed (-0.55mm)]

// Spine font size (mm; auto-scales visually with book thickness)
spine_font_size = 4.0; // [2.4:0.2:8.0]

// Custom title on the front cover (leave blank "" for no front cover text)
cover_title = "";

// Optional second line on the front cover (leave blank "" for single line)
cover_subtitle = "";

// Front cover text style
cover_text_mode = "debossed"; // [debossed:Engraved / Blind-Debossed (-0.45mm), raised:Raised Embossed (+0.60mm)]

// Front cover font size (mm)
cover_font_size = 3.6; // [2.2:0.2:8.0]

// Font family for spine and cover lettering
font_family = "Liberation Serif:style=Bold Italic"; // [Liberation Serif:style=Bold Italic:Classic Book Serif Bold Italic, Liberation Serif:style=Bold:Classic Hardcover Serif Bold, Liberation Sans:style=Bold:Clean Modern Sans Bold, Segoe Script:style=Bold:Cursive Script]

/* [5. Book Stack & Stopper Bead Options] */

// Number of staggered books in `book_stack` mode
stack_book_count = 3; // [2:2-Book Duo Stack, 3:3-Book Trio Pile, 4:4-Book Tall Tower]

// How the `book_stack` attaches (`bead_rod` = vertical Ø3.5mm rod channel; `top_loop` = hanging ornament eyelet)
stack_mount_mode = "bead_rod"; // [bead_rod:Vertical Ø3.5mm Beadable Rod Channel, top_loop:Top Hanging Ornament / Keychain Loop, solid_display:Solid Desk / Shelf Mini Book Pile]

// Stopper / finial bead style (`finial_bead` mode)
finial_style = "fluted_lantern"; // [fluted_lantern:Fluted Pumpkin / Lantern Bead, classic_baluster:Classic Turned Baluster Bead, smooth_sphere:Smooth Faceted Rondelle Bead]

// Outer diameter of the stopper bead (mm)
finial_outer_dia = 10.5; // [7.5:0.5:18.0]

// Height of the stopper bead along the rod (mm)
finial_height = 11.5; // [6.0:0.5:20.0]

/* [6. Arched Mini Bookshelf Options] */

// Number of shelf tiers in `mini_bookshelf` mode
shelf_tiers = 3; // [1:1-Tier Mini Desk Stand, 2:2-Tier Shelf, 3:3-Tier Classic Bookcase, 4:4-Tier Tall TBR Tower]

// How many mini books fit side-by-side per shelf (auto-calculates shelf inner width!)
books_per_shelf = 9; // [4:1:16]

// Extra vertical finger clearance above books inside each shelf bay (mm)
shelf_headroom = 6.5; // [3.0:0.5:15.0]

// Outer wall & shelf thickness of the bookcase (mm)
shelf_wall_thick = 3.2; // [2.4:0.2:5.0]

// Top decoration on the arched bookshelf
shelf_topper_style = "satin_bow_slim_arch"; // [satin_bow_slim_arch:Pleated Satin Bow on Slim #14 Arch (V3 Slim Top), satin_swallowtail_bow:Pleated Satin Bow with Tall Header (V2), sculpted_bow:Classic Sculpted Ribbon Bow (V1), charm_socket:Ø3.6mm Top Socket (Mount Any Charm / Bow), clean_arch:Clean Classic Slim Arch (No Topper)]

// Interior back wall finish behind the books (`wood_ribbing` = vertical beadboard / shiplap wood paneling!)
shelf_back_style = "smooth"; // [smooth:Classic Smooth Back Wall, wood_ribbing:Vertical Wood-Paneling / Beadboard Grooves]

// Center-to-center wood plank spacing when `shelf_back_style = "wood_ribbing"` (mm; 5.6mm = 13 grooves on 9-book shelf)
shelf_wood_plank_pitch = 5.6; // [4.0:0.2:10.0]

// Depth of the vertical wood-paneling grooves (mm; prints facing +Z for razor-sharp detail!)
shelf_wood_groove_depth = 0.80; // [0.40:0.05:1.40]

// Recess interior horizontal shelves 1.6mm behind the outer arch frame (boutique furniture border look)
shelf_recessed_dividers = false;

// Add integrated bottom side-leg feet under the bottom shelf rail
shelf_has_feet = false;

/* [Hidden] */
$fn = 64;
eps = 0.02;

half_t  = book_thick / 2;
inner_z = max(0.8, half_t - cover_thick);

// ============================================================================
// CORE GEOMETRY HELPERS
// ============================================================================

// 2D footprint of one cover board (from x = half_t to book_width, y = 0 to book_height)
// with rounded fore-edge corners at x = book_width
module cover_board_2d(w, h, x_start, r_corner) {
    rc = min(r_corner, (w - x_start) * 0.45, h * 0.25);
    hull() {
        square([eps, h]);
        translate([w - x_start - rc, rc])
            circle(r = rc);
        translate([w - x_start - rc, h - rc])
            circle(r = rc);
    }
}

// Raised horizontal binding bands wrapping 180 deg around the rounded spine
module spine_hub_bands(h, r_spine, band_count) {
    band_r_extra = 0.48;
    band_w = 1.35;
    positions = (band_count == 2)
        ? [0.16, 0.84]
        : (band_count == 4)
            ? [0.11, 0.21, 0.79, 0.89]
            : [];
    for (p = positions) {
        y_pos = h * p;
        translate([r_spine, y_pos, 0])
            rotate([-90, 0, 0])
                intersection() {
                    // Tapered band profile so upright printing has 45-deg self-supporting shoulders
                    union() {
                        translate([0, 0, -band_w/2 - band_r_extra])
                            cylinder(h = band_r_extra + eps, r1 = r_spine, r2 = r_spine + band_r_extra);
                        translate([0, 0, -band_w/2])
                            cylinder(h = band_w, r = r_spine + band_r_extra);
                        translate([0, 0, band_w/2 - eps])
                            cylinder(h = band_r_extra + eps, r1 = r_spine + band_r_extra, r2 = r_spine);
                    }
                    // Keep flush with flat front/back covers (|z| <= r_spine) and overlap 0.3mm into cover boards
                    translate([-r_spine - band_r_extra - 1, -r_spine, -band_w - band_r_extra - 1])
                        cube([r_spine + band_r_extra + 1.3, 2 * r_spine, 2 * (band_w + band_r_extra + 1)]);
                }
    }
}

// Curved text conforming cleanly to the cylindrical spine
module spine_curved_text_solid(title_str, h, r_spine, relief_h, embed_d) {
    if (len(title_str) > 0) {
        intersection() {
            translate([r_spine + embed_d, h / 2, 0])
                rotate([90, 0, -90])
                    linear_extrude(height = r_spine + embed_d + relief_h + 1.0, convexity = 8)
                        text(
                            text = title_str,
                            size = min(spine_font_size, r_spine * 1.45),
                            font = font_family,
                            halign = "center",
                            valign = "center"
                        );
            translate([r_spine, -1, 0])
                rotate([-90, 0, 0])
                    cylinder(h = h + 2, r = r_spine + relief_h);
        }
    }
}

// Decorative front-cover frame groove (at top cover z = +half_t)
module front_cover_frame_cut(w, h, r_spine, style_name, cut_depth = 0.42) {
    if (style_name != "none") {
        margin = 2.1;
        fx0 = r_spine + 1.1;
        fw  = w - fx0 - margin;
        fh  = h - 2 * margin;
        line_w = 0.70;
        if (fw > 3.5 && fh > 6.0) {
            translate([0, 0, half_t - cut_depth])
                linear_extrude(height = cut_depth + 0.2) {
                    if (style_name == "classic_inset") {
                        difference() {
                            offset(r = 0.6)
                                translate([fx0 + 0.6, margin + 0.6])
                                    square([fw - 1.2, fh - 1.2]);
                            offset(r = 0.2)
                                translate([fx0 + 0.6 + line_w, margin + 0.6 + line_w])
                                    square([max(0.5, fw - 1.2 - 2 * line_w), max(0.5, fh - 1.2 - 2 * line_w)]);
                        }
                    } else if (style_name == "arched_window") {
                        arch_r = (fw - 1.2) / 2;
                        body_h = max(1.0, fh - 1.2 - arch_r);
                        difference() {
                            hull() {
                                translate([fx0 + 0.6, margin + 0.6])
                                    square([fw - 1.2, body_h]);
                                translate([fx0 + fw / 2, margin + 0.6 + body_h])
                                    circle(r = arch_r);
                            }
                            offset(delta = -line_w)
                                hull() {
                                    translate([fx0 + 0.6, margin + 0.6])
                                        square([fw - 1.2, body_h]);
                                    translate([fx0 + fw / 2, margin + 0.6 + body_h])
                                        circle(r = arch_r);
                                }
                        }
                    }
                }
        }
    }
}

// Front cover text solid (for raised or debossed lettering on z = +half_t)
module front_cover_text_solid(z_base, extrude_h) {
    cx = (half_t + book_width) / 2 + 0.3;
    cy = book_height / 2;
    if (len(cover_title) > 0) {
        translate([cx, cy + (len(cover_subtitle) > 0 ? cover_font_size * 0.65 : 0), z_base])
            linear_extrude(height = extrude_h, convexity = 6)
                text(
                    text = cover_title,
                    size = cover_font_size,
                    font = font_family,
                    halign = "center",
                    valign = "center"
                );
    }
    if (len(cover_subtitle) > 0) {
        translate([cx, cy - cover_font_size * 0.85, z_base])
            linear_extrude(height = extrude_h, convexity = 6)
                text(
                    text = cover_subtitle,
                    size = cover_font_size * 0.72,
                    font = font_family,
                    halign = "center",
                    valign = "center"
                );
    }
}

// Page block for single-piece books (includes subtle page grooves + 45-deg upper lip transition for zero overhang)
module single_piece_page_block() {
    px0 = max(cover_thick + 0.2, half_t - inner_z + 0.1);
    pw  = book_width - cover_overhang - px0;
    ph  = book_height - 2 * cover_overhang;
    rc_p = max(0.3, corner_radius - cover_overhang * 0.5);

    difference() {
        union() {
            // Main recessed page block
            translate([px0, cover_overhang, -inner_z - 0.15])
                linear_extrude(height = 2 * inner_z + 0.30)
                    cover_board_2d(px0 + pw, ph, px0, rc_p);

            // 45-deg self-supporting bevel up into the top cover overhang so flat printing needs zero supports!
            chamf = min(cover_overhang * 0.75, inner_z * 0.45);
            hull() {
                translate([px0, cover_overhang, inner_z - chamf])
                    linear_extrude(height = 0.05)
                        cover_board_2d(px0 + pw, ph, px0, rc_p);
                translate([px0, cover_overhang - chamf, inner_z - 0.02])
                    linear_extrude(height = 0.10)
                        cover_board_2d(px0 + pw + chamf, ph + 2 * chamf, px0, rc_p + chamf * 0.5);
            }
        }

        // Micro page-riffle striation grooves around fore-edge, top, and bottom page faces
        if (enable_page_grooves) {
            groove_step = 0.80;
            groove_d = 0.28;
            n_grooves = floor((2 * inner_z - 1.2) / groove_step);
            for (i = [0 : n_grooves - 1]) {
                gz = -inner_z + 0.70 + i * groove_step;
                // Fore-edge groove
                translate([book_width - cover_overhang - groove_d, cover_overhang - 0.5, gz])
                    cube([groove_d + 1.0, ph + 1.0, 0.34]);
                // Top & bottom page edge grooves
                translate([px0, book_height - cover_overhang - groove_d, gz])
                    cube([pw + 1.0, groove_d + 1.0, 0.34]);
                translate([px0, cover_overhang - 1.0, gz])
                    cube([pw + 1.0, groove_d + 1.0, 0.34]);
            }
        }
    }
}

// Reinforced FDM Keychain Bail / Lug (centered on Z = 0 or resting flush for strength)
module reinforced_keychain_lug() {
    outer_r = keyring_hole_dia / 2 + keyring_wall;
    lug_t   = min(keyring_lug_thick, book_thick - 0.4);

    if (keychain_style == "top_tab") {
        // Strong rounded tab extending from top center of book, rooted deep into cover & page block
        lug_x = book_width * 0.52;
        lug_y = book_height + outer_r * 0.55;
        difference() {
            hull() {
                translate([lug_x, lug_y, -half_t])
                    cylinder(h = lug_t, r = outer_r);
                translate([lug_x - outer_r * 1.15, book_height - 3.5, -half_t])
                    cube([outer_r * 2.30, 3.5, lug_t]);
            }
            translate([lug_x, lug_y, -half_t - 1])
                cylinder(h = lug_t + 2, d = keyring_hole_dia);
        }
    } else if (keychain_style == "spine_shoulder") {
        // Tucked strong bail emerging from upper spine shoulder (rests flat on Z = 0 back face!)
        lug_x = half_t * 0.85;
        lug_y = book_height + outer_r * 0.52;
        difference() {
            hull() {
                translate([lug_x, lug_y, -half_t])
                    cylinder(h = lug_t, r = outer_r);
                translate([half_t, book_height - 4.0, -half_t])
                    cylinder(h = lug_t, r = min(half_t * 0.92, outer_r));
            }
            translate([lug_x, lug_y, -half_t - 1])
                cylinder(h = lug_t + 2, d = keyring_hole_dia);
        }
    } else if (keychain_style == "dainty_slim_top" || keychain_style == "dainty_slim_spine") {
        dainty_slim_eyelet(
            w = book_width,
            h = book_height,
            z_bottom = -half_t,
            on_spine = (keychain_style == "dainty_slim_spine")
        );
    } else if (keychain_style == "center_page_arch") {
        center_page_arch_loop(
            x_center = (max(cover_thick + 0.2, half_t - inner_z + 0.1) + book_width - cover_overhang) / 2,
            y_page_wall = book_height - cover_overhang,
            cover_lip = cover_overhang
        );
    }
}

// Center-of-Pages U-Arch Loop (emerges straight out of the middle Z=0 of the recessed top page block!)
// Includes deep internal anchor tangs + hidden root fillets inside the cover overhang to reduce peel/shear stress!
module center_page_arch_loop(x_center, y_page_wall, cover_lip) {
    r_in     = slim_loop_hole_dia / 2;
    w_wire   = slim_loop_wall;
    r_out    = r_in + w_wire;
    z_th     = slim_loop_thick;
    // Extend straight legs just enough so the inner hole clears the cover overhang cleanly!
    leg_ext  = max(0.55, cover_lip - r_in * 0.20);
    tang_d   = 3.6; // deep continuous-perimeter rebar anchor inside page block
    bevel_z  = min(0.28, z_th * 0.22);

    translate([x_center, y_page_wall, 0]) {
        minkowski() {
            translate([0, 0, -z_th / 2 + bevel_z])
                linear_extrude(height = z_th - 2 * bevel_z, convexity = 8)
                    offset(delta = -bevel_z)
                        difference() {
                            union() {
                                // Main U-stirrup body + deep anchor tang
                                translate([-r_out, -tang_d])
                                    square([2 * r_out, tang_d + leg_ext]);
                                translate([0, leg_ext])
                                    circle(r = r_out, $fn = 56);
                                // Hidden stress-relief root fillets tucked inside the recessed page wall!
                                difference() {
                                    translate([-r_out - 0.65, -0.50])
                                        square([2 * (r_out + 0.65), 1.15]);
                                    for (sx = [-1, 1])
                                        translate([sx * (r_out + 0.65), 0.65])
                                            circle(r = 0.65, $fn = 32);
                                }
                            }
                            // U-shaped inner keyhole opening
                            hull() {
                                translate([0, leg_ext])
                                    circle(r = r_in, $fn = 48);
                                translate([-r_in, 0.35])
                                    square([2 * r_in, max(0.1, leg_ext - 0.35)]);
                            }
                        }
            union() {
                translate([0, 0, -bevel_z])
                    cylinder(h = bevel_z, r1 = 0, r2 = bevel_z, $fn = 16);
                cylinder(h = bevel_z, r1 = bevel_z, r2 = 0, $fn = 16);
            }
        }
    }
}

// Dainty Slim Jewelry-Style Keychain Eyelet (1.2mm ring wall x 1.4mm thick on Z=0!)
// Extends purely in +Y above the top edge so 100% of Front Cover, Spine & Back Cover stay unobstructed for stickers!
module dainty_slim_eyelet(w, h, z_bottom, on_spine = false) {
    r_hole  = slim_loop_hole_dia / 2;
    r_outer = r_hole + slim_loop_wall;
    lt      = slim_loop_thick;
    lx      = on_spine ? max(r_outer * 0.95, w * 0.20) : (w * 0.52);
    ly      = h + r_outer * 0.68;

    difference() {
        union() {
            // Circular dainty ring
            translate([lx, ly, z_bottom])
                cylinder(h = lt, r = r_outer, $fn = 56);
            // Narrow tapered neck anchoring smoothly into the book body (never wider than the ring!)
            hull() {
                translate([lx, ly - r_outer * 0.35, z_bottom])
                    cylinder(h = lt, r = r_outer * 0.82, $fn = 40);
                translate([lx - r_outer * 0.72, h - 2.4, z_bottom])
                    cube([r_outer * 1.44, 2.4, lt]);
            }
        }
        translate([lx, ly, z_bottom - 0.5])
            cylinder(h = lt + 1.0, r = r_hole, $fn = 48);
    }
}

// ============================================================================
// SMOOTH STICKER-WRAP / DUST-JACKET MINI BOOK (1.00" x 0.65" x 0.20" DEFAULT)
// Zero spine ridges, zero cover insets — 100% smooth wrap surface for stickers!
// Supports true 2-Color AMS split via `sticker_color_part` ("complete" | "cover_only" | "pages_only"):
//   - `cover_only` = Outer hardcover shell + rounded spine (+ SlimTop/SlimSpine loop if keychain)
//   - `pages_only` = Exact Boolean-complement inner 5-groove page block (0.000mm overlap, 0.000mm gap!)
// ============================================================================

module sticker_wrap_cover_shell_local(with_keychain = false) {
    sw  = sticker_book_width;
    sh  = sticker_book_height;
    st  = sticker_book_thick;
    shz = st / 2;
    sc_cov = clamp_val(st * 0.17, 0.75, 1.25);
    s_inz  = max(0.70, shz - sc_cov);
    s_rc   = 0.55; // crisp fore-edge corner so rectangular book-cover stickers align cleanly!

    union() {
        // Completely smooth outer dust-jacket cover + smooth rounded spine (zero ridges, zero frames!)
        difference() {
            union() {
                translate([shz, 0, 0])
                    rotate([-90, 0, 0])
                        cylinder(h = sh, r = shz, $fn = 64);
                translate([shz, 0, -shz])
                    linear_extrude(height = st)
                        cover_board_2d(sw, sh, shz, s_rc);
            }
            hull() {
                translate([shz, -0.5, -s_inz])
                    cube([sw - shz + 2.0, sh + 1.0, 2 * s_inz]);
                translate([shz, -0.5, 0])
                    rotate([-90, 0, 0])
                        cylinder(h = sh + 1.0, r = max(0.25, s_inz - 0.12), $fn = 48);
            }
        }

        // Bottom-flush dainty slim loop stays monolithically fused to the Cover color (maximum ring strength!)
        if (with_keychain && sticker_loop_position != "center_page_arch") {
            dainty_slim_eyelet(
                w = sw,
                h = sh,
                z_bottom = -shz,
                on_spine = (sticker_loop_position == "slim_spine")
            );
        }
    }
}

module sticker_wrap_pages_block_local(with_keychain = false, exact_throat_hull = false) {
    sw  = sticker_book_width;
    sh  = sticker_book_height;
    st  = sticker_book_thick;
    shz = st / 2;
    sc_cov  = clamp_val(st * 0.17, 0.75, 1.25);
    sc_over = clamp_val(st * 0.18, 0.75, 1.20);
    s_inz   = max(0.70, shz - sc_cov);

    px0    = shz;
    pw     = sw - sc_over - shz;
    ph     = sh - 2 * sc_over;
    chamf  = min(sc_over * 0.65, s_inz * 0.34);
    nose_r = max(0.30, s_inz - 0.10);

    union() {
        difference() {
            union() {
                if (exact_throat_hull) {
                    // Exact hull matching the curved U-spine cavity (slightly oversized before cover subtraction -> 0 gap!)
                    hull() {
                        translate([shz, sc_over, 0])
                            rotate([-90, 0, 0])
                                cylinder(h = ph, r = max(0.30, s_inz - 0.04), $fn = 48);
                        translate([shz, sc_over, -s_inz - 0.12])
                            cube([0.40, ph, 2 * s_inz + 0.24]);
                    }
                } else {
                    // Rounded spine-throat nose so pages seat snugly into the curved U-spine with zero gap
                    translate([shz, sc_over, 0])
                        rotate([-90, 0, 0])
                            cylinder(h = ph, r = nose_r, $fn = 48);
                }

                // Main closed page block anchored cleanly into top & bottom covers
                translate([shz, sc_over, -s_inz - 0.12])
                    linear_extrude(height = 2 * s_inz + 0.24)
                        cover_board_2d(sw - sc_over, ph, shz, 0.35);

                // 45-deg self-supporting upper bevel up into the top cover overhang
                hull() {
                    translate([shz, sc_over, s_inz - chamf])
                        linear_extrude(height = 0.05)
                            cover_board_2d(sw - sc_over, ph, shz, 0.35);
                    translate([shz - chamf * 0.4, sc_over - chamf, s_inz - 0.02])
                        linear_extrude(height = 0.08)
                            cover_board_2d(sw - sc_over + chamf, ph + 2 * chamf, shz - chamf * 0.4, 0.45);
                }
            }

            // Crisp stacked-page riffle grooves across bottom, fore-edge, and top page walls!
            if (enable_page_grooves && !sticker_smooth_pages) {
                n_g      = 5;
                z_bot_g  = -s_inz + 0.34;
                z_top_g  = (s_inz - chamf) - 0.28;
                g_step   = (n_g > 1) ? ((z_top_g - z_bot_g) / (n_g - 1)) : 0;
                g_h      = 0.23;
                g_d      = 0.38;
                x_throat = shz - nose_r - 0.2;

                for (i = [0 : n_g - 1]) {
                    gz = z_bot_g + i * g_step;
                    // Fore-edge page groove
                    translate([sw - sc_over - g_d, sc_over - 0.5, gz])
                        cube([g_d + 1.0, ph + 1.0, g_h]);
                    // Bottom page-edge groove (runs right into the curved spine throat!)
                    translate([x_throat, sc_over - 1.0, gz])
                        cube([sw - sc_over - x_throat + 1.0, g_d + 1.0, g_h]);
                    // Top page-edge groove
                    translate([x_throat, sh - sc_over - g_d, gz])
                        cube([sw - sc_over - x_throat + 1.0, g_d + 1.0, g_h]);
                }
            }
        }

        // Center-of-pages U-arch emerges from the middle of the page block -> stays with Pages part!
        if (with_keychain && sticker_loop_position == "center_page_arch") {
            center_page_arch_loop(
                x_center = px0 + pw / 2,
                y_page_wall = sh - sc_over,
                cover_lip = sc_over
            );
        }
    }
}

module sticker_wrap_book_complete(with_keychain = false) {
    shz = sticker_book_thick / 2;

    translate([0, 0, shz]) {
        if (sticker_color_part == "cover_only") {
            sticker_wrap_cover_shell_local(with_keychain = with_keychain);
        } else if (sticker_color_part == "pages_only") {
            // Exact Boolean complement: 0.000 mm volumetric overlap with cover & 0.000 mm gap!
            difference() {
                sticker_wrap_pages_block_local(with_keychain = with_keychain, exact_throat_hull = true);
                sticker_wrap_cover_shell_local(with_keychain = with_keychain);
            }
        } else {
            union() {
                sticker_wrap_cover_shell_local(with_keychain = with_keychain);
                sticker_wrap_pages_block_local(with_keychain = with_keychain, exact_throat_hull = false);
            }
        }
    }
}

// Complete 1-piece book (placed flat on Z = 0 print bed!)
module single_book_complete(with_keychain = false) {
    translate([0, 0, half_t]) {
        difference() {
            union() {
                // Remove debossed spine slice placeholder bug by building clean 1-piece union
                book_outer_cover_clean();
                single_piece_page_block();
                if (with_keychain && keychain_style != "corner_hole")
                    reinforced_keychain_lug();
            }
            if (with_keychain && keychain_style == "corner_hole") {
                hole_x = max(half_t + 1.2, keyring_hole_dia / 2 + 2.2);
                hole_y = book_height - max(cover_overhang + 1.5, keyring_hole_dia / 2 + 2.2);
                translate([hole_x, hole_y, -half_t - 1])
                    cylinder(h = book_thick + 2, d = keyring_hole_dia);
            }
        }
    }
}

// Clean outer hardcover shell without any accidental helper cuts
module book_outer_cover_clean() {
    difference() {
        union() {
            translate([half_t, 0, 0])
                rotate([-90, 0, 0])
                    cylinder(h = book_height, r = half_t);

            translate([half_t, 0, -half_t])
                linear_extrude(height = book_thick)
                    cover_board_2d(book_width, book_height, half_t, corner_radius);

            if (spine_bands > 0)
                spine_hub_bands(book_height, half_t, spine_bands);

            if (len(spine_title) > 0 && spine_text_mode == "raised")
                spine_curved_text_solid(spine_title, book_height, half_t, 0.65, 0.80);

            if ((len(cover_title) > 0 || len(cover_subtitle) > 0) && cover_text_mode == "raised")
                front_cover_text_solid(half_t - 0.15, 0.75);
        }

        // Interior page cavity
        hull() {
            translate([half_t, -0.5, -inner_z])
                cube([book_width - half_t + 2.0, book_height + 1.0, 2 * inner_z]);
            translate([half_t, -0.5, 0])
                rotate([-90, 0, 0])
                    cylinder(h = book_height + 1.0, r = max(0.3, inner_z - 0.15));
        }

        // Debossed curved spine lettering
        if (len(spine_title) > 0 && spine_text_mode == "debossed")
            translate([-0.55, 0, 0])
                spine_curved_text_solid(spine_title, book_height, half_t + 0.55, 0.80, 0.55);

        // Front cover decorative frame
        front_cover_frame_cut(book_width, book_height, half_t, cover_frame_style, 0.42);

        // Front cover debossed lettering
        if ((len(cover_title) > 0 || len(cover_subtitle) > 0) && cover_text_mode == "debossed")
            front_cover_text_solid(half_t - 0.48, 0.70);
    }
}

// ============================================================================
// 2-PIECE MODULAR BOOK (OUTER COVER SHELL + SLIP-FIT PAGE INSERT)
// ============================================================================

// Outer Cover Shell oriented UPRIGHT on its bottom edge (Z = 0) so the U-channel
// and curved spine text print 100% support-free!
module modular_outer_cover_part() {
    translate([0, half_t, 0])
        rotate([90, 0, 0]) {
            difference() {
                book_outer_cover_clean();
                if (enable_bead_hole) {
                    // Center through-hole for metal beadable keychain/bookmark rod
                    // Subtle 0.25mm teardrop crown along +Y (which becomes +Z upright) for crisp bridging
                    translate([book_width * 0.52, book_height / 2, -half_t - 1]) {
                        cylinder(h = book_thick + 2, d = bead_hole_dia);
                        hull() {
                            cylinder(h = book_thick + 2, d = bead_hole_dia * 0.72);
                            translate([0, bead_hole_dia * 0.56, 0])
                                cylinder(h = book_thick + 2, d = 0.5);
                        }
                    }
                }
            }
        }
}

// Slip-fit Inner Page Block oriented FLAT on Z = 0 for fast, strong, zero-AMS printing
module modular_inner_pages_part() {
    tol = modular_slip_clearance;
    // Cavity starts inside rounded spine around x = half_t - (inner_z - 0.15)
    // Seat cleanly against flat start x_seat = half_t * 0.55 + tol with rounded back nose
    nose_r = max(0.25, inner_z - 0.15 - tol);
    page_z_thick = max(1.2, 2 * (inner_z - tol));
    pw_front = book_width - cover_overhang - half_t;
    ph = book_height - 2 * cover_overhang - 2 * tol;
    rc_p = max(0.3, corner_radius - cover_overhang * 0.5);

    translate([0, 0, page_z_thick / 2]) {
        difference() {
            union() {
                // Rounded back nose that nests snugly inside the spine cavity
                translate([half_t, cover_overhang + tol, 0])
                    rotate([-90, 0, 0])
                        cylinder(h = ph, r = nose_r);

                // Main rectangular/rounded-corner page block
                translate([half_t, cover_overhang + tol, -page_z_thick / 2])
                    linear_extrude(height = page_z_thick)
                        cover_board_2d(half_t + pw_front, ph, half_t, rc_p);
            }

            // Micro page grooves on the 3 outer faces
            if (enable_page_grooves) {
                groove_step = 0.80;
                groove_d = 0.26;
                n_g = floor((page_z_thick - 1.0) / groove_step);
                for (i = [0 : n_g - 1]) {
                    gz = -page_z_thick / 2 + 0.55 + i * groove_step;
                    translate([book_width - cover_overhang - groove_d, cover_overhang, gz])
                        cube([groove_d + 1.0, ph + 1.0, 0.32]);
                    translate([half_t - nose_r, cover_overhang + tol + ph - groove_d, gz])
                        cube([pw_front + nose_r + 1.0, groove_d + 1.0, 0.32]);
                    translate([half_t - nose_r, cover_overhang + tol - 1.0, gz])
                        cube([pw_front + nose_r + 1.0, groove_d + 1.0, 0.32]);
                }
            }

            // Aligned Ø3.5mm Beadable Rod Hole
            if (enable_bead_hole) {
                translate([book_width * 0.52, book_height / 2, -page_z_thick])
                    cylinder(h = page_z_thick * 2, d = bead_hole_dia);
            }
        }
    }
}

// ============================================================================
// STAGGERED BOOK STACK BEAD / ORNAMENT (`book_stack`)
// ============================================================================

module book_stack_assembly() {
    angles = [0, 14, -11, 9];
    offsets_x = [0.0, -0.8, 0.7, -0.5];
    offsets_y = [0.0, 0.6, -0.5, 0.4];
    overlap_z = 0.25; // slight Z overlap guarantees 100% single watertight manifold!
    step_z = book_thick - overlap_z;
    total_h = book_thick + (stack_book_count - 1) * step_z;

    cx = book_width * 0.52;
    cy = book_height / 2;

    difference() {
        union() {
            for (i = [0 : stack_book_count - 1]) {
                translate([cx + offsets_x[i], cy + offsets_y[i], i * step_z])
                    rotate([0, 0, angles[i]])
                        translate([-cx, -cy, 0])
                            single_book_complete(with_keychain = false);
            }

            // Optional top ornament eyelet cap when `stack_mount_mode == "top_loop"`
            if (stack_mount_mode == "top_loop") {
                loop_outer_r = keyring_hole_dia / 2 + keyring_wall;
                translate([cx, cy, total_h - 0.4]) {
                    // Collared pedestal base
                    cylinder(h = 1.6, r1 = loop_outer_r + 1.2, r2 = loop_outer_r * 0.85);
                    // Vertical ornament eyelet ring (teardrop inner hole so zero supports!)
                    translate([0, 0, 1.2 + loop_outer_r * 0.85])
                        rotate([90, 0, 0])
                            difference() {
                                hull() {
                                    cylinder(h = keyring_lug_thick, r = loop_outer_r, center = true);
                                    translate([0, -loop_outer_r * 0.85, 0])
                                        cylinder(h = keyring_lug_thick, r = loop_outer_r * 0.9, center = true);
                                }
                                cylinder(h = keyring_lug_thick + 2, d = keyring_hole_dia, center = true);
                                // Self-supporting 45-deg teardrop peak inside hole
                                hull() {
                                    cylinder(h = keyring_lug_thick + 2, d = keyring_hole_dia * 0.7, center = true);
                                    translate([0, keyring_hole_dia * 0.56, 0])
                                        cylinder(h = keyring_lug_thick + 2, d = 0.5, center = true);
                                }
                            }
                }
            }
        }

        // Clean vertical Ø3.5mm Beadable Rod Channel through entire staggered stack
        if (stack_mount_mode == "bead_rod") {
            translate([cx, cy, -1.0])
                cylinder(h = total_h + 2.0, d = bead_hole_dia);
        }
    }
}

// ============================================================================
// BEADABLE ROD STOPPER / FINIAL BEAD (`finial_bead`)
// ============================================================================

module stopper_finial_bead() {
    r_max = finial_outer_dia / 2;
    h_tot = finial_height;
    collar_r = max(bead_hole_dia / 2 + 1.4, r_max * 0.62);

    difference() {
        union() {
            if (finial_style == "fluted_lantern") {
                // Flat print-bed base collar + fluted pumpkin ribs + top collar
                cylinder(h = 1.2, r1 = collar_r, r2 = collar_r + 0.4);
                translate([0, 0, h_tot - 1.2])
                    cylinder(h = 1.2, r1 = collar_r + 0.4, r2 = collar_r);
                // Central core + 10 radial flutes (max 45-deg lower taper for support-free FDM!)
                hull() {
                    translate([0, 0, 1.0])
                        cylinder(h = 0.4, r = collar_r);
                    translate([0, 0, h_tot / 2])
                        scale([1, 1, (h_tot * 0.42) / (r_max * 0.86)])
                            sphere(r = r_max * 0.86);
                    translate([0, 0, h_tot - 1.4])
                        cylinder(h = 0.4, r = collar_r);
                }
                for (a = [0 : 36 : 324]) {
                    rotate([0, 0, a])
                        hull() {
                            translate([collar_r * 0.55, 0, 1.2])
                                sphere(r = 0.8, $fn = 24);
                            translate([r_max - 1.35, 0, h_tot / 2])
                                scale([1.0, 0.78, (h_tot * 0.34) / 1.35])
                                    sphere(r = 1.35, $fn = 28);
                            translate([collar_r * 0.55, 0, h_tot - 1.2])
                                sphere(r = 0.8, $fn = 24);
                        }
                }
            } else if (finial_style == "classic_baluster") {
                rotate_extrude($fn = 72) {
                    polygon(points = [
                        [0, 0],
                        [collar_r, 0],
                        [collar_r + 0.5, 1.2],
                        [collar_r * 0.82, h_tot * 0.24],
                        [r_max, h_tot * 0.50],
                        [collar_r * 0.82, h_tot * 0.76],
                        [collar_r + 0.5, h_tot - 1.2],
                        [collar_r, h_tot],
                        [0, h_tot]
                    ]);
                }
            } else {
                // Smooth truncated sphere rondelle (45-deg safe lower angle)
                intersection() {
                    translate([0, 0, h_tot / 2])
                        scale([1, 1, (h_tot * 0.56) / r_max])
                            sphere(r = r_max, $fn = 72);
                    cylinder(h = h_tot, r = r_max + 1);
                }
            }
        }

        // Vertical beadable rod hole with micro chamfers top & bottom
        translate([0, 0, -1])
            cylinder(h = h_tot + 2, d = bead_hole_dia);
        translate([0, 0, -0.05])
            cylinder(h = 0.7, d1 = bead_hole_dia + 1.0, d2 = bead_hole_dia);
        translate([0, 0, h_tot - 0.65])
            cylinder(h = 0.7, d1 = bead_hole_dia, d2 = bead_hole_dia + 1.0);
    }
}

// ============================================================================
// WATERTIGHT ARCHED MINI TBR BOOKSHELF (`mini_bookshelf`)
// Prints flat on its back panel (Z = 0) — 100% support-free, super strong!
// ============================================================================

module sculpted_ribbon_bow(scale_f = 1.0) {
    // Oriented on the front arch header/crown (+Z = front face when bookshelf prints flat on Z=0!)
    // Includes a 45-deg self-supporting rear gusset down into the arch wall so 0 supports are needed!
    scale([scale_f, scale_f, scale_f]) {
        union() {
            // Center gathered ribbon knot (slight Z-spin avoids float32 collinear edge with arch apex)
            hull() {
                translate([0, -3.2, -3.5])
                    rotate([0, 0, 5])
                        cylinder(h = 1.0, r = 2.6, $fn = 34);
                translate([0, 0, -0.5])
                    scale([1.15, 1.25, 0.90])
                        rotate([0, 0, 5])
                            sphere(r = 3.1, $fn = 38);
            }

            // Left and right plump sculpted ribbon loops with 45-deg rear support bevel
            for (sx = [-1, 1]) {
                difference() {
                    hull() {
                        translate([sx * 1.2, -3.2, -3.8])
                            cylinder(h = 1.0, r = 2.0, $fn = 32);
                        translate([sx * 7.2, -4.2, -4.2])
                            cylinder(h = 1.0, r = 2.4, $fn = 32);
                        translate([sx * 1.2, 0.2, -1.2])
                            cylinder(h = 3.2, r = 2.0, $fn = 36);
                        translate([sx * 8.0, 1.8, -1.4])
                            rotate([0, 0, sx * 14])
                                scale([1.15, 1.50, 1.0])
                                    cylinder(h = 3.6, r = 3.5, $fn = 44);
                    }
                    // Decorative front dimple inside each bow loop (blind pocket so 100% manifold!)
                    translate([sx * 6.0, 1.4, 0.8])
                        rotate([0, 0, sx * 14])
                            scale([1.45, 0.85, 1.0])
                                cylinder(h = 2.5, r1 = 1.3, r2 = 2.0, $fn = 36);
                }

                // Flowing ribbon tails draped onto the front arch frieze
                hull() {
                    translate([sx * 1.4, -0.8, -1.5])
                        cylinder(h = 3.2, r = 1.7, $fn = 32);
                    translate([sx * 5.8, -7.8, -1.5])
                        rotate([0, 0, sx * -26])
                            scale([1.35, 0.65, 1.0])
                                cylinder(h = 2.9, r = 2.1, $fn = 32);
                }
            }
        }
    }
}

// ============================================================================
// V2 PLEATED SATIN BUTTERFLY BOW WITH SWALLOWTAIL V-TAILS (`satin_swallowtail_bow`)
// True C-infinity procedural polyhedron ribbon lofts: wrapped pillowed center
// knot, wide flared radial-pleated satin loops, and V-notched swallowtail ribbons!
// 100% self-supporting when bookshelf prints flat on Z = 0 (0 supports!).
// ============================================================================

function closed_grid_faces(nu, nv) =
    let(
        nt = (nu + 1) * (nv + 1),
        T  = function(i, j) i * (nv + 1) + j,
        B  = function(i, j) nt + i * (nv + 1) + j,
        top_f = [
            for (i = [0 : nu - 1], j = [0 : nv - 1], tri = [
                [T(i, j), T(i, j + 1), T(i + 1, j + 1)],
                [T(i, j), T(i + 1, j + 1), T(i + 1, j)]
            ]) tri
        ],
        bot_f = [
            for (i = [0 : nu - 1], j = [0 : nv - 1], tri = [
                [B(i, j), B(i + 1, j), B(i + 1, j + 1)],
                [B(i, j), B(i + 1, j + 1), B(i, j + 1)]
            ]) tri
        ],
        left_f = [
            for (j = [0 : nv - 1], tri = [
                [T(0, j + 1), T(0, j), B(0, j)],
                [T(0, j + 1), B(0, j), B(0, j + 1)]
            ]) tri
        ],
        right_f = [
            for (j = [0 : nv - 1], tri = [
                [T(nu, j), T(nu, j + 1), B(nu, j + 1)],
                [T(nu, j), B(nu, j + 1), B(nu, j)]
            ]) tri
        ],
        low_f = [
            for (i = [0 : nu - 1], tri = [
                [T(i, 0), T(i + 1, 0), B(i + 1, 0)],
                [T(i, 0), B(i + 1, 0), B(i, 0)]
            ]) tri
        ],
        high_f = [
            for (i = [0 : nu - 1], tri = [
                [T(i + 1, nv), T(i, nv), B(i, nv)],
                [T(i + 1, nv), B(i, nv), B(i + 1, nv)]
            ]) tri
        ]
    )
    concat(top_f, bot_f, left_f, right_f, low_f, high_f);

// 1. Wrapped Pillowed Satin Center Knot (with authentic horizontal satin gather pinch)
module satin_bow_knot_mesh() {
    nu = 25;
    nv = 24;
    kw = 7.6;
    kh = 7.8;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u = i / nu,
                v = j / nv,
                su = 2 * u - 1,
                sv = 2 * v - 1,
                // Subtle wrapped-ribbon waist pinch
                waist_x = 1.0 - 0.09 * (1 - sv * sv),
                waist_y = 1.0 - 0.08 * (1 - su * su),
                x = (kw / 2) * su * waist_x,
                y = (kh / 2) * sv * waist_y,
                edge_falloff = pow(max(0.0, 1.0 - pow(abs(su), 3.2)), 0.48)
                             * pow(max(0.0, 1.0 - pow(abs(sv), 2.5)), 0.52),
                // Soft twin horizontal gather folds like wrapped satin band in reference
                gather = 0.22 * cos(sv * 260) * (1 - 0.5 * su * su),
                z = 1.4 + (4.25 + gather) * edge_falloff
            )
            [x, y, z]
    ];

    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u = i / nu,
                v = j / nv,
                su = 2 * u - 1,
                sv = 2 * v - 1,
                x = (kw / 2 + 1.4) * su,
                y = (kh / 2 + 1.2) * sv - 1.2
            )
            [x, y, -3.2]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 6);
}

// 2. Right (+X) Plump Rounded Radial-Pleated Satin Butterfly Loop (Soft D-Fold Outer Corners!)
module satin_bow_right_loop_mesh() {
    nu = 34;
    nv = 30;
    x_in  = 1.8;
    x_out = 19.0;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                sv = 2 * v - 1,
                s_u = u * u * (3 - 2 * u),
                // Peak height around u=0.72, then round off smoothly into a plump curved ribbon fold (no pointed horn tips!)
                outer_taper = 1.0 - 0.28 * pow(max(0.0, (u - 0.66) / 0.34), 2.0),
                half_h = (2.8 + 6.8 * sin(pow(u, 0.72) * 96)) * outer_taper,
                // Gentle, natural 6-deg upward lift that curves back down softly at outer fold
                y_mid  = 1.15 * sin(u * 125),
                // Generous D-shaped corner rounding in X so upper & lower outer corners curve smoothly like folded satin!
                x_span = (x_out - x_in) * sin(u * 90),
                x_corner_round = -3.8 * pow(u, 2.2) * pow(abs(sv), 2.1),
                x = x_in + max(0.2, x_span + x_corner_round),
                y = y_mid + sv * half_h,
                // Plump satin pillow + 2 radial gather creases fanning from the knot
                edge_v = pow(max(0.0, 1.0 - pow(abs(sv), 3.0)), 0.44),
                arch_u = 1.9 + 3.25 * sin(pow(u, 0.68) * 156) * edge_v,
                pleats = 0.65 * sin(pow(u, 0.68) * 180) * pow(1 - u, 0.50) * cos(sv * 300) * edge_v,
                rim_lip = 0.24 * sin(pow(u, 0.8) * 165) * exp(-pow((abs(sv) - 0.78) / 0.16, 2)),
                z = max(0.8, arch_u + pleats + rim_lip)
            )
            [x, y, z]
    ];

    // 45-deg self-supporting rear gusset embedded cleanly into solid arch wall (0 supports!)
    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                sv = 2 * v - 1,
                outer_taper = 1.0 - 0.28 * pow(max(0.0, (u - 0.66) / 0.34), 2.0),
                half_h = (2.3 + 5.3 * sin(pow(u, 0.72) * 96)) * outer_taper,
                y_mid  = 0.5 * sin(u * 125) - 2.6,
                x_span = (x_out - x_in - 1.5) * sin(u * 90),
                x_corner_round = -3.2 * pow(u, 2.2) * pow(abs(sv), 2.1),
                x = (x_in - 0.3) + max(0.1, x_span + x_corner_round),
                y = y_mid + sv * half_h
            )
            [x, y, -4.4]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 8);
}

// 3. Right (+X) Wide Draped Satin Ribbon Tail with Classic V-Notched Swallowtail Tip
//    Sized so all 4 swallowtail tips sit 100% cleanly on the solid arch header above the shelf opening!
module satin_bow_right_tail_mesh() {
    nu = 22;
    nv = 26;
    ang = 30; // jaunty 30-deg outward satin drape matching reference
    dx = sin(ang);
    dy = -cos(ang);
    nx = cos(ang);
    ny = sin(ang);

    anchor_x = 2.3;
    anchor_y = -1.2;
    tail_len = 10.4;
    notch_d  = 3.4;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                su = 2 * u - 1,
                t  = 1.0 - v,
                half_w = 2.8 + 2.0 * pow(t, 0.82),
                dist_along = t * (tail_len + notch_d * abs(su)),
                x = anchor_x + dist_along * dx + (su * half_w) * nx,
                y = anchor_y + dist_along * dy + (su * half_w) * ny,
                edge_u = pow(max(0.0, 1.0 - pow(abs(su), 4.0)), 0.36),
                drape_z  = 1.55 + 1.45 * sin(t * 145) * edge_u,
                gather_z = -0.40 * (1 - t) * cos(su * 180) * edge_u,
                z = max(0.75, drape_z + gather_z)
            )
            [x, y, z]
    ];

    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                su = 2 * u - 1,
                t  = 1.0 - v,
                half_w = 2.4 + 1.75 * pow(t, 0.82),
                dist_along = t * (tail_len - 0.3 + (notch_d - 0.2) * abs(su)),
                x = anchor_x + dist_along * dx + (su * half_w) * nx,
                y = (anchor_y - 0.3) + dist_along * dy + (su * half_w) * ny
            )
            [x, y, -2.0]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 8);
}

module satin_swallowtail_bow(scale_f = 1.0) {
    scale([scale_f, scale_f, scale_f]) {
        union() {
            satin_bow_knot_mesh();
            satin_bow_right_loop_mesh();
            mirror([1, 0, 0])
                satin_bow_right_loop_mesh();
            satin_bow_right_tail_mesh();
            mirror([1, 0, 0])
                satin_bow_right_tail_mesh();
        }
    }
}

// ============================================================================
// V3 SLIM-ARCH PLEATED SATIN BOW (`satin_bow_slim_arch`)
// Mounts the full Pleated Satin Swallowtail Bow directly onto the slim #14
// arch crown (3.68mm slim arch rim — ZERO beefy top header!).
// Every rear `bot_pt` anchors strictly inside the curved slim arch wall with
// <= 41-deg self-supporting bevels when printed flat on Z = 0 (0 supports!).
// ============================================================================

function slim_arch_y_out(x_mm, circ_r, half_hdr) =
    half_hdr - (circ_r - sqrt(max(1.0, circ_r * circ_r - x_mm * x_mm)));

function slim_arch_y_in(x_mm, r_in, half_hdr) =
    -half_hdr - (r_in - sqrt(max(1.0, r_in * r_in - x_mm * x_mm)));

function slim_arch_y_mid(x_mm, circ_r, r_in, half_hdr) =
    0.5 * (slim_arch_y_out(x_mm, circ_r, half_hdr) + slim_arch_y_in(x_mm, r_in, half_hdr));

function slim_arch_half_t(x_mm, circ_r, r_in, half_hdr) =
    max(0.9, 0.5 * (slim_arch_y_out(x_mm, circ_r, half_hdr) - slim_arch_y_in(x_mm, r_in, half_hdr)));

module satin_bow_knot_slim_mesh(sf, circ_r, r_in, half_hdr, lift_y, z_anchor) {
    nu = 25; // Odd nu prevents coplanar meridian vertex at X = outer_w/2 in float32 STL!
    nv = 24;
    kw = 7.3 * sf;
    kh = 7.5 * sf;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u = i / nu,
                v = j / nv,
                su = 2 * u - 1,
                sv = 2 * v - 1,
                waist_x = 1.0 - 0.09 * (1 - sv * sv),
                waist_y = 1.0 - 0.08 * (1 - su * su),
                x = (kw / 2) * su * waist_x,
                y = lift_y + (kh / 2) * sv * waist_y,
                edge_falloff = pow(max(0.0, 1.0 - pow(abs(su), 3.2)), 0.48)
                             * pow(max(0.0, 1.0 - pow(abs(sv), 2.5)), 0.52),
                gather = 0.22 * sf * cos(sv * 260) * (1 - 0.5 * su * su),
                z = (1.35 + 4.15 * edge_falloff) * sf + gather * edge_falloff
            )
            [x, y, z]
    ];

    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u = i / nu,
                v = j / nv,
                su = 2 * u - 1,
                sv = 2 * v - 1,
                xb = (kw * 0.44) * su,
                ym = slim_arch_y_mid(xb, circ_r, r_in, half_hdr),
                ht = max(0.45, slim_arch_half_t(xb, circ_r, r_in, half_hdr) - 0.65),
                yb = ym + sv * ht
            )
            [xb, yb, -min(z_anchor, 6.2 * sf)]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 6);
}

module satin_bow_right_loop_slim_mesh(sf, circ_r, r_in, half_hdr, lift_y, z_anchor) {
    nu = 34;
    nv = 30;
    x_in  = 1.75 * sf;
    x_out = 18.2 * sf;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                sv = 2 * v - 1,
                outer_taper = 1.0 - 0.28 * pow(max(0.0, (u - 0.66) / 0.34), 2.0),
                half_h = (2.65 + 6.45 * sin(pow(u, 0.72) * 96)) * outer_taper * sf,
                y_mid  = lift_y + (1.05 * sin(u * 125)) * sf,
                // Generous D-shaped corner rounding in X with strictly positive dx/du > 0 everywhere (zero rim fold-under!)
                corner_scale = 1.0 - 0.22 * pow(abs(sv), 2.2),
                x = x_in + (x_out - x_in) * (0.18 * u + 0.82 * sin(u * 90)) * corner_scale,
                y = y_mid + sv * half_h,
                edge_v = pow(max(0.0, 1.0 - pow(abs(sv), 3.0)), 0.44),
                arch_u = (1.75 + 3.15 * sin(pow(u, 0.68) * 156) * edge_v) * sf,
                pleats = (0.62 * sin(pow(u, 0.68) * 180) * pow(1 - u, 0.50) * cos(sv * 300) * edge_v) * sf,
                rim_lip = (0.22 * sin(pow(u, 0.8) * 165) * exp(-pow((abs(sv) - 0.78) / 0.16, 2))) * sf,
                z = max(0.85 * sf, arch_u + pleats + rim_lip)
            )
            [x, y, z]
    ];

    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                sv = 2 * v - 1,
                xb = (1.45 * sf) + (13.2 * sf) * (0.25 * u + 0.75 * sin(u * 90)) * (1.0 - 0.18 * pow(abs(sv), 2.2)),
                ym = slim_arch_y_mid(xb, circ_r, r_in, half_hdr),
                ht = max(0.45, slim_arch_half_t(xb, circ_r, r_in, half_hdr) - 0.68),
                yb = ym + sv * ht
            )
            [xb, yb, -z_anchor]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 8);
}

module satin_bow_right_tail_slim_mesh(sf, circ_r, r_in, half_hdr, lift_y, z_anchor) {
    nu = 22;
    nv = 26;
    ang = 34; // Splayed 34-deg satin drape framing the open top arch below the slim rim!
    dx = sin(ang);
    dy = -cos(ang);
    nx = cos(ang);
    ny = sin(ang);

    anchor_x = 2.15 * sf;
    anchor_y = lift_y - 0.95 * sf;
    tail_len = 8.9 * sf;
    notch_d  = 3.05 * sf;

    top_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                su = 2 * u - 1,
                t  = 1.0 - v,
                half_w = (2.55 + 1.65 * pow(t, 0.82)) * sf,
                dist_along = t * (tail_len + notch_d * abs(su)),
                x = anchor_x + dist_along * dx + (su * half_w) * nx,
                y = anchor_y + dist_along * dy + (su * half_w) * ny,
                edge_u = pow(max(0.0, 1.0 - pow(abs(su), 4.0)), 0.36),
                drape_z  = (1.45 + 1.38 * sin(t * 145) * edge_u) * sf,
                gather_z = (-0.38 * (1 - t) * cos(su * 180) * edge_u) * sf,
                z = max(0.85 * sf, drape_z + gather_z)
            )
            [x, y, z]
    ];

    // Anchor bottom grid monotonically (positive Jacobian!) strictly inside the slim #14 arch wall
    bot_pts = [
        for (i = [0 : nu], j = [0 : nv])
            let(
                u  = i / nu,
                v  = j / nv,
                su = 2 * u - 1,
                t  = 1.0 - v,
                xb = (2.0 + 5.2 * t + 1.45 * su) * sf,
                ym = slim_arch_y_mid(xb, circ_r, r_in, half_hdr),
                ht = max(0.48, slim_arch_half_t(xb, circ_r, r_in, half_hdr) - 0.68),
                // Positive Jacobian in (u, v): as u increases (+su), yb increases slightly; as v increases (-t), yb increases!
                band_pos = clamp_val(-0.52 * t + 0.44 * su, -0.98, 0.98),
                yb = ym + band_pos * ht
            )
            [xb, yb, -z_anchor]
    ];

    polyhedron(points = concat(top_pts, bot_pts), faces = closed_grid_faces(nu, nv), convexity = 8);
}

module satin_swallowtail_bow_slim_arch(scale_f, circ_r, r_in, header_band, max_z_depth) {
    half_hdr = header_band * 0.5;
    lift_y   = 2.15 * scale_f;
    z_anchor = min(max_z_depth, 12.8 * scale_f);
    union() {
        satin_bow_knot_slim_mesh(scale_f, circ_r, r_in, half_hdr, lift_y, z_anchor);
        satin_bow_right_loop_slim_mesh(scale_f, circ_r, r_in, half_hdr, lift_y, z_anchor);
        mirror([1, 0, 0])
            satin_bow_right_loop_slim_mesh(scale_f, circ_r, r_in, half_hdr, lift_y, z_anchor);
        satin_bow_right_tail_slim_mesh(scale_f, circ_r, r_in, half_hdr, lift_y, z_anchor);
        mirror([1, 0, 0])
            satin_bow_right_tail_slim_mesh(scale_f, circ_r, r_in, half_hdr, lift_y, z_anchor);
    }
}

// 2D continuous inner bay outline (from y = base_t up to curved inner arch ceiling `top_apex_y`)
module bookshelf_full_inner_cavity_2d(outer_w, inner_w, wall_t, base_t, top_by, bay_h, top_apex_y, r_in_arch) {
    offset(r = 1.3)
        offset(delta = -1.3)
            intersection() {
                translate([wall_t, base_t])
                    square([inner_w, max(12.0, top_apex_y - base_t + 2.0)]);
                hull() {
                    translate([wall_t, base_t])
                        square([inner_w, max(8.0, (top_by - base_t) + max(6.0, bay_h - 8.0))]);
                    translate([outer_w / 2, top_apex_y - r_in_arch])
                        circle(r = r_in_arch, $fn = 128);
                }
            }
}

// Vertical 45-deg V-beveled wood-paneling / beadboard grooves across the interior back wall (faces +Z!)
module bookshelf_wood_paneling_grooves(outer_w, inner_w, wall_t, base_t, top_by, bay_h, top_apex_y, r_in_arch, back_t, pitch, g_depth) {
    gd    = min(g_depth, back_t - 1.4);
    w_bot = 0.54;
    w_top = w_bot + 2.0 * gd; // Exact 45-deg chamfered wood plank edges!
    cx    = outer_w / 2;
    max_k = floor((inner_w * 0.5 - 2.0) / pitch);
    span_y = (top_apex_y - base_t) + 4.0;

    intersection() {
        // Clip cleanly 0.05mm inside the bay opening so no groove touches or creates coplanar curved arch walls!
        translate([0, 0, back_t - gd - 0.4])
            linear_extrude(height = gd + 0.9, convexity = 6)
                offset(delta = -0.05)
                    bookshelf_full_inner_cavity_2d(outer_w, inner_w, wall_t, base_t, top_by, bay_h, top_apex_y, r_in_arch);

        union() {
            for (k = [-max_k : max_k]) {
                xg = cx + k * pitch;
                translate([xg, base_t - 1.0, back_t])
                    rotate([90, 0, 0])
                        translate([0, 0, -span_y])
                            linear_extrude(height = span_y, convexity = 4)
                                polygon(points = [
                                    [-w_bot / 2, -gd],
                                    [ w_bot / 2, -gd],
                                    [ w_top / 2,  0.0],
                                    [ w_top / 2,  0.45],
                                    [-w_top / 2,  0.45],
                                    [-w_top / 2,  0.0]
                                ]);
            }
        }
    }
}

module arched_mini_bookshelf() {
    is_wood_back    = (shelf_back_style == "wood_ribbing");
    is_legacy_bow2  = (shelf_topper_style == "satin_swallowtail_bow");
    is_slim_bow3    = (shelf_topper_style == "satin_bow_slim_arch");
    recess_d        = shelf_recessed_dividers ? 1.60 : 0.0;
    divider_t       = shelf_recessed_dividers ? max(2.2, shelf_wall_thick * 0.75) : shelf_wall_thick;
    foot_h          = shelf_has_feet ? 3.80 : 0.0;

    slot_pitch = book_thick + 0.55;
    inner_w    = books_per_shelf * slot_pitch + 2.0;
    // Keep full `book_width + 2.5` usable shelf depth even when dividers are recessed behind the outer frame!
    inner_d    = book_width + 2.5 + recess_d;
    bay_h      = book_height + shelf_headroom;
    back_t     = is_wood_back ? max(3.0, 2.2 + shelf_wood_groove_depth) : 2.4;
    base_t     = shelf_has_feet ? (foot_h + shelf_wall_thick + 0.4) : (shelf_wall_thick + 0.8);
    outer_w    = inner_w + 2 * shelf_wall_thick;
    outer_d    = back_t + inner_d;
    rect_h     = base_t + shelf_tiers * bay_h + (shelf_tiers - 1) * divider_t;
    arch_rise  = outer_w * (is_legacy_bow2 ? 0.30 : 0.22);
    // Circle center that produces a smooth circular arch of height `arch_rise` across chord `outer_w`
    circ_r     = ((outer_w / 2) * (outer_w / 2) + arch_rise * arch_rise) / (2 * arch_rise);
    circ_cy    = rect_h + arch_rise - circ_r;

    top_by      = base_t + (shelf_tiers - 1) * (bay_h + divider_t);
    header_band = is_legacy_bow2 ? 24.5 : ((shelf_topper_style == "sculpted_bow") ? 9.5 : shelf_wall_thick * 1.15);
    top_apex_y  = rect_h + arch_rise - header_band;
    r_in_arch   = inner_w * 0.62;

    union() {
        difference() {
            union() {
                // Solid outer bookcase body with true smooth circular arch crown (resting on back panel Z=0!)
                linear_extrude(height = outer_d, convexity = 6) {
                    union() {
                        square([outer_w, rect_h]);
                        intersection() {
                            translate([0, rect_h - 1.0])
                                square([outer_w, arch_rise + 2.0]);
                            translate([outer_w / 2, circ_cy])
                                circle(r = circ_r, $fn = 128);
                        }
                    }
                }

                // Optional V1 classic sculpted ribbon bow
                if (shelf_topper_style == "sculpted_bow") {
                    translate([outer_w / 2, rect_h + arch_rise - 3.6, outer_d])
                        sculpted_ribbon_bow(scale_f = clamp_val(outer_w / 58.0, 1.05, 1.85));
                }

                // Optional V2 legacy tall-header pleated satin butterfly bow (#25)
                if (is_legacy_bow2) {
                    translate([outer_w / 2, rect_h + arch_rise - 2.6, outer_d])
                        satin_swallowtail_bow(scale_f = clamp_val(outer_w / 70.0, 0.95, 1.55));
                }
            }

            if (!is_wood_back && !shelf_recessed_dividers) {
                // Classic rounded individual bay cutouts (preserves exact #13, #14, #25 geometry!)
                if (shelf_tiers > 1) {
                    for (t = [0 : shelf_tiers - 2]) {
                        by = base_t + t * (bay_h + divider_t);
                        translate([shelf_wall_thick, by, back_t])
                            linear_extrude(height = inner_d + 1.0)
                                offset(r = 1.2)
                                    offset(delta = -1.2)
                                        square([inner_w, bay_h]);
                    }
                }

                translate([0, 0, back_t])
                    linear_extrude(height = inner_d + 1.0) {
                        offset(r = 1.4)
                            offset(delta = -1.4)
                                intersection() {
                                    translate([shelf_wall_thick, top_by])
                                        square([inner_w, max(10.0, top_apex_y - top_by + 2.0)]);
                                    hull() {
                                        translate([shelf_wall_thick, top_by])
                                            square([inner_w, max(6.0, bay_h - 8.0)]);
                                        translate([outer_w / 2, top_apex_y - r_in_arch])
                                            circle(r = r_in_arch, $fn = 128);
                                    }
                                }
                    }
            } else {
                // Continuous U-arched inner opening + optional floor-to-ceiling vertical wood-paneling grooves!
                translate([0, 0, back_t])
                    linear_extrude(height = inner_d + 1.0, convexity = 6)
                        bookshelf_full_inner_cavity_2d(outer_w, inner_w, shelf_wall_thick, base_t, top_by, bay_h, top_apex_y, r_in_arch);

                if (is_wood_back) {
                    bookshelf_wood_paneling_grooves(
                        outer_w, inner_w, shelf_wall_thick, base_t, top_by, bay_h,
                        top_apex_y, r_in_arch, back_t, shelf_wood_plank_pitch, shelf_wood_groove_depth
                    );
                }
            }

            // Optional integrated bottom furniture feet cutout below the bottom shelf rail
            if (shelf_has_feet) {
                translate([0, 0, -1.0])
                    linear_extrude(height = outer_d + 2.0)
                        offset(r = 0.7)
                            offset(delta = -0.7)
                                translate([shelf_wall_thick, -1.5])
                                    square([inner_w, foot_h + 1.5]);
            }

            // Optional Ø3.6mm vertical socket at top apex to plug in any custom Tripo / beadable charm!
            if (shelf_topper_style == "charm_socket") {
                translate([outer_w / 2, rect_h + arch_rise + 1.0, outer_d / 2])
                    rotate([90, 0, 0])
                        cylinder(h = shelf_wall_thick * 2.3, d = 3.6, $fn = 48);
            }
        }

        // Weld interior horizontal shelf dividers cleanly across the continuous wood-paneled cavity
        if ((is_wood_back || shelf_recessed_dividers) && shelf_tiers > 1) {
            for (t = [0 : shelf_tiers - 2]) {
                div_y = base_t + (t + 1) * bay_h + t * divider_t;
                translate([shelf_wall_thick - 0.45, div_y, 1.0])
                    cube([inner_w + 0.90, divider_t, outer_d - recess_d - 1.0]);
            }
        }

        // V3 Slim-Arch Pleated Satin Swallowtail Bow — welded directly onto the slim #14 arch crown!
        if (is_slim_bow3) {
            translate([outer_w / 2, rect_h + arch_rise - header_band * 0.5, outer_d])
                satin_swallowtail_bow_slim_arch(
                    scale_f     = clamp_val(outer_w / 88.5, 0.72, 1.35),
                    circ_r      = circ_r,
                    r_in        = r_in_arch,
                    header_band = header_band,
                    max_z_depth = max(6.0, outer_d - back_t - 3.5)
                );
        }
    }
}

function clamp_val(v, lo, hi) = max(lo, min(hi, v));

// ============================================================================
// BATCH DISPATCHER (All parts sit cleanly on Z = 0!)
// ============================================================================

module render_single_selected_item() {
    if (part_mode == "keychain_book") {
        single_book_complete(with_keychain = true);
    } else if (part_mode == "plain_book") {
        single_book_complete(with_keychain = false);
    } else if (part_mode == "sticker_keychain_book") {
        sticker_wrap_book_complete(with_keychain = true);
    } else if (part_mode == "sticker_plain_book") {
        sticker_wrap_book_complete(with_keychain = false);
    } else if (part_mode == "modular_pair") {
        modular_outer_cover_part();
        translate([book_width + 6.0, 0, 0])
            modular_inner_pages_part();
    } else if (part_mode == "modular_cover_only") {
        modular_outer_cover_part();
    } else if (part_mode == "modular_pages_only") {
        modular_inner_pages_part();
    } else if (part_mode == "book_stack") {
        book_stack_assembly();
    } else if (part_mode == "finial_bead") {
        stopper_finial_bead();
    } else if (part_mode == "mini_bookshelf") {
        arched_mini_bookshelf();
    }
}

// Compute XY pitch for batch grids
is_sticker_mode = (part_mode == "sticker_keychain_book" || part_mode == "sticker_plain_book");
pitch_x = (part_mode == "modular_pair")
    ? (book_width * 2 + 6.0 + batch_gap)
    : (part_mode == "finial_bead")
        ? (finial_outer_dia + batch_gap)
        : ((is_sticker_mode ? sticker_book_width : book_width) + batch_gap);

pitch_y = (part_mode == "modular_cover_only")
    ? (book_thick + batch_gap + 2.0)
    : (part_mode == "finial_bead")
        ? (finial_outer_dia + batch_gap)
        : (is_sticker_mode
            ? (sticker_book_height + (part_mode == "sticker_keychain_book" ? (slim_loop_hole_dia + slim_loop_wall * 2) : 0) + batch_gap)
            : (book_height + (part_mode == "keychain_book" ? keyring_hole_dia + keyring_wall * 2 : 0) + batch_gap));

if (part_mode == "mini_bookshelf" || part_mode == "book_stack") {
    render_single_selected_item();
} else {
    for (r = [0 : batch_rows - 1]) {
        for (c = [0 : batch_cols - 1]) {
            translate([c * pitch_x, r * pitch_y, 0])
                render_single_selected_item();
        }
    }
}
