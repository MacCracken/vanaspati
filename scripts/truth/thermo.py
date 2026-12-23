"""What the functions of the bridge to ushma are: see model.py, whose registry and whose domains these use."""
import math
from fractions import Fraction

from model import BY_HAND, TEXTURE, F, Soil, fn, held, most, step
from mp import R, log

# The rows' words are for tests/thermo_by_hand.cyr, which makes the record and the grid of them.
BY_HAND |= {"soil_material", "soil_grid_celsius", "soil_grid_kelvin"}
FREEZING = Fraction(27315, 100)

# ── a soil's heat ───────────────────────────────────────────────────────────────────────────────────────────────────

GRAINS = ((88, 5), (65, 10), (40, 20), (30, 35), (25, 50))           # percent of sand and of clay: Saxton & Rawls 2006, Table 3
NAMES = ("Sand", "SandyLoam", "Loam", "ClayLoam", "Clay")
# The record's fields after `name`, as they are before the call: name_len, conductivity, specific_heat, density,
# melting_point and boiling_point. A refusal leaves them.
BEFORE = [99, "1.5", "2.5", "3.5", "4.5", "5.5"]


def finite(x):
    return x - x == R(0)


def beside_a_turn(g):
    """A soil at a tenth of saturation or full, all but a stone or all but a pond, one whose number is a tie between two
    f64s, and what is no soil."""
    kind = g.randint(0, 4)
    far = g.choice((5e-324, 3e-322, 1e300, 1.7976931348623157e308, g.uniform(1, 2) * 2.0 ** g.randint(-900, 900)))
    depth = g.choice((1.0, 0.5, 2.0, 0.3, g.uniform(0.05, 3), far))
    full = depth * 10 * g.choice((TEXTURE[kind][0], g.uniform(0, 100), 100 * 2.0 ** -g.randint(1, 100)))
    beyond = g.choice((0, 0, 1, -1, 2, -2, 3, -3))
    water = full * g.random()
    how = g.randint(0, 11)
    if how < 3:
        water = step(full / 10, beyond)
    elif how == 3:
        water = step(full, beyond)
    elif how == 4:                                                   # nothing but water, or a little less than that
        depth = g.choice((1.0, 0.5, 2.0, depth))
        full = step(depth * 1000, g.choice((0, beyond)))
        water = full * g.random()
    elif how == 5:                                                   # as good as dry
        water = g.choice((5e-324, 1e-300, full * 1e-17, -0.0))
    elif how == 6:                                                   # less than no water, and more than there is room for
        water = g.choice((-1.0, -5e-324, -math.inf, math.inf, 2 * full))
    elif how == 7:                                                   # 1458 + W kg/m3, W whole and half of its last bit
        depth, full = 1.0, 460.0
        water = g.randint(1, 450) + g.choice((-1, 1, 3, 5)) * 2.0 ** -43
    elif how == 8:
        kind, depth, full, water = g.choice((stone_with_a_tie_of_heat, dry_with_a_tie))(g)
    elif how == 9:
        water = full * g.random() ** 8
    elif how == 10:
        kind, water = g.choice(((-1, water), (5, water), (1 << 40, water), (kind, math.nan)))
    else:
        no = g.choice((math.nan, math.inf, -math.inf, 0.0, -0.0, -1.0))
        depth, full = g.choice(((no, full), (depth, no)))
    return [kind, depth, water, full, full * 0.6, full * 0.3]


def in_f64s(*parts):
    """The fractions as f64s, or None when one is none."""
    try:
        got = [float(x) for x in parts]
    except OverflowError:
        return None
    return got if all(Fraction(a) == b for a, b in zip(got, parts)) else None


