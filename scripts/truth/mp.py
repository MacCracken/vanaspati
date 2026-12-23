"""Exact arithmetic for the truth rows: real numbers of a chosen precision on the system's MPFR, through ctypes.

Nothing here reads the Rust crate or the Cyrius port. A literal is given as a string or an int and is taken as the
decimal it spells; a Python float is taken as the binary number it is.
"""
import ctypes
import ctypes.util
import struct

_lib = ctypes.CDLL(ctypes.util.find_library("mpfr") or "libmpfr.so.6")


class _mpfr(ctypes.Structure):
    _fields_ = [("prec", ctypes.c_long), ("sign", ctypes.c_int), ("exp", ctypes.c_long), ("d", ctypes.c_void_p)]


_P = ctypes.POINTER(_mpfr)
RNDN, RNDZ, RNDU, RNDD = 0, 1, 2, 3


def _sig(name, res, *args):
    f = getattr(_lib, name)
    f.restype, f.argtypes = res, list(args)
    return f


_init2 = _sig("mpfr_init2", None, _P, ctypes.c_long)
_clear = _sig("mpfr_clear", None, _P)
_set = _sig("mpfr_set", ctypes.c_int, _P, _P, ctypes.c_int)
_set_d = _sig("mpfr_set_d", ctypes.c_int, _P, ctypes.c_double, ctypes.c_int)
_set_str = _sig("mpfr_set_str", ctypes.c_int, _P, ctypes.c_char_p, ctypes.c_int, ctypes.c_int)
_get_d = _sig("mpfr_get_d", ctypes.c_double, _P, ctypes.c_int)
_cmp = _sig("mpfr_cmp3", ctypes.c_int, _P, _P, ctypes.c_int)
_mul_2si = _sig("mpfr_mul_2si", ctypes.c_int, _P, _P, ctypes.c_long, ctypes.c_int)
_nan_p = _sig("mpfr_nan_p", ctypes.c_int, _P)
_get_str = _sig("mpfr_get_str", ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_long), ctypes.c_int,
                ctypes.c_size_t, _P, ctypes.c_int)
_free_str = _sig("mpfr_free_str", None, ctypes.c_void_p)
_pi = _sig("mpfr_const_pi", ctypes.c_int, _P, ctypes.c_int)
_two = {
    n: _sig("mpfr_" + n, ctypes.c_int, _P, _P, _P, ctypes.c_int)
    for n in ("add", "sub", "mul", "div", "pow", "atan2")
}
_one = {
    n: _sig("mpfr_" + n, ctypes.c_int, _P, _P, ctypes.c_int)
    for n in ("sqrt", "exp", "expm1", "log", "log1p", "sin", "cos", "tan", "acos", "neg")
}

# MPFR's exponents reach as far as they can: a step of a formula overflows only past 2^(2^62), not past 2^(2^30).
for _end in ("min", "max"):
    if _sig("mpfr_set_e" + _end, ctypes.c_int, ctypes.c_long)(_sig("mpfr_get_e%s_%s" % (_end, _end), ctypes.c_long)()):
        raise RuntimeError("MPFR refuses its own exponent range")

PREC = [500]  # the working precision in bits; gen.py's answer() works at two


class R:
    """A real number at the working precision, or an infinity or NaN with IEEE 754's rules."""

    __slots__ = ("m",)

    def __init__(self, x=0):
        self.m = _mpfr()
        _init2(self.m, PREC[0])
        if isinstance(x, R):
            _set(self.m, x.m, RNDN)
        elif isinstance(x, float):
            _set_d(self.m, x, RNDN)
        elif isinstance(x, (int, str)):
            if _set_str(self.m, str(x).encode(), 10, RNDN):
                raise ValueError(x)
        else:
            raise TypeError(type(x))

    def __del__(self):
        _clear(self.m)

    def _bin(self, name, a, b):
        r = R()
        a, b = (v if isinstance(v, R) else R(v) for v in (a, b))
        _two[name](r.m, a.m, b.m, RNDN)
        return r

    def __add__(self, o): return self._bin("add", self, o)
    def __radd__(self, o): return self._bin("add", o, self)
    def __sub__(self, o): return self._bin("sub", self, o)
    def __rsub__(self, o): return self._bin("sub", o, self)
    def __mul__(self, o): return self._bin("mul", self, o)
    def __rmul__(self, o): return self._bin("mul", o, self)
    def __truediv__(self, o): return self._bin("div", self, o)
    def __rtruediv__(self, o): return self._bin("div", o, self)
    def __pow__(self, o): return self._bin("pow", self, o)

    def __neg__(self):
        r = R()
        _one["neg"](r.m, self.m, RNDN)
        return r

    def _c(self, o):
        o = o if isinstance(o, R) else R(o)
        if _nan_p(self.m) or _nan_p(o.m):
            return None
        return _cmp(self.m, o.m, 1)

    def __lt__(self, o): c = self._c(o); return c is not None and c < 0
    def __le__(self, o): c = self._c(o); return c is not None and c <= 0
    def __gt__(self, o): c = self._c(o); return c is not None and c > 0
    def __ge__(self, o): c = self._c(o); return c is not None and c >= 0
    def __eq__(self, o): c = self._c(o); return c is not None and c == 0
    __hash__ = None

    def isnan(self): return bool(_nan_p(self.m))
    def near(self): return _get_d(self.m, RNDN)

    def cut(self, n):
        """(e, m) of a finite number that is not 0: its size cut to n bits, m * 2^(e - n) with m's top bit set."""
        e = ctypes.c_long()
        p = _get_str(None, ctypes.byref(e), 2, n, self.m, RNDZ)
        digits = ctypes.string_at(p).decode().lstrip("-")
        _free_str(p)
        return e.value, int(digits, 2)

    def __repr__(self): return "R(%r)" % self.near()


def _fn(name):
    def f(x):
        x = x if isinstance(x, R) else R(x)
        r = R()
        _one[name](r.m, x.m, RNDN)
        return r
    f.__name__ = name
    return f


sqrt, exp, expm1, log, log1p, sin, cos, tan, acos = map(
    _fn, ("sqrt", "exp", "expm1", "log", "log1p", "sin", "cos", "tan", "acos"))


def scaled(m, e):
    """m * 2^e, for whole m and e."""
    r = R(m)
    _mul_2si(r.m, r.m, e, RNDN)
    return r


def pi():
    r = R()
    _pi(r.m, RNDN)
    return r


def bits(x):
    """An f64's bits as a signed 64-bit integer; +0 for -0 and one NaN for all."""
    if x != x:
        return 0x7FF8000000000000
    if x == 0:
        return 0
    return struct.unpack("<q", struct.pack("<d", x))[0]


def bits_raw(x):
    """An f64's bits as they are."""
    return struct.unpack("<q", struct.pack("<d", x))[0]


def from_bits(n):
    return struct.unpack("<d", struct.pack("<q", n if n < 1 << 63 else n - (1 << 64)))[0]


CUT = 4300  # bits: any sum of a few products of two f64s fits; every working precision is at least 300 more


def enclose(v):
    """The f64s next below and above v, and the nearest: equal when v is an f64. v is first cut to CUT bits, so that a
    value that is an f64, or halfway between two, in exact arithmetic is seen as that."""
    t = _mpfr()
    _init2(t, CUT)
    _set(t, v.m, RNDN)
    out = _get_d(t, RNDD), _get_d(t, RNDU), _get_d(t, RNDN)
    _clear(t)
    return out
