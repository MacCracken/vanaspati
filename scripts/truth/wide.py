#!/usr/bin/env python3
"""Truth rows for src/wide.cyr's arithmetic: its operations at words chosen to carry, borrow and cancel, answered by
whole numbers, and its two series, answered by MPFR.

    python3 scripts/truth/wide.py            write tests/golden/wide.bin and scripts/truth/wide_digest.txt
    python3 scripts/truth/wide.py --check    fail unless the digest is the committed one, and write the rows

A wide number is its exponent, its sign and n words, the highest first. A row is the operation, n, two whole numbers p
and q that _vanaspati_wide_times takes, two numbers, and the least and the greatest size the answer may have, with its
sign. The two are the same where n words hold the exact answer, or where the operation promises one; else they are a
unit of the last bit on either side of it cut to n words. A quotient, a root and the series may always be off by as much
as wide.cyr allows them.
tests/wide.tcyr replays them.
"""
import argparse
import hashlib
import math
import os
import random
import struct
from fractions import Fraction

import mp
from mp import R

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS = os.path.join(ROOT, "tests", "golden", "wide.bin")
DIGEST = os.path.join(ROOT, "scripts", "truth", "wide_digest.txt")
ZERO, WORD = -(1 << 40), (1 << 64) - 1
WIDTHS = (4, 8, 16, 40)
OPS = ["add", "sub", "mul", "times", "cmp", "num", "expm1", "ln2", "over", "root"]
SERIES = 1 << 24                           # units of the last bit that the exponential may be off, for |x| < 2^20


def significand(g, n):
    """64 n bits, the first of them set, in a shape that carries far, borrows far, or neither."""
    size = 64 * n
    top, full = 1 << size - 1, (1 << size) - 1
    return g.choice((
        lambda: top,
        lambda: full,
        lambda: top | 1,
        lambda: full - (1 << g.randint(0, size - 2)),
        lambda: top | 1 << g.randint(0, size - 1),
        lambda: top | g.getrandbits(53) << size - 53,
        lambda: top | sum(g.choice((0, WORD, WORD, 1, 1 << 63)) << 64 * k for k in range(n)),
        lambda: top | g.getrandbits(size),
    ))()


def number(g, n):
    if g.random() < 0.03:
        return ZERO, 0, 0
    return g.choice((0, g.randint(-5, 5), g.randint(-2200, 2200))), g.randint(0, 1), significand(g, n)


def beside(g, a, n):
    """A number that all but cancels a, or lies a word's edge away from it."""
    e, _, m = a
    size, s = 64 * n, g.randint(0, 1)
    if e == ZERO:
        return number(g, n)
    how = g.randint(0, 4)
    if how == 0:
        return e, s, m
    if how == 1:
        m += g.choice((1, -1)) << g.choice((0, 1, 64, g.randint(0, size - 1)))
        return (e, s, m) if m.bit_length() == size else number(g, n)
    if how == 2:
        return e + g.choice((1, -1)), s, g.choice((m, (1 << size) - 1, 1 << size - 1))
    away = g.choice((63, 64, 65, 127, 128, size - 65, size - 64, size - 1, size, size + 1, size + 64, size + 65, 5000))
    return e + g.choice((1, -1)) * (away if how == 3 else g.randint(0, size + 70)), s, significand(g, n)


def value(a, n):
    e, s, m = a
    return (-1) ** s * m * Fraction(2) ** (e - 64 * n) if m else Fraction(0)


def cut(v, n):
    """A fraction cut to n words, and whether they hold it."""
    if v == 0:
        return (ZERO, 0, 0), True
    size, s = abs(v), int(v < 0)
    e = size.numerator.bit_length() - size.denominator.bit_length() + 1
    if size < Fraction(2) ** (e - 1):
        e -= 1
    whole = size * Fraction(2) ** (64 * n - e)
    m = whole.numerator // whole.denominator
    return (e, s, m), whole.denominator == 1


