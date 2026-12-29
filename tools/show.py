"""Model pictures without the game. Not an engine view: simple lighting, none of its shaders."""
import os
import numpy as np
from PIL import Image
from meshlib import raster, norm, A

SS = int(os.environ.get("SS", 1))          # the pictures for the documents (all.sh sets 2) are drawn this many times larger and then reduced: smooth edges


def near(P, N, UV, eye, f, zn=.04):
    """Near-plane clipping."""
    z = (P - eye) @ f; n = (z > zn).sum(1); keep = n == 3; o = [(P[keep], N[keep], UV[keep])]
    for i in np.where((n == 1) | (n == 2))[0]:
        X = np.concatenate([P[i], N[i], UV[i]], 1); r = []
        for a in range(3):
            b = (a + 1) % 3
            if z[i, a] > zn: r.append(X[a])
            if (z[i, a] > zn) != (z[i, b] > zn): t = (zn - z[i, a]) / (z[i, b] - z[i, a]); r.append(X[a] + t * (X[b] - X[a]))
        for k in range(1, len(r) - 1): q = np.array([r[0], r[k], r[k + 1]])[None]; o.append((q[..., :3], q[..., 3:6], q[..., 6:8]))
    return [np.concatenate(k) for k in zip(*o)]


MIPS = {}


def sample(t, uv, lod=None):
    """Colour of the texture t at uv, read as the game reads it: blended between the four nearest pixels, from the smaller copies of the texture where it is drawn small. lod: level of the copy for every point, may be a fraction."""
    m = MIPS.get(id(t))
    if m is None or m[0] is not t:
        m = [t]
        while lod is not None and min(m[-1].shape[:2]) > 1 and len(m) < 11: q = m[-1]; m.append((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4)
        MIPS[id(t)] = m
    def at(q, uv):
        h, w = q.shape[:2]; x, y = uv[:, 0] % 1 * w - .5, uv[:, 1] % 1 * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = (x - i)[:, None], (y - j)[:, None]; i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
        return (q[j0, i0] * (1 - a) + q[j0, i1] * a) * (1 - b) + (q[j1, i0] * (1 - a) + q[j1, i1] * a) * b
    if lod is None: return at(t, uv)
    l = np.clip(lod, 0, len(m) - 1.001); k = l.astype(int); o = np.empty((len(uv), t.shape[2]))
    for i in np.unique(k): n = k == i; a = (l[n] - i)[:, None]; o[n] = at(m[i], uv[n]) * (1 - a) + (at(m[i + 1], uv[n]) * a if len(m) > i + 1 else 0)
    return o


def view(soup, eye, at, W=1200, H=750, ss=0, **k):
    ss = ss or SS; return draw(soup, eye, at, W * ss, H * ss, **k).reduce(ss) if ss > 1 else draw(soup, eye, at, W, H, **k)


def draw(soup, eye, at, W, H, fov=40, tex=None, bg=(176, 190, 200), sun=(.45, .75, .35), ortho=None, cull=True):
    """soup: [(draw, pos(n,3,3), nrm, uv)]; tex: draw -> (rgba, normal|None)"""
    eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(0, 1, 0), f)) if abs(f[1]) < .99 else A(1, 0, 0); u = np.cross(f, r)
    img = np.ones((H, W, 3)) * np.array(bg) * np.linspace(1.06, .9, H)[:, None, None]; zall = np.full((H, W), 1e30)
    s = H / 2 / np.tan(np.radians(fov / 2)); L = norm(A(*sun))
    for alpha in (0, 1):
        for k, P, N, UV in soup:
            if (k in ("glass", "disk", "sight")) != bool(alpha): continue
            if not ortho: P, N, UV = near(P, N, UV, eye, f)
            if not len(P): continue
            d = P - eye; cx, cy, cz = d @ r, d @ u, d @ f
            fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            ok = (cz > .03).all(1)
            if cull: ok &= (np.einsum("ij,ij->i", fn, (-f if ortho else -d[:, 0]) * np.ones_like(fn)) > 0)
            if not ok.any(): continue
            if ortho: sc = np.stack([W / 2 + cx * H / ortho, H / 2 - cy * H / ortho, cz], 2)[ok]
            else: sc = np.stack([W / 2 + s * cx / np.maximum(cz, .01), H / 2 - s * cy / np.maximum(cz, .01), -1 / np.maximum(cz, .01)], 2)[ok]
            i, b, z = raster(sc, W, H); m = (i >= 0) & (z < zall + 1e-7)
            if not m.any(): continue
            t = i[m]; w = b[m]; zz = cz[ok]; far = np.ones(len(t))
            if not ortho: w = w / zz[t]; q = w.sum(1); w = w / q[:, None]; far = q ** -3 / zz[t].prod(1)          # how much smaller than the mean of its triangle the pixel sees the texture
            n = norm(np.einsum("ij,ijk->ik", w, N[ok][t])); uv = np.einsum("ij,ijk->ik", w, UV[ok][t]); a = np.ones(len(t)); spec = 0
            if tex and k in tex:
                c, nm = tex[k]; a1, a2 = (UV[ok][:, j] - UV[ok][:, 0] for j in (1, 2)); e1, e2 = (sc[:, j, :2] - sc[:, 0, :2] for j in (1, 2)); area = lambda p, q: np.abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0])
                lod = .5 * np.log2(np.maximum((area(a1, a2) / np.maximum(area(e1, e2), 1e-9))[t] * far, 1e-12)); size = lambda q: .5 * np.log2(q.shape[0] * q.shape[1]); c = sample(c, uv, lod + size(c)); col = c[:, :3]; g = c[:, 3] / 255.
                if nm is not None: bm = sample(nm, uv, lod + size(nm)); g = bm[:, 3] / 255.
                if nm is not None:
                    p, q = P[ok][t], UV[ok][t]; e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; a1, a2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
                    det = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]; det = np.where(abs(det) < 1e-12, 1e-12, det)[:, None]
                    T = norm((e1 * a2[:, 1:2] - e2 * a1[:, 1:2]) / det); B = norm((e2 * a1[:, :1] - e1 * a2[:, :1]) / det); v = bm[:, :3] / 127.5 - 1
                    n = norm(T * v[:, :1] + B * v[:, 1:2] + n * v[:, 2:3])
                if k in ("disk",): a = g
                else:
                    h = norm(L - f); spec = (np.maximum(n @ h, 0) ** 36 * g * 150)[:, None]
            else: col = np.full((len(t), 3), {"ext": 150, "int": 120, "glass": 60, "wreck": 90}.get(k, 130), float)
            if k in ("glass", "sight") and tex and k in tex: a = g
            elif k == "glass": col = np.array([[52, 62, 66.]]) * np.ones((len(t), 1)); a = np.full(len(t), .38); spec = (np.maximum(n @ norm(L - f), 0) ** 20 * 90)[:, None]
            lit = .42 + .22 * n[:, 1:2] + .78 * np.maximum(n @ L, 0)[:, None]
            img[m] = img[m] * (1 - a[:, None]) + (col * lit * 1.15 + spec) * a[:, None]
            if not alpha: zall[m] = z[m]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
