"""One ruler for our helicopter and for the helicopters of Project Reality: mesh, UV, textures. Reads finished files only and never writes; from the game it takes two archives.
python3 mil_the_mi4/tools/audit.py [names of PR models ...]"""
import io, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from bake import OFF
from bf2map import staticmesh as SM
from meshlib import raster, norm, weld, pairs, A

HERE = Path(__file__).resolve().parents[1] / "objects"; GAME = Path("/mnt/d/Games/Project Reality/mods/pr/content"); OURS = "mil_the_mi4"
REF = ("ch_the_z9b", "ch_ahe_z9wa", "gb_the_lynx", "gb_the_lynx_ah9a", "ru_the_mi8amtsh", "gb_the_chinook", "us_the_uh60")          # the two best models of PR first, then machines of the size of the Mi-4


class Files:
    """Files of PR (one archive) or ours (a folder) by the names that stand in the mesh."""
    def __init__(s, pr): s.zip = zipfile.ZipFile(GAME / "objects_vehicles_air_client.zip") if pr else None; s.names = {n.lower(): n for n in s.zip.namelist()} if pr else {str(p.relative_to(HERE)).lower(): p for p in HERE.rglob("*.*")}
    def read(s, name):
        n = name.replace("\\", "/").lower().removeprefix("objects/"); f = s.names.get(n); return None if f is None else s.zip.read(f) if s.zip else f.read_bytes()
    def mesh(s, name): n = next((n for n in s.names if n.endswith(f"/{name}/meshes/{name}.bundledmesh")), None); return n and SM.parse(s.read(n), bundled=True)


def dds(b): h, w = np.frombuffer(b[12:20], "<u4"); return dict(w=int(w), h=int(h), mips=int(np.frombuffer(b[28:32], "<u4")[0]), fmt=b[84:88].decode("latin1").strip("\0") or "raw", kb=len(b) // 1024)


def triangles(m, g, l, off):
    """Points, normals, UV, part and material number of every triangle of one LOD."""
    at = {a.usage: a.offset // 4 for a in m.attribs if a.flag != 255}; V = m.vertices.reshape(-1, m.stride // 4); part = V[:, at[2]].copy().view(np.uint32) & 255; P = V[:, :3].astype(float)
    for k, v in (off or {}).items(): P[part == k] += v
    F = [(m.indices[a.istart:a.istart + a.inum].astype(int).reshape(-1, 3) + a.vstart, k) for k, a in enumerate(m.geoms[g][l].materials)]; f = np.concatenate([q for q, _ in F]); M = np.concatenate([np.full(len(q), k) for q, k in F])
    return P[f], V[f][..., at[3]:at[3] + 3].astype(float), V[f][..., at[5]:at[5] + 2].astype(float), part[f][:, 0], M


def islands(v):
    """Number of the connected piece for every triangle."""
    l = np.arange(v.max() + 1)
    while True:
        n = l.copy(); m = l[v].min(1)
        for j in range(3): np.minimum.at(n, v[:, j], m)
        n = n[n]
        if (n == l).all(): return np.unique(l[v[:, 0]], return_inverse=True)[1]
        l = n


angle = lambda a, b: np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))


