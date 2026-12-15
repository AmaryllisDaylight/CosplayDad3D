// 2-Piece Modular Book (Separate Outer Cover + Inner Page Block, 3.5mm center hole)
// Units: mm
$fn = 64;

book_width    = 20.0;
book_height   = 32.0;
book_thick    = 8.0;
cover_thick   = 1.3;
overhang      = 1.3;
hole_dia      = 3.5;
slip_tol      = 0.15;  // clearance per side for easy slip-fit

half_z        = book_thick / 2;
inner_z       = half_z - cover_thick;

module outer_cover_shell() {
    difference() {
        union() {
            translate([half_z, 0, 0])
                rotate([-90, 0, 0])
                    cylinder(h = book_height, r = half_z);
            translate([half_z, 0, inner_z])
                cube([book_width - half_z, book_height, cover_thick]);
            translate([half_z, 0, -half_z])
                cube([book_width - half_z, book_height, cover_thick]);
        }
        translate([book_width / 2, book_height / 2, -half_z - 1])
            cylinder(h = book_thick + 2, d = hole_dia);
    }
}

module inner_page_block() {
    difference() {
        translate([half_z + 0.1, overhang, -(inner_z - slip_tol)])
            cube([
                book_width - overhang - (half_z + 0.1),
                book_height - 2 * overhang,
                2 * (inner_z - slip_tol)
            ]);
        translate([book_width / 2, book_height / 2, -half_z - 1])
            cylinder(h = book_thick + 2, d = hole_dia);
    }
}

// Render separated for multi-color printing (set offset = 0 to preview assembled)
offset_x = 25.0;
outer_cover_shell();
translate([offset_x, 0, 0])
    inner_page_block();
