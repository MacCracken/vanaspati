"""What the functions of the bridge to badal are: see model.py, whose registry and whose domains these use."""
from fractions import Fraction

from model import F, bolton, fn, held, nudge, step, trace
from mp import R, exp, sqrt

# A badal state: kelvins, pascals, percent, metres. badal's own constructor refuses some of what is drawn here.
KELVINS = F(223.15, 323.15, 273.15, 293.15, 298.15, 29.65, 35.85)
STATE = (KELVINS, F(30000, 108000, 101325.0), F(0, 100, 50.0), F(-400, 9000, 100.0))


@fn(*STATE)
def air_from_state(kelvins, pascals, percent, altitude):
    """Bolton's (1980) Eq. 10 at the state's own temperature, which has no meaning at its pole, -243.5 C, and below."""
    t, humid = kelvins - R("273.15"), held(percent, 0, 100)
    dry = 0 * humid if t <= R("-243.5") else bolton(t) * (100 - humid) / 100
    return [t, dry, humid / 100, pascals / 1000]


# ── the day's net radiation ─────────────────────────────────────────────────────────────────────────────────────────

Q = Fraction                               # a decimal as it is spelled, or an f64, exactly
SUN, BEYOND, ALBEDO = F(0, 35, 22.07), F(0, 45, 41.09), F(0, 1, 0.23)
HEIGHT = F(-400, 9000, 100.0, -37500.0)    # at -37,500 m a clear day's sunshine comes to 0


def real(x):
    return R(x.numerator) / R(x.denominator)


def black_body(kelvins):
    """What a black surface sends out in a day, MJ/m2, by FAO-56's Stefan-Boltzmann constant."""
    return Q("4.903e-9") * Q(kelvins) ** 4


def root_of_vapour(kelvins, percent):
    """The root of FAO-56's Eq. 11 (kPa) at a relative humidity. The curve has no meaning at its pole, -237.3 C, and
    below."""
    t = kelvins - R("273.15")
    if t <= R("-237.3"):
        return R(0)
    return sqrt(percent / 100 * R("0.6108") * exp(R("17.27") * t / (t + R("237.3"))))


def cloud(r):
    return Q("1.35") * r - Q("0.35")


# Sunshine, a humidity and an albedo that a processor which flushes subnormals to zero would not see.
SUBNORMAL = ((1e-300, 101325.0, 0.0, 0.0, 1e-310, 0.0, 0.0),
             (312.5, 101325.0, 1e-310, 0.0, 15.897941589355469, 0.0, 0.0),
             (312.5, 101325.0, 0.0, 0.0, 15.897941589355469, 0.0, 1e-310))


def beside_its_roots(g):
    """Air that gives back what the ground sends out, sunshine that makes up for the loss, or both, to within an f64
    or two, or nearly so; with Rs / Rso at an end, past it and between. Some answers hang on a subnormal alone."""
    if g.random() < 0.15:
        return list(g.choice(SUBNORMAL))
    kind, a = g.randrange(6), g.choice((0.0, 0.23, 0.8, g.uniform(0, 1)))
    if kind == 0:
        return all_but_even(g)
    t, p, h = g.uniform(223.15, 309), 101325.0, g.uniform(0, 100)
    z = g.choice((0.0, 100.0, g.uniform(-400, 9000), -40000.0))
    if kind < 5:                                                     # 0.14 sqrt(ea) is 0.34, or close to it
        t, all_but = g.uniform(309.3, 330), 2.0 ** -g.randint(4, 60) if kind == 4 else 0.0
        h = nudge(g, 100 * (R(17) / 7 * (1 - R(all_but)) / root_of_vapour(R(t), R(100))) ** 2)
    if kind == 1:
        return [t, p, h, z, g.uniform(0, 35), g.uniform(0, 45), a]
    if kind == 2:                                                    # the loss alone, under every sky
        s = g.uniform(0, 10)
        return [t, p, h, z, *g.choice(((0.0, 30.0, a), (0.0, 0.0, a), (s, s * g.uniform(0.5, 5), 1.0)))]
    while R(17) / 7 <= root_of_vapour(R(t), R(h)):                   # there is a loss to make up for
        h = step(h, -1)
    r = g.choice((Q(1), Q("0.3"), Q(g.uniform(0.3, 1))))
    sun = real(black_body(t) * cloud(r)) * (R("0.34") - R("0.14") * root_of_vapour(R(t), R(h))) / (1 - R(a))
    beyond = (sun / real(r) / real(Q("0.75") + Q("2e-5") * Q(z))).near()
    if r == 1:
        beyond *= g.choice((1, g.uniform(0, 1), 1e-300, 0, -1))
    elif r == Q("0.3"):
        beyond *= g.choice((1, g.uniform(1, 100)))
    return [t, p, h, z, nudge(g, sun), beyond, a]


def all_but_even(g):
    """Sunshine that makes up for the loss from dry air exactly, in f64s, and beside it a trace of vapour, of albedo or
    of height, or an f64's step of the sun. 0.34 x 4.903e-9 T^4 is an f64 for these T, multiples of 625 / 2^k."""
    r, by = g.choice((Q(1), Q("0.3"), Q("0.5"), Q("0.75"))), 3 * g.randint(1, 47)
    t = g.choice((39.0625, 78.125, 36.62109375, 36.0107421875, 312.5, 625.0 * by / 2 ** (by.bit_length() + 1)))
    if r not in (1, Q("0.3")):
        t = 625.0 * by / 2 ** (by.bit_length() + 1)                  # a multiple of 3, for Ra = 4/3 Rso
    sun = Q("0.34") * black_body(t) * cloud(r)
    beyond = float(sun / r * 4 / 3)
    if r == 1:
        beyond *= g.choice((1, 0.5, 0, -1))
    elif r == Q("0.3"):
        beyond *= g.choice((2, 5))
    if g.random() < 0.3:
        return [t, 101325.0, 0.0, 0.0, step(float(sun), g.choice((-1, 0, 1))), beyond, 0.0]
    dry = t > 100                                                    # below, 1% to 100% give a trace too
    h = trace(g) if dry else g.choice((trace(g), 50.0, g.uniform(0, 100)))
    return [t, 101325.0, h, trace(g), float(sun), beyond, trace(g) if dry else 0.0]


@fn(*STATE[:3], HEIGHT, SUN, BEYOND, ALBEDO, near=beside_its_roots)
def daily_net_radiation(kelvins, pascals, percent, altitude, solar, extraterrestrial, albedo):
    """FAO-56 (1998), Eq. 11 and 37 to 40, with one temperature for the day's highest and lowest. Rs / Rso is held to
    0.3 to 1, as by ASCE-EWRI (2005), Eq. 18, and is 1 where Rso is not above 0. All but the vapour's root is a
    fraction, so that what cancels exactly is 0."""
    used = kelvins, percent, altitude, solar, extraterrestrial, albedo
    odd = sum((x - x for x in used), R(0))
    if odd.isnan():
        return odd
    t, h, z, sun, beyond, a = (Q(x.near()) for x in used)
    h, sun, a = min(max(h, Q(0)), Q(100)), max(sun, Q(0)), min(max(a, Q(0)), Q(1))
    clear = (Q("0.75") + Q("2e-5") * z) * beyond
    r = min(max(sun / clear, Q("0.3")), Q(1)) if clear > 0 else Q(1)
    out = black_body(t) * cloud(r)
    return real((1 - a) * sun - Q("0.34") * out) + real(Q("0.14") * out) * root_of_vapour(kelvins, real(h))
