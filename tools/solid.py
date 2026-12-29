"""Is the model solid? Close-ups of parts from all sides: is a back face visible (a hole in game) and how much. Reads the finished files. python3 mil_the_mi4/tools/solid.py"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import model as M, preview as V
from bake import OFF
from meshlib import raster, norm, A

# part: centre, window size in metres
SPOTS = {"hub": (M.HUB, 1.7), "blade root": (M.HUB + [0, 0, 1.2], 1.2), "blade tip": (M.HUB + [0, -.4, 10.3], 1.0), "tail rotor": (M.TAIL, 1.3), "fin": ((.1, 1.8, -11.8), 2.4), "boom": ((0, 1.08, -7.5), 6.5), "nose": ((0, .1, 3.2), 2.4),
         "intake L": ((-1.1, .45, 1.7), 1.2), "intake R": ((1.1, .45, 1.7), 1.2), "vent L": ((-.95, -.17, 2.1), .7), "vent R": ((.95, -.25, 2.1), .9), "canopy": ((0, 1.5, 1.1), 2.4), "roof": ((0, 1.8, -.3), 3.0), "strut bracket L": ((-1.05, .95, -.92), .5), "strut bracket R": ((1.05, .95, -.92), .5), "doorway": ((-.98, .1, -1.68), 1.9), "exhaust": ((0, -.95, 2.2), 1.6),
         "nose leg": ((.76, -1.2, 2.7), 1.6), "main leg L": ((-1.5, -.6, -1.2), 2.6), "main leg R": ((1.5, -.6, -1.2), 2.6), "step": ((-.9, -1.05, 1.6), 1.2), "gondola": ((0, -1.1, 1.2), 2.2), "handrails": ((-1., .6, .5), 2.2), "stern": ((0, .4, -3.4), 2.6), "tail skid": ((0, .7, -10.5), 1.6), "door sill": ((-.80, -.60, -1.68), 1.1), "bench L": ((-.7, -.1, -.6), 1.5), "bench R": ((.7, -.1, -.6), 2.0)}


def one(a):
    name, soup, c, size, d, S = a; d = norm(A(*d)); r = norm(np.cross(A(0, 1, 0), d)) if abs(d[1]) < .9999 else A(1, 0, 0); u = np.cross(d, r); c = A(*c); Z = np.full((2, S, S), 1e30); slant = np.ones((S, S))
    for k, P, N, UV in soup:
        q = P - c; x, y, z = q @ r, q @ u, q @ d; b = (x.min(1) < size) & (x.max(1) > -size) & (y.min(1) < size) & (y.max(1) > -size); P, x, y, z = P[b], x[b], y[b], z[b]
        if not len(P): continue
        f = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) @ -d > 0) | (k == "glass"); sc = np.stack([S / 2 + x * S / size, S / 2 - y * S / size, z], 2)
        for j, w in ((0, f), (1, ~f)):
            if w.any(): i, _, zz = raster(sc[w], S, S); q = (i >= 0) & (zz < Z[j]); Z[j] = np.where(q, zz, Z[j]); n = np.cross(P[w][:, 1] - P[w][:, 0], P[w][:, 2] - P[w][:, 0]); slant = np.where(q, np.abs(n @ d / np.maximum(np.linalg.norm(n, axis=1), 1e-12))[i], slant) if j else slant
    bad = (Z[1] < 1e29) & (Z[1] < Z[0] - .006 - .001 / np.maximum(slant, .03)); e = bad.copy()          # the two sheets of a wall may lie 1 mm apart, which looks deeper at a grazing angle
    for ax in (0, 1): e &= np.roll(bad, 1, ax) & np.roll(bad, -1, ax)       # hairlines along an edge are not counted
    yy, xx = np.nonzero(e); return name, tuple(d.round(1).tolist()), int(e.sum()), (c + r * np.median((xx - S / 2) * size / S) + u * np.median(-(yy - S / 2) * size / S) + d * np.median(Z[1][e])).round(2).tolist() if e.any() else None


def whole(P, c, r):
    """Triangles of the bodies that lie completely within r of c. Picking single triangles would cut the rack beside the door and show its cut ends as holes."""
    k, i = np.unique((P.reshape(-1, 3) * 2000).round().astype(int), axis=0, return_inverse=True); i = i.reshape(-1, 3); l = np.arange(len(k))
    while True:
        n = l.copy(); m = l[i].min(1)
        for j in range(3): np.minimum.at(n, i[:, j], m)
        if (n == l).all(): break
        l = n
    far = np.zeros(len(k), bool); np.logical_or.at(far, l, np.linalg.norm(k / 2000 - c, axis=1) > r); return ~far[l[i[:, 0]]]


def cas_door(path=None):
    """The shut door of the CAS versions with its porthole, also at grazing angles: this is where a flat rim once stood off the curved side."""
    import cas; from bf2map import staticmesh as SM
    b, r, t, *_ = V.scene(); q = SM.parse(open(path or cas.OUT / f"{cas.S5}_racks/meshes/{cas.S5}_racks.bundledmesh", "rb").read(), bundled=True); hull = V.soup(b, 1, 0, OFF); c = (-.98, M.PORT_R[2][1], M.PORT_R[2][0]); n = 0; J = []
    door = [(k, P[w], N[w], U[w]) for k, P, N, U in V.soup(q, 0, 0) for w in [whole(P, c, 1.3)]]
    D = [(np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)) for a in np.radians((-80, -65, -40, 0, 40, 65, 80)) for e in np.radians((-75, -55, -30, 0, 30, 55, 75))]
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(one, [("CAS door", hull + door, c, .7, d, 420) for d in D], chunksize=4))
    k = sorted((x for x in R if x[2] > 3), key=lambda x: -x[2]); print(f"CAS door porthole: views with a hole {len(k)} of {len(D)}", [x[1:] for x in k[:3]]); return len(k)


if __name__ == "__main__":
    b, r, t, *_ = V.scene(); D = [(x, y, z) for x in (-1, 0, 1) for y in (-.8, 0, .8) for z in (-1, 0, 1) if x or y or z]; S = 260; T = 0
    for l in (0, 1, 2):
        Q = M.DOOR; q = [(-.96, -.78, Q[0] + .06), (-.96, .80, Q[0] + .06), (-.96, .80, Q[1] - .06), (-.96, -.78, Q[1] - .06)]; door = [("glass", np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], float), np.zeros((2, 3, 3)), np.zeros((2, 3, 2)))]       # open door: plate
        s = V.soup(b, 1, l, OFF) + V.soup(r, 0, l, at=M.HUB) + V.soup(t, 0, l, at=M.TAIL) + door; J = [(n, s, c, z, d, S) for n, (c, z) in SPOTS.items() for d in D]
        with ProcessPoolExecutor(6) as ex: R = list(ex.map(one, J, chunksize=8))
        for n in SPOTS:
            k = sorted((x for x in R if x[0] == n and x[2] > 3), key=lambda x: -x[2])
            if k: T += len(k); print(f"LOD{l} {n}: views with a hole {len(k)} of {len(D)}, worst", [x[1:] for x in k[:3]])
    T += cas_door()
    print("SOLIDITY:", "no holes" if not T else f"{T} views with holes")