def root(a, n):
    """The square root of a, which is above 0, cut to n words, and whether they hold it."""
    e, _, m = a
    more = 64 * n + (e & 1)
    whole = math.isqrt(m << more)
    w, held = cut(whole * Fraction(2) ** ((e - 64 * n - more) // 2), n)
    return w, held and whole * whole == m << more


def moved(a, n, by):
    """a with `by` units of its last bit more."""
    e, s, m = a
    m += by
    if m.bit_length() > 64 * n:
        return e + 1, s, m + 1 >> 1
    if m.bit_length() < 64 * n:
        return e - 1, s, 2 * m
    return e, s, m


def answer(op, n, p, q, a, b):
    """The least and the greatest answer."""
    if op == "cmp":
        x, y = abs(value(a, n)), abs(value(b, n))
        w = ((x > y) - (x < y), 0, 0)
        return w, w
    if op == "num":                        # 128 bits, the last of them set when any of the rest is
        e, s, m = a
        low = (1 << 64 * n - 128) - 1
        w = e, s, (m & ~low) | (int(m & low != 0) << 64 * n - 128)
        return w, w
    if op in ("expm1", "ln2"):
        mp.PREC[0] = 64 * n + 3000
        x = mp.scaled(a[2], a[0] - 64 * n)
        v = mp.expm1(-x if a[1] else x) if op == "expm1" else mp.log(R(2))
        e, m = v.cut(64 * n)
        w = e, int(v < R(0)), m
        return moved(w, n, -SERIES), moved(w, n, SERIES)
    if op == "root":                       # less than 2 units off
        w, whole = root(a, n)
        return moved(w, n, -1), moved(w, n, 2 - whole)
    x, y = value(a, n), value(b, n)
    if op == "over":                       # less than 3 units off
        w, whole = cut(x / y, n)
        return (w, w) if x == 0 else (moved(w, n, -2), moved(w, n, 3 - whole))
    w, whole = cut({"add": x + y, "sub": x - y, "mul": x * y, "times": x * p / q}[op], n)
    return (w, w) if whole else (moved(w, n, -1), moved(w, n, 1))


def whole_number(g, size):
    """A whole number of at most `size` bits, the first and the last of them set."""
    size = g.randint(1, size)
    return 1 << size - 1 | 1 | g.choice((0, (1 << size) - 1, g.getrandbits(size)))


def placed(g, m, n):
    """A number of n words that begins with the bits of m, whose exponent is even or odd."""
    return g.choice((0, 1, g.randint(-5, 5), g.randint(-2200, 2200))), g.randint(0, 1), m << 64 * n - m.bit_length()


def next_to(g, a, n):
    """a, or the number a unit of its last bit away, or a bit's."""
    e, s, m = a
    m += g.choice((0, 0, 1, -1)) << g.choice((0, 0, 0, g.randint(0, 64 * n - 1)))
    return (e, s, m) if m.bit_length() == 64 * n else a


def quotient(g, n):
    """Two numbers to divide: a product of whole numbers and one of them, or next to that; the same number; any two."""
    how = g.randint(0, 3)
    if how == 0:
        b = placed(g, whole_number(g, 64 * n - 1), n)
        size = 64 * n - (b[2] // (b[2] & -b[2])).bit_length()
        return next_to(g, placed(g, whole_number(g, size) * (b[2] // (b[2] & -b[2])), n), n), b
    if how == 1:
        b = g.choice((0, g.randint(-2200, 2200))), g.randint(0, 1), significand(g, n)
        return next_to(g, b, n), b
    return number(g, n), (g.randint(-2200, 2200), g.randint(0, 1), significand(g, n))


def square(g, n):
    """A number above 0 to take the root of: a square, a number next to one, or any."""
    if g.random() < 0.5:
        e, _, m = next_to(g, placed(g, whole_number(g, 32 * n) ** 2, n), n)
    else:
        e, _, m = g.choice((0, 1, g.randint(-2200, 2200))), 0, significand(g, n)
    return e, 0, m


def rows(g):
    for n in WIDTHS:
        for _ in range(240 // n + 60):
            for op in OPS[:6]:
                a = number(g, n)
                b, p, q = beside(g, a, n) if g.random() < 0.7 else number(g, n), 0, 1
                if op == "times":
                    p = g.choice((0, 1, -1, 2, 42, 100, -7, -g.getrandbits(31), g.getrandbits(62), (1 << 63) - 1, 1 - (1 << 63)))
                    q = g.choice((1, 2, 3, 9, 10, 100, 18250, 365000, 2**31 - 1, g.randint(1, 2**31 - 1)))
                yield op, n, p, q, a, b
        one = 1, 0, 1 << 64 * n - 1
        yield "ln2", n, 0, 1, one, one
        for e in (-2000, -64 * n, -130, -64, -3, -1, 0, 1, 2, 5, 10, 15, 20):
            a = e, g.randint(0, 1), significand(g, n)
            yield "expm1", n, 0, 1, a, a
        for _ in range(6):                 # beside a whole number of ln 2, or halfway between two
            mp.PREC[0] = 64 * n + 200
            v = mp.log(R(2)) * R(2 * g.randint(-2000, 2000) + g.randint(0, 1)) / 2
            if v != R(0):
                e, m = v.cut(64 * n)
                a = e, int(v < R(0)), m
                yield "expm1", n, 0, 1, a, a
    for n in WIDTHS:
        for _ in range(240 // n + 60):
            yield "over", n, 0, 1, *quotient(g, n)
            a = square(g, n)
            yield "root", n, 0, 1, a, a


def packed(a, n):
    e, s, m = a
    return struct.pack("<2q%dQ" % n, e, s, *(m >> 64 * (n - 1 - k) & WORD for k in range(n)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    o = p.parse_args()
    data, count = bytearray(), 0
    for op, n, times, by, a, b in rows(random.Random("vanaspati")):
        least, most = answer(op, n, times, by, a, b)
        data += struct.pack("<4q", OPS.index(op), n, times, by) + b"".join(packed(x, n) for x in (a, b, least, most))
        count += 1
    digest = "%s  %d rows\n" % (hashlib.sha256(data).hexdigest(), count)
    if o.check and open(DIGEST).read() != digest:
        raise SystemExit("scripts/truth/wide_digest.txt is not current: run scripts/truth/wide.py")
    os.makedirs(os.path.dirname(ROWS), exist_ok=True)
    open(ROWS, "wb").write(data)
    if not o.check:
        open(DIGEST, "w").write(digest)
    print("wide rows: %s, %d rows" % ("current" if o.check else "written", count))


if __name__ == "__main__":
    main()
