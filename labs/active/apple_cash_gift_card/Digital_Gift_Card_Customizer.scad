// ============================================================================
// CUSTOMIZABLE DIGITAL CASH & GIFT CARD (4-COLOR AMS READY)
// Apple Cash | Greenlight | Cash App | Venmo | PayPal | Zelle | Gift Card
// Clean, Simple MakerWorld Parametric Model Maker & OpenSCAD Customizer
// Author: @CosplayDad3D
// ============================================================================

/* [Card Details] */
// Pick the digital cash / gift card brand
Card_Brand = "Apple Cash"; // [Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, Gift Card]

// Pick the holiday or occasion banner
Occasion = "Merry Christmas"; // [Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, Custom]

// Custom banner text (only used when Occasion = "Custom")
Custom_Occasion = "";

// Gift amount displayed in center (e.g. $25, $50, $100)
Amount = "$100";

// Recipient name — leave BLANK for a flush white Sharpie write-in strip!
To_Name = "";

// Sender name (e.g. Dad, Mom, Mom & Dad) — or leave BLANK for a write-in strip!
From_Name = "Mom & Dad";

/* [Print & Colors] */
// Leave false to preview upright (also prints cleanly face-up); check true to flip face-down for smooth Textured PEI!
Print_Face_Down = false;

// Leave false for automatic authentic brand colors, or check true to pick your own 4 AMS colors below
Use_Custom_Colors = false;
Card_Color   = "#18181B"; // color
Text_Color   = "#F5F5F7"; // color
Accent_Color = "#30D158"; // color
Banner_Color = "#D92638"; // color

/* [Hidden] */
$fn = 48;

// Card dimensions (mm) — classic luxury gift card (95 x 60 x 2.4 mm)
card_w     = 95.0;
card_h     = 60.0;
card_r     = 4.5;
card_t     = 2.40;
inlay_h    = 0.60;   // 3 layers at 0.20 mm
refl_h     = 0.20;   // 1 internal white reflector layer (prevents dark bleed-through!)
eps        = 0.02;

font_bold  = "Liberation Sans:style=Bold";

// Clean derived strings & layout mode
banner_raw = (Occasion == "Custom" && len(Custom_Occasion) > 0) ? Custom_Occasion : Occasion;
banner_txt = str_upper(banner_raw);
amt_clean  = Amount;
to_clean   = To_Name;
from_clean = From_Name;

// Automatically switch to spacious 2-row bottom layout for wide senders ("Mom & Dad") or double-blank!
two_row    = (len(from_clean) == 0) || (len(from_clean) > 6);
is_holiday = (Occasion == "Merry Christmas" || Occasion == "Happy Holidays");
is_bday    = (Occasion == "Happy Birthday");

// Automatic per-brand authentic AMS color palette
auto_accent =
    (Card_Brand == "Apple Cash") ? "#30D158" :
    (Card_Brand == "Greenlight") ? "#00C36A" :
    (Card_Brand == "Cash App")   ? "#00D632" :
    (Card_Brand == "Venmo")      ? "#008CFF" :
    (Card_Brand == "PayPal")     ? "#0070BA" :
    (Card_Brand == "Zelle")      ? "#8B3DFF" :
                                   "#F5B82E"; // Gift Card gold

auto_banner =
    is_holiday ? "#D92638" :
    is_bday    ? "#FF3B6B" :
    (Card_Brand == "Venmo" || Card_Brand == "PayPal") ? "#FF6B2B" :
    (Card_Brand == "Zelle") ? "#FF3B6B" :
                              "#D92638";

col_card   = Use_Custom_Colors ? Card_Color   : "#18181B";
col_text   = Use_Custom_Colors ? Text_Color   : "#F5F5F7";
col_accent = Use_Custom_Colors ? Accent_Color : auto_accent;
col_banner = Use_Custom_Colors ? Banner_Color : auto_banner;

