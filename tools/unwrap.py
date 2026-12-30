"""Low-stretch UV. The barrel is cut like a cardboard box (sides, bottom, bonnet top, rear top, as on gb_the_lynx), then every badly
stretched chart is flattened with as-rigid-as-possible iterations: a metre along the skin equals a metre across it."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from meshlib import norm, corner, Charts, warp
import model as M

AL = (-46., 54.)                           # section angles where the barrel is cut: below - bottom, above - top. Behind the canopy the top starts at M.CUT: there the fairing of the rotor mast rises out of the side
TB, TT, TK, TC = (float(np.interp(a, M._al, M._sv) / M._sv[-1] / 2) for a in (*AL, M.CUT, -63)); T0 = float(np.interp(0., M._al, M._sv) / M._sv[-1] / 2)
ZC, ZN, ZK, ZD, ZT = 3.69, 3.27, -2.66, -3.85, 1.3   # the nose in front of ZN is cut off and opens like a flower, its petals start at ZC; the stern behind ZK is a flower too, its petals start at ZD; the front petals of the sheets start at ZF; the canopy opening separates the bonnet from the rear top
CN = (-46, 0, 54)          # section angles of the slits of the round ends, 8 petals with -90 and 90
ZF = dict(L=1.64, R=1.64, B=1.64, TF=2.85); CF = dict(L=(27,), R=(27,), B=(-63,), TF=())          # front petals; the sides have one slit: the louvred panel and the vent lie below it
PARTS = dict(boom=(.5,), fin=(.5,), stabL=(.5,), gond=(.32, .68), earL=(.25, .75), exh=(.5,), tgear=(.5,))          # closed shapes cut along their length into flat sides
PET = dict(boom=((M.BOOMX[0] - M.BOOM[2][0]) / M.BOOMX[1], (.25, .5, .75)), earL=(.33 / .875, (.125, .25, .375, .5, .625, .75, .875)))          # ends that narrow open into petals too: from which length fraction, slits around the section

_w = np.cumsum([0] + [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(M.TYRE, M.TYRE[1:])]); WL, WS = float(_w[-1]), (float(_w[3] / _w[-1]), float(_w[6] / _w[-1]))          # wheel: outer disc, tread, inner disc


FRONT = 20          # numbers of the front petals start here


def petal(t, cuts):
    """Number of the petal, the same for the mesh and for the reference layout. t - old UV fraction around the section."""
    q = np.minimum(t, 1 - t); return 1 + 2 * np.searchsorted(np.interp(cuts, M._al, M._sv) / M._sv[-1] / 2, q) + (t < .5)


def piece(st):
    """Piece of the barrel for face centres: N nose, S stern, L, R sides, B bottom, C the flat underside of the nose with its cheeks, TF bonnet, TR rear top. And the petal: 0 - main sheet."""
    t = np.minimum(st[:, 1], 1 - st[:, 1]); sg = np.sign(M.ub(1.) - M.ub(0.)); ahead = lambda z: (st[:, 0] - M.ub(z)) * sg > 0
    n = np.where(t < TB, "B", np.where(t > np.where(ahead(M.FRAME), TT, TK), np.where(ahead(ZT), "TF", "TR"), np.where(st[:, 1] < .5, "L", "R"))); n = np.where((t < TC) & ahead(M.GS), "C", n); n = np.where(ahead(ZN), "N", np.where(ahead(ZK), n, "S"))
    e = np.where((n == "N") & ~ahead(ZC) | (n == "S") & ahead(ZD), petal(st[:, 1], CN), 0)
    for p, z in ZF.items(): e = np.where((n == p) & ahead(z), FRONT + petal(st[:, 1], CF[p]), e)
    return n, e


def tail(name, st):
    """Petal number for the narrowing end of a closed part."""
    if name not in PET: return np.zeros(len(st), int)
    s, c = PET[name]; return np.where(st[:, 0] > s, 1 + np.searchsorted(c, st[:, 1]), 0)


def split(m):
    """Cut the groups into pieces, each with its own chart name@piece. Shading across the cuts stays smooth."""
    out = []
    for g in m.g:
        if g[3] not in ("body", "wheel", *PARTS): out.append(g); continue
        P, ST, F = g[0], np.asarray(g[1], float), g[2]; k, pt = piece(ST[F].mean(1)) if g[3] == "body" else (np.searchsorted(PARTS.get(g[3], WS), ST[F][..., int(g[3] != "wheel")].mean(1)).astype(str), tail(g[3], ST[F].mean(1))); names = np.unique(k)
        mm = lambda p: np.round(np.asarray(p, np.float32).astype(float) * 2000).astype(int)          # both sides through float32: a point on the edge of rounding must get one key
        V, _ = corner(P, ST, F, 0, g[6]); q = mm(V[:, :3]); d = {}
        for a, n in zip(map(tuple, q), V[:, 3:6]): d.setdefault(a, []).append(n)
        own = {}
        for n in names:
            for e in np.unique(pt[k == n]):
                for a in set(map(tuple, mm(P[np.unique(F[(k == n) & (pt == e)])]))): own[a] = own.get(a, 0) + 1
        sm = np.full((len(P), 3), np.nan) if g[7] is None else np.array(g[7], float).copy()
        for i, a in enumerate(map(tuple, mm(P))):
            if np.isnan(sm[i, 0]) and own.get(a, 0) > 1:
                n = np.array(d[a]); r = norm(n.mean(0))
                if (n @ r).min() > .995: sm[i] = r
        for n in names:
            f = F[k == n]; e = np.repeat(pt[k == n][:, None], 3, 1)          # vertices on a slit belong to both petals; a petal is told apart by a shift of its old UV
            if g[3] == "body" and n in ZF: e = np.where(P[f][..., 2] > ZF[n] + 1e-4, FRONT + petal(ST[f][..., 1].mean(1), CF[n])[:, None], 0)          # a face may cross the line where the petals hang on the main sheet: every corner goes to its own side of it. A whole face sent to one side takes its far corner off the sheet, and the picture tears into wedges at the corners of the hood windows
            q, j = np.unique(np.stack([f.reshape(-1), e.reshape(-1)], 1), axis=0, return_inverse=True); u = q[:, 0]; st = ST[u].copy()
            if g[3] == "body" and n in ("B", "C"): st[:, 1] = np.where(st[:, 1] < .5, st[:, 1] + .5, st[:, 1] - .5)          # the bottom is one piece, without a seam on the axis
            out.append([P[u], st + np.stack([0 * u, 2 * q[:, 1]], 1), j.reshape(-1, 3), g[3] + "@" + str(n), g[4], g[5], g[6], sm[u]])
    m.g = out


def surface(z, a, rear=False):
    """Barrel surface: a = -90..90 left side from the bottom up, 90..270 right side from the top down. rear - with the fairing of the rotor mast, otherwise the bare hull."""
    a = np.where(a < -90, a + 360, a); l = a <= 90; q = np.where(l, a, 180 - a); G = np.array([np.where(l[:, None], M.ring(x, q, -1, rear), M.ring(x, q, 1, rear)) for x in z]); t = np.interp(q, M._al, M._sv) / M._sv[-1] / 2; return G, np.where(l, t, 1 - t)


def strip(P):
    """Straight layout: every section is a straight line across; sections slide along themselves so that shear is the smallest."""
    v = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); g = np.gradient(P, axis=1); w = np.linalg.norm(g, axis=2); T = g / np.maximum(w, 1e-9)[..., None]; w = (w[1:] + w[:-1]) / 2 + 1e-9
    d = np.diff(P, axis=0); t = (d * (T[1:] + T[:-1]) / 2).sum(2); c = ((t - np.diff(v, axis=0)) * w).sum(1) / w.sum(1); u = (np.sqrt(np.maximum((d ** 2).sum(2) - t ** 2, 1e-12)) * w).sum(1) / w.sum(1); z = np.zeros(1)
    return np.stack([np.repeat(np.concatenate([z, np.cumsum(u)])[:, None], P.shape[1], 1), v + np.concatenate([z, np.cumsum(c)])[:, None]], 2)


ARC = dict(L=(AL[0], AL[1]), R=(180 - AL[1], 180 - AL[0]), B=(-90 - (90 + AL[0]), AL[0]), C=(-117, -63), TF=(AL[1], 180 - AL[1]), TR=(M.CUT, 180 - M.CUT))


def slits(n, cuts):
    """Edges of the petals of a piece along the section, in the angles of surface()."""
    lo, hi = ARC.get(n, (-90, 270)); return sorted({lo, hi} | {a for c in (*cuts, -90, 90) for a in (c, 180 - c, -180 - c) if lo < a < hi})


def reference(n):
    """Barrel piece laid flat like a cardboard box -> P, ST, F, U. A straight main sheet with straight stern petals; the nose opens like a flower with the tip in the centre."""
    out = []; tri = lambda h, w: (lambda i: np.concatenate([np.stack([i, i + w, i + w + 1], 1), np.stack([i, i + w + 1, i + 1], 1)]))((np.arange(h - 1)[:, None] * w + np.arange(w - 1)).reshape(-1))
    def patch(z, a, e=0, at=None, to=1):
        P, t = surface(z, a, n == "TR"); U = strip(P) * [to, 1]; U = U if at is None else U - U[0, :1] + at
        if n in ("B", "C"): t = np.where(t < .5, t + .5, t - .5)
        b = sum(len(q[0]) for q in out); out.append((P.reshape(-1, 3), np.stack([np.repeat(M.ub(z), len(a)), np.tile(t, len(z)) + 2 * e], 1), tri(len(z), len(a)) + b, U.reshape(-1, 2))); return U
    side = lambda a, c: int(petal(surface(np.array([ZK]), np.array([a]))[1], c)[0])
    if n in "NS":          # a round end: an uncut disc in the middle, wide petals around it
        z0, z1, zc = (ZN, ZC, np.concatenate([np.linspace(ZC, 3.86, 9), [3.88, 3.895]])) if n == "N" else (ZK, ZD, np.linspace(ZD, -4.27, 9)); E = slits(n, CN); K = 8; A = np.concatenate([np.linspace(a, b, K + 1)[:-1] for a, b in zip(E, E[1:])] + [[270.]]); w = len(A) - 1
        patch(zc, A); key = [(1, i, j % w, 0) for i in range(len(zc)) for j in range(w + 1)]; zp = np.linspace(z0, z1, 9)
        for k, (a, b) in enumerate(zip(E, E[1:])): patch(zp, np.linspace(a, b, K + 1), side((a + b) / 2, CN)); key += [(1, 0, (k * K + j) % w, 0) if i == 8 else (2, i, k * K + j, k) for i in range(9) for j in range(K + 1)]
        P, st, F = (np.concatenate([q[k] for q in out]) for k in range(3)); key = np.array(key); _, u, j = np.unique(key, axis=0, return_index=True, return_inverse=True); j = j.reshape(-1); Q = P[u]
        zs = np.linspace(3.899 if n == "N" else -4.27, z0, 300); G = surface(zs, A)[0]; o = G[0].mean(0)[:2]; r = np.concatenate([np.zeros((1, w + 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]) + np.linalg.norm(G[0, :, :2] - o, axis=1)          # distance from the centre along the skin
        sg = 1 if n == "N" else -1; s = np.array([np.interp(sg * -q[2], sg * -zs, r[:, c]) for q, c in zip(Q, key[u][:, 2] % (w + 1))]); return P, st, F, arap(Q, norm(Q[:, :2] - o + 1e-9) * s[:, None], j[F], 300)[j]
    if n == "C":          # the flat underside of the nose, bent down along the cheeks; behind GF only a leg on each side of the glass is left of it
        z = np.array(sorted({*np.linspace(M.GF, ZN, 18).round(4), *np.linspace(M.GS, M.GF, 4).round(4), *(q for q in M.STAT[0] if M.GS <= q <= ZN)}, reverse=True)); A = np.linspace(*ARC[n], 25); patch(z, A); P, st, F, U = (q[0] for q in zip(*out)); w = len(A); i, j = F.min(1) // w, F.min(1) % w; F = F[(z[i] <= M.GF) <= ((A[j] < -108.01) | (A[j] > -72.01))]; u, k = np.unique(F, return_inverse=True); return P[u], st[u], k.reshape(-1, 3), arap(P[u], U[u], k.reshape(-1, 3), 200)
    lo, hi = ARC[n]; D = slits(n, CF.get(n, ())); A = np.unique(np.round(np.concatenate([np.linspace(a, b, 25) for a, b in zip(D, D[1:])]), 6)); U = patch({"TF": np.linspace(ZF["TF"], 1.6, 24), "TR": np.linspace(M.FRAME, ZK, 30)}.get(n, np.linspace(ZF.get(n, ZN), ZK, 40)), A); at = lambda i, a: U[i, int(abs(A - a).argmin())]
    if n in ZF:
        for a, b in zip(D, D[1:]): patch(np.linspace(ZF[n], M.GS, 7) if n == "B" and a >= -117 and b <= -63 else np.linspace(ZF[n], ZN, 14), np.linspace(a, b, 13), FRONT + side((a + b) / 2, CF[n]), at(0, a), -1)
    return tuple(np.concatenate([q[k] for q in out]) for k in range(4))


def wheel(k):
    """Wheel piece: the tread is a straight strip, the discs are laid out as circles."""
    a, b = [(0., WS[0]), WS, (WS[1], 1.)][k]; q = np.linspace(a, b, 13); t = np.linspace(0, 1, 49); s, t = (x.reshape(-1) for x in np.meshgrid(q, t, indexing="ij")); i = (np.arange(12)[:, None] * 49 + np.arange(48)).reshape(-1); F = np.concatenate([np.stack([i, i + 49, i + 50], 1), np.stack([i, i + 50, i + 1], 1)])
    l = np.interp(s, _w / WL, [y for _, y in M.TYRE]); o = 2 * np.pi * t; P = np.stack([np.interp(s, _w / WL, [x for x, _ in M.TYRE]), l * np.sin(o), l * np.cos(o)], 1); e = (s if k == 0 else 1 - s) * WL
    return P, np.stack([s, t], 1), F, np.stack([s * WL, t * 2 * np.pi * .34], 1) if k == 1 else np.stack([e * np.cos(o), e * np.sin(o) * (1 - k)], 1)


def jac(P, U):
    """Singular values of the map surface -> UV per triangle and triangle areas."""
    a, b = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; n = np.cross(a, b); ar = np.linalg.norm(n, axis=1) / 2; x = norm(a); y = np.cross(norm(n), x)
    L = np.stack([np.stack([(a * x).sum(1), (b * x).sum(1)], 1), np.stack([(a * y).sum(1), (b * y).sum(1)], 1)], 1); ok = ar > 1e-8
    J = np.zeros((len(P), 2, 2)); J[ok] = np.swapaxes(U[ok, 1:] - U[ok, :1], 1, 2) @ np.linalg.inv(L[ok]); s = np.linalg.svd(J, compute_uv=False); return s[:, 0], s[:, 1], ar, J


def bad(P, U):
    """Share of the area stretched more than 1.3 times one way."""
    a, b, ar, _ = jac(P, U); return float(ar[a > 1.3 * np.maximum(b, 1e-9)].sum() / max(ar.sum(), 1e-9))


def arap(P, U, F, it=80):
    """Flatten: local best rotations + global least squares. U is the starting layout in metres."""
    sg = np.sign(np.linalg.det(jac(P[F], U[F])[3])); sg = 1 if sg.sum() >= 0 else -1; U = U * [1, sg]; n = len(P); T = P[F]
    a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; nn = np.cross(a, b); x = norm(a); y = np.cross(norm(nn), x); X = np.stack([np.zeros((len(F), 2)), np.stack([(a * x).sum(1), 0 * a[:, 0]], 1), np.stack([(b * x).sum(1), (b * y).sum(1)], 1)], 1)
    W = np.zeros((len(F), 3))
    for k in range(3):
        p, q = X[:, (k + 1) % 3] - X[:, k], X[:, (k + 2) % 3] - X[:, k]; W[:, k] = np.clip((p * q).sum(1) / np.maximum(abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]), 1e-9), .02, 20) / 2
    L = np.zeros((n, n))
    for k in range(3):
        i, j = F[:, (k + 1) % 3], F[:, (k + 2) % 3]; np.add.at(L, (i, j), -W[:, k]); np.add.at(L, (j, i), -W[:, k]); np.add.at(L, (i, i), W[:, k]); np.add.at(L, (j, j), W[:, k])
    inv = np.linalg.inv(L + np.eye(n) * 1e-7 * np.trace(L) / n)
    for _ in range(it):
        C = np.zeros((len(F), 2, 2))
        for k in range(3): i, j = (k + 1) % 3, (k + 2) % 3; C += W[:, k, None, None] * np.einsum("ij,ik->ijk", U[F[:, i]] - U[F[:, j]], X[:, i] - X[:, j])
        u, _, v = np.linalg.svd(C); d = np.linalg.det(u @ v); u[:, :, 1] *= d[:, None]; R = u @ v; B = np.zeros((n, 2))
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3; e = W[:, k, None] * np.einsum("ijk,ik->ij", R, X[:, i] - X[:, j]); np.add.at(B, F[:, i], e); np.add.at(B, F[:, j], -e)
        U = inv @ B
    return U * [1, sg]


def upright(U, st, f):
    """Turn the piece so that its cross lines stand straight on the texture."""
    D = np.linalg.inv(np.stack([st[f[:, 1]] - st[f[:, 0]], st[f[:, 2]] - st[f[:, 0]]], 2)); J = np.stack([U[f[:, 1]] - U[f[:, 0]], U[f[:, 2]] - U[f[:, 0]]], 2); d = np.einsum("fij,fjk->fik", J, D)[..., 1]; w = abs(np.linalg.det(J)); x, y = (d * w[:, None]).sum(0); a = np.pi / 2 - np.arctan2(y, x)
    return U @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


class Warp:
    """Map old chart fractions -> new fractions through reference triangles."""
    def __init__(self, ST, F, U): self.a, self.b = ST[F], U[F]; self.d = np.linalg.inv(np.stack([self.a[:, 1] - self.a[:, 0], self.a[:, 2] - self.a[:, 0]], 2))
    def __call__(self, st):
        return warp(np.asarray(st, float).reshape(-1, 2), self.a[:, 0], self.d, self.b).reshape(np.shape(st))


def wmed(v, w):
    i = np.argsort(v); return float(v[i][np.searchsorted(np.cumsum(w[i]), w.sum() / 2)])


def parts(F):
    """Number of pieces that do not touch each other."""
    l = np.arange(F.max() + 1)
    while True:
        k = l.copy(); np.minimum.at(k, F.reshape(-1), np.repeat(l[F].min(1), 3))
        if (k == l).all(): return len(set(l[F[:, 0]].tolist()))
        l = k


def flat(a):
    """One chart: (name, record, groups of its closest LOD, UV of all LODs) -> name, new record, stretched share before and after."""
    n, q, G, every = a; q = dict(q); P = np.concatenate([g[0][g[2]] for g in G]); S = np.concatenate([np.asarray(g[1], float)[g[2]] for g in G]); size = np.array([q["w"], q["h"]]); one = Charts(); one.d[n] = q; ready = n.startswith(("body@", "wheel@"))
    old = bad(P, one.bend(n, S) * size); keep = dict(q)
    if ready: q.pop("bend", None); p, st, f, U = reference(n[5:]) if n[0] == "b" else wheel(int(n[6:]))
    else:
        if old < .10 and "@" not in n: return n, q, old, old
        q.pop("bend", None)
        # step 1: true proportions of the rectangle
        _, _, ar, J = jac(P, S); ok = (abs(np.linalg.det(J)) > 1e-9) & (ar > 1e-8)
        if not ok.any(): return n, keep, old, old
        D = np.linalg.norm(np.linalg.inv(J[ok]), axis=1); T = [np.array([wmed(D[:, k], ar[ok]) for k in (0, 1)]), np.average(D, axis=0, weights=ar[ok])]
        T = [(bad(P, S * t), t) for t in T if max(t) < 2.5 * max(keep["w"], keep["h"])]; plain, size = min(T, key=lambda t: t[0], default=(9, size))
        if plain > .95 * old: q, size, plain = dict(keep), np.array([keep["w"], keep["h"]]), old
        else: q["w"], q["h"] = np.maximum(size, .02)
        if plain < .10 or plain < .40 and jac(P, S)[2].sum() < 2 and "@" not in n: return n, q, old, plain          # small parts stay plain rectangles
        # step 2: flatten the largest group
        g = max(G, key=lambda g: jac(g[0][g[2]], np.asarray(g[1], float)[g[2]])[2].sum()); p, st, f = g[0], np.asarray(g[1], float), g[2]
        weld = lambda st: (lambda r: (r[1], r[2].reshape(-1)))(np.unique(np.round(st, 5), axis=0, return_index=True, return_inverse=True)); x = p[f][..., 0].mean(1); i, j = weld(st)
        if np.linalg.norm(p[i][j] - p, axis=1).max() > 1e-3 and (x > 0).any() and (x < 0).any():          # both sides share the chart: flatten one
            f = f[x < 0]; u, k = np.unique(f, return_inverse=True); p, st, f = p[u], st[u], k.reshape(-1, 3); i, j = weld(st)
        if np.linalg.norm(p[i][j] - p, axis=1).max() > 1e-3: return n, q, old, plain
        p, st, f = p[i], st[i], j[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; e1, e2 = st[f[:, 1]] - st[f[:, 0]], st[f[:, 2]] - st[f[:, 0]]; e = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; f = f[abs(e) > 1e-9]; e = e[abs(e) > 1e-9]
        if len(f) < 2 or len(p) > 900 or min((e > 0).mean(), (e < 0).mean()) > 0: return n, q, old, plain
    if not ready:
        k = np.arange(len(p)); z = PET.get(n.split("@")[0])
        if z:          # the petals hang on the main sheet: vertices at their root are common
            own = np.where(st[:, 0] > z[0] + 1e-3, st[:, 1] // 2, 0); _, a, k = np.unique(np.round(np.stack([st[:, 0], st[:, 1] % 2, own], 1), 4), axis=0, return_index=True, return_inverse=True); k = k.reshape(-1); U = arap(p[a], (st % [9, 2])[a] * size, k[f], 200)[k]
        elif parts(f) > 1: return n, q, old, plain          # pieces that do not touch have no place to each other: flattened together they all land in the middle, on top of one another
        else: U = arap(p, st * size, f, 50)
        dt = np.linalg.det(jac(p[f], U[f])[3]); new = Warp(st, f, U)
    if not ready and (min((dt > 0).mean(), (dt < 0).mean()) > .01 or bad(P, new(S)) > .9 * bad(P, S * size)): return n, q, old, plain
    U = upright(U, st, f); a = Warp(st, f, U)(every); lo, hi = a.min(0), a.max(0); hi = np.maximum(hi, lo + 1e-3); q.pop("bend", None); q["w"], q["h"] = np.maximum(hi - lo, .02); q["warp"] = Warp(st, f, (U - lo) / (hi - lo)); return n, q, old, bad(P, q["warp"](S) * [q["w"], q["h"]])


def fit(c, levels):
    """New size and shape for every chart, measured on the closest LOD that uses it."""
    best = {}
    for m, l in levels:
        for g in m.g:
            if g[3] in c.d and len(g[2]): best.setdefault(g[3], {}).setdefault(l, []).append(g)
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(flat, sorted(((n, c.d[n], by[min(by)], np.unique(np.concatenate([np.asarray(g[1], float)[np.unique(g[2])] for G in by.values() for g in G]).round(6), axis=0)) for n, by in best.items()), key=lambda a: -sum(len(g[0]) for g in a[2]))))
    for n, q, *_ in R: c.d[n] = q
    return [(n, a, b) for n, _, a, b in R]


def rechart(c, d):
    """Cut and flatten everything. d - LOD lists by name as in bake.meshes. All LODs and the wreck share the same pieces."""
    L = [m for k in ("out", "wreck", "ins") for m in d[k]]; [split(m) for m in L]
    for n in sorted({g[3] for m in L for g in m.g if "@" in g[3]}): c.d[n] = dict(c.d[n.split("@")[0]])
    for n in ("body", "wheel", *PARTS): c.d.pop(n, None)
    lv = [(m, i + 100 * (k == "wreck")) for k in ("out", "main", "tail", "wreck", "mainb", "tailb") for i, m in enumerate(d[k])] + [(m, 0) for m in d["ins"]]; return fit(c, lv)          # the crumpled wreck is measured last
