"""Clearances and pictures of the CAS versions from the finished files. python3 mil_the_mi4/tools/cas_check.py. Not an in-game view."""
import re, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from bf2map import staticmesh as S, dds
import cas, conf, falanga as F, model as M, preview as PV
from bake import OFF
from show import view

W = zipfile.ZipFile(PV.CZ + "objects_weapons_client.zip"); LOW = {n.lower(): n for n in W.namelist()}; L = "weapons/armament/"
STOCK = {cas.POD: L + "launchers/ru_ub32_57mm/meshes/ru_ub32_57mm.bundledmesh"}
TEX = {cas.POD: L + "launchers/ru_ub32_57mm/textures/ru_ub32_57mm_c.dds"}
bad = []


def items(k):
    """Pods and missiles as written in the .tweak files, in vehicle coordinates: [(name, positions)]."""
    d = cas.OUT / (k if k == cas.AF else ""); o = []
    for ok, n, f, at in ((k in cas.ROCKETS, cas.POD, d / f"{k}_armament/{k}_armament.tweak", 0), (k in cas.MISSILES, cas.MIS, d / f"{k}.tweak", cas.SEAT)):
        if ok: o.append((n, np.array([list(map(float, q.split("/"))) for q in re.findall(rf"addTemplate {n}\s+ObjectTemplate.setPosition (\S+)", f.read_text())]) + at))
    return o


def rack(k, l): d = cas.OUT / (k if k == cas.AF else ""); return [("glass" if q[0] == "glass" else "rack", *q[1:]) for q in PV.soup(PV.load(d / f"{k}_racks/meshes/{k}_racks.bundledmesh"), 0, l)]


def stock(n, l, at): m = SM[n]; return [(n, *q[1:]) for q in PV.soup(m, 0, min(l, len(m.geoms[0]) - 1), at=at)]


def setup():
    global SC, SM, TX
    SC = PV.scene(); SM = {n: S.parse(W.read(LOW[p]), bundled=True) for n, p in STOCK.items()}; TX = dict(SC[3]); X = cas.OUT / f"textures/{cas.A}_racks"
    for n, p in TEX.items(): f = cas.ROOT / "work/castex" / p.split("/")[-1]; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(W.read(LOW[p])) if not f.exists() else None; TX[n] = (dds.read(f).astype(float), None)
    TX["rack"] = (dds.read(f"{X}_c.dds").astype(float), dds.read(f"{X}_b.dds").astype(float)); SM[cas.MIS] = PV.load(F.OUT / f"meshes/{F.GEO}.bundledmesh"); TX[cas.MIS] = tuple(dds.read(F.OUT / f"textures/{F.N}_{q}.dds").astype(float) for q in "cb")          # the missile is our own