// Helper: ASCII uppercase conversion in pure OpenSCAD
function _ch_up(c) =
    let(o = ord(c))
    (o >= 97 && o <= 122) ? chr(o - 32) : c;
function str_upper(s, i = 0, acc = "") =
    (i >= len(s)) ? acc : str_upper(s, i + 1, str(acc, _ch_up(s[i])));

// Helper: substring s[i .. len(s)-1]
function str_sub(s, i = 1, acc = "") =
    (i >= len(s)) ? acc : str_sub(s, i + 1, str(acc, s[i]));

// ============================================================================
// 2D SMOOTH VECTOR PRIMITIVES
// ============================================================================
module rrect(w, h, r) {
    rr = min(r, 0.49 * min(w, h));
    offset(r = rr)
        square([w - 2 * rr, h - 2 * rr], center = true);
}

// Smooth iconic bitten-apple + angled leaf silhouette (normalized to height `h`)
module apple_logo_2d(h = 7.4) {
    scale([h / 1.88, h / 1.88]) {
        // Apple body (2 smooth shoulder/cheek lobes with bite cutout)
        difference() {
            union() {
                hull() {
                    translate([-0.40,  0.16]) circle(r = 0.46);
                    translate([-0.32, -0.50]) circle(r = 0.34);
                    translate([ 0.00, -0.10]) circle(r = 0.42);
                }
                hull() {
                    translate([ 0.40,  0.16]) circle(r = 0.46);
                    translate([ 0.32, -0.50]) circle(r = 0.34);
                    translate([ 0.00, -0.10]) circle(r = 0.42);
                }
            }
            // Top & bottom cleft scallops
            translate([0.00,  0.76]) circle(r = 0.30);
            translate([0.00, -0.96]) circle(r = 0.25);
            // Iconic right-side bite
            translate([0.92,  0.10]) circle(r = 0.42);
        }
        // Angled Apple leaf (vesica-piscis intersection)
        intersection() {
            translate([-0.03, 0.99]) circle(r = 0.41);
            translate([ 0.37, 0.65]) circle(r = 0.41);
        }
    }
}

// Crisp rounded-square app icon badge with centered letter/symbol cutout
module app_badge_2d(glyph, sz = 7.2) {
    difference() {
        rrect(sz, sz, 1.8);
        text(glyph, size = sz * 0.62, font = font_bold, halign = "center", valign = "center");
    }
}

// Minimalist wrapped gift-box icon for generic "Gift Card" brand
module gift_box_icon_2d(sz = 7.4) {
    // Box body with vertical & horizontal ribbon cutouts
    difference() {
        translate([0, -0.7]) rrect(sz * 0.92, sz * 0.72, 0.9);
        translate([0, -0.7]) square([1.25, sz * 0.76], center = true);
        translate([0, -0.7]) square([sz * 0.96, 1.25], center = true);
    }
    // Twin bow loops on top
    translate([-1.55, 2.55]) rotate(22)  scale([1.25, 0.72]) difference() { circle(r = 1.45); circle(r = 0.65); }
    translate([ 1.55, 2.55]) rotate(-22) scale([1.25, 0.72]) difference() { circle(r = 1.45); circle(r = 0.65); }
}

// Contactless NFC payment arcs (3 clean curved bands)
module nfc_waves_2d(stroke = 0.90, gap = 0.92) {
    for (idx = [0 : 2]) {
        r = 1.85 + idx * (stroke + gap);
        ang = 36 + idx * 3;
        // Build rounded-cap arc via short polyline hull segments
        steps = 12;
        for (k = [0 : steps - 1]) {
            a0 = -ang + (2 * ang) * k / steps;
            a1 = -ang + (2 * ang) * (k + 1) / steps;
            hull() {
                translate([r * cos(a0), r * sin(a0)]) circle(r = 0.5 * stroke);
                translate([r * cos(a1), r * sin(a1)]) circle(r = 0.5 * stroke);
            }
        }
    }
}

