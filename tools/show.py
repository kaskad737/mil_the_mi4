"""Model pictures without the game. Not an engine view: simple lighting, none of its shaders."""
import numpy as np
from PIL import Image
from meshlib import raster, norm, A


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


def view(soup, eye, at, W=1200, H=750, fov=40, tex=None, bg=(176, 190, 200), sun=(.45, .75, .35), ortho=None, cull=True):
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
            t = i[m]; w = b[m]
            if not ortho: w = w / cz[ok][t]; w = w / w.sum(1, keepdims=True)
            n = norm(np.einsum("ij,ijk->ik", w, N[ok][t])); uv = np.einsum("ij,ijk->ik", w, UV[ok][t]); a = np.ones(len(t)); spec = 0
            if tex and k in tex:
                c, nm = tex[k]; y = np.clip((uv[:, 1] % 1 * c.shape[0]).astype(int), 0, c.shape[0] - 1); x = np.clip((uv[:, 0] % 1 * c.shape[1]).astype(int), 0, c.shape[1] - 1)
                col = c[y, x, :3].astype(float); g = c[y, x, 3] / 255.
                if nm is not None:          # the normal map is smaller than the colour map: smooth it as the game does
                    a_, b_ = uv[:, 0] % 1 * nm.shape[1] - .5, uv[:, 1] % 1 * nm.shape[0] - .5; i0, j0 = np.floor(a_).astype(int), np.floor(b_).astype(int); fa, fb = (a_ - i0)[:, None], (b_ - j0)[:, None]; q_ = lambda dj, di: nm[(j0 + dj) % nm.shape[0], (i0 + di) % nm.shape[1]]
                    bm = (q_(0, 0) * (1 - fa) + q_(0, 1) * fa) * (1 - fb) + (q_(1, 0) * (1 - fa) + q_(1, 1) * fa) * fb; g = bm[:, 3] / 255.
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