def mesh(P, N, UV, part, M):
    """Cleanliness of the geometry. Lengths are in metres of edge."""
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(c, axis=1) / 2; fn = c / np.maximum(2 * ar, 1e-15)[:, None]; N = norm(N + 1e-12); E = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); e = E.max(1); v = weld(P, part); cnt, (i, a, j, b, same) = pairs(v); o = dict()
    q = np.unique(np.sort(v, 1), axis=0, return_counts=True)[1]; o["empty"] = int((ar < 1e-8).sum()); o["double"] = int((q - 1).sum()); o["needles"] = 100 * (e * e / np.maximum(2 * ar, 1e-12) > 25).mean(); o["tiny"] = 100 * (e < .02).mean(); o["inward"] = int((((N * fn[:, None]).sum(2).min(1) < -.05) & (ar > 1e-6)).sum()); o["turned"] = int((same & (ar[i] > 1e-6) & (ar[j] > 1e-6)).sum())
    f = np.repeat(np.arange(len(P)), 3); w = np.tile(np.arange(3), len(P)); op = np.nonzero((cnt == 1) & (E.reshape(-1) > 1e-4))[0]; X = P[f[op], w[op]]; D = P[f[op], (w[op] + 1) % 3] - X; L = np.linalg.norm(D, axis=1); U = np.concatenate([X, X + D]); U = U[np.unique(np.round(U * 5000), axis=0, return_index=True)[1]]; t = 0
    for k in range(0, len(op), 256):          # a vertex of a neighbour in the middle of an open edge
        d = U[None] - X[k:k + 256, None]; s = np.einsum("ijk,ik->ij", d, D[k:k + 256]) / L[k:k + 256, None] ** 2; h = np.linalg.norm(d - s[..., None] * D[k:k + 256, None], axis=2); t += int(((h < 5e-4) & (s > .02) & (s < .98)).any(1).sum())
    o["tjunctions"] = t; l = E[i, a]; g = lambda T: np.where(same, T[j, b], T[j, (b + 1) % 3]); h = lambda T: np.where(same, T[j, (b + 1) % 3], T[j, b]); G = lambda T, f: np.stack([f(T[..., k]) for k in range(T.shape[2])], 1); jump = np.maximum(angle(N[i, a], G(N, g)), angle(N[i, (a + 1) % 3], G(N, h))); bend = angle(fn[i], fn[j]); big = (ar[i] > 1e-6) & (ar[j] > 1e-6) & ~same
    cut = (np.abs(UV[i, a] - G(UV, g)).max(1) > 2e-4) | (np.abs(UV[i, (a + 1) % 3] - G(UV, h)).max(1) > 2e-4) | (M[i] != M[j]); o["facets"] = l[big & (jump > 6) & (bend < 10)].sum(); o["smeared"] = l[big & (jump < 1) & (bend > 75)].sum(); o["seams"] = l[big & cut].sum(); o["hard_uncut"] = 100 * l[big & ~cut & (jump > 20)].sum() / max(l[big & (jump > 20)].sum(), 1e-9)
    return o, (i, a, j, b, cut & big & (bend < 40), l)


def seen(a):
    """Triangles that show from one side."""
    P, d, S = a; r = norm(np.cross(A(0, 1, 0), d)) if abs(d[1]) < .9999 else A(1, 0, 0); u = np.cross(d, r); c = (P.min((0, 1)) + P.max((0, 1))) / 2; z = np.linalg.norm(np.ptp(P.reshape(-1, 3), axis=0)); q = P - c; i = raster(np.stack([S / 2 + q @ r * S / z, S / 2 - q @ u * S / z, q @ d], 2), S, S)[0]; return np.unique(i[i >= 0])


def hidden(P, n=160, S=1500):
    """Share of triangles that show from none of n sides."""
    g = np.arange(n) + .5; y = 1 - 2 * g / n; t = np.pi * (1 + 5 ** .5) * g; D = np.stack([np.cos(t) * np.sqrt(1 - y * y), y, np.sin(t) * np.sqrt(1 - y * y)], 1); v = np.zeros(len(P), bool); ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    for d in D: v[seen((P, d, S))] = True
    return 100 * (~v & (ar > 1e-7)).mean()


