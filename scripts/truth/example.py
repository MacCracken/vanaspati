#!/usr/bin/env python3
"""What docs/examples/basic.cyr and herd.cyr have to print, from the exact model.

    python3 scripts/truth/example.py            write docs/examples/basic.expected and herd.expected
    python3 scripts/truth/example.py --check    fail unless the files are those texts
"""
import os
import sys
from fractions import Fraction

import mp
import model as m
from mp import R

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXAMPLES = os.path.join(ROOT, "docs", "examples")
mp.PREC[0] = 600
F = float


def show(x, places):
    x = x if isinstance(x, R) else R(x)
    if x == R(0):
        return "%.*f" % (places, 0)
    e, digits = x.cut(400)
    n = round(Fraction(digits) * Fraction(2) ** (e - 400) * 10**places)
    return ("-" if x < R(0) else "") + "%d.%0*d" % (n // 10**places, places, n % 10**places)


def f(*numbers):
    return [R(F(x)) if isinstance(x, float) else x for x in numbers]


def basic():
    oak = f(25.0, 0.005, 0.1)
    names = ("Spring", "Summer", "Autumn", "Winter")
    height = R(m.growth_model_height_at_day(*oak, R(365.0)).near())  # an f64 when it is passed on
    cane = m.growth_model_height_at_day(*bamboo(), R(365.0))
    out = ["Growth in a year", "  Oak: %s m" % show(height, 2), "  Bamboo: %s m" % show(cane, 2)]
    c3 = m.photosynthesis_rate(*f(20.0, 0.05, 1000.0)) * m.temperature_factor(*f(35.0, 25.0))
    c4 = m.photosynthesis_rate(*f(40.0, 0.06, 1000.0)) * m.temperature_factor_c4(R(35.0))
    out += ["Photosynthesis at 35 C and 1000 umol photons/m2/s", "  C3: %s umol CO2/m2/s" % show(c3, 2),
            "  C4: %s umol CO2/m2/s" % show(c4, 2), "Day 172, in the north"]
    for latitude in (0.0, 30.0, 45.0, 60.0):
        out.append("  %s N: %s h daylight, growth modifier %s" % (
            show(latitude, 1), show(m.daylight_hours_at(172, R(latitude)), 1),
            show(m.growth_modifier_at(172, R(latitude)), 2)))
    out += ["January 15"] + ["  35 %s: %s" % (side, names[m.season_from_day_latitude(15, R(latitude))])
                             for side, latitude in (("N", 35.0), ("S", -35.0))]
    out += ["Oak roots", "  5.0 m deep, stabilization %s" % show(m.root_system_stabilization_factor(0, 0, 0, 0), 1)]
    far = R(m.dispersal_distance(0, *f(0.001, 10.0, 5.0)).near())
    out += ["Reproduction", "  Pollination by insects at 100 m: " + show(m.pollination_probability(1, R(100.0)), 2),
            "  Farthest seed on the wind: %s m" % show(far, 1),
            "  A seed at half of that: " + show(m.dispersal_probability(0, far / 2), 3)]
    leaf, stem, root, _ = m.allocate(R(1000.0), 0)
    out += ["1000 g of carbon, balanced",
            "  Leaf %s kg, stem %s kg, root %s kg" % (show(leaf, 3), show(stem, 3), show(root, 3)),
            "  The oak: diameter %s m, leaf area %s m2" % (
                show(m.height_to_diameter(height, R(0.0048)), 6), show(m.height_to_leaf_area(height, R(0.04)), 3))]
    out += ["Mortality", "  Age, an oak of 82 years: %s a day" % show(m.age_mortality_rate(*f(30000.0, 36500.0)), 6),
            "  Frost, -15 C for hardiness -10 C: " + show(m.frost_mortality(*f(-15.0, -10.0)), 3),
            "  Drought, 30 of 100 mm: " + show(m.drought_mortality(*f(30.0, 100.0)), 3),
            "  Self-thinning, 10 plants/m2 of 1 kg: " + show(m.self_thinning_mortality(*f(10.0, 1.0)), 3)]
    out += ["Ecosystem", "  Shannon diversity of four species: " + show(m.shannon_diversity(f(0.4, 0.3, 0.2, 0.1)), 3),
            "  Net primary productivity: %s g C/m2/year" % show(m.net_primary_productivity(*f(1200.0, 500.0)), 1),
            "  Growth under competition: " + show(m.competition_growth(*f(100.0, 0.1, 1000.0, 50.0, 0.5)), 2)]
    return "\n".join(out) + "\n"


def bamboo():
    return f(20.0, 0.05, 0.1)


def herd():
    """Sixty days of ten cattle on a hectare. What the program keeps from one line to the next is an f64."""
    leaf, stem, root, seed = 1200.0, 600.0, 3000.0, 100.0
    before = (R(leaf) + R(stem) + R(root) + R(seed)).near()
    grown = eaten = 0.0
    out = ["day   eaten kg   leaf kg   stem kg   seed kg"]
    for day in range(1, 61):
        leaves = m.competition_growth(*f(leaf, 0.06, 2500.0, 0.0, 0.0)).near()
        leaf += leaves
        grown += leaves
        parts = [x.near() for x in m.biomass_pool_remove_forage(*f(leaf, stem, root, seed), 0, *f(250.0, 400.0))]
        today = ((parts[0] + parts[1]) + parts[2]) + parts[3]
        leaf, stem, root, seed = parts[4:]
        eaten += today
        if day <= 5 or day % 10 == 0:
            out.append("   ".join([str(day)] + [show(x, 1) for x in (today, leaf, stem, seed)]))
    after = (R(leaf) + R(stem) + R(root) + R(seed)).near()
    if abs(before + grown - eaten - after) > 1e-6 or root != 3000.0:
        raise SystemExit("herd: the balance does not close")
    out += ["Grown %s kg, eaten %s kg, changed by %s kg" % (show(grown, 1), show(eaten, 1), show(after - before, 1)),
            "The balance closes, and the roots are whole"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    for name, want in (("basic", basic()), ("herd", herd())):
        path = os.path.join(EXAMPLES, name + ".expected")
        if "--check" not in sys.argv[1:]:
            open(path, "w").write(want)
        elif open(path).read() != want:
            raise SystemExit("docs/examples/%s.expected is not current: run scripts/truth/example.py" % name)
    print("the examples' texts: " + ("current" if "--check" in sys.argv[1:] else "written"))
