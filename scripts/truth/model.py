"""What every function of vanaspati is, in real numbers, and where to try it.

Each definition here is the model's own equation from its documentation or the paper it cites, worked as written with
exact decimals (mp.py) and no regard for speed or rounding. It reads neither the Rust crate nor the Cyrius port, so an
error in either shows as a difference. The f64 inputs are taken as the exact binary numbers they are.

`@fn(domain, ...)` names one domain for each argument in the order of the Cyrius signature; a struct argument is its
fields. A definition returns what the function does: numbers (R), integers, or a list of them, and after them, for a
function that changes a struct, that struct's fields.
"""
import math
import random

from mp import R, acos, cos, exp, expm1, log, log1p, pi, sin, sqrt

FNS = {}
BY_HAND = set()  # functions of a bridge whose call tests/<bridge>_by_hand.cyr has: a row's words are no plain arguments


def fn(*domains, name=None, near=None):
    """`near(g)`, where there is one, draws a whole row next to a root of the function, where its terms cancel."""
    def add(f):
        FNS[name or f.__name__] = (f, domains, near)
        return f
    return add


# ── where to try ────────────────────────────────────────────────────────────────────────────────────────────────────

def step(x, k):
    """The f64 k places from x."""
    for _ in range(abs(k)):
        x = math.nextafter(x, math.inf if k > 0 else -math.inf)
    return x


TINY, HUGE = (5e-324, 2.2250738585072014e-308, 1e-300, 1e-30), (1e30, 1e300, 1.7976931348623157e308)


class F:
    """A float that is mostly in [lo, hi], with the places where the function changes."""

    def __init__(self, lo, hi, *special):
        self.lo, self.hi, self.special = lo, hi, special + (0.0, float(lo), float(hi))

    def draw(self, g, row, plain):
        r = g.random()
        if r < 0.40:
            return [g.uniform(self.lo, self.hi)]
        if r < 0.70:
            return [round(g.uniform(self.lo, self.hi), g.choice((0, 1, 2, 3)) if self.hi - self.lo > 5 else g.choice((1, 2, 3, 6)))]
        if plain or r < 0.82:
            return [step(float(g.choice(self.special)), g.choice((0, 0, 0, 0, -1, 1, -2, 2)))]
        if r < 0.90:
            return [self.hi * 10 ** g.uniform(-12, 3)]
        if r < 0.93:
            return [-self.hi * 10 ** g.uniform(-3, 1)]
        if r < 0.96:
            return [g.choice(TINY + HUGE) * g.choice((1, 1, 1, -1))]
        near = [x for x in row if isinstance(x, float) and abs(x) < 1e300]
        return [step(g.choice(near or [1.0]), g.choice((0, 1, -1, 3, -40)))]


class I:
    """An integer in [lo, hi]."""

    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi

    def draw(self, g, row, plain):
        return [g.randint(self.lo, self.hi)]


class Days(I):
    """A day of the year, with some that are none."""

    def __init__(self):
        super().__init__(1, 365)

    def draw(self, g, row, plain):
        return [g.choice((0, -5, 366, 400, 1, 79, 80, 81, 100, 115, 171, 172, 264, 265, 280, 300, 355, 356, 365))
                if g.random() < 0.25 else g.randint(1, 365)]


class Soil:
    """A SoilWater: usually a real one with some water in it, or six numbers with no sense in them."""

    def draw(self, g, row, plain):
        kind = g.randint(0, 4)
        depth = round(g.uniform(0.05, 3), g.choice((1, 2, 15)))
        if plain or g.random() < 0.8:
            full, field, wilting = [10 * depth * h for h in TEXTURE[kind]]
            water = g.choice((g.uniform(0, full * 1.05), g.uniform(wilting, field), g.uniform(field, full), full, field,
                              wilting, round(g.uniform(wilting, full), 1), step(field, 1), step(wilting, 1), step(full, -1), 0.0))
            return [kind, depth, water, full, field, wilting]
        any_ = F(0, 600)
        return [kind] + [any_.draw(g, row, False)[0] for _ in range(5)]


class List:
    """An array: its length and elements, given to a definition as one list."""

    def __init__(self, element, most, total=None):
        self.element, self.most, self.total = element, most, total

    def draw(self, g, row, plain):
        x = [self.element.draw(g, [], plain)[0] for _ in range(g.choice((0, 1, 2, 3, 5, 8, self.most)))]
        if self.total and x and g.random() < 0.6:                    # shares of a whole
            x = [abs(v) for v in x if abs(v) < 1e300]
            x = [v * self.total / (sum(x) or 1.0) for v in x]
        return [x]


FRAC = F(0, 1, 0.5, 1.0)
TEMP = F(-30, 45, 0.0, 10.0, 20.0, 25.0)
MASS = F(0, 500, 1.0, 1000.0)


def rows(name, count, seed=""):
    """`count` rows of arguments for a function, the same every time."""
    g = random.Random("%s %s" % (name, seed))
    out = []
    _, domains, near = FNS[name]
    for i in range(count):
        plain, row = g.random() < 0.6, []
        for d in domains:
            row += d.draw(g, row, plain)
        if near and i % 4 == 3:
            row = near(g)
        out.append(row)
    return out


def nudge(g, x):
    """x's f64 or one next to it."""
    return step(x.near() if isinstance(x, R) else float(x), g.choice((0, 0, 0, 1, -1, 2)))


def trace(g):
    """An amount far below any other, or none."""
    return 2.0 ** g.randint(-1000, -20) * g.choice((1, 1, g.uniform(0.5, 1))) if g.random() < 0.7 else 0.0


# ── words the documentation uses ────────────────────────────────────────────────────────────────────────────────────

ZERO, ONE = lambda: R(0), lambda: R(1)


def held(x, lo=0, hi=1):
    lo, hi = R(lo), R(hi)
    return lo if x < lo else hi if x > hi else x


def some(x):
    return x if x > R(0) else R(0)


def least(a, b):
    return a if a < b else b


def most(a, b):
    return a if a > b else b


def f64(x):
    """x rounded to an f64, for a comparison the documentation says is made on one."""
    return R(x.near())


def lit(s):
    """The f64 a source file's literal stands for."""
    return R(float(s))


def gone(x):
    """1 - e^-x."""
    return -expm1(-x)


def two_to(x):
    return R(2) ** x


INF = lambda: R(1) / R(0)

# ── growth ──────────────────────────────────────────────────────────────────────────────────────────────────────────


def stage(h, k):
    if h <= R(0) or k <= R(0):
        return 0
    part = f64(h / k)
    for i, end in enumerate(("0.01", "0.05", "0.15", "0.6", "0.8", "0.95")):
        if part < lit(end):
            return i
    return 6


@fn(F(0, 30, 0.01, 0.05, 0.15, 0.6, 0.8, 0.95), F(0, 40, 1.0, 25.0))
def growth_stage(h, k):
    return stage(h, k)


def logistic(k, r, h0, t):
    if h0 <= R(0) or k <= R(0):
        return R(0)
    # K / (1 + (K - h0) / h0 e^-rt), its denominator parted into 1 - e^-rt and K / h0 e^-rt, which do not cancel.
    if r * t < R(0) and exp(-r * t) > R(2) ** 5000:
        return k if k == h0 else R(0)
    return k / (gone(r * t) + k / h0 * exp(-r * t))


def before_the_first_day(g):
    """A plant above its greatest height, going back to where the curve comes from infinity: e^-rt = h0 / (h0 - K)."""
    if g.random() < 0.2:                                             # K - (h0 - K)(e^K - 1) is about K^2 / 2 for h0 = 1
        k = g.uniform(1, 2) * 2.0 ** -g.randint(60, 1040)
        return [k, -1.0, 1.0, k]
    k = g.choice((10.0, 25.0, g.uniform(0.1, 40)))
    h0 = g.choice((k * 2, k * (1 + 2.0 ** -g.randint(1, 50)), k + g.uniform(0, 40), k * 2.0 ** g.randint(1, 900), k))
    r = g.choice((-0.05, -g.uniform(0, 2), 0.01))
    if h0 <= k:
        return [k, r, h0, g.choice((1.0, 1e9, -1e9, math.inf))]
    return [k, r, h0, nudge(g, log(R(h0) / (R(h0) - R(k))) / -R(r))]


@fn(F(0.1, 40, 25.0, 0.5), F(0, 0.2, 0.005, 0.05), F(0, 1, 0.1, 0.01), F(0, 5000, 365.0), near=before_the_first_day)
def growth_model_height_at_day(k, r, h0, t):
    return logistic(k, r, h0, t)


@fn(F(0.1, 40, 25.0, 0.5), F(0, 0.2, 0.005, 0.05), F(0, 1), F(0, 45, 25.0, 0.5))
def growth_model_daily_growth(k, r, h0, h):
    return R(0) if k <= R(0) else r * h * (k - h) / k


CURVE = F(0.1, 40, 28.4, 15.66), F(0, 0.2, 0.0000665, 0.0987), F(0, 10, 1.0, 1.28, 10000 / 1453)