// Festive scalloped holly leaves (Accent color)
module holly_leaf_2d() {
    difference() {
        hull() {
            translate([0.2, 0]) circle(r = 0.65);
            translate([2.2, 1.75]) circle(r = 0.65);
            translate([2.2, -1.75]) circle(r = 0.65);
            translate([4.4, 1.30]) circle(r = 0.55);
            translate([4.4, -1.30]) circle(r = 0.55);
            translate([6.7, 0]) circle(r = 0.35);
        }
        // Subtle concave side scallops
        translate([3.2,  2.35]) circle(r = 1.15);
        translate([3.2, -2.35]) circle(r = 1.15);
        translate([5.6,  1.80]) circle(r = 1.05);
        translate([5.6, -1.80]) circle(r = 1.05);
    }
}

module holly_leaves_2d(sc = 0.92) {
    scale([sc, sc]) {
        rotate(142)  holly_leaf_2d();
        rotate(-124) holly_leaf_2d();
    }
}

module holly_berries_2d(sc = 0.92) {
    scale([sc, sc]) {
        translate([ 0.85,  0.90]) circle(r = 1.28);
        translate([ 1.15, -0.90]) circle(r = 1.28);
        translate([-0.85, -0.05]) circle(r = 1.28);
    }
}

// Birthday cake icon (Accent cake + Banner flames)
module bday_cake_accent_2d(sc = 0.95) {
    scale([sc, sc]) {
        translate([0, -2.0]) rrect(9.2, 4.4, 0.9);
        // 3 candles
        for (cx = [-2.5, 0.0, 2.5]) {
            translate([cx, 1.35]) rrect(1.05, 2.3, 0.35);
        }
    }
}
module bday_cake_banner_2d(sc = 0.95) {
    scale([sc, sc]) {
        // 3 teardrop flames + frosting ribbon stripe
        for (cx = [-2.5, 0.0, 2.5]) {
            hull() {
                translate([cx, 3.25]) circle(r = 0.65);
                translate([cx, 4.35]) circle(r = 0.22);
            }
        }
        translate([0, -2.0]) rrect(9.2, 1.15, 0.35);
    }
}

// Celebration starburst badge (for Congrats / Thank You / Just Because / Custom)
module sparkle_star_2d(r = 2.6, waist = 0.40) {
    offset(r = 0.16)
        polygon([
            for (i = [0 : 7])
                let(a = i * 45, rad = (i % 2 == 0) ? r : r * waist)
                [rad * cos(a), rad * sin(a)]
        ]);
}

// Plump smooth heart icon
module heart_2d(h = 4.6) {
    s = h / 28.5;
    scale([s, s])
        polygon([
            for (i = [0 : 63])
                let(t = i * 360 / 64)
                [
                    16 * pow(sin(t), 3),
                    13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t) + 2.5
                ]
        ]);
}

// Sweeping signature card arcs on right flank (pill-rounded smooth bands)
module sweeping_arc_2d(cx, cy, r, w, a0, a1) {
    steps = 22;
    for (k = [0 : steps - 1]) {
        t0 = a0 + (a1 - a0) * k / steps;
        t1 = a0 + (a1 - a0) * (k + 1) / steps;
        hull() {
            translate([cx + r * cos(t0), cy + r * sin(t0)]) circle(r = 0.5 * w);
            translate([cx + r * cos(t1), cy + r * sin(t1)]) circle(r = 0.5 * w);
        }
    }
}

// ============================================================================
// FRONT-FACE LAYER COMPOSER (EXACT DISJOINT 4-COLOR 2D REGIONS)
// ============================================================================
top_y   = two_row ? 18.6 : 17.6;
hero_y  = two_row ?  3.2 : -0.3;
pill_cy = two_row ? -3.4 : -8.4;
pill_h  = two_row ?  6.2 :  7.0;

