"""Rivets: a row is the line where field f = 0 on the skin; dots are placed along it at an even step in metres.
Each rivet is round: a bump for the normal map, a highlight above and a shadow below for colour (as on the PR UH-1). Adds no polygons."""
import numpy as np


def edge(K, ok, r=7):
    """Distance in pixels to the edge of the own UV chart (up to r)."""
    D = np.full(K.shape, float(r)); ys, xs = np.where(ok); y0, y1, x0, x1 = max(ys.min() - r, 0), ys.max() + r + 1, max(xs.min() - r, 0), xs.max() + r + 1
    k = np.pad(K[y0:y1, x0:x1], r, constant_values=-9); H, W = k.shape; c = k[r:H - r, r:W - r]; d = np.full(c.shape, float(r))
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            e = np.hypot(a, b)
            if 0 < e < r: q = k[r + a:H - r + a, r + b:W - r + b] != c; d[q] = np.minimum(d[q], e)
    D[y0:y1, x0:x1] = d; return D


def crossings(F, K, jump):
    o = []
    for ax in (0, 1):
        a, b = (F[:-1], F[1:]) if ax == 0 else (F[:, :-1], F[:, 1:]); ka, kb = (K[:-1], K[1:]) if ax == 0 else (K[:, :-1], K[:, 1:])
        with np.errstate(invalid="ignore"): q = (a * b <= 0) & (a != b) & (ka == kb) & (np.abs(a - b) < jump)
        i, j = np.where(q); t = a[q] / (a[q] - b[q]); o.append(np.stack([j + (t if ax else 0), i + (0 if ax else t)], 1))
    return np.concatenate(o)


def walk(pts, reach=2.1):
    """Crossing points -> ordered lines."""
    g = {}; key = lambda p: (int(p[0] // 2), int(p[1] // 2)); left = np.ones(len(pts), bool); P = pts.tolist()
    for i, p in enumerate(P): g.setdefault(key(p), []).append(i)
    def go(i):
        o = []
        while True:
            x, y = P[i]; a, b = key(P[i]); best, w = -1, reach * reach
            for u in (a - 1, a, a + 1):
                for v in (b - 1, b, b + 1):
                    for j in g.get((u, v), ()):
                        if left[j]:
                            d = (P[j][0] - x) ** 2 + (P[j][1] - y) ** 2
                            if d < w: best, w = j, d
            if best < 0: return o
            left[best] = False; o.append(best); i = best
    for i in range(len(P)):
        if left[i]: left[i] = False; f = go(i); yield pts[go(i)[::-1] + [i] + f]


def place(rows, P3, K, m, bad, k_=1.):
    """rows: (field, where, step m[, jump]) -> centres (u, v) in pixels."""
    out = []; busy = {}
    for f, on, pitch, *j in rows:
        F = np.full(K.shape, np.nan); F[m] = np.where(on, f, np.nan)
        for L in walk(crossings(F, K, j[0] if j else .12)):
            if len(L) < 6: continue
            q = np.round(L).astype(int); X = P3[q[:, 1], q[:, 0]]; X = np.stack([np.convolve(np.pad(X[:, k], 2, mode="edge"), np.ones(5) / 5, "valid") for k in range(3)], 1)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); n = int(round(s[-1] / pitch))
            if n < 2: continue
            for t in (np.arange(n) + .5) * s[-1] / n:
                u, v = np.interp(t, s, L[:, 0]), np.interp(t, s, L[:, 1]); a, b = int(round(u)), int(round(v)); k = K[b, a]
                if k < 0 or bad[b, a]: continue
                c = (int(u // 8), int(v // 8))
                if any((u - p) ** 2 + (v - w) ** 2 < 14 * k_ * k_ and kk == k for x in (-1, 0, 1) for y in (-1, 0, 1) for p, w, kk in busy.get((c[0] + x, c[1] + y), ())): continue
                busy.setdefault(c, []).append((u, v, k)); out.append((u, v))
    return np.array(out)


def draw(C, P3, K, k_=1.):
    """-> bump 0..1, highlight 0..1, shadow 0..1, rivet number (or -1)"""
    r = 1.25 * k_; H, W = K.shape; dome, hi, lo = (np.zeros((H, W)) for _ in range(3)); who = np.full((H, W), -1); q = np.round(C).astype(int); a, b = np.clip(q[:, 0], 2, W - 3), np.clip(q[:, 1], 2, H - 3)
    up = np.stack([P3[b, a + 1, 1] - P3[b, a - 1, 1], P3[b + 1, a, 1] - P3[b - 1, a, 1]], 1); fl = np.stack([P3[b, a + 1, 2] - P3[b, a - 1, 2], P3[b + 1, a, 2] - P3[b - 1, a, 2]], 1)
    weak = np.linalg.norm(up, axis=1) < .35 * np.linalg.norm(fl, axis=1); up[weak] = fl[weak]; up /= np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]      # on horizontal areas light comes from the front
    for i in range(-6, 7):
        for j in range(-6, 7):
            x, y = q[:, 0] + i, q[:, 1] + j; ok = (x >= 0) & (x < W) & (y >= 0) & (y < H); ok[ok] = K[y[ok], x[ok]] == K[b[ok], a[ok]]; x, y = x[ok], y[ok]; d = np.stack([x, y], 1) - C[ok]; e = np.hypot(*d.T)
            np.maximum.at(dome, (y, x), np.clip(1.25 - (e / r) ** 2 * .62, 0, 1)); g = lambda o, s: np.exp(-(np.hypot(*(d - up[ok] * o).T) / s) ** 2)
            np.maximum.at(hi, (y, x), g(.45 * k_, .95 * k_)); np.maximum.at(lo, (y, x), g(-1.25 * k_, 1.15 * k_)); n = e < 1.6 * k_; who[y[n], x[n]] = np.where(ok)[0][n]
    return dome, hi, lo, who
