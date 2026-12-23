"""What the function of the bridge to pravash is: see model.py, whose registry and whose domains these use.

A row is one cell: the inner one of a grid of 3 by 3, which tests/fluids_by_hand.cyr makes. The definition works in whole
fractions, for which of three amounts is the least has to be seen exactly where they are equal.
"""
import math
from fractions import Fraction

from model import BY_HAND, KS, TEXTURE, F, Soil, fn, step
from mp import R

BY_HAND.add("soak_ground")
REFUSED = 1                                                          # VANASPATI_ERR_INVALID_PARAMETER


class Standing:
    """The level of the water and of the ground under it (m): usually some centimetres of water, or none."""

    def draw(self, g, row, plain):
        ground = g.choice((0.0, 100.0, round(g.uniform(-50, 900), g.choice((0, 1, 2, 3))), g.uniform(-50, 900)))
        if plain or g.random() < 0.7:
            return [ground + g.choice((0.05, g.uniform(0, 0.3), g.uniform(0, 0.3), round(g.uniform(0, 0.1), 3), 2.0,
                                       g.choice((0.0, -0.1)))), ground]
        any_ = F(-50, 900)
        return any_.draw(g, [], False) + any_.draw(g, [], False)


def mm_a_second(kind, depth, water, full):
    """Ks (1 + deficit / depth), Ks in cm/h (Rawls, Brakensiek & Saxton 1982), the column's own depth the wetting front's."""
    return Fraction(KS[kind]) * 10 / 3600 * (1 + max(full - water, 0) / (1000 * depth))


@fn(Standing(), Soil(), F(0, 7200, 60.0, 600.0, 3600.0), near=lambda g: g.choice(NEAR)(g))
def soak_ground(level, ground, kind, depth, water, full, field, wilting, seconds):
    """What stands on the ground goes into the soil below it, no more than there is, than there is room for, and than
    the soil takes in at the rate it has when the time begins. A metre of water is 1000 mm."""
    same = [level, kind, depth, water, full, field, wilting]
    h, z, d, w, s, dt = (x.near() for x in (level, ground, depth, water, full, seconds))
    if not all(math.isfinite(x) and x >= 0 for x in (d, w, s, dt)) or d == 0 or not 0 <= kind <= 4:
        return [REFUSED] + same
    if not (math.isfinite(h) and math.isfinite(z)):
        return [0] + same
    h, z, d, w, s, dt = map(Fraction, (h, z, d, w, s, dt))
    taken = min(max(1000 * (h - z), Fraction(0)), max(s - w, Fraction(0)), mm_a_second(kind, d, w, s) * dt)
    return [0, real(h - taken / 1000), kind, depth, real(w + taken), full, field, wilting]


def real(x):
    return R(x.numerator) / R(x.denominator)


# ── next to where two of the three are the same, or where hardly any water is left ──────────────────────────────────

def beside(g, x):
    """The f64 nearest to a fraction, or one that is 1 or 2 from it."""
    return step(float(x), g.choice((0, 0, 1, -1, 2, -2)))


def cell(g):
    """A soil with room for more than a trace, and ground at 0, or at some height."""
    kind, depth = g.randint(0, 4), g.choice((1.0, 0.5, 0.3, 2.0, g.uniform(0.05, 3)))
    full, field, wilting = (10 * depth * v for v in TEXTURE[kind])
    water = g.choice((field, 0.0, g.uniform(wilting, full), g.uniform(field, full), full - g.uniform(0, 5)))
    ground = g.choice((0.0, 0.0, 100.0, 900.0, g.uniform(-50, 900)))
    return ground, [kind, depth, water, full, field, wilting]


def fills_it(g):
    """What stands is what there is room for, and the time is long enough."""
    ground, soil = cell(g)
    return [beside(g, Fraction(ground) + (Fraction(soil[3]) - Fraction(soil[2])) / 1000), ground, *soil, 1e7]


def just_soaks_in(g):
    """What stands is what the time is enough for."""
    ground, soil = cell(g)
    dt = g.choice((60.0, 600.0, 1.0, g.uniform(0, 600)))
    return [beside(g, Fraction(ground) + mm_a_second(soil[0], *map(Fraction, soil[1:4])) * Fraction(dt) / 1000), ground, *soil, dt]


def just_time_to_fill(g):
    """The time is what the room needs; what stands is more, or as much, so that all three are the same."""
    ground, soil = cell(g)
    room = Fraction(soil[3]) - Fraction(soil[2])
    dt = beside(g, room / mm_a_second(soil[0], *map(Fraction, soil[1:4])))
    return [g.choice((ground + 1.0, *[beside(g, Fraction(ground) + room / 1000)] * 3)), ground, *soil, dt]


def all_the_same(g):
    """Sums that come out: a soil with room for a quarter of its depth, in the time that takes. What stands is as much."""
    kind, ground = g.randint(0, 4), g.choice((0.0, 0.0, 100.0, 896.0, -48.0))
    depth = (7, 259, 11, 23, 1)[kind] * 2.0 ** -(3, 8, 4, 5, 0)[kind] * g.choice((1, 1, 0.5, 2))
    water = g.choice((0.0, 128.0, 100.5))
    dt = float(Fraction(250 * depth) / mm_a_second(kind, *map(Fraction, (depth, water, water + 250 * depth))))
    level, dt = ground + depth / 4, step(dt, g.choice((0, 0, 0, 1, -1)))
    return [step(level, g.choice((0, 0, 0, 1, -1))), ground, kind, depth, water, water + 250 * depth, 2.0, 1.0, dt]


