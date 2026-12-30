"""Puts the numbers of the finished build into README.md, so nobody types them and none of them goes stale. Runs at the end of all.sh, after lods.py and uvmap.py, and reads their logs in work/mi4log.
python3 mil_the_mi4/tools/readme.py [--check]          --check: only say which numbers are old
Every place is found by its words. If the words were rewritten, the script stops and names the place: then change the pattern here too."""
import hashlib, re, sys
from pathlib import Path
import cas, falanga as F

ROOT = Path(__file__).parents[2]; FILE = ROOT / "mil_the_mi4/README.md"; OBJ = ROOT / "mil_the_mi4/objects/vehicles/air"; LOG = {n: (ROOT / f"work/mi4log/{n}.txt").read_text() for n in ("build", "cas", "lods", "uvmap")}; T = FILE.read_text(); OLD = []


def find(log, p): m = re.search(p, LOG[log], re.M); assert m, (log, p); return m.groups()
def ints(s): return re.findall(r"\d+", s)


def put(pattern, *new):
    """The groups of the pattern are replaced by the new values."""
    global T
    m = re.findall(pattern, T); assert len(m) == 1, f"README.md: found {len(m)} times: {pattern}"; m = re.search(pattern, T); assert len(m.groups()) == len(new), pattern
    for i in range(len(new), 0, -1):
        if m[i] != str(new[i - 1]): OLD.append(f"{m[i]} -> {new[i - 1]}   ({pattern[:60]})"); T = T[:m.start(i)] + str(new[i - 1]) + T[m.end(i):]


def row(name, values):
    """All number cells of the table row that begins with name; missing levels stay empty."""
    line = re.search(rf"(?m)^\| {re.escape(name)} \|.*\|$", T); assert line, name; c = [q.strip() for q in line[0].strip("|").split("|")]; k = len(c) - sum(q == "" or q.isdigit() for q in c); v = [str(q) for q in values] + [""] * (len(c) - k - len(values)); put(rf"(?m)^({re.escape(line[0])})$", "| " + " | ".join(c[:k] + v) + " |")


def size(*names): """Megabytes of 1024 x 1024 bytes, as in MODEL_SHEET.md."""; return sum(f.stat().st_size for f in OBJ.rglob("*.dds") if f.name.startswith(names)) / 2 ** 20


hull = ints(find("lods", r"^  hull ([\d ]+)$")[0]); part = lambda n: ints(find("lods", rf"^  {n} ([\d ]+)$")[0]); pit, cabin = part("inside: pilots, cabin"); keep = find("lods", r"each level keeps (\d+)% / (\d+)% / (\d+)% / (\d+)%"); change = [float(q) for q in re.findall(r"the outline changes by ([\d.]+) %", LOG["lods"])]; fill = sorted(map(int, find("build", r"UV sheets filled: ext (\d+)%, int (\d+)%, pit (\d+)%"))); gap = dict(re.findall(r"(?m)^(\S+)_c\.dds .*smallest gap (\d+) px", LOG["uvmap"]))
row("Transport `mil_the_mi4`", part("transport"))
for k in cas.ALL: row(f"`{k}`", part(k))
row("Hull, outside", hull); row("Main rotor, standing", part("main rotor")); row("Tail rotor, standing", part("tail rotor")); row("Gondola gun", part("gun")); row("Wreck", part("wreck")); row("Pilots' cockpit", [pit]); row("Cabin", [cabin])
row("Racks and shut door, S-5", part(f"{cas.S5} racks")); row("Racks and shut door, 9M17 and mixed, with the sight", part(f"{cas.MX} racks")); row("Racks and shut door, April Fools", part(f"{cas.AF} racks")); row("Missile 9M17M", ints(find("cas", r"missile, triangles \[([\d, ]+)\]")[0]))
put(r"\| Outside, triangles per LOD \| ([\d /]+?) \|", " / ".join(hull)); put(r"\| Inside view \| (\d+) \(pilots\) \+ (\d+) \|", pit, cabin); put(r"geom 0 LOD 0 \((\d+) -> (\d+)\)", *find("build", r"pilots' cockpit: (\d+) triangles, (\d+) visible"))
put(r"(\d+) rivets and screws are painted", find("build", r"rivets on the texture: (\d+)")[0]); put(r"a detailed mesh of (\d+) triangles", find("build", r"baked from the detailed mesh: \d+ parts, (\d+) triangles")[0]); put(r"UV charts fill (\d+)–(\d+) % of the three main sheets", fill[0], fill[-1]); put(r"The steps keep (\d+), (\d+), (\d+) and (\d+) % of the triangles", *keep)
put(r"The outline changes by ([\d.]+)–([\d.]+) %, at the last step by ([\d.]+) %", min(change[:-1]), max(change[:-1]), round(change[-1])); put(r"smallest gap in the finished files is (\d+) px outside and (\d+) px in the cabin", gap["mil_the_mi4"], gap["mil_the_mi4_cockpit"])
put(r"\*\*Textures\*\*, ([\d.]+) MB for the transport, ([\d.]+) MB more for the CAS versions and ([\d.]+) MB more for the Vietnamese paint", "%.1f" % size("mil_the_mi4"), "%.1f" % size("mil_ahe", F.N), "%.1f" % size("nva_"))
print("\n".join(OLD) or "nothing old")


def fresh(t):
    """Links to pictures get a mark made from the content of the file. GitHub opens a picture under an address that browsers keep for long, so a new picture showed up as the old one; a changed file now has a changed address. May run again and again."""
    raw = "https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/"; pic = r"preview/[^)?\s]+\.(?:png|jpg)"
    t = re.sub(rf"\[(!\[[^\]]*\]\({pic}\))\]\({raw}{pic}\?v=\w+\)", r"\1", t); t = re.sub(rf"\({raw}({pic})\?v=\w+\)", r"(\1)", t)          # back to the plain form
    new = lambda f: f"({raw}{f}?v={hashlib.md5((ROOT / 'mil_the_mi4' / f).read_bytes()).hexdigest()[:8]})"
    return re.sub(rf"(!?)\[([^\]]*)\]\(({pic})\)", lambda m: f"[![{m[2]}]({m[3]})]{new(m[3])}" if m[1] else f"[{m[2]}]{new(m[3])}", t)


if "--check" not in sys.argv:
    T = fresh(T); s = ROOT / "mil_the_mi4/MODEL_SHEET.md"; s.write_text(fresh(s.read_text()))
    FILE.write_text(T); print(f"README.md: {len(OLD)} numbers renewed")
