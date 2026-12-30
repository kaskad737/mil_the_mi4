"""9M17M Falanga (AT-2 Swatter), the missile of the Mi-4AV. PR has none, so this one is our own: a mesh with four levels, two textures, the missile on the rail and the one that flies. python3 mil_the_mi4/tools/falanga.py; cas.py calls it too.
Sizes come from the US Army drawing (length 1160, body 148 over the bands, span 680 mm), a factory scheme and photos of the missile on the Mi-4AV, Mi-8TV and Mi-24A. Guidance, damage and sound are those of the missile of the MEC Gazelle. Never writes to the game folder."""
import re
from pathlib import Path
import numpy as np
import build as B, hipoly, meshlib as L, paint
from meshlib import Mesh, Charts, A
from prims import box, grid, lathe

ROOT = Path(__file__).parents[2]; N = "ru_at_9m17m"; GEO, FLY = N + "_dummy", N + "_tv"; HOME = "vehicles/air/mil_ahe_mi4/" + N; OUT = ROOT / "mil_the_mi4/objects" / HOME; SRC = ROOT / "work/reference/cas/weapons/armament/missiles/hot2_missile/hot2_missile_tv.tweak"; O = "ObjectTemplate."
LEN, R, TIP, MID = 1.160, .071, .340, .580          # metres. Below s is the distance from the nose; the model stands around its middle, nose along +z
WINGS = tuple(np.radians((45, 225, 135, 315)))          # an X. The first two carry the canards and the tracers (photo of the Mi-4AV: the lower wing on the left side has one), the other two the cable ducts
PROF = ([(0, 0), (.004, .040), (.016, .058), (.040, .068), (.087, R), (1.100, R), (1.135, .066), (1.155, .050), (LEN, 0)], [(0, 0), (.012, .054), (.050, .070), (1.115, R), (1.152, .052), (LEN, 0)],
        [(0, 0), (.022, .064), (1.140, .066), (LEN, 0)], [(0, 0), (.030, .064), (1.140, .064), (LEN, 0)])
SIDES, FAT = (12, 7, 5, 3), (1.012, 1.04, 1.10, 1.30)          # a coarse ring is drawn larger, so the body does not get thinner with the distance
FAR = (25, 60, 130)          # metres at which the next level takes over
JOINT, BAND = (.087, .235, .311, .360, .974, .985, .996), ((.471, .514), (.519, .547)); NOZZLE = .815          # joints of the body, raised bands, the exhausts on both sides
LIGHT, MOTOR, WING = A(158, 162, 160), A(62, 70, 54), A(150, 155, 152)          # nose, tail cap and wings light grey, the motor between them dark green


def outward(m, n=None):
    """Turns the faces of the last group away from the middle of the group, or towards n."""
    g = m.g[-1]; T = g[0][g[2]]; f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); v = T.mean(1) - g[0].mean(0) if n is None else np.broadcast_to(n, f.shape); g[2] = g[2][:, ::-1] if np.einsum("ij,ij->", f, v) < 0 else g[2]


def body(m, lv):
    """Turned body. The seam of the texture lies underneath, over the rail."""
    a = np.linspace(0, 2 * np.pi, SIDES[lv] + 1) - np.pi / 2; fine = np.array(PROF[0]); way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]); q = np.array(PROF[lv]); k = FAT[lv]
    grid(m, [np.stack([r * k * np.cos(a), r * k * np.sin(a), np.full(len(a), MID - s)], 1) for s, r in q], "body", (way[-1], 2 * np.pi * R), s=np.interp(q[:, 0], fine[:, 0], way) / way[-1], crease=(62, 70, 80, 50)[lv]); outward(m)


def fin(m, a, W, F, chart, org, size, crease=8):
    """Plate that stands on the body along the direction a, both of its sides. W: (s, distance from the axis, half thickness)."""
    d, n = A(np.cos(a), np.sin(a), 0), A(-np.sin(a), np.cos(a), 0); m.c.add(chart, *size, "ext", "skin"); W = np.array(W, float)
    for e in (1, -1): m.add(d * W[:, 1:2] + n * W[:, 2:] * e + A(0, 0, MID) - A(0, 0, 1) * W[:, :1], np.clip((W[:, :2] - org) / size, 0, 1), F, chart, "ext", 0, crease); outward(m, n * e)
    return lambda i, e: d * W[i, 1] + n * W[i, 2] * e + A(0, 0, MID - W[i, 0])