def richards(a, k, p, h, t):
    """A (1 - (1 - (h / A)^(1 / p)) e^-kt)^p, for a plant that begins at h."""
    if a <= R(0) or p <= R(0):
        return R(0)
    if h <= R(0):
        h = R(0)
    if k <= R(0) or t <= R(0):
        return h
    had = log(h / a) / p                                                # ln of (h / A)^(1 / p)
    if had - k * t > R(10) ** 6:                                        # then the 1 - e^-kt beside it is nothing
        return a * exp(p * (had - k * t))
    return a * exp(p * log(gone(k * t) + exp(had - k * t)))


def nearly_grown(g):
    """A plant next to its greatest height, on either side, or one that has all its growth behind it or ahead."""
    a, p = g.choice((28.4, g.uniform(0.1, 40))), g.choice((1.28, g.uniform(0.2, 8), 2.0 ** g.randint(-20, 40)))
    h = g.choice((step(a, g.choice((0, 1, -1, 2))), a * (1 + g.choice((1, -1)) * 2.0 ** -g.randint(1, 50)), trace(g),
                  a * 2.0 ** g.randint(1, 900)))
    return [a, 0.01, p, h, g.choice((2.0 ** g.randint(-60, 12), g.uniform(0, 400)))]


@fn(*CURVE, F(0, 60000, 365.0, 3652.5))
def height_curve_height_at_day(a, k, p, t):
    return richards(a, k, p, R(0), t)


@fn(*CURVE, F(0, 45, 28.4, 15.66), F(0, 60000, 1.0, 365.0), near=nearly_grown)
def height_curve_height_after(a, k, p, h, t):
    return richards(a, k, p, h, t)


@fn(F(0, 1, 0.56))
def water_stress_growth_factor(rwc):
    """Sadras & Milroy 1996: tissue expansion gives way below 0.56 of the available water."""
    return held(rwc / R("0.56"))


# ── photosynthesis ──────────────────────────────────────────────────────────────────────────────────────────────────

PMAX, QY, LIGHT = F(0, 50, 20.0), F(0, 0.1, 0.05), F(0, 2200, 800.0)
CO2, LAI, EXT = F(0, 1200, 400.0), F(0, 10, 3.0), F(0, 1, 0.5)


def light_curve(pmax, a, light):
    if pmax <= R(0) or a <= R(0) or light <= R(0):
        return R(0)
    return pmax * gone(a * light / pmax)


def bell(t, best, width):
    return exp(-(t - best) * (t - best) / width)


def co2(c, pathway):
    k = R((300, 30, 200)[pathway])
    return R(0) if c <= R(0) else (c / (c + k)) / (R(400) / (R(400) + k))


def below(light, lai, k):
    return R(0) if light <= R(0) or lai < R(0) or k < R(0) else light * exp(-k * lai)


@fn(PMAX, QY, LIGHT)
def photosynthesis_rate(pmax, a, light):
    return light_curve(pmax, a, light)


@fn(F(0, 5), QY)
def light_compensation_point(rd, a):
    return R(0) if rd <= R(0) or a <= R(0) else rd / a


def hard_to_pay_for(g):
    """A respiration next to the greatest rate, past which no light pays for it, or far below it, where the curve is straight."""
    pmax, a = g.choice((20.0, 40.0, g.uniform(1, 60))), g.choice((0.05, g.uniform(0.01, 0.1)))
    if g.random() < 0.5:
        return [step(pmax, g.choice((0, -1, 1, -2, -g.randint(3, 10**6)))), a, pmax]
    return [pmax * 2.0 ** -g.uniform(1, 200), a, pmax]


@fn(F(0, 5), QY, PMAX, near=hard_to_pay_for)
def light_compensation_point_saturating(rd, a, pmax):
    """Where pmax (1 - e^(-a light / pmax)) is rd: at no light when rd is pmax or more."""
    if rd <= R(0) or a <= R(0):
        return R(0)
    return INF() if rd >= pmax else -pmax * log1p(-rd / pmax) / a


@fn(F(-5, 50), F(0, 500))
def water_use_efficiency(carbon, water):
    return R(0) if water <= R(0) else carbon / water


@fn(TEMP, F(10, 40, 25.0))
def temperature_factor(t, best):
    return bell(t, best, 200)


@fn(TEMP)
def temperature_factor_c4(t):
    return bell(t, 32, 150)


@fn(TEMP)
def temperature_factor_cam(t):
    return bell(t, 28, 250)


@fn(I(0, 2))
def pathway_params(p):
    return [R(v) for v in ((25, "0.05", 20), (32, "0.06", 40), (28, "0.04", 10))[p]]


@fn(CO2, I(0, 2))
def co2_factor(c, p):
    return co2(c, p)


@fn(PMAX, QY, LIGHT, CO2, I(0, 2))
def photosynthesis_rate_co2(pmax, a, light, c, p):
    return light_curve(pmax * co2(c, p), a, light)


@fn(F(0, 1, 0.4))
def water_stress_factor(rwc):
    return held(rwc / R("0.4"))


@fn(LIGHT, LAI, EXT)
def canopy_light_at_depth(light, lai, k):
    return below(light, lai, k)


@fn(LAI, EXT)
def understory_light_fraction(lai, k):
    return R(1) if lai <= R(0) or k < R(0) else exp(-k * lai)


@fn(LAI, EXT)
def light_interception(lai, k):
    return R(0) if lai <= R(0) or k < R(0) else gone(k * lai)


@fn(PMAX, QY, LIGHT, LAI, EXT)
def shaded_photosynthesis_rate(pmax, a, light, lai, k):
    return light_curve(pmax, a, below(light, lai, k))


# ── season ──────────────────────────────────────────────────────────────────────────────────────────────────────────

LATITUDE = F(-90, 90, 45.0, -45.0, 66.56, -66.56, 89.99, -89.99, 23.44)


def day_of(d):
    return min(max(d, 1), 365)


def northern(d):
    return 3 if d < 80 or d >= 356 else 0 if d < 172 else 1 if d < 265 else 2


def sin_of_turn(k, n):
    """sin(2 pi k / n), 0 where it is."""
    return R(0) if 2 * k % n == 0 else sin(2 * pi() * (k % n) / n)


def daylight(day, latitude):
    edge = R("89.99")
    phi = held(latitude, -edge, edge) * pi() / 180
    turn = sin_of_turn(284 + day_of(day), 365)
    d = R("23.44") * turn * pi() / 180
    c = -(sin(phi) / cos(phi)) * (sin(d) / cos(d))
    if c >= R(1):
        return R(0)
    if c <= R(-1):
        return R(24)
    return 2 * acos(c) * 180 / pi() / 15


@fn(Days())
def season_from_day(d):
    return northern(day_of(d))


@fn(Days(), LATITUDE)
def season_from_day_latitude(d, latitude):
    return (2, 3, 0, 1)[northern(day_of(d))] if latitude < R(0) else northern(day_of(d))


@fn(I(0, 3))
def season_daylight_hours(s):
    return R(("12.5", 15, "11.5", 9)[s])


@fn(I(0, 3))
def season_growth_modifier(s):
    return R(("0.8", 1, "0.4", 0)[s])


@fn(Days(), LATITUDE)
def daylight_hours_at(d, latitude):
    return daylight(d, latitude)


@fn(Days(), LATITUDE)
def growth_modifier_at(d, latitude):
    return held((daylight(d, latitude) - 8) / 8)


# ── water and roots ─────────────────────────────────────────────────────────────────────────────────────────────────
# Water by volume, in %: saturated, at 33 kPa and at 1500 kPa, for sand, sandy loam, loam, clay loam and clay (Saxton &
# Rawls 2006, Soil Sci. Soc. Am. J. 70, Table 3). Ks in cm/h: Rawls, Brakensiek & Saxton 1982, by Ahuja et al. 2007,
# Table 1.

TEXTURE = ((46, 10, 5), (45, 18, 8), (46, 28, 14), (48, 36, 22), (50, 42, 30))
KS = ("21.00", "2.59", "1.32", "0.23", "0.06")
DRAINS = ("0.60", "0.40", "0.25", "0.15", "0.08")
MM = F(0, 60, 1.0)


def column(kind, depth):
    full, field, wilting = (R(h) / 100 * depth * 1000 for h in TEXTURE[kind])
    return [kind, depth, field, full, field, wilting]


def drying(potential, water, field):
    if potential <= R(0) or water <= R(0) or field <= R(0):
        return R(0)
    return potential * sqrt(least(water / field, R(1)))


@fn(I(0, 4), F(0, 3, 1.0, 0.3))
def soil_water_new(kind, depth):
    return column(kind, depth)


@fn(name="soil_water_sand")
def _():
    return column(0, R(1))


@fn(name="soil_water_loam")
def _():
    return column(2, R(1))


@fn(name="soil_water_clay")
def _():
    return column(4, R(1))


@fn(Soil())
def soil_water_available_water_mm(kind, depth, water, full, field, wilting):
    return some(water - wilting)


