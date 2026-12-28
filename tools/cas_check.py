"""Clearances and pictures of the CAS versions from the finished files. python3 mil_the_mi4/tools/cas_check.py. Not an in-game view."""
import re, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from bf2map import staticmesh as S, dds
import cas, conf, model as M, preview as PV
from bake import OFF
from show import view

W = zipfile.ZipFile(PV.CZ + "objects_weapons_client.zip"); LOW = {n.lower(): n for n in W.namelist()}; L = "weapons/armament/"
STOCK = {cas.POD: L + "launchers/ru_ub32_57mm/meshes/ru_ub32_57mm.bundledmesh", cas.MIS: L + "missiles/gazelle_at3_wire/meshes/gazelle_at3_dummy.bundledmesh"}
TEX = {cas.POD: L + "launchers/ru_ub32_57mm/textures/ru_ub32_57mm_c.dds", cas.MIS: L + "missiles/gazelle_at3_wire/textures/at3_missile_c.dds"}
bad = []


def items(k):
    """Pods or missiles as written in the .tweak, in vehicle coordinates."""
    d = cas.OUT / (k if k == cas.AF else ""); f = d / f"{k}.tweak" if k == cas.AT else d / f"{k}_armament/{k}_armament.tweak"; n = cas.MIS if k == cas.AT else cas.POD
    p = np.array([list(map(float, q.split("/"))) for q in re.findall(rf"addTemplate {n}\s+ObjectTemplate.setPosition (\S+)", f.read_text())]); return n, p + (cas.SEAT if k == cas.AT else 0)


def rack(k, l): d = cas.OUT / (k if k == cas.AF else ""); return [("rack", *q[1:]) for q in PV.soup(PV.load(d / f"{k}_racks/meshes/{k}_racks.bundledmesh"), 0, l)]


def stock(n, l, at): m = SM[n]; return [(n, *q[1:]) for q in PV.soup(m, 0, min(l, len(m.geoms[0]) - 1), at=at)]


def setup():
    global SC, SM, TX
    SC = PV.scene(); SM = {n: S.parse(W.read(LOW[p]), bundled=True) for n, p in STOCK.items()}; TX = dict(SC[3]); X = cas.OUT / f"textures/{cas.A}_racks"
    for n, p in TEX.items(): f = cas.ROOT / "work/castex" / p.split("/")[-1]; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(W.read(LOW[p])) if not f.exists() else None; TX[n] = (dds.read(f).astype(float), None)
    TX["rack"] = (dds.read(f"{X}_c.dds").astype(float), dds.read(f"{X}_b.dds").astype(float))


def whole(k, l=0, inside=False):
    b, r, t, _, g = SC; n, p = items(k); s = PV.soup(b, 0 if inside else 1, 0 if inside else l, OFF) + (PV.soup(r, 0, min(l, 3), at=M.HUB) + PV.soup(t, 0, min(l, 2), at=M.TAIL) if not inside else []) + rack(k, min(l, 2)) + sum((stock(n, l, q) for q in p), [])
    return s + (g if l < 2 else [])


def cloud(s, step=.03):
    P = np.concatenate([q[1] for q in s]); a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; n = np.minimum(np.ceil(a / step ** 2 * 2).astype(int) + 3, 4000); T = np.repeat(P, n, 0); w = np.random.default_rng(0).dirichlet((1, 1, 1), len(T)); return np.concatenate([np.einsum("ij,ijk->ik", w, T), P.reshape(-1, 3)])


