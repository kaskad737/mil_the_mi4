"""What a person sees on the finished model and the other checks miss: 1) breaks of light on smooth skin, 2) facets on the silhouette, 3) triangles nobody sees,
4) jumps of texture sharpness between neighbours. Reads the FINISHED files. python3 mil_the_mi4/tools/shade.py [folder for the zebra pictures]. The checklist follows EL4CTEO/blender-skills (MIT): hard surface, UV, asset QA."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import model as M, preview as V
from bake import OFF
from meshlib import raster, norm, A

PX = 1080 / 2 / np.tan(np.radians(30))          # pixels per metre at 1 m: 1080 lines, 60 degrees


def load():
    b, *_ = V.scene(); o = [(k, P, N, UV) for k, P, N, UV in V.soup(b, 1, 0, OFF)]; K = np.concatenate([[k] * len(q) for k, q, *_ in o]); P, N, UV = (np.concatenate([q[i] for q in o]).astype(float) for i in (1, 2, 3)); w = K != "glass"; _, i = np.unique(np.round(P[w].reshape(len(P[w]), -1), 5), axis=0, return_index=True)
    return K[w][i], P[w][i], N[w][i], UV[w][i]


def groups(w, P, val, size=.35):
    """Bad triangles gathered by place: (sum, number, worst place)."""
    if not w.any(): return []
    c = P[w].mean(1); k = np.floor(c / size).astype(int); _, j = np.unique(k, axis=0, return_inverse=True); j = j.reshape(-1); s = np.bincount(j, val[w]); return sorted(((round(float(s[i]), 1), int((j == i).sum()), c[j == i].mean(0).round(2).tolist()) for i in range(len(s))), reverse=True)


def edges(P):
    q = np.round(P.reshape(-1, 3) * 5000).astype(int); _, v = np.unique(q, axis=0, return_inverse=True); v = v.reshape(-1, 3); e = np.stack([v, np.roll(v, -1, 1)], 2).reshape(-1, 2); t = np.repeat(np.arange(len(P)), 3); s = np.sort(e, 1); o = np.lexsort((s[:, 1], s[:, 0])); s, t, c = s[o], t[o], np.tile(np.arange(3), len(P))[o]
    k = np.where((s[1:] == s[:-1]).all(1))[0]; return t[k], c[k], t[k + 1], c[k + 1]


def seen(a):
    P, d, S = a; d = norm(d); r = norm(np.cross(A(0, 1, 0), d)) if abs(d[1]) < .95 else A(1, 0, 0); u = np.cross(d, r); c = A(0, .3, -4.5); q = P - c; z = 17.5; i, *_ = raster(np.stack([S / 2 + q @ r * S / z, S / 2 - q @ u * S / z, q @ d], 2), S, S); return np.unique(i[i >= 0])


def zebra(a):
    """Reflection of a striped sky: on a smooth panel the stripes run smoothly, at a break of the normals they jump."""
    s, eye, at, fov = a; W, H = 1100, 720; eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(0, 1, 0), f)); u = np.cross(f, r); K, P, N, _ = s; d = P - eye; cz = d @ f; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ok = (cz > .05).all(1) & ((fn * -d[:, 0]).sum(1) > 0); P, N, d, cz = P[ok], N[ok], d[ok], cz[ok]; k = H / 2 / np.tan(np.radians(fov / 2))
    i, b, z = raster(np.stack([W / 2 + k * (d @ r) / cz, H / 2 - k * (d @ u) / cz, -1 / cz], 2), W, H); m = i >= 0; t = i[m]; w = b[m] / cz[t]; w /= w.sum(1, keepdims=True); n = norm(np.einsum("ij,ijk->ik", w, N[t])); v = norm(np.einsum("ij,ijk->ik", w, d[t])); R = v - 2 * (v * n).sum(1, keepdims=True) * n
    I = np.full((H, W, 3), 90.); g = 128 + 110 * np.tanh(6 * np.sin(np.degrees(np.arcsin(np.clip(R[:, 1], -1, 1))) * np.pi / 9)); I[m] = g[:, None] * [1, 1, 1]; return I.astype(np.uint8)


if __name__ == "__main__":
    K, P, N, UV = S = load(); fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(fn, axis=1) / 2; fn = norm(fn + 1e-15); n = norm(N); E = np.linalg.norm(P - np.roll(P, -1, 1), axis=2); print("треугольников", len(P))
    # 1. light
    i, a, j, b = edges(P); dih = np.degrees(np.arccos(np.clip((fn[i] * fn[j]).sum(1), -1, 1))); L = E[i, a]; q = np.arange(len(i)); g = lambda x, y: np.degrees(np.arccos(np.clip((x * y).sum(1), -1, 1)))
    jump = np.maximum(g(n[i, a], n[j, (b + 1) % 3]), g(n[i, (a + 1) % 3], n[j, b])); f = (dih < 15) & (jump > 4) & (L > .03) & (ar[i] > 2e-4) & (ar[j] > 2e-4) & (K[i] == K[j]); val, top = np.zeros(len(P)), np.zeros(len(P)); np.add.at(val, i[f], L[f] * 100); np.maximum.at(top, i[f], jump[f])          # the skin hardly bends, but the light jumps
    print("1. скачок света на почти ровном месте: см рёбер", round(val.sum())); [print("   см %s, треуг. %d, место %s" % x) for x in groups(val > 0, P, val, .5)[:14]]
    # 2. facets: how far the straight edge is from the round outline, in pixels at 6 m
    smooth = (np.einsum("ijk,ijk->i", n[i], n[j]) > 2.7) & (dih > 3) & (dih < 70); h = np.minimum(2 * ar[i] / np.maximum(L, 1e-9), 2 * ar[j] / np.maximum(L, 1e-9)); sag = h / 2 * np.tan(np.radians(dih) / 4) * PX / 6; f = smooth & (sag > 1.0) & (L > .03)
    print("2. углы вместо кривой, больше 1 пикселя с 6 м: рёбер", int(f.sum())); val = np.zeros(len(P)); np.maximum.at(val, i[f], sag[f]); w = val > 0; [print("   пикс. %.1f, рёбер %d, место %s" % x) for x in sorted(((float(val[w][q].max()), int(q.sum()), P[w].mean(1)[q].mean(0).round(2).tolist()) for q in [(np.floor(P[w].mean(1) / .5).astype(int) == u).all(1) for u in np.unique(np.floor(P[w].mean(1) / .5).astype(int), axis=0)]), reverse=True)[:14]]
    # 3. nobody sees
    g = np.arange(400) + .5; ph = np.arccos(1 - 2 * g / 400); th = np.pi * (1 + 5 ** .5) * g; D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); v = np.zeros(len(P), bool)
    with ProcessPoolExecutor(8) as ex:
        for q in ex.map(seen, [(P, d, 1800) for d in D], chunksize=5): v[q] = True
        h = ~v & (ar > 1e-8); print("3. не видно ни с одной из 400 сторон (непрозрачное, стекло снято): треугольников", int(h.sum()), f"{h.mean() * 100:.0f} %, площадь {ar[h].sum():.2f} м²"); [print("   треуг. %d, место %s" % (x[1], x[2])) for x in groups(h, P, np.ones(len(P)), .5)[:14]]
        # 4. sharpness
        R = {"ext": 2048 * 2048, "int": 1024 * 1024, "pit": 2048 * 1024}; uv = np.abs((UV[:, 1, 0] - UV[:, 0, 0]) * (UV[:, 2, 1] - UV[:, 0, 1]) - (UV[:, 2, 0] - UV[:, 0, 0]) * (UV[:, 1, 1] - UV[:, 0, 1])) / 2; den = np.sqrt(uv * np.array([R.get(k, 1) for k in K]) / np.maximum(ar, 1e-12)); big = ar > 1e-4
        for k in ("ext", "int"): q = big & (K == k); o = np.argsort(den[q]); cw = np.cumsum(ar[q][o]) / ar[q].sum(); print(f"4. пикселей на метр, {k}: по площади 5 % ниже {den[q][o][np.searchsorted(cw, .05)]:.0f}, середина {den[q][o][np.searchsorted(cw, .5)]:.0f}, 5 % выше {den[q][o][np.searchsorted(cw, .95)]:.0f}")
        q = big[i] & big[j] & (K[i] == K[j]); r = np.maximum(den[i], den[j]) / np.maximum(np.minimum(den[i], den[j]), 1e-6); f = q & (r > 1.6); val = np.zeros(len(P)); np.add.at(val, i[f], L[f] * 100); print("   рядом чёткость отличается больше чем в 1,6 раза: см края", round(L[f].sum() * 100)); [print("   см %s, треуг. %d, место %s" % x) for x in groups(val > 0, P, val, .5)[:10]]
        if len(sys.argv) > 1:
            from PIL import Image
            I = list(ex.map(zebra, [(S, *c) for c in (((-5, 1.2, 6.5), (0, .5, 2), 34), ((5, 1.2, 6.5), (0, .5, 2), 34), ((-6, .8, -.5), (-.9, .4, -.5), 34), ((6, .8, -.5), (.9, .4, -.5), 34), ((-6, 1.6, -9), (0, .8, -5), 40), ((0.1, 6, 4), (0, 1, 1), 40))])); Image.fromarray(np.concatenate([np.concatenate(I[q:q + 2], 1) for q in (0, 2, 4)])).save(sys.argv[1] + "/zebra.png")