@fn(Soil())
def soil_water_available_capacity_mm(kind, depth, water, full, field, wilting):
    return some(field - wilting)


@fn(Soil())
def soil_water_relative_water_content(kind, depth, water, full, field, wilting):
    return R(0) if field <= wilting else held(some(water - wilting) / (field - wilting))


@fn(Soil())
def soil_water_volumetric_water_content(kind, depth, water, full, field, wilting):
    return R(0) if depth <= R(0) else water / (depth * 1000)


@fn(Soil())
def soil_water_is_saturated(kind, depth, water, full, field, wilting):
    return int(water >= full)


@fn(Soil())
def soil_water_is_wilted(kind, depth, water, full, field, wilting):
    return int(water <= wilting)


@fn(Soil())
def soil_water_deficit_mm(kind, depth, water, full, field, wilting):
    return some(field - water)


def nearly_full(g):
    """A soil that a trace more or less than its room fills; one that holds less than nothing, which 1.0.1 accepts."""
    kind, full = g.randint(0, 4), g.choice((230.0, 1.0, trace(g)))
    water = g.choice((-1.0, -trace(g), g.uniform(0, 1) * full, full, 0.0))
    return [kind, 1.0, water, full, full / 2, full / 4, nudge(g, R(full) - R(water))]


@fn(Soil(), MM, near=nearly_full)
def soil_water_add_water(kind, depth, water, full, field, wilting, more):
    soaks = least(some(more), some(full - water))
    return [some(more) - soaks, kind, depth, water + soaks, full, field, wilting]


@fn(Soil(), MM)
def soil_water_remove_water(kind, depth, water, full, field, wilting, less):
    taken = R(0) if less <= R(0) else some(least(less, water))
    return [taken, kind, depth, water - taken, full, field, wilting]


@fn(Soil(), FRAC)
def soil_water_drain(kind, depth, water, full, field, wilting, part):
    """A day takes its share of what is above field capacity, and a part of one (1 - share)^part of it leaves."""
    out = some(water - some(field)) * (1 - (1 - R(DRAINS[kind])) ** held(part))
    return [out, kind, depth, water - out, full, field, wilting]


@fn(I(0, 4))
def saturated_conductivity(kind):
    return R(KS[kind]) * 10 * 24


@fn(I(0, 4), F(0, 300), F(0, 1000), F(0, 100))
def infiltration_rate(kind, deficit, depth, rain):
    if rain <= R(0) or depth <= R(0):
        return R(0)
    return least(R(KS[kind]) * 10 * (1 + some(deficit) / depth), rain)


@fn(F(0, 10), F(0, 400), F(0, 400, 280.0))
def soil_evaporation(potential, water, field):
    return drying(potential, water, field)


@fn(MM, MM, MM, MM, MM, MM)
def water_fluxes_net_change_mm(rain, soaked, ran, drained, transpired, evaporated):
    return soaked - drained - transpired - evaporated


def nearly_dry(g):
    """A day that takes all but a trace of what there is above wilting point, or a trace of rain on a full soil."""
    kind, depth = g.randint(0, 4), g.choice((1.0, 0.5, 2.0, 0.3, g.uniform(0.05, 3)))
    full, field, wilting = [10 * depth * h for h in TEXTURE[kind]]
    keeps = 1 - R(DRAINS[kind])
    if g.random() < 0.35:
        wilting = 0.0
    rain, plants, sun = trace(g), 0.0, g.choice((0.0, 5.0, 3.0, g.uniform(0, 8)))
    part = g.choice((0.25, 0.5, 0.75, 0.125, 1.0))
    how = g.randint(0, 6)
    if how == 0:                                                     # by the plants, from field capacity or below
        water = g.choice((field, nudge(g, field), g.uniform(wilting, field), float(round(g.uniform(wilting, field)))))
        plants = nudge(g, water - wilting)
    elif how == 1:                                                   # by the plants, after draining
        water = field + 20 * g.randint(1, 8) * 2.0 ** g.randint(-3, 1)
        plants = nudge(g, R(field) + (R(water) - R(field)) * keeps - R(wilting))
    elif how == 2:                                                   # by the sun, whose E^2 is content x field capacity
        water, sun, wilting = field * part * part, nudge(g, field * part), g.choice((0.0, 0.0, wilting))
    elif how == 3:                                                   # by both
        water, plants, sun, wilting = field, field - field * part * part, nudge(g, field * part), 0.0
    elif how == 4:                                                   # by the plants, after filling and draining
        water = nudge(g, full - g.choice((0, 1.0, 5.0)))
        rain = g.choice((trace(g), nudge(g, full - water), 5.0))
        plants = nudge(g, R(field) + some(least(R(water) + R(rain), R(full)) - R(field)) * keeps - R(wilting))
    elif how == 5:                                                   # by the sun, down to wilting point
        water = g.uniform(wilting, field)
        sun = nudge(g, some(R(water) - R(wilting)) / sqrt(R(water) / R(field)))
    else:                                                            # none held, or less than none
        water, full, field = g.choice((-1.0, 0.0, trace(g))), g.choice((full, trace(g))), g.choice((field, 0.0))
        rain, plants = 1.0, g.choice((0.75, 1.0))
    return [kind, depth, water, full, field, wilting, rain, plants, sun]


@fn(Soil(), MM, F(0, 10), F(0, 10), near=nearly_dry)
def daily_water_balance(kind, depth, water, full, field, wilting, rain, transpiration, potential):
    given, rain = field, some(rain)
    field = some(field)
    soaks = least(rain, some(full - water))
    water = water + soaks
    drains = some(water - field) * R(DRAINS[kind])
    water = water - drains
    # No plant or sun takes what is held past wilting point, or more than there is.
    transpired = some(least(least(some(transpiration), some(water - wilting)), water))
    water = water - transpired
    dried = some(least(least(drying(potential, water, field), some(water - wilting)), water))
    water = water - dried
    return [rain, soaks, rain - soaks, drains, transpired, dried, kind, depth, water, full, given, wilting]


ROOTS = (I(0, 2), F(0, 6, 5.0, 0.3), F(0, 20), F(0, 250, 200.0))


@fn(*ROOTS, F(0, 5, 1.0))
def root_system_root_zone_fraction(kind, reach, spread, rate, depth):
    return R(0) if depth <= R(0) else held(reach / depth)


@fn(*ROOTS, Soil(), F(0, 12))
def root_system_water_uptake_mm(form, reach, spread, rate, kind, depth, water, full, field, wilting, demand):
    if demand <= R(0) or depth <= R(0):
        return R(0)
    there = some(water - wilting) * held(reach / depth)
    return some(least(least(demand, rate), there))


@fn(*ROOTS)
def root_system_stabilization_factor(form, reach, spread, rate):
    return R(("0.6", "0.9", "0.7")[form])


# ── pollination and dispersal ───────────────────────────────────────────────────────────────────────────────────────


@fn(I(0, 4), F(0, 2100, 100.0, 500.0, 1000.0, 2000.0))
def pollination_probability(method, far):
    if method == 4:
        return R(1)
    reach = R((1000, 500, 2000, 100)[method])
    return R(0) if far < R(0) or far >= reach else 1 - far / reach


@fn(I(0, 4), F(0, 1500, 1.0, 0.001, 6.0), F(0, 60), F(0, 20))
def dispersal_distance(method, mass, height, wind):
    if mass <= R(0) or height < R(0):
        return R(0)
    if method == 0:
        return R(0) if wind <= R(0) else height / (4 * mass ** R("0.3")) * wind
    return (None, R(5000), height / 2, R(10000), 12 / sqrt(mass))[method]


@fn(I(0, 4), F(0, 1500, 1.0, 0.001, 6.0), F(0, 15, 0.39, 0.9), F(0, 60), F(0, 20))
def seed_profile_dispersal_distance(method, mass, falls, height, wind):
    """The wind carries a seed for as long as it falls, at the speed that is its own."""
    if method != 0:
        return dispersal_distance(method, mass, height, wind)
    if mass <= R(0) or height < R(0) or wind <= R(0) or falls <= R(0):
        return R(0)
    return height / falls * wind


@fn(I(0, 4), F(0, 5000, 100.0))
def dispersal_probability(method, far):
    return R(0) if far < R(0) else exp(-far / (100, 500, 3, 1000, 2)[method])


# ── biomass ─────────────────────────────────────────────────────────────────────────────────────────────────────────


@fn(F(0, 60), F(0, 2500), F(0, 600), F(0, 30))
def biomass_pool_total_kg(leaf, stem, root, fruit):
    return leaf + stem + root + fruit


@fn(F(0, 1000, 100.0), I(0, 2))
def allocate(grams, strategy):
    """Dry mass, by the carbon in it: Ma et al. 2018, Biogeosciences 15:693, Table 1, all plants."""
    shares = (("0.30", "0.35", "0.30", "0.05"), ("0.15", "0.15", "0.65", "0.05"), ("0.15", "0.15", "0.10", "0.60"))
    carbon = ("0.4685", "0.4788", "0.4564", "0.4501")
    return [some(grams) * R(s) / 1000 / R(c) for s, c in zip(shares[strategy], carbon)]