// Brand icon + wordmark
module brand_text_white_2d() {
    h_txt = two_row ? 6.0 : 6.5;
    if (Card_Brand == "Apple Cash") {
        translate([-37.4, top_y + (two_row ? 3.35 : 3.65)])
            apple_logo_2d(h = two_row ? 6.9 : 7.5);
        translate([-32.4, top_y])
            text("Cash", size = h_txt, font = font_bold, halign = "left", valign = "baseline");
    } else if (Card_Brand == "Greenlight") {
        translate([-30.4, top_y + 0.1])
            text("Greenlight", size = h_txt * 0.86, font = font_bold, halign = "left", valign = "baseline");
    } else if (Card_Brand == "Cash App") {
        translate([-30.4, top_y + 0.1])
            text("Cash App", size = h_txt * 0.90, font = font_bold, halign = "left", valign = "baseline");
    } else if (Card_Brand == "Venmo") {
        translate([-30.4, top_y + 0.1])
            text("Venmo", size = h_txt * 0.96, font = font_bold, halign = "left", valign = "baseline");
    } else if (Card_Brand == "PayPal") {
        translate([-30.4, top_y + 0.1])
            text("PayPal", size = h_txt * 0.96, font = font_bold, halign = "left", valign = "baseline");
    } else if (Card_Brand == "Zelle") {
        translate([-30.4, top_y + 0.1])
            text("Zelle", size = h_txt * 0.96, font = font_bold, halign = "left", valign = "baseline");
    } else {
        translate([-30.4, top_y + 0.1])
            text("Gift Card", size = h_txt * 0.90, font = font_bold, halign = "left", valign = "baseline");
    }
}

module brand_badge_accent_2d() {
    b_sz = two_row ? 6.8 : 7.4;
    b_cy = top_y + (two_row ? 3.1 : 3.4);
    if (Card_Brand == "Greenlight") {
        translate([-36.4, b_cy]) app_badge_2d("G", sz = b_sz);
    } else if (Card_Brand == "Cash App") {
        translate([-36.4, b_cy]) app_badge_2d("$", sz = b_sz);
    } else if (Card_Brand == "Venmo") {
        translate([-36.4, b_cy]) app_badge_2d("V", sz = b_sz);
    } else if (Card_Brand == "PayPal") {
        translate([-36.4, b_cy]) app_badge_2d("P", sz = b_sz);
    } else if (Card_Brand == "Zelle") {
        translate([-36.4, b_cy]) app_badge_2d("Z", sz = b_sz);
    } else if (Card_Brand == "Gift Card") {
        translate([-36.4, b_cy]) gift_box_icon_2d(sz = b_sz);
    }
}

// Center Hero Amount ($ in Accent_Color + Digits in Text_Color, auto-scaled for long amounts!)
amt_has_dollar = (len(amt_clean) > 1 && amt_clean[0] == "$");
amt_digits     = amt_has_dollar ? str_sub(amt_clean, 1) : amt_clean;
amt_scale_x    = (len(amt_clean) > 4) ? min(1.0, 4.3 / len(amt_clean)) : 1.0;
amt_size_base  = two_row ? 13.0 : 14.5;
amt_cx         = -3.8;

module hero_amount_accent_2d() {
    if (amt_has_dollar) {
        // Estimate horizontal offset so "$" sits cleanly left of centered digits
        est_num_w = len(amt_digits) * amt_size_base * 0.62 * amt_scale_x;
        translate([amt_cx - 0.5 * est_num_w - 0.38 * amt_size_base * amt_scale_x, hero_y + 0.5])
            scale([amt_scale_x, 1.0])
                text("$", size = amt_size_base * 0.92, font = font_bold, halign = "center", valign = "baseline");
    }
}

module hero_amount_white_2d() {
    if (amt_has_dollar) {
        translate([amt_cx + 0.25 * amt_size_base * amt_scale_x, hero_y])
            scale([amt_scale_x, 1.0])
                text(amt_digits, size = amt_size_base, font = font_bold, halign = "center", valign = "baseline");
    } else {
        translate([amt_cx, hero_y])
            scale([amt_scale_x, 1.0])
                text(amt_clean, size = amt_size_base, font = font_bold, halign = "center", valign = "baseline");
    }
}

