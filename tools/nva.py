"""Vietnamese Mi-4: nva_the_mi4 and nva_ahe_mi4 (S-5, 9M17, both). python3 mil_the_mi4/tools/nva.py (after build.py and cas.py, which also paint its two textures).
As nva_the_mi17 in PR: own names and own paint, everything else comes from the mil_ machines, so the mil_ archives must be mounted too. The April Fools version stays militia only."""
import re, sys, zipfile
from bf2map import staticmesh as S
import cas, conf, falanga as F

AIR = cas.AIR; PAIR = {conf.N: "nva_the_mi4", cas.A: "nva_ahe_mi4"}; PAINT = [f"objects/vehicles/air/{a}/textures/{a}{e}_c.dds" for a, e in ((conf.N, ""), (cas.A, "_racks"))]


def ren(t):
    for a, b in PAIR.items(): t = t.replace(a, b)
    return t


def convert():
    for a, b in PAIR.items():
        assert len(a) == len(b); new = set()
        for p in sorted((AIR / a).rglob("*")):
            q = p.relative_to(AIR / a).as_posix()
            if not p.is_file() or "aprilfools" in q or q.startswith(F.N) or p.suffix == ".dds": continue          # the missile is the same for both
            o = AIR / b / ren(q); o.parent.mkdir(parents=True, exist_ok=True); d = p.read_bytes(); new.add(o)
            if p.suffix in (".con", ".tweak"): d = ren(d.decode("ascii")).encode("ascii")
            elif p.suffix == ".bundledmesh":          # paths of the same length: only the paint is our own
                for t in PAINT: d = d.replace(t.encode(), ren(t).encode())
            o.write_bytes(d)
        for p in [p for p in (AIR / b).rglob("*") if p.is_file() and p.suffix != ".dds" and p not in new]: p.unlink()          # files that the original no longer has
        for side, ext in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):
            with zipfile.ZipFile(cas.ROOT / f"mil_the_mi4/{b}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.relative_to(cas.ROOT / "mil_the_mi4/objects").as_posix()) for p in sorted((AIR / b).rglob("*")) if p.suffix in ext]


def check():
    """Every own template is created once, nothing points to a militia template, every texture is on disk."""
    bad = []; T = "\n".join(p.read_text() for b in PAIR.values() for p in (AIR / b).rglob("*") if p.suffix in (".con", ".tweak")); low = T.lower()
    bad += ["reference to mil_: " + m for m in set(re.findall(r"\bs?_?mil_\w+", low)) if "mi4" in m]; made = re.findall(r"objecttemplate\.create \S+ (\S+)", low); known = set(made) | set(re.findall(r"objecttemplate\.activesafe \S+ (\S+)", low))
    bad += ["created twice: " + n for n in set(made) if made.count(n) > 1]; mis = {p.stem for p in F.OUT.glob("*.con")}; bad += ["no template: " + n for n in set(re.findall(r"(?:addtemplate|addbarrelname|projectiletemplate) (\S+)", low)) if "nva_" in n and n not in known or n.startswith(F.N) and n not in mis]
    geo = set(re.findall(r"geometrytemplate\.create \S+ (\S+)", low)); bad += ["no model: " + n for n in set(re.findall(r"objecttemplate\.geometry (\S+)", low)) if "nva_" in n and n not in geo]; own = 0
    for b in PAIR.values():
        for p in (AIR / b).rglob("*.bundledmesh"):
            for t in {t.decode() for g in S.parse(p.read_bytes(), bundled=True).geoms for l in g for a in l.materials for t in a.maps}:
                if "mi4" in t: own += "/nva_" in t; bad += [] if (AIR.parents[2] / t).exists() else [f"no texture {t} for {p.name}"]
                bad += [f"old paint on {p.name}"] if t in PAINT else []
    print("RESULT NVA:", sorted(set(bad)) or "clean", "| own templates", len(set(made)), "| materials with own paint", own); return bad


if __name__ == "__main__":
    convert(); sys.exit(bool(check()))