def layout(P, UV, part, W, H):
    """UV of the triangles that share one texture of W x H."""
    q = (UV - np.floor(UV.mean(1))[:, None]) * [W, H]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; a3 = np.linalg.norm(np.cross(e1, e2), axis=1) / 2; ok = a3 > 1e-7; l1 = np.maximum(np.linalg.norm(e1, axis=1), 1e-9); x2 = (e1 * e2).sum(1) / l1; y2 = np.maximum(2 * a3 / l1, 1e-9); a, b = (q[:, 1] - q[:, 0]) / l1[:, None], None; b = ((q[:, 2] - q[:, 0]) - a * x2[:, None]) / y2[:, None]
    a2 = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]); den = np.sqrt(np.abs(a2)); f = (a * a).sum(1) + (b * b).sum(1); s = np.sqrt(np.maximum(f * f - 4 * a2 * a2, 0)); k = np.sqrt((f + s) / np.maximum(f - s, 1e-12)); w = a3 * ok; pct = lambda p: float(den[np.argsort(den)][np.searchsorted(np.cumsum(w[np.argsort(den)]) / w.sum(), p)]); o = {}
    i = raster(np.concatenate([q, np.zeros((len(q), 3, 1))], 2), W, H)[0]; isl = islands(weld(P, part, UV)); on = i >= 0; o["fill"] = 100 * on.mean(); o["shared"] = 100 * max(0, 1 - on.sum() / max((np.abs(a2) * a3).sum(), 1)); o["outside"] = 100 * w[(UV.min((1, 2)) < -.002) | (UV.max((1, 2)) > 1.002)].sum() / w.sum(); o["stretch"] = 100 * w[k > 1.5].sum() / w.sum()
    o["den5"], o["den50"], o["den95"] = pct(.05), pct(.5), pct(.95); o["mirrored"] = 100 * min(w[a2 > 0].sum(), w[a2 < 0].sum()) / w.sum(); o["islands"] = int(isl.max() + 1); L = np.where(on, isl[np.maximum(i, 0)], -1); near = set()
    for d in range(1, 4):          # fewer than three free pixels between two pieces
        for dy, dx in {(y, x) for y in range(0, d + 1) for x in range(-d, d + 1) if max(abs(y), abs(x)) == d}: u, t = L[:H - dy, max(0, -dx):W - max(0, dx)], L[dy:, max(0, dx):W - max(0, -dx)]; z = (u >= 0) & (t >= 0) & (u != t); near |= set(map(tuple, np.unique(np.sort(np.stack([u[z], t[z]], 1), 1), axis=0).tolist()))
    lo, hi = np.full((o["islands"], 2), 1e9), np.full((o["islands"], 2), -1e9); np.minimum.at(lo, isl, q.min(1)); np.maximum.at(hi, isl, q.max(1)); area = lambda a, b: np.prod(np.maximum(b - a, 0))
    twin = lambda a, b: area(np.maximum(lo[a], lo[b]), np.minimum(hi[a], hi[b])) > .5 * min(area(lo[a], hi[a]), area(lo[b], hi[b]))          # left and right parts laid on the same place are not neighbours
    o["close"] = 100 * len({x for p in near if not twin(*p) for x in p}) / max(len(np.unique(L[on])), 1); return o, den


def paint(img, UV, S, den, P, lim=24):
    """Does the paint run on over the seams of the UV? Colour just inside both edges at the same place: share of the seam length that differs by more than lim levels, and the worst places."""
    i, a, j, b, f, l = S; f = f & (l > .01); i, a, j, b, l = (x[f] for x in (i, a, j, b, l)); H, W = img.shape[:2]
    if not len(i): return 0., []
    v = weld(P); same = v[i, a] == v[j, b]; n = np.clip(np.ceil(l * np.median(den) / 3), 2, 90).astype(int); r = np.repeat(np.arange(len(i)), n); t = ((np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) + .5) / n[r]
    def side(t_, c, back):
        A_, B_, C_ = UV[t_, c], UV[t_, (c + 1) % 3], UV[t_, (c + 2) % 3]; A_, B_ = np.where(back[:, None], B_, A_), np.where(back[:, None], A_, B_); p = (A_[r] + (B_ - A_)[r] * t[:, None]) * [W, H]; d = ((A_ + B_) / 2 - C_)[r] * [W, H]; e = (B_ - A_)[r] * [W, H]; k = np.stack([-e[:, 1], e[:, 0]], 1); k /= np.maximum(np.linalg.norm(k, axis=1), 1e-9)[:, None]; k *= -np.sign((k * d).sum(1))[:, None]; p = np.floor(p + k * .75).astype(int); return img[p[:, 1] % H, p[:, 0] % W].astype(float)
    d = np.abs(side(i, a, np.zeros(len(i), bool)) - side(j, b, ~same)).mean(1); bad = np.bincount(r, d > lim, len(i)) / n * l; c = (P[i, a] + P[i, (a + 1) % 3]) / 2; g = np.unique(np.floor(c / .4).astype(int), axis=0, return_inverse=True)[1].reshape(-1); s = np.bincount(g, bad); return 100 * bad.sum() / l.sum(), [(round(float(s[k]), 2), np.round(np.average(c[g == k], axis=0, weights=bad[g == k] + 1e-9), 2).tolist()) for k in np.argsort(-s)[:10] if s[k] > .03]