// Festive Occasion Sub-Banner Pill + Text
sub_cap  = two_row ? 4.0 : 4.4;
sub_sx   = (len(banner_txt) > 16) ? min(1.0, 16.5 / len(banner_txt)) : 1.0;
pill_w   = min(card_w - 13.5, max(52.0, len(banner_txt) * sub_cap * 0.78 * sub_sx + 13.0));

module banner_pill_2d() {
    translate([0, pill_cy])
        rrect(pill_w, pill_h, 0.5 * pill_h);
}

module banner_text_white_2d() {
    translate([0, pill_cy])
        scale([sub_sx, 1.0])
            text(banner_txt, size = sub_cap, font = font_bold, halign = "center", valign = "center");
}

// Bottom Personalization Zone (1-row sleek OR 2-row spacious)
module bottom_white_2d() {
    if (!two_row) {
        ry = -21.4;
        rm = ry + 2.35;
        // "To:"
        translate([-40.6, ry])
            text("To:", size = 4.6, font = font_bold, halign = "left", valign = "baseline");
        // Right-aligned "From: <Sender>" cleanly clear of the heart at x=38.2!
        translate([34.4, ry])
            text(str("From: ", from_clean), size = 4.6, font = font_bold, halign = "right", valign = "baseline");
        // Blank white Sharpie strip when To_Name is empty
        if (len(to_clean) == 0) {
            est_from_w = (5.8 + len(from_clean)) * 3.95;
            sx0 = -30.2;
            sx1 = min(10.0, 34.4 - est_from_w - 3.0);
            translate([0.5 * (sx0 + sx1), rm])
                rrect(max(16.0, sx1 - sx0), 7.6, 2.2);
        }
    } else {
        ra_m = -12.2;
        ra_b = ra_m - 2.15;
        rb_m = -21.0;
        rb_b = rb_m - 2.15;

        // Row A: "To:" + wide 69 mm white write-in bar (when To_Name is empty)
        translate([-40.4, ra_b])
            text("To:", size = 4.5, font = font_bold, halign = "left", valign = "baseline");
        if (len(to_clean) == 0) {
            translate([5.4, ra_m])
                rrect(70.0, 6.8, 2.0);
        }

        // Row B: Either centered "From: Mom & Dad" OR "From:" + wide white write-in bar
        if (len(from_clean) > 0) {
            f_str = str("From: ", from_clean);
            f_sx  = (len(f_str) > 18) ? min(1.0, 18.0 / len(f_str)) : 1.0;
            translate([-3.8, rb_b])
                scale([f_sx, 1.0])
                    text(f_str, size = 4.6, font = font_bold, halign = "center", valign = "baseline");
        } else {
            translate([-40.4, rb_b])
                text("From:", size = 4.5, font = font_bold, halign = "left", valign = "baseline");
            translate([7.0, rb_m])
                rrect(52.4, 6.8, 2.0);
        }
    }
}

module bottom_accent_2d() {
    // Printed recipient name in crisp Accent color + sleek underline when To_Name is typed!
    if (len(to_clean) > 0) {
        if (!two_row) {
            ry = -21.4;
            est_from_w = (5.8 + len(from_clean)) * 3.95;
            sx0 = -30.0;
            sx1 = min(10.0, 34.4 - est_from_w - 3.0);
            sw  = max(16.0, sx1 - sx0);
            nsx = (len(to_clean) * 3.6 > sw) ? (sw / (len(to_clean) * 3.6)) : 1.0;
            translate([sx0, ry])
                scale([nsx, 1.0])
                    text(to_clean, size = 5.0, font = font_bold, halign = "left", valign = "baseline");
            translate([0.5 * (sx0 + sx1), ry - 1.35])
                rrect(sw, 0.90, 0.45);
        } else {
            ra_b = -14.35;
            sw   = 69.0;
            nsx  = (len(to_clean) * 3.6 > sw) ? (sw / (len(to_clean) * 3.6)) : 1.0;
            translate([-29.6, ra_b])
                scale([nsx, 1.0])
                    text(to_clean, size = 5.0, font = font_bold, halign = "left", valign = "baseline");
            translate([5.4, ra_b - 1.30])
                rrect(sw, 0.85, 0.42);
        }
    }
}