def whole(k, l=0, inside=False):
    b, r, t, _, g = SC; s = PV.soup(b, 0 if inside else 1, 0 if inside else l, OFF) + (PV.soup(r, 0, min(l, 3), at=M.HUB) + PV.soup(t, 0, min(l, 2), at=M.TAIL) if not inside else []) + rack(k, min(l, 3)) + sum((stock(n, l, q) for n, p in items(k) for q in p), [])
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
    for k in cas.ALL:
        I = [(cloud(stock(n, 0, (0, 0, 0)), .03), p) for n, p in items(k)]; A = [one + q for one, p in I for q in p]; p = np.concatenate([p for _, p in I]); al = np.concatenate(A); d = min(gap(a, hull) for a in A); R = cloud(rack(k, 0)); R = R[(R[:, 2] > -1.1) & (R[:, 1] < 1.2)]; far = np.hypot(rot[:, 0], rot[:, 2]) > 1.5
        near = min([gap(A[i], A[j]) for i in range(len(p)) for j in range(i) if np.linalg.norm(p[i] - p[j]) < 1.2 and (len(p) < 9 or i < 6)], default=9); touch = max(gap(a, R) for a in A); fix = gap(R[(abs(R[:, 0]) < 1.1) & (abs(R[:, 0]) > .7)], hull); up = rot[far, 1].min() - max(al[:, 1].max(), R[:, 1].max()); g = min(al[:, 1].min(), R[:, 1].min()) - ground
        ex = np.array([[-1.95, -.8, 3], [1.95, -.8, 3]]); e = min(np.hypot(al[:, 0] - x[0], al[:, 2] - x[2]).min() for x in ex); side = [(p[:, 0] < 0).sum(), (p[:, 0] > 0).sum()]
        print(f"{k}: left/right {side}, to hull and gear {d * 100:.0f} cm, to each other {near * 100:.0f} cm, off the rack {touch * 100:.1f} cm, to the ground {g * 100:.0f} cm, below the rotor {up * 100:.0f} cm, to the exit point {e * 100:.0f} cm, rack to hull {fix * 100:.1f} cm")
        hold = 0.          # every pod is held in front and behind, on its straight part
        for n, u in items(k):
            if n == cas.POD:
                one = cloud(stock(n, 0, (0, 0, 0)), .015); hold = max([hold] + [gap(one[(one[:, 2] > a) & (one[:, 2] < b)] + q, R2) for q in u for R2 in (R[abs(R[:, 0] - q[0]) < .13],) for a, b in ((-.5, -.1), (.0, .4))])
        print(f"   pod locks: widest gap {hold * 100:.1f} cm")
        for t_, q in (("pod not held at both ends", hold > .012), ("touches the hull", d < .05), ("touch each other", near < .02), ("hangs in the air", touch > .02), ("too low", g < .3), ("rotor", up < .5), ("exit", e < .6), ("rack does not reach the hull", fix > .02), ("sides", side[0] != side[1])):
            if q: bad.append((k, t_)); print("  !!", k, t_)
    # racks are held by the structure: nothing may touch a porthole or its rim
    for k in cas.ALL:
        R = cloud(rack(k, 0), .015); R = R[R[:, 2] > -1.1]; h = [9, 9]
        for s, Q in ((-1, M.PORT), (1, M.PORT_R)):
            q = R[(R[:, 0] * s > .5) & (abs(R[:, 1] - .3) < 1)]
            for z, y in Q:
                w = q[np.hypot(q[:, 2] - z, q[:, 1] - y) < M.HOLE + .03]          # the rim is 3 cm wide
                if len(w): h[s > 0] = min(h[s > 0], (w[:, 0] * s - np.array([float(M.hull_x(a, b)) for a, b in w[:, 1:]])).min())
        print(f"{k}: in front of the windows the frame stands off the hull, left/right, by", ["does not pass" if d == 9 else f"{d * 100:.0f} cm" for d in h]); bad.extend([(k, "frame runs into a window")] if min(h) < .05 else [])
    # the transport leaves the doorway open, the CAS versions shut it: nothing that belongs to the sill or the cabin may come through the door panel
    q = cloud([("", np.concatenate([x[1] for x in PV.soup(SC[0], 1, 0, OFF)]))], .012); q = q[(q[:, 0] < -.6) & (q[:, 2] > M.DOOR[1] + .02) & (q[:, 2] < M.DOOR[0] - .02) & (q[:, 1] > M.DOORY[0] + .004) & (q[:, 1] < M.DOORY[1] - .02)]
    o = -q[:, 0] - np.array([float(M.hull_x(a, b)) for a, b in q[:, 1:]]); w = q[(o > .006) & (o < .05)]; print("through the shut door:", f"{len(w)} points near {w.mean(0).round(2).tolist()}" if len(w) else "nothing"); bad.extend([("something comes through the shut door", len(w))] if len(w) else [])
    # the missile sight must see past the machine
    s = np.concatenate([q[1] for q in PV.soup(SC[0], 1, 0, OFF) + rack(cas.MX, 0) + sum((stock(n_, 0, u) for n_, p in items(cas.MX) for u in p), [])]); o = np.array(cas.EYE); n = 0
    for yaw in range(-60, 61, 5):
        for pit in range(-10, 21, 5):
            a, q = np.radians(yaw), np.radians(pit); f = np.array([np.sin(a) * np.cos(q), -np.sin(q), np.cos(a) * np.cos(q)]); e1, e2 = s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]; h = np.cross(f, e2); det = np.einsum("ij,ij->i", e1, h); det[abs(det) < 1e-12] = 1e-12; t0 = o - s[:, 0]; u = np.einsum("ij,ij->i", t0, h) / det; v = np.cross(t0, e1) @ f / det; t = np.einsum("ij,ij->i", e2, np.cross(t0, e1)) / det
            n += bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > .01)).any())
    print("sight: blocked directions", n); bad.extend([("sight blocked", n)] if n else [])


E_ = conf.EYE
J = [("mixed_sight", cas.MX, 0, cas.EYE, tuple(np.array(cas.EYE) + [0, -.05, 1]), 1000, 600, dict(fov=50)), ("mixed_visor", cas.MX, -1, (.47, 1.69, 1.05), (.55, 1.45, 1.75), 1000, 600, dict(fov=63))] + [(f"{a}_{q}", k, l, eye, at, w, h, kw) for k, a in ((cas.S5, "s5"), (cas.AT, "9m17"), (cas.MX, "mixed"), (cas.AF, "april")) for q, l, eye, at, w, h, kw in (
    ("main", 0, (-7.5, 1.6, 9.5), (0, .3, -1.2), 1200, 700, dict(fov=70 if a == "april" else 42)), ("front", 0, (.01, 0, 30), (0, .3, 0), 1000, 600, dict(ortho=14.5 if a == "april" else 5.8)), ("rack", 0, (-4.6, .3, 3.4), (-1.2, -.2, .3), 1000, 600, {}), ("door", 0, (-4.6, .5, -1.0), (-1.0, .05, -1.5), 1000, 600, {}), ("rear", 0, (-4.4, -.9, -2.2), (-1.3, -.2, .3), 1000, 600, {}), ("lod", 2, (-9, 3, 11), (0, .4, -1.8), 600, 400, {}), ("pilot", -1, E_, (E_[0] - 1.5, E_[1] - 1.2, E_[2] + .7), 800, 500, dict(fov=63)))]


def shot(a): name, k, l, eye, at, w, h, kw = a; return name, view(whole(k, max(l, 0), l < 0), eye, at, w, h, tex=TX, **kw)


if __name__ == "__main__":
    import time; q0 = time.time(); setup(); print('loading %.0f s' % (time.time() - q0)); clear(); print('measuring %.0f s' % (time.time() - q0), flush=True); D = cas.ROOT / "mil_the_mi4/preview/cas"; D.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        for n, i in ex.map(shot, J): (i if isinstance(i, Image.Image) else Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))).save(D / f"{n}.png")
    print("RESULT CAS:", bad or "clean")