@fn(F(0, 60, 25.0, 1.0), F(0, 0.01, 0.0048, 0.004))
def height_to_diameter(h, c):
    return R(0) if h <= R(0) or c <= R(0) else c * h ** R("1.5")


@fn(F(0, 60, 25.0, 1.0), F(0, 0.1, 0.04, 0.08))
def height_to_leaf_area(h, c):
    return R(0) if h <= R(0) or c <= R(0) else c * h * h * h


# ── mortality ───────────────────────────────────────────────────────────────────────────────────────────────────────


@fn(F(0, 80000), F(0, 180000, 73000.0))
def age_mortality_rate(age, longest):
    """1 - S(age + 1) / S(age) with Weibull's S(t) = e^(-(t / scale)^3)."""
    if age < R(0) or longest <= R(0):
        return R(0)
    scale = R("0.8") * longest
    return gone((3 * age * age + 3 * age + 1) / (scale * scale * scale))


def on_the_line(g):
    """As many plants as Yoda's law allows, or next to that; exactly as many for a mass that is 4 over a power of 8."""
    if g.random() < 0.3:
        k = g.randint(-12, 12)
        return [4.0 ** k, 4 / 8.0 ** k]
    mass = g.choice((10 ** g.uniform(-4, 4), 0.5, 10 ** g.uniform(-300, 300)))
    return [nudge(g, (4 / R(mass)) ** (R(2) / 3)), mass]


@fn(F(0, 100), F(0, 1000, 4.0, 1.0), near=on_the_line)
def self_thinning_mortality(density, mass):
    if density <= R(0) or mass <= R(0):
        return R(0)
    whole = mass * mass * density * density * density                # 16 on the line, where the power is inexact
    return R(0) if whole <= R(16) else gone(log1p((whole - 16) / 16) / 3)


def frost(t, hardiness):
    return 1 / (1 + exp(4 * (t - hardiness)))


@fn(TEMP, F(-40, 5, -15.0))
def frost_mortality(t, hardiness):
    return frost(t, hardiness)


@fn(F(0, 100), F(0, 100))
def drought_mortality(there, needed):
    if needed <= R(0):
        return R(0)
    lack = held(1 - there / needed)
    return lack * lack


@fn(FRAC, F(0, 1, 0.8, 0.1))
def fire_mortality(intensity, bark):
    return held(intensity) * (1 - held(bark))


@fn(FRAC)
def disease_mortality(stress):
    return R("0.0001") * (1 + 4 * held(stress))


def half_the_speed(g):
    """A wind next to half the critical speed, from where on it throws trees."""
    if g.random() < 0.2:
        half = 2.0 ** -g.randint(0, 3)
        return [half * x if i < 2 else x for i, x in enumerate(g.choice((
            (2048.000506722844, 4623.0255532913825, 0.3799997308908648),
            (2457.5993899876257, 5060.536657417348, 0.09573284895853329), (10.0, 20.0, 0.0))))]
    critical, wet = g.choice((20.0, 30.0, g.uniform(1, 60))), g.choice((0.0, 1.0, 0.5, g.random()))
    return [nudge(g, R(critical) * (1 - R("0.3") * R(wet)) / 2), critical, wet]


@fn(F(0, 60, 15.0), F(0, 60, 30.0), FRAC, near=half_the_speed)
def windthrow_mortality(wind, critical, wet):
    if wind <= R(0) or critical <= R(0):
        return R(0)
    part = wind / (critical * (1 - R("0.3") * held(wet)))
    return held((part * part * part - R("0.125")) / R("0.875"))


# ── decomposition and soil carbon ───────────────────────────────────────────────────────────────────────────────────

LITTER = ("1.5", "0.8", "0.1", 3)
SOM = ("0.5", "0.02", "0.001")
ON, CO2_LOST = ("0.40", "0.03", 0), ("0.60", "0.55", "0.55")
WETNESS = F(0, 1, 0.6)


def warmth(t):
    """Q10 = 2 about 25 degrees C, and nothing in frozen soil."""
    return R(0) if t < R(0) else two_to((t - 25) / 10)


def damp(m):
    d = held(m) - R("0.6")
    return exp(-d * d / R("0.08"))


@fn(I(0, 3))
def base_decomposition_rate(kind):
    return R(LITTER[kind])


@fn(TEMP)
def temperature_decomposition_factor(t):
    return warmth(t)


@fn(WETNESS)
def moisture_decomposition_factor(m):
    return damp(m)


@fn(I(0, 3), TEMP, WETNESS)
def daily_decomposition_rate(kind, t, m):
    return R(LITTER[kind]) / 365 * warmth(t) * damp(m)


@fn(MASS, F(0, 0.05), F(0, 3650, 365.0))
def remaining_mass(mass, k, days):
    return R(0) if mass <= R(0) else mass if days <= R(0) else mass * exp(-k * days)


@fn(MASS, F(0, 0.05), F(0, 3650, 365.0))
def mass_decomposed(mass, k, days):
    return R(0) if mass <= R(0) or days <= R(0) else mass * gone(k * days)


@fn(MASS, F(0, 500, 40.0))
def nitrogen_release(mass, ratio):
    return R(0) if mass <= R(0) or ratio <= R(0) else mass * R("0.45") / ratio


@fn(F(0, 0.05, 1.0))
def half_life_days(k):
    return INF() if k <= R(0) else log(R(2)) / k


POOL = F(0, 10, 0.5, 3.0, 8.0)


@fn(POOL, POOL, POOL)
def soil_carbon_new(a, s, p):
    return [some(a), some(s), some(p)]


@fn(name="soil_carbon_temperate_forest")
def _():
    return [R("0.5"), R(3), R(8)]


@fn(name="soil_carbon_grassland")
def _():
    return [R("0.3"), R(2), R(5)]


@fn(POOL, POOL, POOL)
def soil_carbon_total(a, s, p):
    return a + s + p


@fn(I(0, 2))
def som_turnover_rate(pool):
    return R(SOM[pool])


@fn(I(0, 2))
def som_transfer_fractions(pool):
    return [R(ON[pool]), R(CO2_LOST[pool])]


def tuned(g, much):
    """A temperature and a moisture whose decay factors' product is `much` to within about 2^-75 of it."""
    warm = R(step((25 + 10 * log(much) / log(R(2))).near(), g.randint(1, 4)))
    off = sqrt(((warm - 25) * log(R(2)) / 10 - log(much)) * 2) / 5
    return warm.near(), R("0.6") + off * g.choice((1, -1))


def nearly_all_decays(g):
    """A day so warm that one pool's whole content goes, or a pool of less than nothing that another fills."""
    how, size = g.random(), 2.0 ** g.choice((0, 0, -900, 990))
    if how < 0.2:                                                    # to 75 bits
        which = g.randint(0, 2)
        pools = [g.choice((0.0, 0.0, 1e-300, trace(g))) for _ in SOM]
        pools[which] = g.uniform(0.1, 9) * size
        t, m = tuned(g, 365 / R(SOM[which]))
        if which == 0 and g.random() < 0.4:                          # of the litter alone
            return [0.0, *pools[1:], pools[0], t, m.near()]
        return [*pools, g.choice((0.0, 0.0, 5e-324, 0.002 * size)), t, m.near()]
    if how < 0.3:                                                    # and what an exponential brings
        t, m = tuned(g, R(365 * 50) * R(21) / R(100) / R("0.42"))
        return [-21.0 * size, 100.0 * size, 0.0, 0.0, t, m.near()]
    if how < 0.35:                                                   # that leave a trace of litter beside a part
        x = g.randint(1, 60) * 2.0 ** 984
        return [-21 * x, 50 * x, g.choice((1e-300, 1e-310)), g.choice((5e-324, 1e-300)), g.uniform(168, 205), 0.6]
    if how < 0.5:                                                    # and exactly, on any hotter day
        x, some_ = g.randint(1, 60) * size, g.choice((0.0, 0.0, 5e-324, 1e-300, trace(g)))
        if g.random() < 0.2:                                         # with the litter for what fills it
            return [*g.choice(([0.0, -2 * x, 0.0, 5 * x], [-3 * x, -2 * x, 0.0, 8 * x])), g.uniform(210, 1000), 0.6]
        pools = g.choice(([-21 * x, 50 * x, 0.0], [-9 * x, 0.0, 20 * x], [5 * x, -2 * x, 0.0], [0.0, 100 * x, -3 * x]))
        return [*pools, some_, g.choice((300.0, 1e8, 1e20, 1.7976931348623157e308)), g.choice((0.6, 0.0, g.random()))]
    pools, m = [0.5, 3.0, 8.0], g.choice((0.6, 0.6000000024253407, g.random()))
    which, t = g.randint(0, 2), g.uniform(0, 35)
    if g.random() < 0.6:
        t = nudge(g, 25 + 10 * log(365 / R(SOM[which]) / damp(R(m))) / log(R(2)))
        pools = [x if i == which or g.random() < 0.5 else 0.0 for i, x in enumerate(pools)]
        return [*pools, g.choice((0.0, 0.002, trace(g))), t, m]
    pools[which] = 0.0
    comes = soil_day(*map(R, (*pools, 0.0, t, m)))[1][which]
    pools[which] = nudge(g, -comes)
    return [*pools, 0.0, t, m]