module bottom_heart_banner_2d() {
    if (!two_row) {
        translate([38.2, -19.05]) heart_2d(4.6);
    } else if (len(from_clean) > 0) {
        f_str = str("From: ", from_clean);
        f_sx  = (len(f_str) > 18) ? min(1.0, 18.0 / len(f_str)) : 1.0;
        est_w = len(f_str) * 3.50 * f_sx;
        translate([min(38.2, -3.8 + 0.5 * est_w + 5.0), -21.0])
            heart_2d(4.6);
    } else {
        translate([38.0, -21.0]) heart_2d(4.6);
    }
}

// Top-right occasion corner icons + NFC waves + sweeping flank arcs
corner_cx = 36.0;
corner_cy = two_row ? 21.0 : 21.2;

module corner_accent_2d() {
    if (is_holiday) {
        translate([corner_cx, corner_cy]) holly_leaves_2d(sc = two_row ? 0.88 : 1.00);
    } else if (is_bday) {
        translate([corner_cx - 1.0, corner_cy - 0.5]) bday_cake_accent_2d(sc = two_row ? 0.86 : 0.96);
    } else {
        translate([corner_cx - 1.2, corner_cy]) sparkle_star_2d(r = two_row ? 4.0 : 4.4, waist = 0.38);
    }
}

module corner_banner_2d() {
    if (is_holiday) {
        translate([corner_cx, corner_cy]) holly_berries_2d(sc = two_row ? 0.88 : 1.00);
    } else if (is_bday) {
        translate([corner_cx - 1.0, corner_cy - 0.5]) bday_cake_banner_2d(sc = two_row ? 0.86 : 0.96);
    } else {
        translate([corner_cx - 1.2, corner_cy]) heart_2d(h = two_row ? 3.3 : 3.6);
    }
}

module corner_halo_2d() {
    offset(r = 0.85) {
        corner_accent_2d();
        corner_banner_2d();
    }
}

module card_outline_2d() { rrect(card_w, card_h, card_r); }
module safe_interior_2d() { rrect(card_w - 9.2, card_h - 9.2, max(card_r - 3.5, 0.6)); }

module border_frame_2d() {
    difference() {
        rrect(card_w - 4.6, card_h - 4.6, max(card_r - 2.1, 1.2));
        rrect(card_w - 6.7, card_h - 6.7, max(card_r - 3.1, 0.8));
        corner_halo_2d();
    }
}

module raw_white_2d() {
    intersection() {
        card_outline_2d();
        union() {
            brand_text_white_2d();
            hero_amount_white_2d();
            banner_text_white_2d();
            bottom_white_2d();
        }
    }
}

module raw_banner_2d() {
    v_sh = two_row ? 4.0 : 0.0;
    intersection() {
        card_outline_2d();
        union() {
            banner_pill_2d();
            corner_banner_2d();
            bottom_heart_banner_2d();
            translate([-35.8, 8.2 + (two_row ? 3.2 : 0.0)])
                sparkle_star_2d(r = two_row ? 2.65 : 2.85, waist = 0.38);
            intersection() {
                safe_interior_2d();
                sweeping_arc_2d(55.5, -2.5 + v_sh, 24.3, 1.70, two_row ? 151 : 142, two_row ? 178 : 179);
            }
        }
    }
}

