"""Do the small painted parts have the colour of the skin beside them? Rails, rims and handrails stand on different patches of the camouflage. Parts that share one place on the UV all get the paint of the first one:
a rail stays green over a brown patch, and a window has a brown rim on green skin. Every point of a part on the skin is compared with the nearest point of the hull, brown against not brown.
Parts of one name are judged piece by piece: seven right rims out of eight hid the wrong one in their average.
python3 mil_the_mi4/tools/camo.py          finished files, LOD0 of the transport"""
import numpy as np
from bf2map import dds, staticmesh as S
import uvmatch as UM
from bake import OFF
from paint import GEAR, GOND

NEAR, SHARE, LEAST = .08, .25, .0020          # metres from the skin, share of the points that may differ: a part can lie on the ragged edge of a patch, smallest piece in square metres
BODY = ("body", "boom", "roof", "fin", "earL")
PLAIN = ("bar", "baredge", "visor", "sillbar", "win0", "win1", "win2", "skid", "stab")          # painted in one colour on purpose, as on the photos: frame of the glazing, tail
DARK = ("net", "lidw", "gask", "vent", "land", "beacon", "nav", "exh", "earlip", "tread", "ant", "mast", "wire", "wiper", "dedge", "p_", "blade", "spar", "hub", "swash", "rod", "vane", "earback", "earin", "glampl")          # not painted like the skin at all, or deep in the dark of an intake


def pieces(T):
    """Number of the connected piece for every triangle."""
    _, v = np.unique(np.round(T.reshape(-1, 3) * 1000).astype(int), axis=0, return_inverse=True); v = v.reshape(-1, 3); l = np.arange(v.max() + 1)
    while True:
        m = l[v].min(1); n = l.copy(); np.minimum.at(n, v.reshape(-1), np.repeat(m, 3))
        if (n == l).all(): return l[v[:, 0]]
        l = n


def main():
    f = next(p for p in UM.OBJ.rglob("mil_the_mi4.bundledmesh")); m = S.parse(f.read_bytes(), bundled=True); at = {a.usage: a.offset // 4 for a in m.attribs if a.flag != 255}; V = m.vertices.reshape(-1, m.stride // 4); P = V[:, :3].astype(float); part = V[:, at[2]].copy().view(np.uint32) & 255; I = np.asarray(m.indices); z = np.load(UM.UV / f"who/{f.stem}.npz"); who = z["names"][z["ix"]]
    for k, v in OFF.items(): P[part == k] += v
    C = dds.read(f.parents[1] / "textures/mil_the_mi4_c.dds")[..., :3].astype(float); H, W = C.shape[:2]; rng = np.random.default_rng(0); a = next(a for a in m.geoms[1][0].materials if a.maps[0].decode().endswith("mil_the_mi4_c.dds")); i = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3)
    T, U = P[i], V[i][..., at[5]:at[5] + 2].astype(float); own = np.array([str(q).split("@")[0] for q in who[i[:, 0]]]); ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    def points(q, per):
        n = np.maximum(np.ceil(ar[q] / per).astype(int), 2); j = np.repeat(q, n); w = rng.dirichlet((1, 1, 1), len(j)); u = np.einsum("ij,ijk->ik", w, U[j]) % 1; c = C[np.minimum((u[:, 1] * H).astype(int), H - 1), np.minimum((u[:, 0] * W).astype(int), W - 1)]; return np.einsum("ij,ijk->ik", w, T[j]), c[:, 0] - c[:, 1] > .06 * c.sum(1)          # brown: red above green, measured against the brightness, or brown in the shade counts as green
    B, cb = points(np.nonzero(np.isin(own, BODY))[0], 4e-4); k = B[:, 0].argsort(); B, cb = B[k], cb[k]; R = []; n = 0
    def nearest(p):
        """Index of the nearest point of the skin and whether it lies within NEAR; cell by cell, so that every point is compared only with the skin around it."""
        o, on = np.zeros(len(p), int), np.zeros(len(p), bool); _, cell = np.unique(np.floor(p / .2), axis=0, return_inverse=True); cell = cell.reshape(-1)
        for c in range(cell.max() + 1):
            q = np.nonzero(cell == c)[0]; lo, hi = p[q].min(0) - NEAR, p[q].max(0) + NEAR; a, b = np.searchsorted(B[:, 0], (lo[0], hi[0])); j = a + np.nonzero(((B[a:b, 1:] > lo[1:]) & (B[a:b, 1:] < hi[1:])).all(1))[0]
            if len(j): d = ((p[q][:, None] - B[j][None]) ** 2).sum(2); o[q], on[q] = j[d.argmin(1)], d.min(1) < NEAR ** 2
        return o, on
    for c in sorted(set(own) - set(BODY)):
        if c.startswith(PLAIN + DARK) or c in GEAR or c in GOND: continue
        w = np.nonzero(own == c)[0]; g = pieces(T[w])
        for q in np.unique(g):
            if ar[w][g == q].sum() < LEAST: continue
            p, k = points(w[g == q], 2e-4); q = rng.permutation(len(p))[:1500]; p, k = p[q], k[q]; d, on = nearest(p)
            if on.sum() < 5: continue
            n += 1; bad = k[on] != cb[d][on]; R.append((bad.mean(), c, p[on][bad].mean(0).round(2).tolist() if bad.any() else None))
    far = [r for r in sorted(R, reverse=True) if r[0] > SHARE]; [print("    %s: %.0f %% of the piece has another colour than the skin beside it, around %s" % (c, 100 * s, p)) for s, c, p in far]
    print(f"{n} painted pieces on the skin compared with it"); print("RESULT CAMOUFLAGE:", "clean" if not far else f"{len(far)} pieces of a foreign colour"); return bool(far)


if __name__ == "__main__": raise SystemExit(main())