def soil_day(a, s, p, litter, t, m):
    """The day's flows, the last two what the slow and the passive pool give back, and the pools after it."""
    here = warmth(t) * damp(m) / 365
    litter = some(litter)
    pools = [a + litter, s, p]
    lost = [some(least(x * R(k) * here, x)) for x, k in zip(pools, SOM)]
    air = lost[0] * R(CO2_LOST[0]) + lost[1] * R(CO2_LOST[1]) + lost[2] * R(CO2_LOST[2])
    to_slow, to_passive = lost[0] * R(ON[0]), lost[1] * R(ON[1])
    back = [lost[1] * (1 - R(ON[1]) - R(CO2_LOST[1])), lost[2] * (1 - R(CO2_LOST[2]))]
    return [air, to_slow, to_passive, litter, *back], [
        pools[0] - lost[0] + back[0] + back[1], pools[1] - lost[1] + to_slow, pools[2] - lost[2] + to_passive]


@fn(POOL, POOL, POOL, F(0, 0.05, 0.002), TEMP, WETNESS, near=nearly_all_decays)
def daily_som_turnover(a, s, p, litter, t, m):
    flows, pools = soil_day(a, s, p, litter, t, m)
    return flows[:4] + pools


@fn(POOL, POOL, POOL, F(0, 0.05, 0.002), TEMP, WETNESS, near=nearly_all_decays)
def daily_som_budget(a, s, p, litter, t, m):
    flows, pools = soil_day(a, s, p, litter, t, m)
    return flows + pools


# ── respiration ─────────────────────────────────────────────────────────────────────────────────────────────────────

NCONC = F(0, 0.05, 0.02, 0.003)


def upkeep(t):
    """A Q10 of 2 about 20 degrees C at any temperature, as maint_resp.c of Biome-BGC 4.2 has it."""
    return two_to((t - 20) / 10)


@fn(I(0, 1))
def organ_respiration_coefficient(woody):
    return R("0.010" if woody else "0.218")


@fn(MASS, NCONC, TEMP)
def maintenance_respiration(mass, n, t):
    return R(0) if mass <= R(0) or n <= R(0) else mass * n * R("0.218") * upkeep(t)


@fn(F(0, 60), F(0, 2500), F(0, 600), NCONC, NCONC, TEMP)
def partitioned_maintenance_respiration(leaf, stem, root, leaf_n, wood_n, t):
    wood = (some(stem) + some(root)) * some(wood_n) * R("0.010")
    all_of_it = some(leaf) * some(leaf_n) * R("0.218") + wood
    # Of nothing it is nothing at any finite temperature, also where 2^((t - 20) / 10) is past MPFR's own range.
    return all_of_it * upkeep(t) if all_of_it > R(0) else R(0)


@fn(F(0, 10))
def growth_respiration(carbon):
    return some(carbon) / 4


@fn(I(0, 1))
def growth_respiration_fraction(fruit):
    """A growth yield of 0.75; seeds and fruits have the same mean by Penning de Vries et al. 1989, Table 11."""
    return R("0.25")


@fn(F(0, 10), F(0, 10))
def total_autotrophic_respiration(maintenance, growth):
    return some(maintenance) + some(growth)


@fn(F(0, 20), F(0, 20))
def net_primary_productivity_carbon(gross, respired):
    return gross - respired


# ── leaf area ───────────────────────────────────────────────────────────────────────────────────────────────────────


@fn(F(0, 100), F(0, 40, 25.0), F(0, 100, 1.0))
def lai_from_biomass(mass, sla, ground):
    return R(0) if mass <= R(0) or sla <= R(0) or ground <= R(0) else mass * sla / ground


@fn(I(0, 2), Days(), LATITUDE)
def seasonal_lai_multiplier(habit, day, latitude):
    day, south = day_of(day), latitude < R(0)
    if habit == 2:
        return R(1)
    if habit == 1:
        swing = cos(2 * pi() * (day - 172) / 365) * R("0.15")
        return R("0.85") - swing if south else R("0.85") + swing
    since = day - 100 if not south else day - 280 if day >= 280 else day + 365 - 280
    return sin_of_turn(since, 400) if 0 <= since <= 200 else R(0)


@fn(FRAC, I(0, 2))
def drought_leaf_retention(rwc, habit):
    rwc = held(rwc)
    return (rwc, sqrt(rwc), rwc * rwc)[habit]


@fn(TEMP, F(-20, 5, 0.0, -2.0))
def frost_leaf_loss(t, threshold):
    return R(0) if t >= threshold else held((threshold - t) / 10 * (threshold - t) / 10)


@fn(I(0, 1), I(0, 1))
def max_lai(conifer, tropical):
    return R(10 if conifer else 8 if tropical else 7)


@fn(LAI, LAI, FRAC, FRAC, FRAC)
def effective_lai(lai, top, season, kept, lost):
    return held(lai * held(season) * held(kept) * (1 - held(lost)), 0, some(top))


# ── evapotranspiration ──────────────────────────────────────────────────────────────────────────────────────────────

RAD, VPD, WIND = F(0, 30, 13.28), F(0, 5, 0.589), F(0, 12, 0.5, 2.078)
AIR = F(-30, 45, 0.0, 16.9, 20.0, -273.0, -237.3)


def fao_slope(t):
    es = R("0.6108") * exp(R("17.27") * t / (t + R("237.3")))
    return 4098 * es / ((t + R("237.3")) * (t + R("237.3")))


def fao_gamma(p):
    return R("0.000665") * p


@fn(AIR)
def svp_slope(t):
    return fao_slope(t)


@fn(F(50, 110, 101.3))
def psychrometric_constant(p):
    return fao_gamma(p)


@fn(RAD, F(-5, 5, 0.0), AIR, VPD, WIND, F(0, 500, 70.0), F(50, 110, 101.3))
def penman_monteith_et(rn, g, t, vpd, wind, rs, p):
    """FAO-56 Eq. 3 over 2.45 MJ/kg, with Eq. 4's r_a of short grass and the density of Box 6."""
    if t <= R(-273) or p < R(0):
        return R(0)
    ra = 208 / most(wind, R("0.5"))
    rho = p / (R("1.01") * (t + 273) * R("0.287"))
    slope, gamma = fao_slope(t), fao_gamma(p)
    top = slope * some(rn - g) + 86400 * rho * R("0.001013") * some(vpd) / ra
    under = slope + gamma * (1 + some(rs) / ra)
    if under <= R(0) or under.isnan():
        return R(0)
    return some(top / under / R("2.45"))


@fn(F(0, 1, 0.2), LAI)
def surface_resistance(g, lai):
    return INF() if g <= R(0) or lai <= R(0) else 1 / (g * lai * R("0.0224"))


@fn(RAD, AIR, VPD, WIND)
def reference_et(rn, t, vpd, wind):
    """FAO-56 Eq. 6 with G = 0 at 101.3 kPa."""
    if t <= R(-273):
        return R(0)
    slope, gamma, wind = fao_slope(t), fao_gamma(R("101.3")), most(wind, R("0.5"))
    top = R("0.408") * slope * some(rn) + gamma * 900 / (t + 273) * wind * some(vpd)
    under = slope + gamma * (1 + R("0.34") * wind)
    return R(0) if under <= R(0) or under.isnan() else some(top / under)


# ── plant functional types ──────────────────────────────────────────────────────────────────────────────────────────

SHARE = F(0, 0.6, 0.25, 0.3, 0.45)
PFT = (I(0, 6), I(0, 2), PMAX, QY, F(10, 40), F(0, 45, 2.0), F(0, 0.2), I(0, 2), I(0, 2), F(5, 35), LAI, NCONC,
       SHARE, SHARE, SHARE, F(0, 5), F(1, 500), FRAC, FRAC, NCONC, F(-50, 5), NCONC)


@fn(*PFT)
def pft_params_alloc_reproductive(*p):
    return some(1 - p[12] - p[13] - p[14])


@fn(*PFT)
def pft_params_is_woody(*p):
    return int(p[5] > R(2))


@fn(*PFT)
def pft_params_is_conifer(*p):
    return int(p[0] in (2, 3))


# ── stomata ─────────────────────────────────────────────────────────────────────────────────────────────────────────

COND, KPA = F(0, 1, 0.2, 0.01), F(0, 8, 1.0)


def bolton(t):
    """Bolton 1980, Eq. 10, in kPa."""
    return R("0.6112") * exp(R("17.67") * t / (t + R("243.5")))