def gap(a, b, R=.6, C=.05):
    """Smallest distance between two clouds, R at most. Coarse cells first, then exact distances only for the closest cells."""
    a = a[((a > b.min(0) - R) & (a < b.max(0) + R)).all(1)]
    if not len(a): return R
    b = b[((b > a.min(0) - R) & (b < a.max(0) + R)).all(1)]
    if not len(b): return R
    ca, ia = np.unique(np.floor(a / C).astype(int), axis=0, return_inverse=True); cb, ib = np.unique(np.floor(b / C).astype(int), axis=0, return_inverse=True); ia, ib = ia.reshape(-1), ib.reshape(-1); fa, fb = ca.astype(np.float32), cb.astype(np.float32)
    D = np.concatenate([np.sqrt(((q[:, None] - fb[None]) ** 2).sum(2)) for q in np.array_split(fa, len(fa) // 500 + 1)]) * C; lim = D.min() + 2 * 1.7321 * C; pa, pb = np.where(D <= lim); best = R
    A = a[np.isin(ia, np.unique(pa))].astype(np.float32); B = b[np.isin(ib, np.unique(pb))].astype(np.float32)
    for q in np.array_split(A, len(A) // 500 + 1): best = min(best, float(np.sqrt(((q[:, None] - B[None]) ** 2).sum(2).min())))
    return best


def clear():
    b, r, t = SC[:3]; hull = cloud(PV.soup(b, 1, 0, OFF)); rot = np.concatenate([q[1] for q in PV.soup(r, 0, 0, at=M.HUB)]).reshape(-1, 3); ground = hull[:, 1].min()
    for k in (cas.S5, cas.AT, cas.AF):
        n, p = items(k); one = cloud(stock(n, 0, (0, 0, 0)), .03); A = [one + q for q in p]; al = np.concatenate(A); d = min(gap(a, hull) for a in A); R = cloud(rack(k, 0)); far = np.hypot(rot[:, 0], rot[:, 2]) > 1.5
        off = {tuple(np.round(p[i] - p[j], 3)) for i in range(len(p)) for j in range(i) if np.linalg.norm(p[i] - p[j]) < 1}; near = min((gap(one, one + np.array(q)) for q in off), default=9); touch = max(gap(a, R) for a in A); fix = gap(R[abs(R[:, 0]) < 1.1], hull); up = rot[far, 1].min() - max(al[:, 1].max(), R[:, 1].max()); g = min(al[:, 1].min(), R[:, 1].min()) - ground
        ex = np.array([[-1.95, -.8, 3], [1.95, -.8, 3]]); e = min(np.hypot(al[:, 0] - x[0], al[:, 2] - x[2]).min() for x in ex); side = [(p[:, 0] < 0).sum(), (p[:, 0] > 0).sum()]
        print(f"{k}: слева/справа {side}, до корпуса и шасси {d * 100:.0f} см, между собой {near * 100:.0f} см, от стойки {touch * 100:.1f} см, до земли {g * 100:.0f} см, под винтом {up * 100:.0f} см, до места выхода {e * 100:.0f} см, стойка крепится к борту {fix * 100:.1f} см")
        for t_, q in (("задевает корпус", d < .05), ("задевают друг друга", near < .02), ("висит в воздухе", touch > .02), ("низко", g < .3), ("винт", up < .5), ("выход", e < .6), ("стойка не достаёт до борта", fix > .02), ("стороны", side[0] != side[1])):
            if q: bad.append((k, t_)); print("  !!", k, t_)
    # racks are held by the structure: nothing may touch a porthole or its rim
    for k in (cas.S5, cas.AT, cas.AF):
        R = cloud(rack(k, 0), .015); h = [9, 9]
        for s, Q in ((-1, M.PORT), (1, M.PORT_R)):
            q = R[(R[:, 0] * s > .5) & (abs(R[:, 1] - .3) < 1)]
            for z, y in Q:
                w = q[np.hypot(q[:, 2] - z, q[:, 1] - y) < M.HOLE + .03]          # the rim is 3 cm wide
                if len(w): h[s > 0] = min(h[s > 0], (w[:, 0] * s - np.array([float(M.hull_x(a, b)) for a, b in w[:, 1:]])).min())
        print(f"{k}: перед окнами каркас отстоит от борта слева/справа на", ["не проходит" if d == 9 else f"{d * 100:.0f} см" for d in h]); bad.extend([(k, "каркас упирается в окно")] if min(h) < .05 else [])
    # the missile sight must see past the machine
    s = np.concatenate([q[1] for q in whole(cas.AT)]); o = np.array(cas.EYE); n = 0
    for yaw in range(-60, 61, 5):
        for pit in range(-10, 26, 5):
            a, q = np.radians(yaw), np.radians(pit); f = np.array([np.sin(a) * np.cos(q), -np.sin(q), np.cos(a) * np.cos(q)]); e1, e2 = s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]; h = np.cross(f, e2); det = np.einsum("ij,ij->i", e1, h); det[abs(det) < 1e-12] = 1e-12; t0 = o - s[:, 0]; u = np.einsum("ij,ij->i", t0, h) / det; v = np.cross(t0, e1) @ f / det; t = np.einsum("ij,ij->i", e2, np.cross(t0, e1)) / det
            n += bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > .01)).any())
    print("прицел: закрытых направлений", n); bad.extend([("прицел закрыт", n)] if n else [])


E_ = conf.EYE
J = [(f"{a}_{q}", k, l, eye, at, w, h, kw) for k, a in ((cas.S5, "s5"), (cas.AT, "9m14"), (cas.AF, "april")) for q, l, eye, at, w, h, kw in (
    ("main", 0, (-7.5, 1.6, 9.5), (0, .3, -1.2), 1200, 700, dict(fov=70 if a == "april" else 42)), ("front", 0, (.01, 0, 30), (0, .3, 0), 1000, 600, dict(ortho=14.5 if a == "april" else 5.8)), ("rack", 0, (-4.6, .3, 3.4), (-1.2, -.2, .3), 1000, 600, {}), ("rear", 0, (-4.4, -.9, -2.2), (-1.3, -.2, .3), 1000, 600, {}), ("lod", 2, (-9, 3, 11), (0, .4, -1.8), 600, 400, {}), ("pilot", -1, E_, (E_[0] - 1.5, E_[1] - 1.2, E_[2] + .7), 800, 500, dict(fov=63)))]


def shot(a): name, k, l, eye, at, w, h, kw = a; return name, view(whole(k, max(l, 0), l < 0), eye, at, w, h, tex=TX, **kw)


if __name__ == "__main__":
    import time; q0 = time.time(); setup(); print('загрузка %.0f с' % (time.time() - q0)); clear(); print('замеры %.0f с' % (time.time() - q0), flush=True); D = cas.ROOT / "mil_the_mi4/preview/cas"; D.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        for n, i in ex.map(shot, J): (i if isinstance(i, Image.Image) else Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))).save(D / f"{n}.png")
    print("ИТОГ CAS:", bad or "чисто")