def rim(m, P, out, at=0.):
    """Blunt edge of a plate. at: where on the strip of the texture it begins; the back and the tip of a wing touch each other, so they may not share a place."""
    P = np.array(P); u = P[:, 2] if np.ptp(P[:, 2]) > .05 else np.linalg.norm(P[:, :2], axis=1); m.c.add("rim", .42, .02, "ext", "skin"); w = np.linalg.norm(P - (P[0] + P[-1]) / 2, axis=1); m.add(P, np.stack([(at + u - u.min()) / .42, np.where(np.arange(len(P)) < (len(P) + 1) // 2, .2, .8)], 1), [[0, i, i + 1] for i in range(1, len(P) - 1)], "rim", "ext", 0, 30); outward(m, out)


def missile(c, lv):
    """lv 0..3."""
    m = Mesh(c); body(m, lv); org, size = A(.625, .050), A(.297, .295); corg, csize = A(.100, .060), A(.122, .068)
    for i, a in enumerate(WINGS):
        d = A(np.cos(a), np.sin(a), 0); back = A(0, 0, -1)
        if lv == 0:          # sharp front edge, its bevel, the flat of the wing; a small ramp leads from the body into the front edge
            p = fin(m, a, [(.632, .068, 0), (.690, .086, 0), (.790, TIP, 0), (.716, .060, .006), (.808, TIP, .0045), (.917, .060, .0036), (.917, TIP, .003)], [(0, 1, 3), (1, 2, 4), (1, 4, 3), (3, 4, 6), (3, 6, 5)], "wing", org, size)
            rim(m, [p(5, 1), p(6, 1), p(6, -1), p(5, -1)], back); rim(m, [p(2, 1), p(4, 1), p(6, 1), p(6, -1), p(4, -1)], d, .29)
        elif lv < 3: fin(m, a, [(.662, .050, 0), (.790, TIP, 0), (.917, TIP, 0), (.917, .050, 0)], [(0, 1, 2), (0, 2, 3)], "wing", org, size)
        else: fin(m, a, [(.640, .0, 0), (.917, TIP + .02, 0), (.917, .0, 0)], [(0, 1, 2)], "wing", org, size)          # at this distance the missile is eight pixels long
        if i < 2 and lv == 0: p = fin(m, a, [(.105, .066, 0), (.203, .124, 0), (.218, .124, .0025), (.218, .066, .0035)], [(0, 1, 2), (0, 2, 3)], "canard", corg, csize); rim(m, [p(3, 1), p(2, 1), p(2, -1), p(3, -1)], back)
        elif i < 2 and lv < 3: fin(m, a, [(.105, .060, 0), (.212, .124, 0), (.218, .060, 0)], [(0, 1, 2)], "canard", corg, csize)
        if i < 2 and lv < 2: lathe(m, ([(0, .002), (.050, .0165), (.072, .0165), (.082, .0135), (.300, .0135), (.325, .0165), (.325, 0)], [(0, .002), (.060, .0165), (.325, .0155), (.325, 0)])[lv], (6, 3)[lv], "tracer", (0, 0, -1), d * .107 + A(0, 0, MID - .815), mat="skin", dens=1, crease=62 if lv == 0 else 130)
        if i > 1 and lv == 0:
            for e in (-1, 1):          # two thin ducts, one on each side of the wing, laid over the bands
                t = lambda q, r, s: A(r * np.cos(a + e * q), r * np.sin(a + e * q), MID - s); P = [t(q, r, s) for s in (.390, .970) for q, r in ((.135, R - .003), (.215, R + .008), (.295, R - .003))]; m.c.add("duct", .60, .034, "ext", "skin"); m.add(P, [(u, v) for u in (.03, .97) for v in (.05, .5, .95)], [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (0, 1, 2)], "duct", "ext", 0, 30); outward(m, A(np.cos(a + e * .215), np.sin(a + e * .215), .02))
    if lv == 0:
        for e in (-1, 1): q = np.radians(12); lathe(m, [(0, .024), (.027, .024), (.027, .0165), (.010, 0)], 7, "nozzle", (e * np.cos(q), 0, -np.sin(q)), (e * .056, 0, MID - NOZZLE), mat="skin", dens=1, crease=52)
        lathe(m, [(0, .003), (.036, .0125), (.112, .0125), (.144, .0165), (.138, 0)], 5, "pipe", (0, -.03, -1), (0, R + .010, MID - .812), mat="skin", dens=1, crease=80)
        for s in (.300, .905): box(m, (0, -R - .006, MID - s), (.022, .026, .070), "shoe", dens=1, faces="xXyzZ")          # they run in the slot of the rail
    return m


def texture(c, ms, W=512, H=256):
    d = c.pack("ext", W, H, [(m, i) for i, m in enumerate(ms)], ROOT / "work/mi4uv/falanga"); names, P3, N3, K = paint.texels(c, [(m, {}) for m in ms], "ext", W, H); paint.remember("falanga", P3, K, names); print("missile: %.0f pixels per metre, %.0f %% filled" % (d, 100 * c.used["ext"]))
    m = K >= 0; P, V, k = P3[m], N3[m], K[m]; nm = np.array(names)[k]; s, a, r = MID - P[:, 2], np.arctan2(P[:, 1], P[:, 0]), np.hypot(P[:, 0], P[:, 1]); is_ = lambda *q: np.isin(nm, q); sm = paint.sm; ln = lambda q, w: np.exp(-(q / w) ** 2)
    f = paint.Noise(11); big, fine = f.fbm(P, 5., 3)[:, None] - .5, f.fbm(P + 9, 45., 3)[:, None] - .5; bd = is_("body"); col = np.where((is_("wing", "canard", "rim", "tracer"))[:, None], WING, MOTOR); col = np.where((bd & ((s < .311) | (s > .985)))[:, None], LIGHT, col) * (1 + big * .12 + fine * .06); gl = np.where(col[:, 0] > 120, 62., 48.)
    near = lambda q, w: np.abs(np.arctan2(np.sin(a - q), np.cos(a - q))) * R - w          # distance along the skin to the line at the angle q, less w
    h = np.zeros(len(P)); dark = np.zeros(len(P)); h[bd] += .003 * sum(sm(p - .003, p, s) * (1 - sm(q, q + .003, s)) for p, q in BAND)[bd]
    for j in JOINT: g = ln(s - j, .0026) * bd; h -= .0022 * g; dark += .55 * g
    for j, n in ((.248, 10), (.324, 10), (.962, 12)): u = (a / (2 * np.pi / n) - np.round(a / (2 * np.pi / n))) * 2 * np.pi / n * R; q = np.hypot(u, s - j); h -= .0012 * ln(q, .0032) * bd; dark += .42 * ln(q, .0036) * bd          # screws of the joints
    for q in WINGS: g = (1 - sm(-.002, .002, np.maximum(near(q, .017), np.abs(s - .775) - .150))) * bd; h += .0016 * g; dark += .30 * ln(np.maximum(near(q, .017), np.abs(s - .775) - .150), .0022) * bd          # plates under the roots of the wings ...
    for q in WINGS[:2]: e = np.maximum(near(q, .020), np.abs(s - .164) - .068); h += .0014 * (1 - sm(-.002, .002, e)) * bd; dark += .30 * ln(e, .0022) * bd          # ... and of the canards
    z = np.hypot(s - NOZZLE, P[:, 1]); q = bd & (np.abs(P[:, 0]) > .04); hole = q & (z < .0175); rg = q & (z >= .0175) & (z < .0255); col[hole] = (20, 20, 19); col[rg] = (92, 93, 88); dark += .35 * ln(z - .030, .004) * q          # from the second level on the exhausts are only painted
    e = np.maximum(np.maximum(.836 - s, .133 - r), r - .310); w = is_("wing"); g = np.clip(ln(e, .0022) + ln(r - .205, .0016) * .6 * (s < .834), 0, 1) * w; dark += .55 * g; h -= .0010 * g          # rudder and the joint in the middle of the wing
    u = (r / .022 - np.round(r / .022)) * .022; g = ln(np.hypot(s - .826, u), .0028) * w * (r > .10); dark += .20 * g; h += .0005 * g
    q = is_("tracer"); t = s - .815; kn = q & (t > .049) & (t < .075) | q & (t > .302); col[kn] = (104, 106, 101); an = np.arctan2(*[P[:, i] - np.sign(P[:, 0]) * .107 * np.sqrt(.5) for i in (1, 0)]); dark += .30 * (np.sin(an * 16) > .1) * kn; gl[kn] = 95; q &= V[:, 2] < -.8; col[q] = (34, 31, 28); gl[q] = 12
    q = is_("nozzle"); n_ = np.hypot(P[:, 1], s - NOZZLE - .006); col[q] = (100, 100, 95) * (1 + fine[q] * .3); gl[q] = 95; q &= n_ < .0166; col[q] = (17, 17, 16); gl[q] = 8; q = is_("pipe"); col[q] = np.where((s[q] > .905)[:, None], A(100, 100, 95), MOTOR * 1.12) * (1 + fine[q] * .2); q &= V[:, 2] < -.7; col[q] = (20, 20, 19)
    q = is_("shoe"); col[q] = (104, 104, 99) * (1 + fine[q] * .3); gl[q] = 100; q = is_("duct"); col[q] *= 1.14
    for tx, j, z_, ink in (("9М17М", .336, .026, 188), ("ТГ-20", .273, .018, 44), ("9Н114", .196, .020, 44), ("4-66-У", .060, .016, 44), ("5-61-14", .588, .018, 176), ("4-10", 1.050, .018, 44)):          # stencils run around the body, as on the factory scheme; both sides carry them
        for side in (-1, 1): u = np.where(P[:, 0] < 0, np.arctan2(P[:, 1], -P[:, 0]), -np.arctan2(P[:, 1], P[:, 0])) * R; g = paint.letters(tx, u, j - s, z_) * bd * (P[:, 0] * side > 0) * .8; col = col * (1 - g[:, None]) + ink * g[:, None]
    col *= (1 - np.clip(dark, 0, .8))[:, None]; tri = np.concatenate([p for _, p, *_ in ms[0].soup()]); col *= (.60 + .40 * paint.ao(P, V, tri, 64, 512, reach=.30))[:, None]
    H3 = np.zeros((H, W)); H3[m] = h; H3 = paint.dilate(H3[..., None], m, 3)[0][..., 0]; gx, gy, same = paint.slopes(H3, m, K, paint.density(c, names, K)); bx, by = hipoly.bevels([(ms[0], {})], c, names, P3, K, lambda g: g[3] != "body", .005); gx += bx; gy += by; col *= (1 + paint.lit(P3, gx, gy, same)[m])[:, None]
    X = np.zeros((H, W, 4)); X[..., :3] = MOTOR; X[..., 3] = 40; X[m, :3] = np.clip(col, 0, 255); X[m, 3] = gl; X = paint.dilate(X, m, 6)[0]; b = np.zeros((H, W, 4)); b[..., :3] = np.round(paint.normals(gx, gy) * 127 + 128); b[..., :3][~m] = (128, 128, 255); b[..., :3] = paint.dilate(b[..., :3], m, 6)[0]; b[..., 3] = X[..., 3]
    return np.clip(X, 0, 255).astype(np.uint8), b.astype(np.uint8)


def one(a, b, t): assert t.count(a) == 1, (a, t.count(a)); return t.replace(a, b)


def texts():
    """Both templates share one mesh. The projectile is the stock hot2_missile_tv of the MEC Gazelle with our mesh, the speed of the Falanga (230 m/s, 18 s are its 4 km) and the smoke behind the longer tail."""
    con = f"GeometryTemplate.create BundledMesh {GEO}\n\n{O}create SimpleObject {GEO}\n{O}saveInSeparateFile 1\n{O}geometry {GEO}\n\ninclude {GEO}.tweak\n"
    tweak = "".join(f"GeometryTemplate.setSubGeometryLodDistance 0 {i} {d}\n" for i, d in enumerate(FAR)) + f"GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 16\n{O}activeSafe SimpleObject {GEO}\n{O}saveInSeparateFile 1\n{O}createdInEditor 1\n{O}cullRadiusScale 8\n{O}geometry {GEO}\n{O}floaterMod 0\n{O}hasMobilePhysics 0\n"
    t = re.sub(rf"(?m)^(rem \*\*\*|GeometryTemplate|{O}(creator|modifiedByUser)).*\n", "", SRC.read_text("latin1").replace("\r", "")).replace("hot2_missile_tv", FLY); t = one(f"{O}geometry hot2_missile\n", f"{O}geometry {GEO}\n", t); t = one("maxSpeed 240", "maxSpeed 230", t); t = one("timeToLive CRD_NONE/15/0/0", "timeToLive CRD_NONE/18/0/0", t); t = one("setPosition 0/0/-0.25", "setPosition 0/0/-0.58", t); assert "hot2" not in t
    return {GEO + ".con": con, GEO + ".tweak": tweak, FLY + ".con": f"{O}create GenericProjectile {FLY}\n{O}saveInSeparateFile 1\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}geometry {GEO}\n\ninclude {FLY}.tweak\n", FLY + ".tweak": t.rstrip() + "\n"}


def main():
    c = Charts(); ms = [missile(c, i) for i in range(4)]; X, b = texture(c, ms); tx = f"objects/{HOME}/textures/{N}"; B.wtex(OUT / f"textures/{N}_c.dds", X, False); B.wtex(OUT / f"textures/{N}_b.dds", b, True)
    L.write_bundled(OUT / f"meshes/{GEO}.bundledmesh", [ms], dict(ext=(0, b"", [(tx + "_c.dds").encode(), (tx + "_b.dds").encode(), L.LUT]))); print("missile, triangles", [m.tris() for m in ms])
    for n, t in texts().items(): (OUT / n).write_bytes(t.replace("\n", "\r\n").encode("ascii"))


if __name__ == "__main__": main()
