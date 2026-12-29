"""Shape against a photo: finds the camera from points named on both, then draws the outline of the finished model over the photo.
python3 mil_the_mi4/tools/photofit.py photo.jpg out.png 'px,py=x,y,z' ...          pixels of the photo = metres of the model, 6 points at least, spread over the whole picture

Take side photos from far away. Use points that are certain for the camera (portholes, tip of the nose, a strut bracket), not the wheels, because the legs of a parked machine are pressed together. Judge everything else by the outline: a rotor drawn 22 cm too high and a boom a third too thin
passed every other check of this project and were found only this way. A point whose error is much larger than the rest is either marked wrongly or modelled in the wrong place."""
import sys
import numpy as np
from PIL import Image, ImageDraw


def turn(y, p, r): f = np.array([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)]); R = np.cross([0, 1, 0], f); R /= np.linalg.norm(R); u = np.cross(f, R); c, s = np.cos(r), np.sin(r); return np.stack([R * c + u * s, u * c - R * s, f])


def project(q, P, W, H): d = (np.asarray(P, float) - q[:3]) @ turn(*q[3:6]).T; return np.stack([W / 2 + q[6] * d[:, 0] / d[:, 2], H / 2 - q[6] * d[:, 1] / d[:, 2]], 1)


def solve(X, U, W, H):
    """Camera (place, yaw, pitch, roll, focal length in pixels) with the smallest error, from 24 starting places round the machine."""
    best = (1e30, None); c = X.mean(0)
    for dist in (15, 30, 60):
        for a in np.radians(range(0, 360, 45)):
            q = np.array([*(c + dist * np.array([np.sin(a), -.05, np.cos(a)])), a + np.pi, .05, 0, max(W, H) * dist / 20]); lam = 1.; err = lambda q: (project(q, X, W, H) - U).ravel(); r = err(q)
            for _ in range(200):
                J = np.empty((len(r), 7))
                for i in range(7): h = 1e-4 * max(1, abs(q[i])); p = q.copy(); p[i] += h; J[:, i] = (err(p) - r) / h
                N = J.T @ J; s = np.linalg.solve(N + lam * np.diag(np.diag(N) + 1e-9), -J.T @ r); n = err(q + s)
                if n @ n < r @ r: q, r, lam = q + s, n, max(lam / 3, 1e-9)
                else: lam *= 4
                if lam > 1e12 or not np.isfinite(r).all(): break
            if ((X - q[:3]) @ turn(*q[3:6])[2] > .5).all() and r @ r < best[0]: best = (r @ r, q)          # the machine has to be in front of the camera
    return best[1]


if __name__ == "__main__":
    import model as M, preview as V
    from bake import OFF
    im = Image.open(sys.argv[1]).convert("RGB"); W, H = im.size; P = [a.split("=") for a in sys.argv[3:]]; U = np.array([[float(x) for x in p.split(",")] for p, _ in P]); X = np.array([[float(x) for x in q.split(",")] for _, q in P]); assert len(P) >= 6, "6 points at least"
    q = solve(X, U, W, H); e = project(q, X, W, H) - U; r = np.linalg.norm(e, axis=1); m = np.linalg.norm(X - q[:3], axis=1) / q[6]; print(f"camera {q[:3].round(1).tolist()}, {np.linalg.norm(q[:3] - X.mean(0)):.0f} m away; error {np.sqrt((r * r).mean()):.1f} px on average")
    for (a, b), d, k in zip(P, r, m): print(f"  {a} = {b}: {d:.1f} px, {d * k * 100:.0f} cm" + ("   <- check this one" if d > 2.5 * np.median(r) + 2 else ""))
    k = max(1, round(2000 / W)); b, _, t, *_ = V.scene(); mask = Image.new("L", (W * k, H * k)); d = ImageDraw.Draw(mask)
    for _, T, *_ in V.soup(b, 1, 0, OFF) + V.soup(t, 0, 0, at=M.TAIL):
        for v in project(q, T.reshape(-1, 3), W, H).reshape(-1, 3, 2) * k: d.polygon([tuple(a) for a in v], fill=255)
    m = np.asarray(mask) > 0; edge = np.zeros_like(m); a = np.asarray(im.resize((W * k, H * k), Image.LANCZOS)).copy()
    for ax in (0, 1):
        for s in (1, -1, 2, -2): edge |= m & ~np.roll(m, s, ax)
    a[edge] = (255, 255, 0); Image.fromarray(a).save(sys.argv[2]); print(sys.argv[2], "outline of the model in yellow")
