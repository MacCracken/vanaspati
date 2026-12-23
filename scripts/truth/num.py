#!/usr/bin/env python3
"""Truth rows for src/num.cyr's arithmetic: its operations and functions at arguments of 128 bits, answered by MPFR.

    python3 scripts/truth/num.py            write tests/golden/num.bin and scripts/truth/num_digest.txt
    python3 scripts/truth/num.py --check    fail unless the digest is the committed one, and write the rows
    python3 scripts/truth/num.py --rows 2000 --seed 7 --out tests/golden/num.bin        other rows, for once

A number is four words, as VanaspatiNum has them: exponent, sign, high and low half of the significand; a whole number
that an operation takes is the high half of one. A row is the operation, four numbers, how far the answer may lie from
the exact value, that value cut to 128 bits, and the two f64s the answer may round to, mostly the same. "How far" is in
units of the last of the 128 bits, as num.cyr promises it: 0 is that value and no other, n is less than n units from it.
tests/num.tcyr replays them.
"""
import argparse
import hashlib
import math
import os
import random
import struct

import mp
from mp import R

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS = os.path.join(ROOT, "tests", "golden", "num.bin")
DIGEST = os.path.join(ROOT, "scripts", "truth", "num_digest.txt")
ZERO, INF, NAN = -(1 << 40), 1 << 40, 1 << 41
TOP, ALL = 1 << 127, (1 << 128) - 1
WORD = (1 << 64) - 1
NONE = (ZERO, 0, 0)
OPS = ["add", "sub", "mul", "div", "sqrt", "exp", "expm1", "ln", "pow", "sin_deg", "cos_deg", "acos", "f64", "exp2",
       "sin_turn", "cos_turn", "sum", "four", "taken", "expm1_near", "sin_near", "cos_near", "sin_part", "cos_part",
       "short", "scale", "neg", "times", "left", "of_left", "whole", "entry", "cmp", "lt", "max", "min", "clamp",
       "unit", "some", "none", "ln2", "pi", "ln_next"]
# A term of _vanaspati_sum has its last bit at 2^-2304 or above, and is below 2^2112.
LEAST, MOST = -2176, 2112


def number(e, s, m):
    """(-1)^s * m * 2^(e - 128), for an m of 128 bits with the first set."""
    return e, s, m


def of_float(x):
    """The f64 x, exactly."""
    if x != x:
        return NAN, 0, TOP
    if math.isinf(x):
        return INF, int(x < 0), TOP
    if x == 0:
        return ZERO, 0, 0
    m, e = math.frexp(abs(x))
    return e, int(x < 0), int(m * (1 << 53)) << 75


def value(n):
    """The real that the number n is."""
    e, s, m = n
    if e == ZERO:
        return R(0)
    if e == INF:
        return R(float("-inf") if s else float("inf"))
    if e == NAN:
        return R(float("nan"))
    return mp.scaled(-m if s else m, e - 128)


def of_real(v):
    """v cut to 128 bits."""
    if v.isnan():
        return NAN, 0, TOP
    if v == R(0):
        return ZERO, 0, 0
    s = int(v < R(0))
    if v == R(float("inf")) or v == R(float("-inf")):
        return INF, s, TOP
    e, m = v.cut(128)
    return e, s, m


def whole(n):
    """The whole number n, as an operation takes one."""
    return 0, 0, (n & WORD) << 64


def count(n):
    """The whole number that whole() made n of."""
    return (n[2] >> 64 ^ 1 << 63) - (1 << 63)


def normal(m, e=0, s=0):
    """(-1)^s * m * 2^e, for a whole m of at most 128 bits."""
    return (e + m.bit_length(), s, m << (128 - m.bit_length())) if m else NONE