def stone_with_a_tie_of_heat(g):
    """Stone with a trace of pores and of water: its specific heat is halfway between two f64s.

    Heat c needs W / (D - s) = (2700 c - A) / (4188000 - 1000 c), A = 1000 (2128 sand + 2385 clay) / (sand + clay)."""
    while True:
        kind = g.randint(0, 4)
        sand, clay = GRAINS[kind]
        dry = Fraction(1000 * (2128 * sand + 2385 * clay), (sand + clay) * 2700)
        c = Fraction(2 * math.ceil(dry * 2 ** 43) + 1 + 2 * g.randint(0, 9), 2 ** 44)       # f64s there are 2^-43 apart
        part = (2700 * c - dry * 2700) / (4188000 - 1000 * c)
        solid = part.denominator                                     # D - s, in units of W / part's numerator
        thousand = 1000 * 2 ** max(0, solid.bit_length() - 53 - 9)
        whole = -(-solid // thousand) + g.randint(0, 3)
        size = Fraction(2) ** (10 - solid.bit_length() + g.randint(-3, 3))
        got = in_f64s(whole * thousand // 1000 * size, (whole * thousand - solid) * size, part.numerator * size)
        if got and got[2] <= got[1]:
            return kind, got[0], got[1], got[2]


def dry_with_a_tie(g):
    """Dry stone with a trace of pores: its conductivity is halfway between two f64s.

    V needs s / D = (4292 - 1431 V) / (3645 + 25569 V). With V = m / 2^52 and m odd, where f64s are 2^-51 apart, both are
    whole numbers over 2^52, the lower one of 69 bits. A factor of 4292 x 25569 + 1431 x 3645, 30631, can be in both,
    and what is left of the lower one has to be 1000 times an f64."""
    last, common = 2 ** 52, 30631
    unit = 125 * common
    m = -3645 * last * pow(25569, -1, unit) % unit
    m += (4292 * last // 1431 - m) // unit * unit - unit * g.randint(0, 9)
    if m % 2 == 0:
        m -= unit
    pores, whole = (4292 * last - 1431 * m) // common, (3645 * last + 25569 * m) // common
    size = Fraction(2) ** (10 - whole.bit_length() + g.randint(-3, 3))
    depth, full = in_f64s(whole * size / 1000, pores * size)
    return g.randint(0, 4), depth, full, g.choice((0.0, full / 16))


@fn(Soil(), near=beside_a_turn)
def soil_material(kind, depth, water, full, field, wilting):
    """CLM5.0 Technical Note, 2.6.3, for mineral soil that is not frozen: Eq. 2.6.76, 2.6.78 to 2.6.84, with the log10 of
    CLM's own code, and 2.6.87 to 2.6.89."""
    whole = depth * 1000                                             # mm
    if kind not in range(5) or water.isnan() or not (finite(depth) and finite(full) and R(0) < full < whole):
        return [1] + [x if isinstance(x, int) else R(x) for x in BEFORE]
    sand, clay = GRAINS[kind]
    water = held(water, 0, full)
    pores = full / whole
    solids = (R("8.80") * sand + R("2.92") * clay) / (sand + clay)
    wet = solids ** (1 - pores) * R("0.57") ** pores
    bulk = 2700 * (1 - pores)
    dry = (R("0.135") * bulk + R("64.7")) / (2700 - R("0.947") * bulk)
    kersten = R(0) if water == R(0) else most(1 + log(water / full) / log(R(10)), R(0))
    # The other two as whole numbers over one, so that a value halfway between two f64s is seen as that.
    solid = whole - full
    weight = 2700 * solid + 1000 * water
    heat = (1000 * (2128 * sand + 2385 * clay) * solid + 4188000 * (sand + clay) * water) / ((sand + clay) * weight)
    return [0, len(NAMES[kind]), kersten * wet + (1 - kersten) * dry, heat, weight / whole, R(0), R(0)]


# ── the temperature in a grid ───────────────────────────────────────────────────────────────────────────────────────

class Grid:
    """A grid and a depth: how many nodes, dx (m), the depth (m), then a node's number, the temperature (K) of all the
    others, of that node and of the next."""

    def draw(self, g, row, plain):
        nodes = g.choice((2, 3, 4, 5, 11, 21, 41, 101, 1001, g.randint(3, 60), g.randint(3, 5000)))
        dx = g.choice((1.0, 2.0, 3.0, 0.5, 1.5, 10.0)) / (nodes - 1)
        dx = g.choice((dx, g.uniform(0.001, 0.5), round(g.uniform(0.01, 1), 2)))
        depth = g.choice((g.uniform(0, 1), g.uniform(0, 1.1), g.random() ** 6)) * dx * (nodes - 1)
        at = min(int(depth / dx), nodes - 1)
        here, there = [g.choice((g.uniform(250, 320), round(g.uniform(260, 310), 2), 273.15)) for _ in range(2)]
        if not plain:
            here = g.choice((here, F(200, 350, 273.15).draw(g, row, plain)[0]))
            depth = g.choice((depth, F(0, dx * (nodes - 1)).draw(g, [dx], plain)[0]))
        return [nodes, dx, depth, at, g.choice((math.nan, 280.0, -1000.0)), here, there]


def exactly(nodes, dx, depth, at, here, there):
    """The row whose other nodes nothing should read."""
    return [nodes, dx, depth, at, math.nan, here, there]


def in_a_grid(g):
    """The depth where the line crosses 0 degrees C, a node, the grid's end and what is let pass it, a tie, and what is no
    grid, no depth or no temperature."""
    nodes = g.choice((3, 11, 41, 101, 1001, 65537, 200000, g.randint(3, 200000)))
    length = g.choice((1.0, 2.0, 3.0, 0.5, 1.5, 10.0, round(g.uniform(0.1, 20), 2), g.uniform(0.1, 20)))
    dx = length / (nodes - 1)                                        # as us_grid1d_new makes it
    end = Fraction(dx) * (nodes - 1)
    beyond = g.choice((0, 0, 1, -1, 2, -2, 3))
    here, there = g.uniform(263, 283), g.uniform(263, 283)
    how = g.randint(0, 15)
    if how < 5:                                                      # 273.15 K within a cell, and close to a node of it
        at = g.choice((0, nodes - 2, g.randint(0, nodes - 2)))
        here = g.choice((g.uniform(263, 273.15), 273.15 - 2.0 ** -g.randint(1, 44), 273.15))
        there = g.choice((g.uniform(273.15, 283), 273.15 + 2.0 ** -g.randint(1, 44), 283.15))
        if how > 2:                                                  # just below the surface, where most bits cancel
            at, here, there = 0, 273.15 - g.choice((0.0, 2.0 ** -g.randint(20, 44))), g.uniform(274, 293)
        elif g.random() < 0.5:
            here, there = there, here
        part = (FREEZING - Fraction(here)) / (Fraction(there) - Fraction(here))
        depth = step(float((at + part) * Fraction(dx)), beyond)
        if depth < 0:
            depth = 0.0
        return exactly(nodes, dx, depth, at, here, there)
    if how in (5, 6):                                                # on a node, or a few f64s beside it
        dx = g.choice((dx, g.choice((0.25, 0.0625, 0.1, 0.05, 1.0))))
        at = g.choice((nodes - 1, 1, g.randint(1, nodes - 1)))
        depth = step(float(at * Fraction(dx)), beyond)
        on = at if Fraction(depth) >= at * Fraction(dx) else at - 1
        return exactly(nodes, dx, depth, on, here, there)
    if how == 7:                                                     # the length the grid was made with
        depth = step(length, beyond)
        return exactly(nodes, dx, depth, nodes - 1 if Fraction(depth) >= end else nodes - 2, here, there)
    if how == 8:                                                     # what is let pass the end, and what is not
        nodes = g.choice((2, 3, nodes))
        depth = step(float(Fraction(dx) * (nodes - 1 + Fraction(1, 2 ** 20))), beyond)
        return exactly(nodes, dx, depth, nodes - 1, here, there)
    if how == 9:                                                     # halfway between two f64s, in K
        dx = g.choice((0.25, 0.0625, 2.0 ** -g.randint(5, 300)))
        at = g.randint(0, nodes - 2)
        return exactly(nodes, dx, (at + 0.5) * dx, at, here, step(here, g.choice((1, -1, 3, 5))))
    if how == 10:                                                    # and in degrees C, or 0: a fifth down the cell,
        while True:                                                  # 4 T + T' = 5 V + 1365.75
            value = Fraction(g.choice((0.0, g.uniform(1, 30), g.uniform(1, 30), g.uniform(1, 30))))
            value += Fraction(math.ulp(float(value))) / 2 if value else 0
            here = float((5 * value + 5 * FREEZING - Fraction(g.uniform(0, 8) if value else g.uniform(270, 276))) / 4)
            other = in_f64s(5 * value + 5 * FREEZING - 4 * Fraction(here))
            if other and other[0] > 0:
                break
        dx, at = 5 * 2.0 ** -g.randint(0, 40), g.randint(0, 3)
        return exactly(max(nodes, 5), dx, at * dx + dx / 5, at, here, other[0])
    if how == 11:                                                    # sizes far from any soil's
        dx = g.choice((5e-324, 3 * 5e-324, 1e-310, 1e-300, 1e300, 1.7976931348623157e308 / nodes))
        at = g.choice((0, 1, nodes - 2))
        depth = float((at + Fraction(g.random())) * Fraction(dx))
        at = min(Fraction(depth) // Fraction(dx), nodes - 1)
        here = g.choice((here, 1e-300, 5e-324, 1.7976931348623157e308, -1.7976931348623157e308, 0.0))
        there = g.choice((there, -here, step(here, 1), 1.7976931348623157e308, -5e-324))
        return exactly(nodes, dx, depth, int(at), here, there)
    nodes = min(nodes, 1001)
    at, no = g.randint(0, nodes - 2), g.choice((math.nan, math.inf, -math.inf))
    row = exactly(nodes, dx, g.choice(((at + 0.5) * dx, float(at * Fraction(dx)))), at, here, there)
    if how == 12:
        row[g.choice((5, 6))] = no
    elif how == 13:                                                  # one node has a surface, and no line
        row[0], row[2], row[3] = g.choice((0, 1, 1, 2)), 0.0, 0
    elif how == 14:
        row[1] = g.choice((no, 0.0, -0.0, -dx))
    else:                                                            # -0.0 is the surface
        row[2], row[3] = g.choice((no, -5e-324, -0.0, -dx, 1e300)), 0
    return row


def line(nodes, dx, depth, at, rest, here, there):
    """The kelvins at a depth on the straight line between the two nodes about it, node i at i dx; NaN where none is."""
    nan = R(math.nan)
    if nodes < 2 or not (finite(dx) and dx > R(0) and finite(depth) and depth >= R(0)):
        return nan

    def node(i):
        return here if i == at else there if i == at + 1 else rest

    end = (nodes - 1) * dx
    if depth >= end:
        t = node(nodes - 1)
        return t if finite(t) and depth <= end + dx / 2 ** 20 else nan
    i = int((depth / dx).near())
    while i * dx > depth:
        i -= 1
    while (i + 1) * dx <= depth:
        i += 1
    a, b = node(i), node(i + 1)
    return (a * ((i + 1) * dx - depth) + b * (depth - i * dx)) / dx if finite(a) and finite(b) else nan


@fn(Grid(), near=in_a_grid)
def soil_grid_kelvin(*row):
    return line(*row)


@fn(Grid(), near=in_a_grid)
def soil_grid_celsius(*row):
    return line(*row) - R("273.15")
