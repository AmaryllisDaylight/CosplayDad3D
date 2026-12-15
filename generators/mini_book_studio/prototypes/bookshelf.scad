// Parametric Miniature 3-Shelf Arched Bookshelf with Bow (units: mm)
// Sized to fit 20mm x 32mm x 8mm (+3.7mm loop) book keychains
$fn = 64;

inner_w     = 76.0;   // fits ~9 books per shelf (8mm thick)
wall_t      = 3.0;
shelf_t     = 3.0;
base_t      = 4.0;
back_t      = 2.0;
inner_d     = 22.0;   // fits 20mm book width
bay_h       = 40.0;   // fits 34.4mm book+loop height
arch_rise   = 16.0;

outer_w     = inner_w + 2 * wall_t; // 82mm
outer_d     = inner_d + back_t;     // 24mm
y_s1        = base_t + bay_h;
y_s2        = y_s1 + shelf_t + bay_h;
y_arch_base = y_s2 + shelf_t + bay_h;

module arch_frame() {
    // Back panel + side walls + base + 2 interior shelves + arched top
    // Outer silhouette minus 3 shelf cutouts
    difference() {
        union() {
            cube([outer_w, y_arch_base, outer_d]);
            // Arched top cap
            hull() {
                translate([0, y_arch_base - 1, 0])
                    cube([outer_w, 1, outer_d]);
                translate([outer_w/2, y_arch_base + arch_rise - 1, 0])
                    cylinder(h = outer_d, r = 1);
            }
        }
        // Shelf 1 & 2 cutouts
        translate([wall_t, base_t, back_t])
            cube([inner_w, bay_h, inner_d + 1]);
        translate([wall_t, y_s1 + shelf_t, back_t])
            cube([inner_w, bay_h, inner_d + 1]);
        // Shelf 3 arched cutout
        translate([wall_t, y_s2 + shelf_t, back_t])
            cube([inner_w, bay_h, inner_d + 1]);
    }
}

module top_bow() {
    translate([outer_w / 2, y_arch_base + arch_rise, outer_d / 2]) {
        // Center knot
        scale([1.1, 1.0, 0.9])
            sphere(r = 2.6);
        // Left and right bow loops
        for (sx = [-1, 1]) {
            translate([sx * 4.8, 1.2, 0])
                rotate([0, 0, sx * 12])
                    scale([1.4, 0.9, 0.65])
                        difference() {
                            sphere(r = 4.2);
                            scale([0.55, 0.45, 2.0])
                                sphere(r = 4.2);
                        }
            // Ribbon tails
            translate([sx * 2.5, -2.5, 0])
                rotate([0, 0, sx * -28])
                    cube([2.2, 6.0, 2.0], center = true);
        }
    }
}

union() {
    arch_frame();
    top_bow();
}
