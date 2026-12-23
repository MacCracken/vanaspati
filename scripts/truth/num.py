#!/usr/bin/env python3
"""Truth rows for src/num.cyr's arithmetic: its operations and functions at arguments of 128 bits, answered by MPFR.

    python3 scripts/truth/num.py            write tests/golden/num.bin and scripts/truth/num_digest.txt
    python3 scripts/truth/num.py --check    fail unless the digest is the committed one, and write the rows

A number is four words, as VanaspatiNum has them: exponent, sign, high and low half of the significand. A row is the
operation, two numbers, how far from the exact value the answer may lie (as k: 2^k units of the last of the 128 bits),
the exact value cut to 128 bits, and the f64 nearest the exact value. tests/num.tcyr replays them.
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
OPS = ["add", "sub", "mul", "div", "sqrt", "exp", "expm1", "ln", "pow", "sin_deg", "cos_deg", "acos", "f64", "exp2",
       "sin_turn", "cos_turn", "sum"]
SLACK = {"exp": 20, "expm1": 20, "pow": 20, "exp2": 20}  # the rest within 2^10 units: 2^-118 of the value


def number(e, s, m):
    return e, s, m


def of_float(x):
    if x != x:
        return NAN, 0, TOP
    if math.isinf(x):
        return INF, int(x < 0), TOP
    if x == 0:
        return ZERO, 0, 0
    m, e = math.frexp(abs(x))
    return e, int(x < 0), int(m * (1 << 53)) << 75


def value(n):
    e, s, m = n
    if e == ZERO:
        return R(0)
    if e == INF:
        return R(float("-inf") if s else float("inf"))
    if e == NAN:
        return R(float("nan"))
    v = R(m) * R(2) ** R(e - 128)
    return -v if s else v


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


def rows(n, g):
    out = []

    def add(op, a, b=(ZERO, 0, 0)):
        out.append((op, a, b))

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

    whole = lambda: of_float(float(g.randint(1, 2000)))
    either = lambda x: of_float(g.choice([-1, 1]) * x)
    for op in ("add", "sub", "mul", "div"):
        for _ in range(n):
            add(op, any_number(), any_number())
            add(op, any_number(0, 3), any_number(0, 3))
            a = any_number(0, 1)  # near each other, so that much cancels
            m = max(TOP, min(a[2] + g.randint(-5, 5) * (1 << g.randint(0, 100)), ALL))
            add(op, a, number(a[0] + g.choice([0, 0, 0, 1, -1]), g.getrandbits(1), m))
            add(op, whole(), whole())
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
        for bits in (g.getrandbits(64), g.getrandbits(52) >> g.randint(0, 51), g.getrandbits(52) | g.randint(0, 60) << 52):
            add("f64", (0, 0, bits << 64))
        # Halfway between two f64s and just off it, among the normal ones, the denormals and the greatest.
        m = (g.getrandbits(53) | 1 << 52) << 75
        m += g.choice([0, 1 << 74, (1 << 74) + 1, (1 << 74) - 1, (1 << 74) + (1 << 64), 1, (1 << 75) - 1])
        e = g.choice([5, 1024, 1025, 1023, -1020, -1021, -1022, -1023, -1040, -1060, -1072, -1073, -1074, -1075])
        add("add", number(e, g.getrandbits(1), min(m, ALL)))
        add("add", number(g.randint(-1080, -1015), 0, TOP | g.choice([0, 1, g.getrandbits(127), g.getrandbits(60) << 67])))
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
    return out


def answer(op, a, b):
    if op == "f64":
        return R(mp.from_bits(a[2] >> 64))
    x, y = value(a), value(b)
    degree = mp.pi() / R(180)
    size = -x if x < R(0) else x
    return {
        "add": lambda: x + y, "sub": lambda: x - y, "mul": lambda: x * y, "div": lambda: x / y,
        "sqrt": lambda: mp.sqrt(x), "exp": lambda: mp.exp(x), "expm1": lambda: mp.expm1(x), "ln": lambda: mp.log(x),
        "pow": lambda: x**y, "sin_deg": lambda: mp.sin(x * degree),
        "cos_deg": lambda: mp.sin((R(90) - size) * degree), "acos": lambda: mp.acos(x), "exp2": lambda: R(2) ** x,
        "sin_turn": lambda: turned(int(x.near()), 365), "cos_turn": lambda: turned(4 * int(x.near()) + 365, 1460),
        "sum": lambda: x + y + x * y - y * y,
    }[op]()


def turned(k, n):
    """sin(2 pi k / n), exactly 0 at a half turn."""
    return R(0) if 2 * k % n == 0 else mp.sin(mp.pi() * R(2 * k) / R(n))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    p.add_argument("--rows", type=int, default=600)
    p.add_argument("--seed", default="vanaspati")
    o = p.parse_args()
    mp.PREC[0] = 4600
    made = rows(o.rows, random.Random(o.seed))
    data = bytearray()
    half = lambda n: (n[0], n[1], n[2] >> 64, n[2] & (1 << 64) - 1)
    for op, a, b in made:
        v = answer(op, a, b)
        words = (OPS.index(op), *half(a), *half(b), SLACK.get(op, 10), *half(of_real(v)), mp.bits(v.near()))
        data += struct.pack("<15Q", *(w & (1 << 64) - 1 for w in words))
    digest = "%s  %d rows\n" % (hashlib.sha256(data).hexdigest(), len(made))
    if o.check and open(DIGEST).read() != digest:
        raise SystemExit("scripts/truth/num_digest.txt is not current: run scripts/truth/num.py")
    os.makedirs(os.path.dirname(ROWS), exist_ok=True)
    open(ROWS, "wb").write(data)
    if not o.check:
        open(DIGEST, "w").write(digest)
    print("num rows: %s, %d rows" % ("current" if o.check else "written", len(made)))


if __name__ == "__main__":
    main()