def boundary(wind, width):
    """Campbell & Norman 1998, ch. 7: g_v = 0.147 sqrt(u / d), one side of a leaf in forced convection, d = 0.72 width."""
    return R(0) if wind <= R(0) or width <= R(0) else R("0.147") * sqrt(wind / (R("0.72") * width))


@fn(KPA, KPA)
def vapor_pressure_deficit(es, ea):
    return some(es - ea)


@fn(TEMP)
def saturation_vapor_pressure(t):
    return bolton(t)


def nearly_shut(g):
    """An intercept below 0, or a slope, that all but closes the stomata."""
    if g.random() < 0.3:                                             # -(x + 1)^2 + x (x + 2) is -1, and 1 the other way
        x, up = g.randint(1 << 30, (1 << 52) - 1) * 2, g.choice((1, -1))
        size, turn = 2.0 ** g.randint(-60, 0), g.randint(0, 60)
        return [-up * float(x + 1) * size, up * float(x) * size, float(x + 2) * 2.0 ** -turn, 1.0, float(x + 1) * 2.0 ** -turn]
    a, rh = g.choice((16.0, g.uniform(0, 50))), g.choice((1.0, 0.5, g.random()))
    slope, c = g.choice((8.0, g.uniform(1, 15))), g.choice((400.0, 512.0, g.uniform(100, 1200)))
    size = 2.0 ** g.choice((0, 0, 0, -900, 900))
    g0 = nudge(g, R(slope) * R(size) * R(a) * R(rh) / R(c))
    return [-g0, slope * size, a, rh, c] if g.random() < 0.5 else [g0, -slope * size, a, rh, c]


@fn(F(0, 0.05, 0.01), F(0, 15, 9.0), F(-2, 50), FRAC, CO2, near=nearly_shut)
def ball_berry_conductance(g0, g1, a, rh, c):
    return some(g0 if a <= R(0) or c <= R(0) else g0 + g1 * a * held(rh) / c)


@fn(COND, VPD, F(50, 110, 101.3))
def transpiration_rate(g, vpd, p):
    return R(0) if g <= R(0) or vpd <= R(0) or p <= R(0) else g * vpd / p * 1000


@fn(F(-2, 50), F(0, 15))
def instantaneous_wue(a, e):
    return R(0) if e <= R(0) else a / e


@fn(F(0, 0.5, 0.14, 0.28), F(0, 0.4, 0.14), F(0, 0.5, 0.28), I(0, 1))
def drought_stomatal_factor(water, wilting, field, behaviour):
    if field <= wilting:
        return R(0)
    part = held((water - wilting) / (field - wilting))
    return part * part if behaviour else part


@fn(VPD, F(0, 5, 1.5))
def vpd_stomatal_factor(vpd, d0):
    return R(1) if vpd <= R(0) else R(0) if d0 <= R(0) else 1 / (1 + vpd / d0)


@fn(WIND, F(0, 0.5, 0.05))
def boundary_layer_conductance(wind, width):
    return boundary(wind, width)


@fn(COND, COND)
def total_leaf_conductance(gs, gb):
    return R(0) if gs <= R(0) or gb <= R(0) else gs * gb / (gs + gb)


# ── phenology ───────────────────────────────────────────────────────────────────────────────────────────────────────

GDD = F(0, 2000, 150.0, 300.0, 500.0, 800.0, 1800.0)
WAITS = (0, 150, 300, 500, 800, 1800, 0)


def chills(t):
    """An hour from 32 to 45 degrees F, the ends included, on the f64s nearest them in degrees C."""
    return R(int(R(0) <= t <= f64((R(45) - 32) * 5 / 9)))


@fn(TEMP, F(0, 15, 5.0, 10.0))
def growing_degree_days(mean, base):
    return some(mean - base)


@fn(List(TEMP, 30), F(0, 15, 5.0, 10.0))
def accumulated_gdd(means, base):
    total = R(0)
    for t in means:
        total = total + some(t - base)
    return total


@fn(List(F(-5, 15, 7.2, 7.222222222222222), 48))
def accumulated_chill(hours):
    return R(sum(int(chills(t).near()) for t in hours))


@fn(I(0, 6))
def gdd_threshold(event):
    return R(WAITS[event])


@fn(GDD, I(0, 6))
def event_reached(gdd, event):
    return int(WAITS[event] > 0 and gdd >= R(WAITS[event]))


@fn(F(-5, 15, 7.2, 7.222222222222222, 45.0))
def chilling_contribution(t):
    return chills(t)


@fn(F(0, 1500, 800.0), F(0, 1500, 800.0))
def dormancy_broken(hours, wanted):
    return int(wanted <= R(0) or hours >= wanted)


HOURS = F(6, 18, 11.0, 12.0)


@fn(HOURS, HOURS, TEMP, F(-5, 15, 10.0))
def senescence_triggered(light, light_edge, t, t_edge):
    return int(light < light_edge and t < t_edge)


@fn(HOURS, HOURS, TEMP, F(-5, 15, 0.0))
def dormancy_onset_triggered(light, light_edge, t, t_edge):
    return int(light < light_edge or t < t_edge)


@fn(GDD, I(0, 6))
def phenological_progress(gdd, event):
    return R(0) if WAITS[event] == 0 else held(gdd / WAITS[event])


@fn(I(0, 6))
def event_to_growth_stage(event):
    return (7, 1, 2, 4, 5, 6, 7)[event]


@fn(I(0, 6))
def event_to_growth_stage_perennial(event):
    """What has roots and wood already puts out leaves: it is vegetative, and no seedling."""
    return (7, 3, 3, 4, 5, 6, 7)[event]


# ── nitrogen ────────────────────────────────────────────────────────────────────────────────────────────────────────

AVAIL, ORG = F(0, 0.01, 0.008, 0.004), F(0, 0.6, 0.4, 0.5)
DEMAND, ROOT_KG = F(0, 0.001), F(0, 5, 1.0)
SEEPS, HOLDS = F(0, 40), F(0, 400, 280.0)


def mineral(organic, t, m):
    return R(0) if organic <= R(0) else organic * R("0.02") / 365 * warmth(t) * damp(m)


def uptake(demand, there, roots, m):
    if demand <= R(0) or there <= R(0) or roots <= R(0):
        return R(0)
    return least(least(demand, there), roots * R("0.001") * held(m))


def washed(there, drains, water):
    return R(0) if there <= R(0) or drains <= R(0) else there * drains / (some(water) + drains)


@fn(AVAIL, ORG)
def soil_nitrogen_new(a, o):
    return [some(a), some(o)]


@fn(name="soil_nitrogen_fertile")
def _():
    return [R("0.008"), R("0.4")]


@fn(name="soil_nitrogen_forest")
def _():
    return [R("0.004"), R("0.5")]


@fn(name="soil_nitrogen_poor")
def _():
    return [R("0.001"), R("0.1")]


@fn(AVAIL, ORG)
def soil_nitrogen_total_n(a, o):
    return a + o


@fn(AVAIL, ORG, AVAIL)
def soil_nitrogen_add_available(a, o, more):
    return [some(more), a + some(more), o]


@fn(AVAIL, ORG, AVAIL)
def soil_nitrogen_add_organic(a, o, more):
    return [some(more), a, o + some(more)]


@fn(AVAIL, ORG, AVAIL)
def soil_nitrogen_remove_available(a, o, less):
    taken = R(0) if less <= R(0) else some(least(less, a))
    return [taken, a - taken, o]


@fn(ORG, TEMP, WETNESS)
def mineralization_rate(organic, t, m):
    return mineral(organic, t, m)


@fn(DEMAND, AVAIL, ROOT_KG, FRAC)
def nitrogen_uptake(demand, there, roots, m):
    return uptake(demand, there, roots, m)


@fn(AVAIL, SEEPS, HOLDS)
def nitrogen_leaching(there, drains, water):
    return washed(there, drains, water)


@fn(F(0, 0.04, 0.012), F(0, 0.03, 0.012, 0.008))
def nitrogen_stress_factor(has, wants):
    return R(0) if has <= R(0) or wants <= R(0) else held(has / wants)


@fn(I(0, 1))
def critical_n_concentration(conifer):
    return R("0.008" if conifer else "0.012")


@fn(F(0, 0.05), F(0, 0.04, 0.018))
def plant_n_demand(growth, target):
    return R(0) if growth <= R(0) or target <= R(0) else growth * target


@fn(DEMAND, DEMAND, DEMAND)
def nitrogen_fluxes_net_available_change(freed, taken, lost):
    return freed - taken - lost