def model(name):
    """All numbers for one helicopter."""
    F = Files(name != OURS); m = F.mesh(name)
    if m is None: return name, None
    T = {n: dds(b) for n in {x.decode("latin1") for g in m.geoms for l in g for q in l.materials for x in q.maps} if "specularlut" not in n.lower() for b in [F.read(n)] if b}; o = dict(lods=[[sum(q.inum for q in l.materials) // 3 for l in g] for g in m.geoms], tex=T, kb=sum(t["kb"] for t in T.values()))
    for k, g in (("out", 1), ("pit", 0)):
        X = P, N, UV, part, M = triangles(m, g, 0, OFF if name == OURS else None); mat = m.geoms[g][0].materials; r, S = mesh(*X); r["calls"] = len(mat); r["vertices"] = sum(q.vnum for q in mat) / len(P); glass = np.isin(M, [i for i, q in enumerate(mat) if q.alphamode]); r["hidden"] = hidden(P[~glass]) if g == 1 else None
        big = np.bincount(M[~glass], minlength=len(mat)).argmax(); tx = mat[big].maps[0].decode("latin1"); w = M == big; t = T.get(tx)
        if t:
            r["uv"], den = layout(P[w], UV[w], part[w], t["w"], t["h"]); q = np.full(len(M), -1); q[w] = np.arange(w.sum()); i, a, j, b, f, l = S; z = f & w[i] & w[j]; img = np.asarray(Image.open(io.BytesIO(F.read(tx))).convert("RGB")); r["paint"], r["where"] = paint(img, UV[w], (q[i[z]], a[z], q[j[z]], b[z], f[z], l[z]), den, P[w]); r["sheet"] = tx.split("/")[-1]
        o[k] = r
    return name, o


def litter(path):
    """Rubbish in every level of one of our meshes: triangles without area, flatter than .2 mm, laid twice the same way."""
    m = SM.parse(path.read_bytes(), bundled=True); o = []
    for g, geom in enumerate(m.geoms):
        for l in range(len(geom)):
            if not sum(q.inum for q in geom[l].materials): continue
            P, N, UV, part, M = triangles(m, g, l, None); h = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); e = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2).max(1); v = weld(P, part); k = np.argmin(v, 1); v = np.stack([v[np.arange(len(v)), (k + j) % 3] for j in range(3)], 1); same = len(v) - len(np.unique(v, axis=0))
            o.append((path.stem, g, l, len(P), int((h < 1e-8).sum()), int((h / np.maximum(e, 1e-9) < 2e-4).sum()), same))
    return o


# metric: what it is, where it lies, format, our own limit (None - for comparison only; two numbers - outside and pilots' cockpit)
ROWS = [("triangles, LOD0", lambda o, k: o["lods"][k == "out"][0], "{:.0f}", None), ("vertices per triangle", lambda o, k: o[k]["vertices"], "{:.2f}", 1.6), ("draw calls", lambda o, k: o[k]["calls"], "{:.0f}", 4), ("empty triangles", lambda o, k: o[k]["empty"], "{:.0f}", 0), ("double triangles", lambda o, k: o[k]["double"], "{:.0f}", (120, 200)),
        ("needles, %", lambda o, k: o[k]["needles"], "{:.1f}", 8), ("smaller than 2 cm, %", lambda o, k: o[k]["tiny"], "{:.1f}", (5, 30)), ("normals inward", lambda o, k: o[k]["inward"], "{:.0f}", 30), ("neighbours wound differently", lambda o, k: o[k]["turned"], "{:.0f}", 40), ("open edges with a foreign vertex", lambda o, k: o[k]["tjunctions"], "{:.0f}", (30, 60)),
        ("light breaks on flat skin, m", lambda o, k: o[k]["facets"], "{:.1f}", 6), ("sharp edges shaded round, m", lambda o, k: o[k]["smeared"], "{:.1f}", None), ("hard edges without a UV cut, %", lambda o, k: o[k]["hard_uncut"], "{:.0f}", None), ("not visible from outside, %", lambda o, k: o[k]["hidden"], "{:.1f}", 5),
        ("UV: sheet filled, %", lambda o, k: o[k]["uv"]["fill"], "{:.0f}", None), ("UV: area used twice, %", lambda o, k: o[k]["uv"]["shared"], "{:.0f}", None), ("UV: outside 0-1, %", lambda o, k: o[k]["uv"]["outside"], "{:.1f}", 0), ("UV: stretched over 1.5, %", lambda o, k: o[k]["uv"]["stretch"], "{:.1f}", 5), ("UV: mirrored, %", lambda o, k: o[k]["uv"]["mirrored"], "{:.0f}", None),
        ("UV: pieces", lambda o, k: o[k]["uv"]["islands"], "{:.0f}", None), ("UV: pieces closer than 3 px, %", lambda o, k: o[k]["uv"]["close"], "{:.0f}", 0), ("px per metre, lowest 5 %", lambda o, k: o[k]["uv"]["den5"], "{:.0f}", None), ("px per metre, median", lambda o, k: o[k]["uv"]["den50"], "{:.0f}", None), ("px per metre, highest 5 %", lambda o, k: o[k]["uv"]["den95"], "{:.0f}", None), ("UV seams, m", lambda o, k: o[k]["seams"], "{:.0f}", None), ("seams where the paint jumps, %", lambda o, k: o[k]["paint"], "{:.1f}", 6)]


if __name__ == "__main__":
    N = [OURS, *(sys.argv[1:] or REF)]
    with ProcessPoolExecutor(min(8, len(N))) as ex: R = dict(ex.map(model, N))
    gone = [n for n in N if R[n] is None]; N = [n for n in N if R[n]]; short = [n.replace("mil_the_", "").split("_", 1)[-1].replace("the_", "").replace("ahe_", "")[:10] for n in N]; print("not in the archive:", gone) if gone else None; bad = []
    for k, t in (("out", "OUTSIDE, LOD0"), ("pit", "PILOTS' COCKPIT")):
        print(f"\n{t:36}" + "".join(f"{s:>11}" for s in short) + "      limit")
        for n, f, p, lim in ROWS:
            v = []; lim = lim[k == "pit"] if isinstance(lim, tuple) else lim
            for x in N:
                try: v.append(f(R[x], k))
                except (KeyError, TypeError): v.append(None)
            print(f"{n:36}" + "".join(f"{'-' if x is None else p.format(x):>11}" for x in v) + (f"{lim:>11}" if lim is not None else "")); bad += [f"{t.lower()}: {n} {p.format(v[0])}, limit {lim}, PR {p.format(min(x for x in v[1:] if x is not None))}-{p.format(max(x for x in v[1:] if x is not None))}"] if lim is not None and v[0] is not None and v[0] > lim else []
    print("\nLODs outside:"); [print(f"   {n:20}", R[n]["lods"][1], "each next keeps", [f"{b / a:.0%}" for a, b in zip(R[n]["lods"][1], R[n]["lods"][1][1:]) if a]) for n in N]
    with ProcessPoolExecutor(8) as ex: Q = [x for r in ex.map(litter, sorted(HERE.rglob("*.bundledmesh"))) for x in r]
    k = [x for x in Q if max(x[4:])]; print(f"\nour {len({x[0] for x in Q})} meshes, {len(Q)} levels in all; with empty, flat or repeated triangles:", len(k)); [print("   %s geometry %d LOD%d: %d triangles, empty %d, flat %d, repeated %d" % x) for x in k]; bad += ["rubbish triangles in %s geometry %d LOD%d" % x[:3] for x in k]
    print("\ntextures:"); [print(f"   {n:20} {R[n]['kb'] / 1024:5.1f} MB ", ", ".join(f"{x.replace(chr(92), '/').split('/')[-1]} {t['w']}x{t['h']} {t['fmt']} {t['mips']}" for x, t in sorted(R[n]["tex"].items()))) for n in N]
    for k in ("out", "pit"): print(f"\npaint jumps at our seams, {k}, metres and place:", R[OURS][k].get("where"))
    print("\nWORSE THAN OUR LIMITS:" if bad else "\nRESULT AUDIT: all within limits"); [print("  ", b) for b in bad]