def one_from_full(g):
    """A soil that one f64 fills, or that is full, or one f64 past it; and water one f64 deep."""
    ground, soil = cell(g)
    soil[2] = step(soil[3], g.choice((-1, -1, -2, 0, 1)))
    if g.random() < 0.3:
        soil[2] = g.choice((soil[2], 0.0, soil[4]))
        return [step(ground, g.choice((1, 2, 3))), ground, *soil, g.choice((600.0, 1e-9, 1e-14))]
    return [ground + g.choice((0.05, 1.0)), ground, *soil, g.choice((600.0, 1.0, 1e-12))]


def hardly_any_left(g):
    """A level and a time in the ratio of the rate but for one part in some 2^106: two whole numbers below 2^53, a
    convergent of its continued fraction, each times a power of 2. On ground below 0 the level can end on either side."""
    kind = g.randint(0, 4)
    depth = g.uniform(0.3, 3)
    full, field, wilting = (10 * depth * v for v in TEXTURE[kind])
    water = g.uniform(0, 0.8) * full
    rate = mm_a_second(kind, *map(Fraction, (depth, water, full))) / 1000
    up = math.ceil(-math.log2(rate))
    x, p, q, found = rate * 2 ** up, (0, 1), (1, 0), []
    while True:
        a = math.floor(x)
        p, q = (p[1], a * p[1] + p[0]), (q[1], a * q[1] + q[0])
        if max(p[1], q[1]) >= 2 ** 53:
            break
        found.append((p[1], q[1]))
        if x == a:
            break
        x = 1 / (x - a)
    ground = g.choice((0.0, 0.0, -0.3, -50.0))
    left = [(m, n) for m, n in found if ground < 0 or m > rate * 2 ** up * n]
    m, n = g.choice(left[-2:])
    down = m.bit_length() + g.randint(4, 7)                          # the level is 1/128 to 1/16 m
    return [math.ldexp(m, -down), ground, kind, depth, water, full, field, wilting, math.ldexp(n, up - down)]


def hardly_too_much(g):
    """A soil with as much room as there stands but for the last bits of an f64 far smaller than either."""
    kind, ground = g.randint(0, 4), g.choice((0.0, 0.0, -0.3, -50.0))
    level = g.uniform(0.01, 0.4)
    full = step(float(1000 * Fraction(level)), g.randint(1, 3))
    water = step(float(Fraction(full) - 1000 * Fraction(level)), g.choice((1, 2, 3) if ground == 0 else (-2, -1, 0, 1, 2)))
    return [level, ground, kind, 1.0, water, full, full / 2, full / 4, 1e7]


def a_trace_too_much(g):
    """A soil that holds as much as stands there, and has a trace in it: that is what is left."""
    level = g.randint(1, 400) / 1024
    return [level, 0.0, g.randint(0, 4), 1.0, 2.0 ** -g.randint(60, 1060), 1000 * level, 2.0, 1.0, 1e7]


def but_for_the_last_bits(g):
    """The three are the same but for one part in some 2^134, on clay. As much stands as there is room for, 1000 h, and
    the time for it is 6e6 h d / (d + h). With h = H 2^y and that time T 2^(y + 22), where 46875 H - 2^15 T = 1, it takes
    d = H T 2^(y + 15): one H in some thousand makes that an f64 but for a last bit in 2^66."""
    first = pow(46875, -1, 2 ** 15)
    while True:
        h = first + g.randrange(2 ** 36, 2 ** 38) * 2 ** 15
        t = (46875 * h - 1) >> 15
        d = Fraction(float(h * t))
        if t < 2 ** 53 and 0 < abs(d - h * t) < d / 2 ** 66:
            break
    y = g.randint(-122, -120)
    level = math.ldexp(h, y)
    full = step(float(1000 * Fraction(level)), 1)
    water = float(Fraction(full) - 1000 * Fraction(level))
    return [level, 0.0, 4, math.ldexp(float(d), y + 15), water, full, 2.0, 1.0, math.ldexp(t, y + 22)]


def all_of_it(g):
    """Dry soil takes what stands on ground close to 0, whose bits go on below those of the level. The depth is halfway
    between two f64s, and in mm half of that is nearly one of the content's: it cannot be rounded first."""
    ground, over = math.ldexp(g.randrange(2 ** 51, 2 ** 52) | 1, -58), math.ldexp(g.randrange(2 ** 52, 2 ** 52 + 2 ** 46), -57)
    level = ground + over                                            # the ground is below 1/64 m, what stands 1/32 or little more
    return [level, ground, *cell(g)[1][:2], 0.0, 460.0, 100.0, 50.0, 1e7]


def next_to_nothing(g):
    """Numbers below the least normal f64 for the water, the room, the time or the depth."""
    least = [math.ldexp(g.randint(1, 2 ** 40), -1074) for _ in range(3)]
    ground, soil = 0.0, cell(g)[1]
    level, dt = 0.05, 600.0
    how = g.randint(0, 3)
    if how == 0:
        ground, level, soil[2] = g.choice((0.0, -least[0], least[0])), least[0] + least[1], g.choice((0.0, least[2]))
    elif how == 1:
        level, soil[2], soil[3] = g.choice((least[2], 0.05)), g.choice((0.0, least[0])), least[0] + least[1]
    elif how == 2:
        level, dt, soil[2] = g.choice((least[0], 0.05)), least[1], g.choice((0.0, least[2]))
    else:
        soil[1] = least[0]
    return [level, ground, *soil, dt]


NEAR = (fills_it, just_soaks_in, just_time_to_fill, all_the_same, one_from_full, hardly_any_left, hardly_any_left,
        hardly_too_much, a_trace_too_much, but_for_the_last_bits, but_for_the_last_bits, all_of_it, next_to_nothing,
        next_to_nothing, next_to_nothing)