def rows(n, g):
    """The rows: random arguments, `n` of most kinds, and then those of directed()."""
    out = []

    def add(op, a, b=NONE, c=NONE, d=NONE):
        out.append((op, a, b, c, d))

    def any_number(low=-60, high=60, positive=False):
        m, kind = g.getrandbits(128) | TOP, g.random()
        if kind < 0.3:
            m = m >> 75 << 75
        elif kind < 0.4:
            m = m >> 120 << 120
        elif kind < 0.45:
            m = ALL - g.getrandbits(3)
        elif kind < 0.5:
            m = TOP + g.getrandbits(3)
        return g.randint(low, high), 0 if positive else g.getrandbits(1), m

    some = lambda: of_float(float(g.randint(1, 2000)))
    either = lambda x: of_float(g.choice([-1, 1]) * x)
    for op in ("add", "sub", "mul", "div"):
        for _ in range(n):
            add(op, any_number(), any_number())
            add(op, any_number(0, 3), any_number(0, 3))
            a = any_number(0, 1)  # near each other, so that much cancels
            m = max(TOP, min(a[2] + g.randint(-5, 5) * (1 << g.randint(0, 100)), ALL))
            add(op, a, number(a[0] + g.choice([0, 0, 0, 1, -1]), g.getrandbits(1), m))
            add(op, some(), some())
    for _ in range(n):
        q, b = g.randint(1, 2000), g.randint(1, 2000)
        add("div", of_float(float(q * b)), of_float(float(b)))
        x = of_float(g.uniform(0.1, 50))
        add("div", x, x)
        add("sqrt", any_number(positive=True))
        add("sqrt", of_float(float(g.randint(1, 2000) ** 2)))
        for op in ("exp", "expm1", "exp2"):
            add(op, any_number(-140, 10))
            add(op, any_number(-3, 3))
        add("ln", any_number(-2000, 2000, True))
        add("ln", any_number(0, 1, True))
        d = g.getrandbits(128) >> g.randint(1, 127)  # on either side of 1
        add("ln", number(1, 0, TOP + d // 2) if g.getrandbits(1) else number(0, 0, ALL - d // 2))
        add("pow", any_number(-30, 30, True), any_number(-3, 4))
        for op in ("sin_deg", "cos_deg"):
            add(op, of_float(g.uniform(-90, 90)))
        add("sin_deg", either(10 ** g.uniform(-20, 0)))
        add("cos_deg", either(90 - 10 ** g.uniform(-14, 0)))
        add("acos", any_number(-60, 0))
        add("acos", either(1 - 10 ** g.uniform(-15, 0)))
        for bits in (g.getrandbits(64), g.getrandbits(52) >> g.randint(0, 51),
                     g.getrandbits(52) | g.randint(0, 60) << 52):
            add("f64", (0, 0, bits << 64))
        # Halfway between two f64s and just off it, among the normal ones, the denormals and the greatest.
        m = (g.getrandbits(53) | 1 << 52) << 75
        m += g.choice([0, 1 << 74, (1 << 74) + 1, (1 << 74) - 1, (1 << 74) + (1 << 64), 1, (1 << 75) - 1])
        e = g.choice([5, 1024, 1025, 1023, -1020, -1021, -1022, -1023, -1040, -1060, -1072, -1073, -1074, -1075])
        add("add", number(e, g.getrandbits(1), min(m, ALL)))
        m = lambda: TOP | g.choice([0, 1, g.getrandbits(127), g.getrandbits(60) << 67])
        add("add", number(g.randint(-1080, -1015), 0, m()))
        # A sum of four: a and b, and the two products the test makes of them, 1 and 2^-1074 for the last.
        x, y = g.uniform(-9, 9), g.uniform(-9, 9)
        add("sum", of_float(x), of_float(g.choice([y, -x, x * (1 + 2.0**-52), 2.0 ** g.randint(-1074, 1000)])))
    for k in range(366 * 2):
        add("sin_turn", of_float(float(k)))
        add("cos_turn", of_float(float(k)))
    odd = [of_float(x) for x in (0.0, float("inf"), float("-inf"), float("nan"), 1.0, -1.0, 2.0, -3.5, 1e300, 5e-324)]
    for a in odd:
        for op in ("add", "sub", "mul", "div"):
            for b in odd:
                add(op, a, b)
        for op in ("sqrt", "exp", "expm1", "ln"):
            add(op, a)
    for d in (0.0, 45.0, -45.0, 90.0, -90.0):
        add("sin_deg", of_float(d))
        add("cos_deg", of_float(d))
    for bits in (0, 1 << 63, 1, 1 << 63 | 1, (1 << 52) - 1, 1 << 52, 0x7FEFFFFFFFFFFFFF, 0x7FF << 52, 0xFFF << 52,
                 0x7FF8000000000001):
        add("f64", (0, 0, bits << 64))
    return out + directed(n, g, any_number, odd)


def directed(n, g, any_number, odd):
    """Rows for what a random argument does not reach."""
    out = []

    def add(op, a, b=NONE, c=NONE, d=NONE):
        out.append((op, a, b, c, d))

    def wide(bits):
        """A whole number of `bits` bits, the first and the last set."""
        return g.getrandbits(bits) | 1 << bits - 1 | 1

    def beside(v):
        """The real v cut to 128 bits, moved by a random step."""
        e, s, m = of_real(v)
        return e, s, min(max(m + g.choice([0, 1, -1, few(1, 100), -few(1, 100)]), TOP), ALL)

    def few(least, most):
        """A whole number of a random width between those, in bits."""
        return g.getrandbits(g.randint(least, most))

    def mixed(*numbers):
        return g.sample(numbers, len(numbers))

    full = lambda: g.getrandbits(128) | TOP
    sign = lambda: g.getrandbits(1)
    minus = lambda x: (x[0], 1 - x[1], x[2])

    # Sums: every distance at which a word changes its place, a carry through a word of ones, a borrow through words of
    # zeros, and neighbours whose difference is in the last bits alone.
    gaps = [*range(0, 4), *range(61, 68), *range(125, 132), *range(186, 195), 255, 256, 1000]
    for d in gaps:
        for _ in range(4):
            for op in ("add", "sub"):
                for a, b in ((full(), full()), (TOP, full()), (ALL, full()), (TOP, ALL), (full(), TOP), (ALL, ALL)):
                    a, b = number(d, sign(), a), number(0, sign(), b)
                    add(op, *mixed(a, b))
            for op in ("add", "sub"):  # what is dropped of the smaller below the 64 bits kept is not zero
                b = number(0, int(op == "add"), full() >> 64 << 64 | 1 << g.randint(0, 9))
                add(op, number(d, 0, TOP + g.getrandbits(8)), b)
    for _ in range(n // 4):
        a = full()
        for m in ((1 << 128) - a, (1 << 128) - a + g.getrandbits(64), (1 << 128) - a - 1):
            add("add", number(0, 0, a), normal(m, -128))
        d = g.randint(1, 63)                   # b, moved down by d bits, has a's low word and bits below it
        m = full() << 64 - d & ~(WORD << 64) | (a & WORD) << 64 | g.getrandbits(d) << 64 - d
        add("sub", number(d, 0, a), number(0, 0, m >> 64 - d))
        a, k = g.choice([TOP, full(), TOP + 1]), g.getrandbits(3)
        add("sub", number(1, 0, a), number(1, 0, max(a - k, TOP)))
        add("sub", number(1, 0, TOP + k), number(0, 0, ALL - g.getrandbits(3)))
        add("sub", number(1, 0, TOP), number(0, 0, ALL - few(1, 127)))

    # Products: all of the 256 bits, a middle word that only the last carry fills, and factors with an empty half.
    for _ in range(n):
        add("mul", number(0, sign(), full()), number(0, sign(), full()))
        add("mul", *mixed(number(0, 0, full()), number(0, 0, full() >> 64 << 64)))
    for up in (1, 2):
        for _ in range(12):
            add("mul", *mixed(*carrying(g, up)))
    for a in (TOP, TOP + 1, ALL, ALL - 1, ALL >> 64 << 64, TOP | WORD):
        for b in (TOP, TOP + 1, ALL, ALL - 1, ALL >> 64 << 64, TOP | WORD):
            for op in ("mul", "div"):
                add(op, number(0, 0, a), number(0, 1, b))

    # Quotients: divisors of every width, the exact quotients by them, and quotients whose digits are all ones or zeros.
    for bits in range(1, 129):
        for _ in range(4):
            b = wide(bits)
            add("div", any_number(), normal(b, g.randint(-90, 90), sign()))
            if bits < 128:
                add("div", normal(b * wide(g.randint(1, 128 - bits))), normal(b, 0, sign()))
        b = number(g.randint(-9, 9), sign(), full() >> 128 - bits << 128 - bits)
        add("div", b, b)
    for _ in range(n):
        q = 0
        for _ in range(5):
            q = q << 28 | g.choice([0, 1, (1 << 28) - 1, (1 << 28) - 2, g.getrandbits(28)])
        b = g.choice([full(), full() | 0xFFFF << 112, 0x80000000 << 96 | g.getrandbits(96), TOP + g.getrandbits(64),
                      ALL - g.getrandbits(100)])
        a = of_real(R(q | 1) * R(b))
        add("div", number(0, 0, min(ALL, max(TOP, a[2] + g.randint(-1, 1)))), number(0, 0, b))
        # What is left after a digit is just below a divisor whose first word is all ones.
        first, less = g.randrange(1 << 27, (1 << 28) - 1), 1 + few(1, 34)
        add("div", number(0, 0, first << 100 | WORD << 36 | g.getrandbits(36)), number(0, 0, (1 << 128) - less))
        # The first digit times the divisor's high word is just below a power of 2, which the low word's part carries it
        # over, and what is left is not so little that the digit is found one too small.
        q = wide(28)
        b = -g.randrange(1, q >> 2) * pow(q, -1, 1 << 64) & WORD
        if b >> 63:
            b = b << 64 | WORD ^ g.getrandbits(62)
            a = q * b + g.randrange(b // 4, b) >> 28
            if TOP <= a < b:
                add("div", number(0, 0, a), number(0, 0, b))

    # Roots: exact ones, next to exact ones, next to 1 and 4, and three whose second Newton step ends a unit low.
    for h in (0xB34C8DF6FDD69B04, 0x8C5BD3FDF4881965, 0x978711EFB670013F):
        add("sqrt", normal(h * h, -126))
    for bits in range(1, 65):
        for _ in range(4):
            add("sqrt", normal(wide(bits) ** 2, 2 * g.randint(-1000, 1000)))
    for _ in range(n // 2):
        v = value(number(g.randint(0, 1), 0, full()))
        add("sqrt", beside(v * v))
        add("sqrt", number(g.randint(0, 1), 0, g.choice([TOP, ALL ^ TOP]) ^ few(1, 126) | TOP))

    # Exponentials: arguments of every size to 2^20, which is where they stop, and next to multiples of ln 2 / 2.
    ln2 = mp.log(R(2))
    for e in range(-131, 21):
        for op in ("exp", "expm1", "exp2", "taken"):
            add(op, number(e, sign(), full()))
    for _ in range(n // 2):
        for op in ("exp", "expm1", "exp2", "taken"):
            add(op, any_number(8, 20))
        k = g.choice([1, 2, 3, g.randint(1, 1100), g.randint(1, 1500000)]) * g.choice([1, -1])
        x = beside(R(k) * ln2 / R(2))
        add("exp", x)
        add("expm1", x)
        add("exp2", beside(R(g.choice([k, 2 * k]) if abs(k) < 1 << 20 else 1) / R(2)))
        add("exp2", of_float(float(g.choice([1, -1]) * few(1, 20))))
        add("taken", any_number(-140, 9))
        add("pow", any_number(-1073, 1024, True), any_number(-9, 1))
        a = g.choice([number(1, 0, TOP + few(20, 126)), number(0, 0, ALL - few(20, 126))])  # near 1
        add("pow", a, of_real(R(g.uniform(-744, 709)) / mp.log(value(a))))
    for op in ("exp", "expm1", "exp2", "taken"):
        for m in (TOP, TOP + 1, ALL, full()):
            for e in (20, 21, 22, 63, 64, 1024, 2200):
                add(op, number(e, 0, m))
                add(op, number(e, 1, m))
    add("pow", of_float(2.0), of_float(1e300))
    add("pow", of_float(0.5), of_float(1e300))

    # Logarithms next to 1, to 3/4 and 3/2, where m is chosen, and to powers of 2.
    for bits in range(1, 127):
        add("ln", number(1, 0, TOP + wide(bits)))
        add("ln", number(0, 0, ALL - wide(bits) + 1))
    for _ in range(n // 2):
        add("ln", beside(R(g.choice([3, 6, 12, 1])) / R(4)) if g.getrandbits(1) else
            number(g.randint(-1, 2), 0, (3 << 126) + g.choice([1, -1]) * few(1, 126)))
        add("ln", number(g.randint(-1080, 1080), 0, g.choice([TOP, ALL ^ TOP]) ^ few(1, 126) | TOP))

    # Angles: tiny ones, and next to 45 and 90 degrees; parts of a turn that are whole turns away, and behind.
    right = number(7, 0, 90 << 121)
    for e in [*range(-131, 6), -1074, -600]:
        for op in ("sin_deg", "cos_deg"):
            add(op, number(e, sign(), full()))
        for op in ("sin_deg", "cos_deg"):
            add(op, of_real(value(right) - value(number(e, 0, full()))))
    for _ in range(n // 2):
        for op in ("sin_deg", "cos_deg"):
            add(op, any_number(6, 6))
            add(op, beside(R(g.choice([45, -45]))))
            add(op, number(7, sign(), right[2] - few(1, 120)))
        m = g.choice([1, 2, 3, 4, 7, 8, 12, 24, 360, 365, 366, 400, g.randint(1, 1000), g.getrandbits(40) + 1])
        k = g.choice([g.randint(-9, 9) * m + g.randint(-1, 1), g.randint(-9, 9) * m // 8, g.randint(-3 * m, 3 * m),
                      g.randint(-1 << 56, 1 << 56)])
        add("sin_part", whole(k), whole(m))
        add("cos_part", whole(k), whole(m))
    for m in (0xCF991F60ED5FF203E900A5DCCF931CAD, 0xCF952733BB3B134FD120283F73E4E797,
              0xCF991F65FC82784BF1B934C60DB2CC7D):
        add("expm1_near", number(-1, 0, m))  # just below ln 1.5: a series one term short is 5 units off here
    for e in range(-131, 0):
        for op in ("expm1_near", "sin_near", "cos_near", "acos"):
            add(op, number(e - (op == "expm1_near"), sign(), full()))
    for _ in range(n):
        add("expm1_near", number(-1, sign(), TOP + g.randrange(TOP // 100 * 64)))  # to 0.41
        for op in ("sin_near", "cos_near"):
            add(op, number(0, sign(), TOP + g.randrange(TOP // 100 * 60)))  # to 0.8
        c = g.choice([R(1), R(0), mp.sqrt(R(1) / R(2))])
        x = beside(c) if not c == R(0) else any_number(-300, -2)
        add("acos", number(0, sign(), ALL - few(1, 126)) if x[0] == 1 else (x[0], sign(), x[2]))
        add("acos", number(0, sign(), full()))

    # Sums of four: the middle of two f64s with a trace beside it, at every place in a word; the least and the greatest
    # terms, whole and past their bounds; and terms that cancel, in part or to nothing.
    for at in range(-64, 64):
        for t in (54, 75, 76, 100, 140, 212, 900, 2100):
            m = number(at, sign(), full() >> 75 << 75 | (at & 1) << 75)
            trace = number(at - 53 - (t if at - 53 - t > LEAST else 0), sign(), TOP)
            add("four", *mixed(m, number(at - 53, m[1], TOP), trace, NONE))
        m = number(at, sign(), ALL)            # and carries into the next word
        add("four", m, m, m, m)
        add("four", *mixed(m, m, number(at - 1, m[1], ALL), number(at - 127, 1 - m[1], full())))
    for low, high in ((LEAST, LEAST + 9), (LEAST, LEAST + 130), (MOST - 130, MOST), (LEAST, MOST), (-300, 300),
                      (-60, 60)):
        for _ in range(n // 4):
            a, b, c, d = (any_number(low, high) for _ in range(4))
            last = lambda x: (x[0], 1 - x[1], x[2] ^ 1 << g.randint(0, 99))
            add("four", a, b, c, d)
            add("four", *mixed(a, minus(a), b, c))
            add("four", *mixed(a, minus(a), b, minus(b)))
            add("four", *mixed(a, last(a), b, NONE))
            add("four", *mixed(a, last(a), b, last(b)))
            add("four", *mixed(a, NONE, NONE, NONE))
    small, large = of_float(5e-324), of_float(1.7976931348623157e308)
    least, most = of_real(value(small) * value(small)), of_real(value(large) * value(large))
    for s in (0, 1):
        for low in (least, number(LEAST, s, TOP), number(LEAST, s, ALL)):
            for high in (most, number(MOST, s, TOP), number(MOST, s, ALL)):
                add("four", *mixed(high, minus(high), low, NONE))
                add("four", *mixed(high, minus(high), low, low))
                add("four", high, high, high, high)
                add("four", low, low, low, low)
                add("four", low, NONE, high, NONE)
        for e in (LEAST - 1, LEAST - 24, LEAST - 63, LEAST - 64, LEAST - 65, -3221, -1 << 21,
                  MOST + 1, MOST + 63, MOST + 64, MOST + 65, 3072, 1 << 21):
            bad = number(e, s, full())
            add("four", *mixed(bad, NONE, NONE, NONE))
            add("four", *mixed(bad, any_number(), least, NONE))
            add("four", bad, bad, bad, bad)

    # What puts the operations together, and what asks about numbers.
    for _ in range(n // 2):
        a, b, c = any_number(), any_number(), any_number()
        x = any_number(0, 2)
        add("short", a)
        add("short", number(a[0], a[1], ALL - few(1, 60)))
        add("scale", a, whole(g.randint(-2000, 2000)))
        add("neg", a)
        p, q = g.randint(-9999, 9999), g.randint(1, 9999)
        add("times", a, whole(p), whole(q))
        add("times", any_number(), whole(p), whole(g.randint(1, 1 << 40)))
        add("entry", whole(p), whole(10 ** g.randint(0, 4)))
        add("whole", whole(p))
        add("whole", whole(g.getrandbits(64) >> g.randint(0, 63)))
        k = of_float(g.uniform(0.01, 99))
        for y in (of_float(g.uniform(0, 99)), a, beside(value(k))):
            add("left", y, k)
            add("of_left", x, y, k)
        add("of_left", x, beside(value(b)), b)
        near = g.choice([a, (a[0], a[1], a[2] ^ 1), (a[0], a[1], a[2] ^ 1 << 64), (a[0] + 1, a[1], a[2]),
                         (a[0], 1 - a[1], a[2]), b, (a[0], a[1], full())])
        for op in ("cmp", "lt", "max", "min"):
            add(op, a, near)
            add(op, near, a)
        low, high = sorted((b, c), key=lambda v: value(v).near())
        add("clamp", a, low, high)
        add("unit", any_number(-2, 2))
        add("none", a)
        add("some", (0, 0, g.getrandbits(64) << 64))
    add("ln2", NONE)
    add("pi", NONE)
    for v in (0, 1, -1, (1 << 63) - 1, -1 << 63, 10**18):
        add("whole", whole(v))
    for op in ("neg", "scale", "short", "taken", "exp2", "none", "unit", "expm1_near", "sin_near", "cos_near"):
        for a in odd:
            if op.endswith("_near") and (a[0] > 0 and a[0] < INF or op == "expm1_near" and a[0] == INF):
                continue                       # past what they are for
            add(op, a, whole(-3))
    for a in odd:
        add("some", (0, 0, (mp.bits_raw(value(a).near()) & WORD) << 64))
        if a[0] >= INF or a[0] == ZERO:
            for op in ("sin_deg", "cos_deg", "acos"):
                add(op, a)
        for b in odd:
            add("left", a, b)
            add("max", a, b)
            add("min", a, b)
            add("lt", a, b)
            if a[0] != NAN and b[0] != NAN:
                add("cmp", a, b)
            for c in odd:
                add("of_left", c, a, b)
                add("four", *mixed(c, a, b, any_number()))
            if b[0] != NAN and (b[0] == ZERO or b[1] == 0):
                add("clamp", a, NONE, b)
        for p, q in ((3, 7), (0, 1), (-1, 5)):
            add("times", a, whole(p), whole(q))
        if a[0] != ZERO and a[1] == 0:
            for y in odd:
                add("pow", a, y)

    # Sums at the same distances where the smaller's exponent is not 0, and of a number and 0; and differences from a
    # power of 2 whose last bit hangs on one bit of the smaller's lower word.
    for d in gaps:
        for op in ("add", "sub"):
            for a, b in ((full(), full()), (TOP, full()), (TOP + g.getrandbits(8), full()), (TOP, ALL)):
                e = g.randint(-1000, 1000)
                add(op, *mixed(number(e + d, 0, a), number(e, int(op == "add"), b)))
                add(op, *mixed(number(e + d, sign(), a), number(e, sign(), b)))
            add(op, *mixed(number(d, sign(), full()), NONE))
    for d in range(65, 128):
        add("sub", number(63, 0, TOP), number(63 - d, 0, TOP | 1 << 62))
    # Divisors of 31 bits and one more at every place below them, which the short division would lose; a table's entry
    # that is 0; a sum of nothing; and exponentials whose series is 1 and a multiple of 2^-64.
    for place in range(97):
        add("div", number(0, 0, full()), number(0, sign(), (g.getrandbits(31) | 1 << 30) << 97 | 1 << place))
    add("entry", whole(0), whole(7))
    add("four", NONE)
    add("expm1_near", number(-2, 0, 0x96F23EEFBDE5C09968CA1083DE5D2942))
    add("expm1_near", number(-2, 1, 0xB5DB50CCF1446BED4077131BF82BE873))
    # ln(1 + x) from -1/4 to 1/2: both ends and their neighbours, 0, and an x of every size down to 2^-200 and far below.
    for x in (number(-1, 1, TOP), number(-2, 1, ALL), number(-1, 0, ALL), number(-1, 0, TOP), NONE):
        add("ln_next", x)
    for e in (*range(-200, -1), -1074, -2100, -3300):
        for s in (0, 1):
            for m in (TOP, ALL, full()):
                add("ln_next", number(e, s, m))
    for _ in range(n):
        add("ln_next", number(-1, 0, full()))
        add("ln_next", any_number(-6, -2))
    return out


def carrying(g, up):
    """Two factors whose product's second word is all ones, or one less, until the words below carry `up` into it."""
    while True:
        a, b = (g.getrandbits(128) | TOP for _ in range(2))
        ah, al, bh = a >> 64, a & WORD, b >> 64
        need = -up - ah * bh - (al * bh >> 64) & WORD
        bl = -(-(need << 64) // ah) if need < ah else 0
        low = (ah * bl & WORD) + (al * bh & WORD) + (al * bl >> 64)
        if 0 < bl <= WORD and ah * bl >> 64 == need and low >> 64 == up:
            return number(0, 0, a), number(0, 0, bh << 64 | bl)


def grown(x):
    """e^x as num.cyr has it: from |x| = 2^20 on it is 2^(2^21) or its inverse."""
    if x.isnan() or x == R(float("inf")) or x == R(float("-inf")) or R(-1 << 20) < x < R(1 << 20):
        return mp.exp(x)
    return R(2) ** R(1 << 21 if x > R(0) else -1 << 21)


def size(x):
    """|x|."""
    return -x if x < R(0) else x


def exact(v):
    """Whether 128 bits hold v."""
    return v.isnan() or v == value(of_real(v))


def fault(x):
    """How far e^x may lie from the exact value, but for the last cut, in units."""
    return R(2) + R("2.5") * size(x)


def up_to(v):
    """The least whole number not below v."""
    n = int(v.near())
    return n + (R(n) < v)


def answer(op, a, b, c, d):
    """The exact value of a row, and how far from it the answer may lie."""
    if op == "f64":
        return R(mp.from_bits(a[2] >> 64)), 0
    if op == "some":
        x = R(mp.from_bits(a[2] >> 64))
        return x if x > R(0) else R(0), 0
    x, y, z = value(a), value(b), value(c)
    k, m, q = map(count, (a, b, c))
    near_one = lambda v, n: (v, 0 if v == R(0) or v == R(1) or v == R(-1) else n)
    if op in ("add", "sub"):
        y = y if op == "add" else -y
        v = x + y
        # What a difference drops of the smaller, when the two are over 64 bits apart, puts it less than 2^-61 units
        # above the exact one, and so, now and then, a unit when both are cut.
        apart = (x < R(0)) != (y < R(0)) and abs(a[0] - b[0]) > 64 and not v.isnan() and max(a[0], b[0]) < INF
        return v, 2 if apart and of_real(v * (R(1) + R(2) ** R(-189))) != of_real(v) else 0
    if op == "mul":
        return x * y, 0
    if op == "div":
        return x / y, 0
    if op == "sqrt":
        v = mp.sqrt(x)
        return v, 0 if exact(v) else 2
    if op == "exp":
        return grown(x), up_to(fault(x) + R(1)) if a[0] <= 20 else 0
    if op in ("expm1", "taken"):
        x = x if op == "expm1" else -x
        v = grown(x) - R(1) if a[0] > 20 else mp.expm1(x)
        n = 5
        if -2 < a[0] < INF:
            n = up_to(fault(x) * R(2) ** R(of_real(grown(x))[0] - of_real(v)[0]) + R(1)) if a[0] <= 20 else 2
        return v if op == "expm1" else -v, n
    if op == "exp2":
        v = R(2) ** x if a[0] <= 20 or a[0] == NAN else grown(x)
        return v, 0 if exact(v) else 3
    if op == "ln":
        return mp.log(x), 7
    if op == "ln_next":
        return (x, 0) if x == R(0) else (mp.log1p(x), 7)
    if op == "pow":
        t = y * mp.log(x)                  # NaN for 1 to an infinite power, and for an infinity to the power 0
        if size(t) < R(1 << 20):
            return x**y, up_to(R(3) + R(13) * size(t))
        return grown(t), 0
    if op in ("sin_deg", "cos_deg"):
        return near_one(mp.sin((x if op == "sin_deg" else R(90) - size(x)) * mp.pi() / R(180)), 6)
    if op in ("sin_turn", "sin_part", "cos_turn", "cos_part"):
        if op.endswith("turn"):
            k, m = int(x.near()), 365
        return near_one(turned(k, m) if op.startswith("sin") else turned(4 * k + m, 4 * m), 6)
    if op == "acos":
        return mp.acos(x), 8
    if op == "expm1_near":
        return mp.expm1(x), 5
    if op == "sin_near":
        return mp.sin(x), 3
    if op == "cos_near":
        return near_one(mp.cos(x), 4)
    if op == "sum":
        return x + y + x * y - y * y, 0
    if op == "four":
        finite = [t[0] for t in (a, b, c, d) if t[0] != ZERO]
        if max(finite + [0]) < INF and not all(LEAST <= e <= MOST for e in finite):
            return R(float("nan")), 0
        return x + y + z + value(d), 0
    if op == "times":
        v = x * R(m)
        return v / R(q), 0 if exact(v) else 3
    if op == "left":
        if b[0] == INF and a[0] < INF:
            return R(1), 0
        return (y - x) / y, 0 if exact(y - x) else 3
    if op == "of_left":
        if c[0] == INF and b[0] < INF:
            return x, 0
        return x * (z - y) / z, 0 if exact(z - y) and exact(x * (z - y)) else 5
    if op == "entry":
        return R((R(k) / R(m)).near()) if k >= 0 else R(float("nan")), 0
    if op == "scale":
        return x * R(2) ** R(m), 0
    low, high = (R(0), R(1)) if op == "unit" else (y, z)
    return {
        "ln2": lambda: mp.log(R(2)), "pi": mp.pi, "whole": lambda: R(k), "neg": lambda: -x,
        "short": lambda: nearest(x, 120),
        "cmp": lambda: R(int(x > y) - int(x < y)), "lt": lambda: R(int(x < y)), "none": lambda: R(int(x <= R(0))),
        "max": lambda: y if x.isnan() or x < y else x, "min": lambda: y if x.isnan() or y < x else x,
        "clamp": lambda: low if x < low else high if high < x else x,
        "unit": lambda: low if x < low else high if high < x else x,
    }[op](), 0


def nearest(v, bits):
    """v to the nearest number of so many bits, the one farther from 0 when two are."""
    e, s, m = of_real(v)
    if abs(e) >= INF:
        return v
    last = 1 << 128 - bits
    return value((e, s, (m + last // 2) // last * last))


def turned(k, n):
    """sin(2 pi k / n), exactly 0 at a half turn."""
    k %= n
    return R(0) if 2 * k % n == 0 else mp.sin(mp.pi() * R(2 * k) / R(n))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    p.add_argument("--rows", type=int, default=600)
    p.add_argument("--seed", default="vanaspati")
    p.add_argument("--out", help="write the rows there, and leave the digest alone")
    o = p.parse_args()
    mp.PREC[0] = 4600                      # it holds the least term of a sum beside the greatest
    if mp.exp(R(4 * 10**17)) == R(float("inf")):  # reference_et meets e^(3.6e17) at -237.3 degrees C
        raise SystemExit("scripts/truth/mp.py leaves MPFR too small a range of exponents")
    made = rows(o.rows, random.Random(o.seed))
    data = bytearray()
    halves = lambda n: (n[0], n[1], n[2] >> 64, n[2] & WORD)
    for row in made:
        op = row[0]
        v, n = answer(*row)
        e, s, m = want = of_real(v)
        if op in ("sum", "four") and not exact(v):  # what a sum cut off is marked in its last bit
            m |= 1
            want = e, s, m
        ends = [mp.bits(value((e, s, m + k)).near()) if abs(e) < INF else mp.bits(v.near()) for k in (-n, n)]
        words = OPS.index(op), *(w for x in row[1:] for w in halves(x)), n, *halves(want), *ends
        data += struct.pack("<24Q", *(w & WORD for w in words))
    digest = "%s  %d rows\n" % (hashlib.sha256(data).hexdigest(), len(made))
    if o.check and open(DIGEST).read() != digest:
        raise SystemExit("scripts/truth/num_digest.txt is not current: run scripts/truth/num.py")
    path = o.out or ROWS
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, "wb").write(data)
    if not o.check and not o.out:
        open(DIGEST, "w").write(digest)
    print("num rows: %s, %d rows" % ("current" if o.check else "written", len(made)))


if __name__ == "__main__":
    main()