def nearly_all_taken(g):
    """Plants that take all but a trace of what there is and decay frees, or a day so warm that all of it is freed."""
    if g.random() < 0.3:                                             # to 75 bits, and exactly
        organic, comes = 0.5, R(g.choice((1, 1, "0.25")))
        there = float(g.choice((0.0, 1.0, -0.5 * comes.near(), 1e-305)))
        t, pores = tuned(g, 18250 * comes)
        wanted = g.choice((0.0, max(0.0, there + 0.5 * comes.near())))
        return [there, organic, t, ((pores * 46 - 14) / 14).near(), wanted, 1e6, 0.0, 200.0]
    t, m = g.choice((25.0, 20.0, g.uniform(0, 35), -5.0)), g.choice((1.0, 0.5, g.uniform(0.01, 1)))
    organic = trace(g) if g.random() < 0.8 else 0.5
    there, roots, wanted = g.choice((0.005, 0.004, g.uniform(0, 0.02))), g.uniform(5, 60), 1.0
    how = g.randint(0, 5)
    if how == 0:                                                     # as much as was there
        roots, wanted = 1000.0, nudge(g, there)
    elif how == 1:                                                   # as much as the roots can
        there = g.randint(1, 63) / 4096
        roots, m = nudge(g, 1000 * there), 1.0
    elif how == 2:
        wanted, roots = nudge(g, there), nudge(g, 1000 * R(there) / R(m))
    elif how in (3, 4):                                              # fitted to what decay frees
        organic, t = g.uniform(0.1, 1), g.choice((25.0, 20.0, 15.0))
        freed = daily_nitrogen_balance(*map(R, (0.0, organic, t, m, 0.0, 1.0, 0.0, 0.0)))[0]
        wanted, roots = step(freed.near(), 1), 1000.0
        there = nudge(g, R(wanted) - freed) if how == 3 else nudge(g, -freed)
    else:                                                            # hot enough to free it all
        organic = 0.5
        pores = (14 + R(m) * 14) / 46
        t = nudge(g, 25 + 10 * log(18250 / damp(pores)) / log(R(2)))
    return [there, organic, t, m, wanted, roots, g.choice((0.0, 10.0, g.uniform(0, 60))),
            g.choice((200.0, 0.0, g.uniform(0, 400)))]


@fn(AVAIL, ORG, TEMP, FRAC, DEMAND, ROOT_KG, SEEPS, HOLDS, near=nearly_all_taken)
def daily_nitrogen_balance(a, o, t, rwc, demand, roots, drains, water):
    full, field, wilting = TEXTURE[2]
    pores = (wilting + held(rwc) * (field - wilting)) / full
    freed = some(least(mineral(o, t, pores), o))
    a = a + freed
    taken = uptake(demand, a, roots, rwc)
    a = a - taken
    stays = a if a <= R(0) or drains <= R(0) else a * some(water) / (some(water) + drains)
    return [freed, taken, washed(a, drains, water), stays, o - freed]


# ── herbivory ───────────────────────────────────────────────────────────────────────────────────────────────────────

REACH = (("0.8", "0.1", 0, "0.1"), ("0.5", "0.3", 0, "0.2"), (0, 0, 0, 1), (0, 0, 1, 0))
ORGANS = (F(0, 60), F(0, 2500), F(0, 600), F(0, 30))


def eaten(masses, kind, intensity):
    return [m * R(v) * held(intensity) for m, v in zip(masses, REACH[kind])]


@fn(I(0, 3))
def organ_vulnerability(kind):
    return [R(v) for v in REACH[kind]]


@fn(*ORGANS, I(0, 3), FRAC)
def biomass_removal(leaf, stem, root, fruit, kind, intensity):
    return eaten((leaf, stem, root, fruit), kind, intensity)


def less_than_nothing(g):
    """Organs of which one, below 0, takes back all the rest but a trace."""
    kind, stem = g.randint(0, 1), g.choice((trace(g), g.uniform(0, 1)))
    leaf = float(g.randint(1, 1 << 40)) * 2.0 ** g.randint(-60, 10)
    fruit = -(8 if kind == 0 else 2.5) * leaf
    return [leaf, stem, g.uniform(0, 1), fruit, kind, g.choice((1.0, 0.5, g.random()))]


@fn(*ORGANS, I(0, 3), FRAC, near=less_than_nothing)
def total_biomass_removed(leaf, stem, root, fruit, kind, intensity):
    a, b, c, d = eaten((leaf, stem, root, fruit), kind, intensity)
    return a + b + c + d


def beside_what_is_there(g):
    """Animals that want as much as they can reach, or as much as is not spared; and a stand of which they leave all but
    a trace, or no more than one."""
    kind, how = g.randint(0, 3), g.randint(0, 6)
    if how < 2 or g.random() < 0.4:                                  # one organ's share is an f64 far above the others
        kind = g.randint(0, 1) if how < 2 else kind
        n = float(g.randint(1, 1 << g.choice((3, 40)))) * 2.0 ** g.choice((0, -3, g.randint(-900, 900)))
        pool = [n * g.choice((0.0, 2.0 ** -g.randint(40, 130), 2.0 ** -g.randint(40, 1100), -1.0)) for _ in range(4)]
        pool[g.choice([i for i, v in enumerate(REACH[kind]) if R(v) > R(0)])] = 10 * n
    else:
        pool = [g.choice((0.02, 0.01, g.uniform(0, 60), trace(g), 0.0)) for _ in range(4)]
    there = sum(some(R(m)) * R(v) for m, v in zip(pool, REACH[kind]))
    wanted = g.choice((math.inf, there.near(), 2 * there.near(), 1.7976931348623157e308))
    spared = g.choice((0.0, -1.0, trace(g), 5e-324))
    if how < 2:                                                      # a trace is left to eat, or none
        spared = there.near()
    elif how == 2:
        spared = nudge(g, there)
    elif how == 3:                                                   # all there is, or all but a trace
        wanted, spared = g.choice((nudge(g, there), math.inf)), trace(g)
    elif how < 6:                                                    # what is wanted ends where what is spared begins
        spared = there.near() * g.choice((0.5, 0.25, g.random(), 1 - 2.0 ** -g.randint(2, 50)))
        wanted = nudge(g, there - R(spared))
    else:                                                            # a trace is wanted
        wanted = trace(g) * g.choice((1.0, there.near()))
    return [*pool, kind, wanted, spared]


@fn(*ORGANS, I(0, 3), F(0, 100, 0.01), F(0, 20, 0.002), near=beside_what_is_there)
def biomass_pool_remove_forage(leaf, stem, root, fruit, kind, wanted, spared):
    """What is eaten comes from each organ by its part of what is in reach, until no more is in reach than is spared."""
    pool, tenths = [leaf, stem, root, fruit], [round(10 * float(v)) for v in REACH[kind]]
    if wanted.isnan() or spared.isnan() or any(v and (m - m).isnan() for m, v in zip(pool, tenths)):
        return [R(0) / R(0)] * 4 + pool
    reach = [some(m) * v if v else R(0) for m, v in zip(pool, tenths)]                      # tenths of a kg, and exact
    there = sum(reach)
    eats = least(10 * some(wanted), there - 10 * some(spared))
    if eats <= R(0):
        return [R(0)] * 4 + pool
    lost = [r * eats / there / 10 for r in reach]
    return lost + [m - x for m, x in zip(pool, lost)]


@fn(FRAC, F(0, 0.5, 0.3))
def compensatory_growth_factor(d, c):
    d, c = held(d), held(c, 0, "0.5")
    return 1 + 8 * c * d * (R("0.5") - d) if d <= R("0.5") else 1 + c * (1 - 2 * d)


@fn(F(0, 1, 0.7), FRAC)
def herbivory_mortality(d, v):
    over = some(held(d) - R("0.7")) / R("0.3")
    return over * over * held(v)


# ── fire ────────────────────────────────────────────────────────────────────────────────────────────────────────────


@fn(I(0, 3))
def bark_protection(s):
    return R(("0.1", "0.3", "0.8", "0.2")[s])


@fn(I(0, 3), FRAC)
def resprout_vigor(s, x):
    return R((0, "0.9", "0.4", "0.1")[s]) * (1 - R("0.3") * held(x))


@fn(I(0, 3), F(0, 5000, 1000.0), FRAC)
def serotinous_release(s, bank, x):
    return R(0) if s != 3 or bank <= R(0) else bank * (R("0.5") + R("0.5") * held(x))


@fn(I(0, 3), FRAC)
def post_fire_establishment(s, x):
    return R(("0.5", "1.5", "1.2", 2)[s]) * (1 + R("0.5") * held(x))


@fn(I(0, 1))
def fire_return_interval_years(prone):
    return R(15 if prone else 200)


# ── mycorrhiza ──────────────────────────────────────────────────────────────────────────────────────────────────────

MORE_N, COSTS = ("1.6", "1.3", "1.8"), ("0.20", "0.15", "0.12")


def helped(base, kind, colonised):
    return R(0) if base <= R(0) else base * (1 + (R(MORE_N[kind]) - 1) * held(colonised))


@fn(I(0, 2))
def nutrient_enhancement(kind):
    return [R(MORE_N[kind]), R(("1.5", "1.8", "1.4")[kind])]


@fn(I(0, 2))
def carbon_cost_fraction(kind):
    return R(COSTS[kind])


@fn(I(0, 2), FRAC)
def colonization_rate(kind, p):
    return R(("0.7", "0.8", "0.6")[kind]) * (1 - held(p))


