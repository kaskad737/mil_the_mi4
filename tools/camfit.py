"""Points of the real machine from several photos at once. The cameras are unknown, the machine is symmetric, the same point is marked on two photos or more. One photo never gives the depth, four of them agreed within 1-5 cm.
python3 mil_the_mi4/tools/camfit.py canopy.json                                   finds the cameras and the points, prints them with the error on every photo, writes both back into the file
python3 mil_the_mi4/tools/camfit.py canopy.json 107.jpg 'A;B;C' 'x,y x,y ...'     pixels of a solved photo -> metres on the plane through three points (names from the file or x,y,z): outlines of windows, doors, hatches

The file: {"known": {name: [x, y, z]}, "guess": {name: [x, y, z]}, "firm": {name: [axis, value, spread]}, "photos": {file: {"size": [w, h], "side": 1, "spread": 1, "camera": [x, y, z, yaw, pitch, roll, focal length in pixels], "points": {name: [px, py]}}}}
known - points of the model that are certain (portholes, tip of the nose, hub), guess - points to find, roughly. A name with ' at its end is the same point on the other side of the machine. side -1 - the photo shows the other side. firm - what is known about one coordinate of a point from elsewhere.
Start the cameras by hand, roughly: where the photographer stood and where he looked (yaw 0 is forward along z). Look at the errors: a point far worse than the rest is marked wrongly, or left and right are swapped."""
import json, sys
import numpy as np
from photofit import project, turn


def fit(res, x, free, n=300):
    """Least squares with a damped step (Levenberg-Marquardt), derivatives by differences."""
    lam = 1e-2; r = res(x)
    for _ in range(n):
        J = np.empty((len(r), len(free)))
        for j, i in enumerate(free): p = x.copy(); h = 1e-5 * max(1, abs(x[i])); p[i] += h; J[:, j] = (res(p) - r) / h
        N = J.T @ J; g = J.T @ r; gain = 0
        for _ in range(14):
            q = x.copy(); q[free] += np.linalg.solve(N + lam * np.diag(np.diag(N) + 1e-9), -g); e = res(q)
            if np.isfinite(e).all() and e @ e < r @ r: gain = r @ r - e @ e; x, r, lam = q, e, max(lam / 4, 1e-10); break
            lam *= 4
        if gain < 1e-8 * (r @ r): break
    return x, r, np.sqrt(np.diag(np.linalg.pinv(N)))


def point(d, n, side=1):
    m = n.endswith("'"); b = n.rstrip("'"); p = np.array(d["known"].get(b) or d["guess"][b], float); return p * [(-1 if m else 1) * side, 1, 1]


def main(f):
    d = json.load(open(f)); N, K = list(d["guess"]), list(d["photos"]); k = 3 * len(N); x = np.array([v for n in N for v in d["guess"][n]] + [v for q in K for v in d["photos"][q]["camera"]], float)
    def put(x):
        for i, n in enumerate(N): d["guess"][n] = [round(float(v), 4) for v in x[3 * i:3 * i + 3]]
        for i, q in enumerate(K): d["photos"][q]["camera"] = [round(float(v), 5) for v in x[k + 7 * i:k + 7 * i + 7]]
    kn = {n: np.array(v, float) for n, v in d["known"].items()}; at = lambda n, x: (lambda b, s: (kn[b] if b in kn else x[3 * N.index(b):3 * N.index(b) + 3]) * [s, 1, 1])(n.rstrip("'"), -1 if n.endswith("'") else 1)
    def res(x):
        o = []
        for i, q in enumerate(K): p = d["photos"][q]; c = x[k + 7 * i:k + 7 * i + 7]; P = np.array([at(n, x) for n in p["points"]]) * [p.get("side", 1), 1, 1]; o += [*((project(c, P, *p["size"]) - np.array(list(p["points"].values()))) / p.get("spread", 1)).ravel(), c[5] / .05]          # nobody holds the camera more than a few degrees crooked
        return np.array(o + [(x[3 * N.index(n) + a] - v) / s for n, (a, v, s) in d.get("firm", {}).items()])
    for i in range(len(K)): x, *_ = fit(res, x, list(range(k + 7 * i, k + 7 * i + 7)), 200)          # first each camera for itself
    x, r, s = fit(res, x, list(range(len(x)))); put(x); json.dump(d, open(f, "w"), indent=1)
    for i, n in enumerate(N): print(f"{n:16s} {x[3 * i]:7.3f} {x[3 * i + 1]:7.3f} {x[3 * i + 2]:7.3f}   +- {s[3 * i]:.3f} {s[3 * i + 1]:.3f} {s[3 * i + 2]:.3f} m")
    for i, q in enumerate(K):
        p = d["photos"][q]; c = x[k + 7 * i:k + 7 * i + 7]; P = np.array([at(n, x) for n in p["points"]]) * [p.get("side", 1), 1, 1]; e = np.linalg.norm(project(c, P, *p["size"]) - np.array(list(p["points"].values())), axis=1); w = np.linalg.norm(P - c[:3], axis=1) / c[6]
        print(f"{q}: camera {c[:3].round(1).tolist()}, " + ", ".join(f"{n} {a:.1f} px = {a * b * 100:.0f} cm" for n, a, b in zip(p["points"], e, w)))


def onplane(f, photo, names, pixels):
    """Where the lines of sight through the pixels meet the plane."""
    d = json.load(open(f)); p = d["photos"][photo]; q = np.array(p["camera"]); W, H = p["size"]; A = [np.array([float(v) for v in n.split(",")]) if "," in n else point(d, n, p.get("side", 1)) for n in names.split(";")]; n = np.cross(A[1] - A[0], A[2] - A[0]); R = turn(*q[3:6])
    for u in pixels.split(): a, b = (float(v) for v in u.split(",")); v = np.array([(a - W / 2) / q[6], (H / 2 - b) / q[6], 1]) @ R; print(u, "->", (q[:3] + v * ((A[0] - q[:3]) @ n) / (v @ n)).round(3).tolist())


if __name__ == "__main__": main(sys.argv[1]) if len(sys.argv) == 2 else onplane(*sys.argv[1:5])
