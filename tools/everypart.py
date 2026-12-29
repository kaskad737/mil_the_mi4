"""Every part of the finished helicopter on a picture of its own, from the side from which it is seen best. A walk around shows the machine, this shows its details: a joint, a corner or a needle of a few centimetres is a few pixels on the walk and half a picture here.
python3 mil_the_mi4/tools/everypart.py [folder, default work/mi4_parts] [--cas | --fools | --pit | --cabin] [--only=name,name]
Without a switch: the hull and the rotors. --cas, --fools: weapon racks of the mixed and of the April Fools version. --pit, --cabin: the pilots' cockpit and the cabin, as their crew sees them. --only: these parts, large.
The cameras are written to cameras.txt beside the pictures, in the form look.py reads."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import cas, cas_check as CC, conf, cull, look, model as M, preview as V, ubt_check as U
from meshlib import Charts, raster, norm, A
from show import view
from tour import scene

ONLY = next((a[7:].split(",") for a in sys.argv if a.startswith("--only=")), []); W, H, FOV, COLS, ROWS = (900, 680, 24, 1, 3) if ONLY else (420, 320, 30, 3, 6); SUN = norm(A(.45, .75, .35)); KIND = next((k for k in ("cas", "fools", "pit", "cabin") if "--" + k in sys.argv), "hull"); RACKS = {"cas": cas.MX, "fools": cas.AF}.get(KIND)
DIRS = [norm(A(x, y, z)) for x in (-1, 0, 1) for y in (-1, -.35, .35, 1) for z in (-1, 0, 1) if x or z]


def piece(T):
    """The largest connected piece of a part and what lies next to it: a name may stand for several things far apart, such as wheels."""
    q, v = np.unique(np.round(T.reshape(-1, 3) * 500).astype(int), axis=0, return_inverse=True); v = v.reshape(-1, 3); l = np.arange(len(q))
    while True:
        m = l[v].min(1); n = l.copy(); np.minimum.at(n, v.reshape(-1), np.repeat(m, 3))
        if (n == l).all(): break
        l = n
    c = l[v[:, 0]]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); k = c == max(set(c), key=lambda i: a[c == i].sum()); lo, hi = T[k].min((0, 1)) - .06, T[k].max((0, 1)) + .06; return T[((T.max(1) > lo) & (T.min(1) < hi)).all(1)]


def groups():
    """Triangles of the machine and the number of the part for each of them."""
    hull = [p for p in look.parts(0) if p[0] != "glass"] if KIND in ("hull", "cas", "fools") else []; mine = cas.racks(Charts(), RACKS, 0).g if RACKS else M.inside(Charts(), int(KIND == "cabin")).g if KIND != "hull" else []; own = [(g[4], g[3], np.asarray(g[0], float)[g[2]] + np.asarray(CC.OFF.get(g[5], (0, 0, 0)) if not RACKS else 0)) for g in mine if g[4] != "glass"] or hull; rest = hull if mine else []; G = {}
    for m, n, T in own:
        x = T[..., 0].mean(1)
        for s, k in (("L", x < -.03), ("C", abs(x) <= .03), ("R", x > .03)):          # a part that exists on both sides is shown on the left
            if k.any(): G.setdefault(n.split("@")[0], {}).setdefault(s, []).append(T[k])
    P = []
    for n, q in G.items(): s = max(q, key=lambda s: (sum(map(len, q[s])) * (1.5 if s == "L" else 1))); P.append((n, piece(np.concatenate(q[s]))))
    T = np.concatenate([t for _, t in P] + [p[2] for p in rest] + [t for n, q in G.items() for s in q for t in q[s]]); k = np.concatenate([np.full(len(t), i) for i, (_, t) in enumerate(P)]); return P, T, np.concatenate([k, np.full(len(T) - len(k), -1)])


def places(c, r):
    """[(eye, field of view, direction from the part to the eye)]: all around the part, or the places of the heads inside."""
    if not HEADS: dist = r * 1.15 / np.tan(np.radians(FOV / 2)); return [(c + d * dist, FOV, d) for d in DIRS]
    return [(e, float(np.clip(np.degrees(2 * np.arctan(r * 1.3 / np.linalg.norm(e - c))), 4, 80)), norm(e - c)) for e in HEADS]


def best(i):
    n, t = PARTS[i]; p = t.reshape(-1, 3); lo, hi = p.min(0), p.max(0); c = (lo + hi) / 2; r = np.clip(np.linalg.norm(hi - lo) / 2, .03 if HEADS else .07, .75)
    if np.linalg.norm(hi - lo) / 2 > .75: a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); c = t.mean(1)[np.argmin(np.linalg.norm(t.mean(1) - (t.mean(1) * a[:, None]).sum(0) / a.sum(), axis=1))]          # a long part: its middle
    o = []
    for eye, fov, d in places(c, r):
        f = -d; x = norm(np.cross(A(0, 1, 0), f)); y = np.cross(f, x); q = TRI - eye; z = q @ f; k = (z > .03).all(1) & (np.einsum("ij,ij->i", NRM, eye - TRI[:, 0]) > 0); s = 40 / np.tan(np.radians(fov / 2)); sc = np.stack([52 + s * (q[k] @ x) / z[k], 40 - s * (q[k] @ y) / z[k], -1 / z[k]], 2); j, _, _ = raster(sc, 104, 80); m = NUM[k][j[j >= 0]]; o.append(((m == i).sum() * (1 + .35 * (d @ SUN)), tuple(eye), d, fov))
    a = max(o, key=lambda q: q[0]); b = max(o, key=lambda q: q[0] * (1.02 - q[2] @ a[2]) if HEADS else q[0] * (q[2] @ a[2] < .35)); I, C = [], []
    if a[0] < 4: return None          # nobody sees it: cull.py takes such parts out of the file
    for v, eye, _, fov in (a, b): im = view(SOUP, eye, tuple(c), W, H, fov=fov, tex=CC.TX); ImageDraw.Draw(im).text((6, 4), n, fill="yellow"); I.append(np.asarray(im)); C.append("%s;%s;%.1f" % (",".join("%.3f" % q for q in eye), ",".join("%.3f" % q for q in c), fov))
    return np.concatenate(I, 1), C          # from its best side and from another one


if __name__ == "__main__":
    out = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), "work/mi4_parts")); out.mkdir(parents=True, exist_ok=True)
    U.setup(); CC.setup(); CC.TX.update({k: U.TX[k] for k in ("ubt", "sight")}); SOUP = CC.whole(RACKS) if RACKS else scene() if KIND == "hull" else V.soup(CC.SC[0], 0, conf.PIT if KIND == "pit" else conf.CABIN, V.OFF); PARTS, TRI, NUM = groups(); NRM = np.cross(TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]); HEADS = [A(*e) for e in (*cull.EYES, *cull.heads())] if KIND == "pit" else [A(*V.px(k)) for k in range(len(conf.PAX))] + [A(*V.DOOR)] if KIND == "cabin" else []; PICK = [i for i, p in enumerate(PARTS) if not ONLY or p[0] in ONLY]
    with ProcessPoolExecutor(10) as ex: R = [(PARTS[i][0], *x) for i, x in zip(PICK, ex.map(best, PICK, chunksize=4)) if x is not None]
    (out / "cameras.txt").write_text("\n".join(f"{n}  '{a}' '{b}'" for n, _, (a, b) in R) + "\n")
    for k in range(0, len(R), COLS * ROWS):
        J = [x for _, x, _ in R[k:k + COLS * ROWS]]; J += [np.zeros_like(J[0])] * (-len(J) % COLS); f = out / f"{KIND}{'_only' if ONLY else ''}{k // (COLS * ROWS)}.png"
        Image.fromarray(np.concatenate([np.concatenate(J[i:i + COLS], 1) for i in range(0, len(J), COLS)])).save(f); print(f, *(n for n, *_ in R[k:k + COLS * ROWS]))