@fn(DEMAND, I(0, 2), FRAC)
def enhanced_n_uptake(base, kind, colonised):
    return helped(base, kind, colonised)


@fn(I(0, 2), FRAC, FRAC)
def net_benefit_ratio(kind, colonised, lack):
    return (R(MORE_N[kind]) - 1) * held(colonised) * held(lack) / R(COSTS[kind])


@fn(I(0, 2))
def hyphal_reach_m(kind):
    return R((3, "1.5", "0.5")[kind])


# ── allelopathy ─────────────────────────────────────────────────────────────────────────────────────────────────────

POISON, SENSE = ("0", "0.001", "0.005", "0.015"), F(0, 15, 1.0)


@fn(I(0, 3))
def production_rate(potency):
    return R(POISON[potency])


@fn(F(0, 2), F(0, 0.1), TEMP, WETNESS)
def soil_concentration(now, more, t, m):
    """A half-life of 30 days at 25 degrees C and the best moisture."""
    return some(now) * exp(-log(R(2)) / 30 * warmth(t) * damp(m)) + some(more)


@fn(F(0, 2), SENSE)
def growth_inhibition(c, s):
    return R(0) if c <= R(0) or s <= R(0) else gone(s * c)


@fn(F(0, 2), SENSE)
def germination_inhibition(c, s):
    return R(0) if c <= R(0) or s <= R(0) else gone(2 * s * c)


@fn(MASS, I(0, 3))
def daily_input(mass, potency):
    return some(mass) * R(POISON[potency])


# ── succession ──────────────────────────────────────────────────────────────────────────────────────────────────────

SHADE = ("0.15", "0.5", "0.8")
DIM = F(0, 1, 0.85, 0.5, 0.2)


def grows(light, kind):
    if kind == 0:
        part = least(light / R("0.85"), R(1))
        return 2 * part * part
    return light if kind == 1 else R("0.5") * sqrt(light)


@fn(I(0, 2))
def shade_tolerance(kind):
    return R(SHADE[kind])


@fn(I(0, 2))
def max_growth_rate_multiplier(kind):
    return R((2, 1, "0.5")[kind])


@fn(I(0, 2))
def typical_lifespan_years(kind):
    return R((30, 150, 500)[kind])


@fn(DIM, I(0, 2))
def establishment_probability(light, kind):
    least_light = 1 - R(SHADE[kind])
    part = held((held(light) - least_light) / (1 - least_light))
    return (sqrt(part), part, part * part)[kind]


@fn(DIM, I(0, 2))
def competitive_displacement(light, kind):
    return R(SHADE[kind]) * (1 - held(light))


@fn(DIM, I(0, 2))
def effective_growth_multiplier(light, kind):
    return grows(held(light), kind)


# ── reproduction ────────────────────────────────────────────────────────────────────────────────────────────────────

SPREAD, RAMETS, COST = ("1.5", 3, 5, 2), (8, 15, 5, 2), ("0.02", "0.015", "0.05", "0.03")


@fn(I(0, 3))
def spread_distance_m(m):
    return R(SPREAD[m])


@fn(I(0, 3))
def base_ramet_rate(m):
    return R(RAMETS[m])


@fn(I(0, 3))
def ramet_cost_fraction(m):
    return R(COST[m])


@fn(I(0, 3), FRAC, FRAC)
def resource_limited_ramets(m, water, nitrogen):
    return R(RAMETS[m]) * least(held(water), held(nitrogen))


@fn(I(0, 3), F(0, 50, 1.0))
def clonal_area_m2(m, years):
    return R(0) if years <= R(0) else pi() * (R(SPREAD[m]) * years) * (R(SPREAD[m]) * years)


@fn(MASS, I(0, 3), F(0, 80, 20.0, 50.0))
def parent_cost_kg(mass, m, ramets):
    return R(0) if mass <= R(0) or ramets <= R(0) else least(mass * R(COST[m]) * ramets, mass)


# ── ecosystem ───────────────────────────────────────────────────────────────────────────────────────────────────────


@fn(F(0, 1000, 100.0), F(-0.1, 1), F(0, 1000, 1000.0), F(0, 1000), F(0, 2, 1.0))
def competition_growth(n, r, k, m, a):
    return R(0) if k <= R(0) else r * n * (k - n - a * m) / k


@fn(List(F(0, 1, 0.5, 0.25), 24, 1.0))
def shannon_diversity(shares):
    total = R(0)
    for p in shares:
        if p > R(0):
            total = total - least(p, R(1)) * log(least(p, R(1)))
    return total


@fn(F(0, 3000), F(0, 3000))
def net_primary_productivity(gross, respired):
    return some(gross - respired)


# ── bridge ──────────────────────────────────────────────────────────────────────────────────────────────────────────

KELVIN, SUN = F(240, 320, 273.15, 293.15, 298.15), F(0, 1200, 1000.0)


def par(watts):
    return some(watts) * R("0.45") * R("4.57")


@fn(SUN)
def solar_to_par(watts):
    return par(watts)


@fn(KELVIN, SUN)
def atmosphere_to_photosynthesis_inputs(k, watts):
    return [k - R("273.15"), par(watts)]


@fn(F(0, 50), F(0, 24))
def rainfall_to_water_supply(rate, hours):
    return some(rate) * some(hours)


@fn(TEMP, FRAC, F(-40, 5, -15.0))
def frost_risk_to_mortality(t, risk, hardiness):
    return held(risk) * frost(t, hardiness)


@fn(TEMP, FRAC, F(-10, 5, 0.0))
def frost_to_dormancy(t, risk, edge):
    return int(risk > R("0.5") and t < edge)


@fn(F(0, 30), F(0, 60, 10.0), F(0, 60, 10.0), F(0, 2, 0.03, 1.0))
def wind_to_dispersal_speed(v, ref, z, z0):
    if z0 <= R(0) or ref <= z0 or z <= z0 or v <= R(0):
        return R(0)
    return v * log(z / z0) / log(ref / z0)


@fn(TEMP, F(10, 40, 25.0), SUN, Days(), LATITUDE)
def growing_conditions_to_growth_multiplier(t, best, watts, day, latitude):
    return bell(t, best, 200) * held(par(watts) / 800) * held((daylight(day, latitude) - 8) / 8)


fn(F(0, 1, 0.4), name="soil_water_to_photosynthesis_stress")(water_stress_factor)
fn(F(0, 1, 0.56), name="soil_water_to_growth_stress")(water_stress_growth_factor)
fn(F(0, 0.04, 0.012), F(0, 0.03, 0.012), name="nitrogen_to_growth_stress")(nitrogen_stress_factor)


@fn(KELVIN)
def soil_temperature_to_root_activity(k):
    return bell(k - R("273.15"), 20, 200)


@fn(KELVIN)
def soil_temperature_to_growth_factor(k):
    return R(0) if k < lit("273.15") else bell(k - R("273.15"), 20, 200)


@fn(F(0, 10, 6.0))
def evapotranspiration_cooling(et):
    return least(R("2.5") * some(et), R(15))


@fn(F(290, 315, 301.15, 308.15))
def wet_bulb_to_heat_stress(k):
    return held((k - R("273.15") - 28) / 7)


fn(WIND, F(0, 0.5, 0.05), name="wind_to_boundary_conductance")(boundary_layer_conductance)


@fn(TEMP, FRAC)
def humidity_to_vpd(t, rh):
    return bolton(t) * (1 - held(rh))


@fn(DIM)
def light_to_successional_advantage(light):
    light = held(light)
    return R(1) if light == R(0) else grows(light, 2) / grows(light, 0)


@fn(F(-10, 50, 20.0, 40.0), FRAC, F(0, 30, 15.0))
def fire_weather_risk(t, rh, wind):
    windy = R("0.2") + R("0.8") * held(some(wind) / 15)
    return held((t - 20) / 20) * (1 - held(rh)) * windy


@fn(DEMAND, FRAC, I(0, 1))
def mycorrhiza_enhanced_uptake(base, colonised, ecto):
    return helped(base, 0 if ecto else 1, colonised)


@fn(F(0, 2), SENSE)
def allelopathy_growth_factor(c, s):
    return R(1) if c <= R(0) or s <= R(0) else exp(-s * c)


def less_for_a_beast(g):
    leaf, stem, root, fruit, kind, intensity = less_than_nothing(g)
    return [leaf, stem, root, fruit, intensity, kind]


@fn(*ORGANS, FRAC, I(0, 1), near=less_for_a_beast)
def herbivore_to_biomass_loss(leaf, stem, root, fruit, intensity, browser):
    a, b, c, d = eaten((leaf, stem, root, fruit), 1 if browser else 0, intensity)
    return a + b + c + d


@fn(LAI)
def canopy_to_habitat_score(lai):
    return gone(R("0.5") * some(lai))


@fn(F(0, 30), F(0, 1500, 1.0))
def seed_production_to_food(kg, grams):
    return R(0) if kg <= R(0) or grams <= R(0) else gone(kg * 1000 / grams / 1000)
