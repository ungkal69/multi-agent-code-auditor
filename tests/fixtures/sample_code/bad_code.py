"""Intentionally smelly module used by the scanner tests."""

import os  # unused

DEBUG = True


def fetch(items=[]):
    items.append("x")
    try:
        return items
    except:  # noqa: E722
        print("oops")


def deeply_nested(x):
    if x > 0:
        for i in range(x):
            if i % 2 == 0:
                while i < 5:
                    if i == 3:
                        return i
                    i += 1
    return 0


def very_long_function():
    a = 1
    b = 2
    c = 3
    d = 4
    e = 5
    f = 6
    g = 7
    h = 8
    i = 9
    j = 10
    k = 11
    m = 12
    n = 13
    o = 14
    p = 15
    q = 16
    r = 17
    s = 18
    t = 19
    u = 20
    v = 21
    w = 22
    x = 23
    y = 24
    z = 25
    aa = 26
    bb = 27
    cc = 28
    dd = 29
    ee = 30
    ff = 31
    gg = 32
    hh = 33
    ii = 34
    jj = 35
    kk = 36
    ll = 37
    mm = 38
    nn = 39
    oo = 40
    pp = 41
    return sum(
        [
            a, b, c, d, e, f, g, h, i, j, k, m, n, o, p, q, r, s, t, u, v, w,
            x, y, z, aa, bb, cc, dd, ee, ff, gg, hh, ii, jj, kk, ll, mm, nn, oo, pp,
        ]
    )
