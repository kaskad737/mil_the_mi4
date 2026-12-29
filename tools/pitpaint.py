"""Cockpit paint: instrument panels and labels are drawn as a picture, walls and parts are painted in 3D as in paint.py. Labels stay in Russian, as on the real Mi-4."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from meshlib import A
import pit as T

K = 2600                                       # pixels per metre of the drawn panels
LUM, INK = (222, 224, 206), (17, 18, 18)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(h):
    try: return ImageFont.truetype(FONT, max(6, int(h)))
    except OSError: return ImageFont.load_default(max(6, int(h)))


class Plate:
    def __init__(s, x0, x1, v1, bg): s.boxes, s.x0, s.v1, s.im = [], x0, v1, Image.new("RGB", (int((x1 - x0) * K), int(v1 * K)), bg); s.d = ImageDraw.Draw(s.im)
    def p(s, x, v): return (x - s.x0) * K, (s.v1 - v) * K
    def circ(s, x, v, r, **k): a, b = s.p(x, v); r *= K; s.d.ellipse((a - r, b - r, a + r, b + r), **k)
    def rect(s, x, v, w, h, **k): a, b = s.p(x, v); s.d.rectangle((a - w * K / 2, b - h * K / 2, a + w * K / 2, b + h * K / 2), **k)
    def text(s, x, v, t, h, c=LUM): a, b = s.p(x, v); s.d.text((a, b), t, c, font=font(h * K), anchor="mm")
    def ray(s, x, v, a, r0, r1, w, c=LUM): u, q = s.p(x, v); y, z = math.sin(a) * K, -math.cos(a) * K; s.d.line((u + y * r0, q + z * r0, u + y * r1, q + z * r1), fill=c, width=max(1, int(w * K)))
    def label(s, x, v, t, h=.0068): f = font(h * K); w = f.getlength(t) / K + .006; s.boxes.append((t, x, v, w, h * 1.45)); s.rect(x, v, w, h * 1.45, fill=(24, 25, 25), outline=(92, 94, 90)); s.text(x, v, t, h)
    def screw(s, x, v, r=.0034): s.circ(x, v, r, fill=(104, 106, 100), outline=(20, 20, 20)); s.ray(x, v, x * 60 + v * 40, -r * .8, r * .8, .0008, (30, 30, 30))
    def at(s, x, v):
        a = np.asarray(s.im.filtered if hasattr(s.im, "filtered") else s.im, float); H, W = a.shape[:2]; u, w = np.clip((x - s.x0) * K, 0, W - 1.01), np.clip((s.v1 - v) * K, 0, H - 1.01); i, j = u.astype(int), w.astype(int); fu, fw = (u - i)[:, None], (w - j)[:, None]
        return (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fw) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fw


NAME = dict(spd=("км/ч", ("0", "50", "100", "150", "200", "250")), alt=("м", tuple("0123456789")), vsi=("м/с", ("0", "5", "10", "20", "10", "5")), rpm=("ОБ/МИН", ("4", "8", "12", "16", "20", "24")), man=("НАДДУВ", ("4", "6", "8", "10", "12", "14")), amp=("А", ("0", "100", "200", "300")), vol=("V", ("0", "10", "20", "30")),
            one=("АТМ", ("0", "5", "10", "15")), clk=("", ("12", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11")), gyr=("", ("0", "3", "6", "9", "12", "15", "18", "21", "24", "27", "30", "33")), red=("РЕДУКТОР", ("0", "2", "4", "6", "8", "10")), cyl=("ЦИЛИНДР", ("0", "1", "2", "3")), oil=("КГ/СМ²", ("0", "3", "6", "9", "12", "15")), tri=("", ()), hor=("", ()), knb=("", ()))


def dial(q, x, v, r, k, g):
    q.circ(x, v, r * 1.10, fill=(8, 8, 8)); q.circ(x, v, r, fill=INK, outline=(58, 60, 58), width=3); name, num = NAME[k]; full = k in ("alt", "clk", "gyr")
    if k == "hor":      # artificial horizon: aircraft silhouette, horizon line, scale
        a, b = q.p(x, v); R = r * .90 * K; q.d.pieslice((a - R, b - R, a + R, b + R), 0, 180, fill=(52, 44, 34)); q.d.pieslice((a - R, b - R, a + R, b + R), 180, 360, fill=(48, 62, 70)); q.rect(x, v, r * 1.78, .0016, fill=LUM)
        for i in range(-6, 7): t = i * math.pi / 12; q.ray(x, v, t, r * (.72 if i % 2 == 0 else .78), r * .90, .0014)
        for u in (-.45, .45): q.rect(x, v + u * r, r * .5, .0014, fill=LUM); q.text(x + r * .36, v + u * r, "2", r * .22)
        q.rect(x - r * .38, v - r * .03, r * .42, .0032, fill=(240, 240, 232)); q.rect(x + r * .38, v - r * .03, r * .42, .0032, fill=(240, 240, 232)); q.circ(x, v - r * .03, r * .09, fill=(240, 240, 232)); q.ray(x, v, 0, r * .80, r * 1.0, .003, (190, 40, 28)); q.rect(x, v - r * .72, r * .34, r * .16, fill=(210, 212, 196)); q.circ(x, v - r * .72, r * .07, fill=(20, 20, 20)); return
    if k == "tri":      # three-needle gauge: fuel, oil, temperature
        for (dx, dy, s, t), a0 in zip(((0, .36, .52, "°C"), (-.40, -.32, .42, "кг"), (.40, -.32, .42, "°C")), (-1, .8, -.4)):
            cx, cy = x + dx * r, v + dy * r
            for i in range(7): q.ray(cx, cy, -1.6 + i * .533, r * s * .72, r * s * (.98 if i % 3 == 0 else .88), .0011)
            q.ray(cx, cy, a0, 0, r * s * .80, .0016, (244, 244, 236)); q.circ(cx, cy, r * .07, fill=(60, 60, 58)); q.text(cx, cy - r * .20, t, r * .17)
        q.rect(x, v + .02 * r, r * 1.7, .0008, fill=(90, 92, 88)); return
    if k == "knb":      # magneto switch
        for i, t in enumerate("01234"): a = -1.6 + i * .8; q.text(x + math.sin(a) * r * .76, v + math.cos(a) * r * .76, t, r * .30)
        q.circ(x, v, r * .52, fill=(38, 39, 38), outline=(110, 110, 104), width=3); q.ray(x, v, .8, -r * .45, r * .52, .005, (226, 226, 214)); return
    a0, a1 = (0, 2 * math.pi) if full else (-2.35, 2.35); n = len(num); N = n * (5 if full else 5) if full else (n - 1) * 5
    for i in range(N + (0 if full else 1)): a = a0 + (a1 - a0) * i / N; q.ray(x, v, a, r * (.76 if i % 5 == 0 else .84), r * .93, .0017 if i % 5 == 0 else .0009)
    for i, t in enumerate(num):
        if n > 10 and i % (3 if k == "clk" else 2) and k != "alt": continue
        a = a0 + (a1 - a0) * i / (n if full else n - 1); q.text(x + math.sin(a) * r * .57, v + math.cos(a) * r * .57, t, r * (.24 if n > 6 or len(t) > 2 else .28))
    if k in ("rpm", "man", "oil", "red", "cyl", "spd"):      # coloured sector: normal and limit
        u, w = q.p(x, v); R = r * .945 * K; d = lambda a: math.degrees(a) - 90; q.d.arc((u - R, w - R, u + R, w + R), d(.3), d(1.7), fill=(70, 130, 62), width=int(.0024 * K)); q.d.arc((u - R, w - R, u + R, w + R), d(1.75), d(2.2), fill=(178, 44, 30), width=int(.0024 * K))
    if name: q.text(x, v - r * (.29 if full else .73), name, r * (.19 if len(name) < 6 else .15))
    a = -2.35 if k in ("spd", "rpm", "red", "amp") else g.uniform(-2.2, 2.2); q.ray(x, v, a, -r * .22, r * .80, .0030, (244, 244, 236))
    if k in ("clk", "alt", "gyr"): q.ray(x, v, a + 1.9, -r * .12, r * .50, .0044, (244, 244, 236))
    q.circ(x, v, r * .11, fill=(48, 49, 48), outline=(120, 120, 114), width=2)


def clear(q):
    """Nothing on the instrument panel may cover anything: bezels, knobs, lamps, switches and painted labels. A knob touches only its own dial."""
    C = [("dial", x, v, r * 1.17) for x, v, r, _ in T.DL + T.DR] + [("knob", x, v, .024) for x, v in T.KNOB] + [("lamp", x, v, .017) for x, v in T.LAMP] + [("switch", s * x, v, .0055) for s in (-1, 1) for x, v in T.TOG]; bad = []
    for i, (n, x, v, r) in enumerate(C):
        bad += [f"{n} {x:.3f}, {v:.3f} touches the {k} {a:.3f}, {b:.3f}" for k, a, b, c in C[:i] if math.hypot(x - a, v - b) < r + c and not (n == "knob" and k == "dial" and abs(math.hypot(x - a, v - b) - c / 1.17 * 1.265) < 1e-3)]
        bad += [f"{n} {x:.3f}, {v:.3f} covers {t}" for t, a, b, w, h in q.boxes if math.hypot(max(abs(x - a) - w / 2, 0), max(abs(v - b) - h / 2, 0)) < r]
    assert not bad, "instrument panel: " + "; ".join(bad)


def boards():
    g = np.random.default_rng(4); q = Plate(-.62, .62, .43, (33, 35, 36)); d = q.d
    for x, v, r, k in T.DL + T.DR:
        dial(q, x, v, r, k, g); [q.screw(x + a * r * .93, v + b * r * .93, .0030) for a in (-1, 1) for b in (-1, 1) if k != "hor"]
    for s in (-1, 1): [q.screw(s * x, v, .0042) for x, v in ((.022, .400), (.022, .015), (.42, .400), (.588, .225), (.588, .015), (.30, .012), (.022, .200))]
    x, v, a, b = T.LAMPS; q.rect(x, v, 2 * a, 2 * b, fill=(26, 26, 25))
    for i in range(4):
        for j in range(2): c = ((150, 34, 24), (160, 120, 30), (150, 34, 24), (52, 118, 56))[i]; q.rect(x - a * .42 + j * a * .84, v + b * (.62 - .42 * i), a * .70, b * .32, fill=c, outline=(12, 12, 12))
    for x, v, t in ((-.368, .290, "АВИАГОРИЗОНТ"), (-.440, .1655, "СКОРОСТЬ"), (-.150, .1635, "КУРС"), (-.440, .029, "НЕСУЩИЙ ВИНТ"), (-.325, .029, "ВЫСОТА"), (-.210, .029, "НАДДУВ"), (-.080, .0325, "ДВИГАТЕЛЬ"), (-.548, .038, "ТОПЛИВО"), (.368, .290, "АВИАГОРИЗОНТ"), (.150, .1635, "СКОРОСТЬ"), (.440, .1655, "МОТОР"),
                    (.175, .4045, "ГЛАВН. РЕДУКТОР"), (.300, .4045, "ХВОСТ. РЕДУКТОР"), (.050, .055, "МАГНЕТО"), (.170, .0325, "АККУМ."), (.275, .0325, "ГЕНЕР."), (.390, .029, "МАСЛО"), (.520, .029, "ЦИЛИНДРЫ"), (-.300, .4045, "ЧАСЫ")): q.label(x, v, t, .0062)
    q.rect(.078, .281, .096, .024, fill=(20, 20, 20), outline=(140, 140, 132)); q.text(.078, .286, "ЗАПРЕЩАЕТСЯ", .0070); q.text(.078, .276, "висение без контроля t°", .0050); q.boxes.append(("placard", .078, .281, .096, .024))
    for x, v, t in ((.110, .136, "ПОЖАР"), (-.110, .136, "СТРУЖКА"), (-.388, .1405, "ПВД"), (.388, .1405, "ПВД"), (-.486, .1365, "СТЕКЛО"), (.486, .1365, "ФАРА")): q.label(x, v, t, .006)
    clear(q)
    # overhead panel
    o = Plate(-.20, .20, .48, (92, 108, 104)); rows = (("ПУСК", "ЗАЖИГ", "НАСОС", "ГЕНЕР", "АККУМ", "ПО-500", "КАБИНА", "ПВД"), ("АНО", "МАЯК", "ФАРА", "СПУ", "УКВ", "КВ", "АРК", "РВ-2"), ("ЛЕВ", "ПРАВ", "СТЕКЛО", "ВИНТ", "ХВОСТ", "ОБДУВ", "СИРЕНА", "РЕЗЕРВ"))
    for v, n, w in zip(T.SWV, rows, ("ЭЛЕКТРОСЕТЬ БОРТА", "РАДИО И ОГНИ", "ПРОТИВООБЛЕДЕНЕНИЕ")):
        o.rect(0, v + .033, .372, .0125, fill=(24, 25, 25)); o.text(0, v + .033, w, .0082); o.rect(0, v - .032, .372, .009, fill=(40, 48, 46))
        for x, t in zip(T.SWX, n): o.circ(x, v, .0100, fill=(58, 62, 60), outline=(20, 20, 20), width=2); o.circ(x, v, .0066, fill=(150, 152, 144)); o.text(x, v - .032, t, .0056)
    for x, v, t in ((-.12, .062, "ПОДСВЕТ Л"), (0, .062, "ОБОГРЕВ"), (.12, .062, "ПОДСВЕТ П"), (-.12, .430, "ГРОМК."), (.12, .430, "КАНАЛ")):
        for i in range(11): o.ray(x, v, -2.3 + i * .46, .028, .034, .0014)
        o.label(x, v - .043, t, .0066)
    o.rect(0, .430, .10, .050, fill=(214, 208, 186), outline=(40, 40, 38)); [o.rect(0, .446 - i * .0085, .084 - .012 * (i % 2), .0018, fill=(70, 70, 66)) for i in range(5)]
    o.rect(0, .112, .372, .0060, fill=(168, 74, 40))
    [o.screw(a * .19, b, .0045) for a in (-1, 1) for b in (.012, .125, .24, .36, .468)]
    # console between the pilots
    c = Plate(-.13, .13, .235, (50, 54, 53)); c.rect(-.045, .150, .115, .075, fill=(18, 18, 18), outline=(120, 120, 112))
    for x, t in ((-.085, "ГАЗ"), (-.045, "КОРР"), (-.005, "МУФТА")): c.label(x, .200, t, .0068); c.rect(x, .150, .007, .062, fill=(4, 4, 4))
    for i in range(3): x = .045 + i * .032; c.circ(x, .170, .010, fill=(26, 26, 26), outline=(140, 140, 130), width=3); c.ray(x, .170, i, -.007, .009, .002); c.label(x, .150, ("АРК", "СПУ", "УКВ")[i], .0055)
    c.rect(.077, .195, .088, .020, fill=(12, 20, 14)); [c.rect(.077 + (i - 1.5) * .0165, .195, .0145, .017, fill=(20, 21, 21), outline=(70, 72, 70)) for i in range(4)]; [c.text(.077 + (i - 1.5) * .0165, .195, q, .0125) for i, q in enumerate("1184")]
    for i in range(2):
        for j in range(6): x = -.10 + j * .040; v = .035 + i * .045; c.circ(x, v, .0085, fill=((150, 40, 30) if (i + j) % 5 == 0 else (150, 150, 140)), outline=(16, 16, 16), width=3); c.rect(x, v - .015, .026, .0042, fill=(196, 196, 182))
    [c.screw(a * .122, b, .004) for a in (-1, 1) for b in (.01, .11, .225)]
    m = Plate(-.033, .033, .066, (16, 17, 17)); m.circ(0, .033, .031, fill=(20, 21, 21)); [m.ray(0, .033, i * math.pi / 18, .024 if i % 3 == 0 else .027, .030, .0008) for i in range(36)]; [m.text(math.sin(a) * .0185, .033 + math.cos(a) * .0185, t, .0085) for a, t in ((0, "С"), (math.pi / 2, "В"), (math.pi, "Ю"), (-math.pi / 2, "З"))]; m.ray(0, .033, .5, -.017, .019, .0026, (190, 50, 36))
    return q, o, c, m


SOFT = ("p_wire", "p_wir2", "p_wir3", "p_loom", "p_hose", "p_fhos", "p_cstr")          # rubber and cloth: no paint that could chip off


def pit(charts, meshes, tris, W, H):
    from paint import texels, remember, Noise, dilate, ao, soften, line, sm, rim
    names, P3, N3, K_ = texels(charts, meshes, "pit", W, H); remember("pit", P3, K_, names); m = K_ >= 0; P, N, k = P3[m], N3[m], K_[m]; x, y, z = P.T; ax = np.abs(x); mat = np.array([charts.d[n]["mat"] for n in names])[k]; nm = np.array(names)[k]
    n1, n2, n3 = Noise(15), Noise(18), Noise(43); fine = n2.fbm(P, 9, 4); big = n1.fbm(P, 2.2, 3); chip = n3.fbm(P, 26, 4)
    base = dict(pw=(98, 116, 110), pq=(98, 116, 110), pfr=(88, 104, 98), pf=(60, 62, 58), pk=(34, 35, 35), pvin=(30, 30, 30), pgrip=(27, 27, 27), pl=(80, 52, 38), ps=(56, 70, 96), pm=(94, 98, 93), pr=(142, 34, 24), pyel=(170, 128, 40), pbx=(74, 82, 78), prad=(70, 78, 75), pmed=(196, 194, 180), pcan=(128, 134, 128), plens=(168, 40, 26), pnl=(34, 36, 36), ovh=(92, 108, 104), csl=(50, 54, 53), cmp=(16, 17, 17))
    glo = dict(pw=34, pq=30, pfr=40, pf=26, pk=62, pvin=22, pgrip=40, pl=74, ps=14, pm=120, pr=110, pyel=90, pbx=50, prad=46, pmed=50, pcan=90, plens=210, pnl=60, ovh=40, csl=44, cmp=150)
    c, g = np.zeros((len(P), 3)), np.zeros(len(P))
    for a, v in base.items(): q = mat == a; c[q] = v; g[q] = glo[a]
    c *= (1 + (fine - .5) * .28 + (big - .5) * .22)[:, None]
    def mark(q, f, k): c[q] *= 1 - k * np.clip(f[q], 0, 1)[:, None]
    def tint(q, f, col): f = np.clip(f, 0, 1)[:, None] * q[:, None]; c[:] = c * (1 - f) + A(*col) * f
    # wear: metal and black parts down to aluminium. Walls, frames and padding stay clean: yellow primer spots looked like dirt in game
    q = np.isin(mat, ["pk", "pbx", "prad", "pr", "pcan"]) & ~np.isin(nm, SOFT + ("p_fire",)); tint(q, sm(.70, .74, chip) * .8, (128, 130, 124))
    # walls: seams and rivets in world coordinates
    w = np.isin(mat, ["pw"]) & np.isin(nm, ["p_kside", "p_kside2", "p_kside3", "p_kstep", "p_kfront"]); u = np.where(nm == "p_kstep", x, z); u = np.where(nm == "p_kfront", x, u)
    mark(w, line((u + 10.02) % .24, .12, .0035), .5); rv = np.hypot((y + 10) % .035 - .0175, np.minimum(abs((u + 10.02) % .24 - .108), abs((u + 10.02) % .24 - .132))); mark(w, 1 - sm(.0025, .0042, rv), .35); mark(w, line(y, .70, .003), .45)
    q = mat == "pq"      # rear wall: quilted padding and door opening
    a, b = (x + y) / .085, (x - y) / .085; st = np.maximum(line(a - np.round(a), 0, .035), line(b - np.round(b), 0, .035)); mark(q, st, .42); pil = .5 + .5 * np.cos((a - np.round(a)) * np.pi * 1.9) * np.cos((b - np.round(b)) * np.pi * 1.9); c[q] *= (.90 + .16 * pil[q])[:, None]; bt = np.hypot(a - np.round(a), b - np.round(b)); tint(q, 1 - sm(.05, .075, bt), (60, 66, 62)); g[q] = 24
    # floor: ribbed rubber mat, worn at the pedals and stick
    q = mat == "pf"; rb = .5 + .5 * np.cos(x * 2 * np.pi / .022); c[q] *= (.72 + .40 * rb[q])[:, None]; wear = np.exp(-(((ax - .47) / .20) ** 2 + ((z - 1.72) / .26) ** 2)); tint(q, wear * (.30 + .5 * fine) * rb, (128, 130, 124)); tint(q, sm(.52, .78, n1.fbm(P, 5, 3)) * .5, (84, 74, 58))
    # leather: seams, folds, worn middle
    q = mat == "pl"; px = ax - .47; mark(q, line(px, 0, .0035) + line(np.abs(px), .115, .003), .5); mark(q, sm(.50, .62, n3.fbm(P * [1, 2.2, 1], 34, 3)), .16); tint(q, np.exp(-(px / .13) ** 2) * .22 * fine, (124, 88, 66)); tint(q, sm(.72, .78, n3.fbm(P, 70, 3)) * .25, (136, 100, 72))
    q = mat == "ps"; mark(q, .5 + .5 * np.sin((x + y * 1.0 + z) * 2 * np.pi / .006), .16); q2 = q & (np.abs(np.abs(px) - .0) < 9); mark(q2, sm(.6, .8, n1.fbm(P, 8, 3)), .3)
    q = mat == "pgrip"; c[q] *= (.80 + .30 * (np.cos(y * 2 * np.pi / .006) * np.cos((x + z) * 2 * np.pi / .006) > 0))[q][:, None]
    q = mat == "pvin"; c[q] *= (1 + (n3.fbm(P, 60, 2) - .5) * .5)[q][:, None]; tint(q, sm(.55, .8, fine) * .25, (92, 88, 78))
    # radio, first-aid kit, tank
    q = (mat == "prad") & (N[:, 2] > .5); mark(q, rim(x, -.155, .155, y, .955, 1.445, .004), .6)
    for i in range(6): q3 = q & (np.hypot(x - (-.12 + .048 * i), y - 1.43) < .009); c[q3] = (30, 31, 31); 
    q = (mat == "pmed") & (N[:, 2] > .5); cr_ = ((np.abs(x + .34) < .014) & (np.abs(y - 1.68) < .045)) | ((np.abs(y - 1.68) < .014) & (np.abs(x + .34) < .045)); c[q & cr_] = (168, 34, 26)
    q = mat == "pbx"; mark(q, 1 - sm(.0, .5, np.abs(np.cos(z * 20) * np.cos(y * 20)) * 9), .12)
    q = mat == "pcan"; mark(q, line((x + 5) % .10, .05, .003), .35); q = (mat == "pr") & (nm == "p_fire") & (z > .66); lab = (np.abs(x + .06) < .031) & (np.abs(y - 1.030) < .031); tint(q, lab * 1., (206, 200, 178)); tint(q, (lab & (np.abs(x + .06) < .022) & (np.abs(y - 1.030) < .024) & (y % .012 < .0045)) * .75, (52, 46, 42))          # paper label with lines of text
    # drawn panels
    Q, O_, C_, M_ = boards(); loc = lambda o, e: (x, (P - o) @ e)
    for ma, pl, o, e in (("pnl", Q, T.PO, T.PE), ("ovh", O_, T.OO, T.OE), ("csl", C_, T.CO, T.CE)):
        q = mat == ma; r = pl.at(x[q], ((P - o) @ e)[q]); wr = sm(.70, .74, n3.fbm(P[q], 95, 3)) * sm(.40, .60, big[q]) * .8; r = r * (.90 + .22 * fine[q])[:, None]; dk = (r.mean(1) < 70) if ma != "ovh" else np.ones(len(r), bool); wr = (wr * dk)[:, None] * .75; c[q] = r * (1 - wr) + A(134, 136, 128) * wr; g[q] = np.where((r.mean(1) < 24), 130, 46)
    q = mat == "cmp"; c[q] = M_.at(x[q], y[q] - 1.872 + .033)
    tint(~np.isin(mat, ["pnl", "ovh", "csl", "cmp", "plens", "pr"]), sm(.55, .85, big) * .28, (72, 64, 50))        # dust and dirt
    occ = soften(ao(P, N, tris, n=80, res=900, reach=.40, down=1.), m, k, 3); keep = np.isin(mat, ["pnl", "ovh", "csl", "cmp", "plens"]); occ = np.where(keep, .55 + .45 * occ, occ); c *= (.56 + .52 * np.clip(occ, 0, 1))[:, None]
    C = np.zeros((H, W, 4)); C[..., :3] = 45; C[..., 3] = 15; C[m, :3] = np.clip(c, 0, 255); C[m, 3] = np.clip(g, 0, 255); C, _ = dilate(C, m, 16); return C.astype(np.float32), m
