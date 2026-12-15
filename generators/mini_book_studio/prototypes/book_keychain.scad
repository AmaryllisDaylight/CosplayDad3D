// Parametric Miniature Book Keychain CAD (units: mm)
$fn = 64;

book_width    = 20.0;
book_height   = 32.0;
book_thick    = 8.0;
cover_thick   = 1.3;
overhang      = 1.3;

loop_x        = 10.5;
loop_major_r  = 2.5;
loop_minor_r  = 0.65;
loop_embed    = 0.5;

half_z        = book_thick / 2;
inner_z       = half_z - cover_thick;

module book_cover_and_spine() {
    difference() {
        union() {
            // Rounded spine
            translate([half_z, 0, 0])
                rotate([-90, 0, 0])
                    cylinder(h = book_height, r = half_z);
            // Front and back covers
            translate([half_z, 0, -half_z])
                cube([book_width - half_z, book_height, book_thick]);
        }
        // Hollow interior for recessed page block
        translate([half_z, -0.1, -inner_z])
            cube([book_width - half_z + 0.1, book_height + 0.2, inner_z * 2]);
        translate([half_z, -0.1, 0])
            rotate([-90, 0, 0])
                cylinder(h = book_height + 0.2, r = inner_z);
    }
}

module page_block() {
    translate([half_z - inner_z, overhang, -inner_z])
        cube([book_width - overhang - (half_z - inner_z), book_height - 2 * overhang, inner_z * 2]);
}

module keychain_loop() {
    translate([loop_x, book_height - overhang, 0]) {
        // Semicircular arch
        rotate_extrude(angle = 180)
            translate([loop_major_r, 0, 0])
                circle(r = loop_minor_r);
        // Embedded legs into page block
        for (sx = [-1, 1]) {
            translate([sx * loop_major_r, -loop_embed, 0])
                rotate([-90, 0, 0])
                    cylinder(h = loop_embed + 0.01, r = loop_minor_r);
        }
    }
}

union() {
    book_cover_and_spine();
    page_block();
    keychain_loop();
}
