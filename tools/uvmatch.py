"""Do the finished meshes read the pixels that were painted for them? The painters store for every pixel the chart and the point of the machine it was painted for (paint.remember), write_bundled stores the
chart of every vertex. Here three points inside every triangle of the finished files are looked up on the texture. It found what no other check saw: the armed versions were written with one layout and
painted with another, because a coarse level added after painting had changed the packing.
A second list names charts that parts of different size share: there the paint is stretched or squeezed. It is no error on plain paint, so it does not fail the check.
python3 mil_the_mi4/tools/uvmatch.py (after build.py, cas.py and nva.py) [--shared]"""
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from bf2map import staticmesh as S
from bake import OFF
from paint import dilate

ROOT = Path(__file__).resolve().parents[2]; OBJ = ROOT / "mil_the_mi4/objects"; UV = ROOT / "work/mi4uv"
SHEET = {"mil_the_mi4_c.dds": "ext", "nva_the_mi4_c.dds": "ext", "mil_the_mi4_cockpit_c.dds": "int", "mil_the_mi4_pit_c.dds": "pit", "mil_ahe_mi4_racks_c.dds": "racks", "nva_ahe_mi4_racks_c.dds": "racks", "ru_at_9m17m_c.dds": "falanga"}
B = np.array([(.7, .15, .15), (.15, .7, .15), (.15, .15, .7)])


def look(P, U, own, at, K, names):
    """-> triangles on foreign pixels, triangles whose size on the texture is not their size on the mesh (more than a quarter off), triangles too small on the texture to tell."""
    H, W = K.shape; p, u = np.einsum("ab,fbc->fac", B, P), np.einsum("ab,fbc->fac", B, U) % 1; x, y = np.minimum((u[..., 0] * W).astype(int), W - 1), np.minimum((u[..., 1] * H).astype(int), H - 1); k = K[y, x]; got = np.where(k >= 0, names[np.maximum(k, 0)], "")
    a, b = (U[:, 1] - U[:, 0]) * (W, H), (U[:, 2] - U[:, 0]) * (W, H); area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]); e = lambda q: np.linalg.norm(q - np.roll(q, -1, 1), axis=2); px = np.linalg.norm((U - np.roll(U, -1, 1)) * (W, H), axis=2).max(1); small = area < 1.5 * px          # less than a pixel and a half high
    d, t = e(p), e(at[y, x] / 2000.); s = np.linalg.norm((u - np.roll(u, -1, 1)) * (W, H), axis=2); return (got != own[:, None]).all(1) & ~small, (np.abs(d - t) > .004 + .25 * d + 2. * d / np.maximum(s, .5)).any(1) & (got == own[:, None]).all(1) & ~small, small


def one(f):
    m = S.parse(f.read_bytes(), bundled=True); at = {a.usage: a.offset // 4 for a in m.attribs if a.flag != 255}; V = m.vertices.reshape(-1, m.stride // 4); P = V[:, :3].astype(float); part = V[:, at[2]].copy().view(np.uint32) & 255; I = np.asarray(m.indices); o = []
    z = np.load(UV / f"who/{f.stem.replace('nva_', 'mil_')}.npz"); who = z["names"][z["ix"]]; assert len(who) == len(V), ("the mesh was not written by this build", f.stem)
    if f.stem in ("mil_the_mi4", "nva_the_mi4"):
        for k, v in OFF.items(): P[part == k] += v
    for g, G in enumerate(m.geoms):
        for l, L in enumerate(G):
            for a in L.materials:
                s = SHEET.get(a.maps[0].decode().split("/")[-1])
                if not s: continue
                i = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); T = P[i]; own = who[i[:, 0]]; bad, off, small = look(T, V[i][..., at[5]:at[5] + 2].astype(float), own, *MAP[s]); ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); total = max(ar.sum(), 1e-9)
                o.append((f.stem, g, l, s, len(i), bad.sum(), 100 * ar[bad].sum() / total, Counter(own[bad]).most_common(6), 100 * ar[off].sum() / total, sorted(((100 * ar[off & (own == n)].sum() / total, str(n)) for n in set(own[off])), reverse=True)[:6], small.sum()))
    return o


if __name__ == "__main__":
    MAP = {n: (z["P"], dilate(z["K"], z["K"] >= 0, 2)[0], z["names"]) for n in ("ext", "int", "pit", "racks", "falanga") for z in [np.load(UV / f"{n}_at.npz")]}; F = sorted(OBJ.rglob("*.bundledmesh"))
    with ThreadPoolExecutor(8) as ex: R = [r for q in ex.map(one, [f for f in F if (UV / f"who/{f.stem.replace('nva_', 'mil_')}.npz").exists()]) for r in q]
    bad = [r for r in R if r[5]]; [print(f"{r[0]} geom {r[1]} LOD {r[2]} sheet {r[3]}: {r[5]} of {r[4]} triangles ({r[6]:.1f} % of the area) read foreign pixels:", ", ".join(f"{n} {c}" for n, c in r[7])) for r in bad]
    if "--shared" in sys.argv: [print(f"   {r[0]} geom {r[1]} LOD {r[2]} sheet {r[3]}: {r[8]:.1f} % of the area is painted for a part of another size:", ", ".join(f"{n} {a:.1f}" for a, n in r[9])) for r in R if r[8] > .5 and not r[0].startswith("nva_")]
    print(f"looked at {sum(r[4] for r in R)} triangles of {len(F)} files, {sum(r[10] for r in R)} are too thin on the texture to tell"); print("RESULT UV:", f"{len(bad)} pieces do not match their texture" if bad else "clean"); sys.exit(bool(bad))