module raw_accent_2d() {
    v_sh = two_row ? 4.0 : 0.0;
    intersection() {
        card_outline_2d();
        difference() {
            union() {
                border_frame_2d();
                brand_badge_accent_2d();
                translate([17.5, top_y + (two_row ? 2.95 : 3.25)]) nfc_waves_2d(0.88, 0.90);
                corner_accent_2d();
                hero_amount_accent_2d();
                bottom_accent_2d();
                translate([-31.8, 2.6 + (two_row ? 3.2 : 0.0)])
                    sparkle_star_2d(r = two_row ? 1.75 : 1.85, waist = 0.42);
                intersection() {
                    safe_interior_2d();
                    union() {
                        sweeping_arc_2d(55.5, -2.5 + v_sh, 21.2, 1.65, two_row ? 151 : 141, two_row ? 177 : 178);
                        sweeping_arc_2d(55.5, -2.5 + v_sh, 27.4, 1.50, two_row ? 154 : 145, two_row ? 179 : 180);
                    }
                }
            }
            // Crisp black separation outline around holly berries / cake flames
            if (is_holiday) offset(r = 0.48) corner_banner_2d();
        }
    }
}

// EXACT DISJOINT 2D COLOR PARTITION (0 overlap, 0 gaps!)
module final_white_2d()  { raw_white_2d(); }
module final_banner_2d() { difference() { raw_banner_2d(); final_white_2d(); } }
module final_accent_2d() { difference() { raw_accent_2d(); final_white_2d(); final_banner_2d(); } }
module final_colored_2d() {
    union() {
        final_white_2d();
        final_accent_2d();
        final_banner_2d();
    }
}
module final_black_face_2d() {
    difference() {
        card_outline_2d();
        final_colored_2d();
    }
}

// Internal White Reflector Layer (inset 2.2 mm from edge so perimeter stays pure Matte Black!)
module white_reflector_2d() {
    intersection() {
        rrect(card_w - 4.4, card_h - 4.4, max(card_r - 2.0, 1.0));
        offset(r = -0.26) offset(r = 0.48)
            final_colored_2d();
    }
}
module black_reflector_rim_2d() {
    difference() {
        card_outline_2d();
        white_reflector_2d();
    }
}

// ============================================================================
// 3D 4-COLOR WATER-TIGHT ASSEMBLY (FACE-UP PREVIEW OR FACE-DOWN PEI PRINT)
// ============================================================================
module gift_card_assembly_upright() {
    z_refl_bot = card_t - inlay_h - refl_h; // 1.60 mm
    z_inlay    = card_t - inlay_h;          // 1.80 mm

    // Slot 1: Crisp White (flush top graphics + internal white reflector layer)
    color(col_text) {
        translate([0, 0, z_inlay])
            linear_extrude(height = inlay_h)
                final_white_2d();
        translate([0, 0, z_refl_bot])
            linear_extrude(height = refl_h + eps)
                white_reflector_2d();
    }

    // Slot 2: Brand Accent Color (flush top inlay)
    color(col_accent) {
        translate([0, 0, z_inlay])
            linear_extrude(height = inlay_h)
                final_accent_2d();
    }

    // Slot 3: Holiday / Occasion Banner Color (flush top inlay)
    color(col_banner) {
        translate([0, 0, z_inlay])
            linear_extrude(height = inlay_h)
                final_banner_2d();
    }

    // Slot 4: Matte Black Card Body (solid back + reflector rim + flush face surround)
    color(col_card) {
        linear_extrude(height = z_refl_bot + eps)
            card_outline_2d();
        translate([0, 0, z_refl_bot])
            linear_extrude(height = refl_h + eps)
                black_reflector_rim_2d();
        translate([0, 0, z_inlay])
            linear_extrude(height = inlay_h)
                final_black_face_2d();
    }
}

// Final Output: Upright (great for live preview & face-up printing) OR Flipped Face-Down onto Z=0!
if (Print_Face_Down) {
    translate([0, 0, card_t])
        rotate([0, 180, 0])
            gift_card_assembly_upright();
} else {
    gift_card_assembly_upright();
}
