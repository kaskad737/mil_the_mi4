"""Mi-4 physics = a blend of the Mi-8 (ru_the_mi8) and H-34 (us_the_h-34) from Project Reality.

Independent quantities (mass, inertia, controls, stabilisers, tail rotor) are taken in the middle.
The lift group (gravity, torque, angle of attack) is averaged only within one scheme: ru_the_mi8 uses the old one
(no gravityModifier, torque 170), the H-34 the new one (gravityModifier 1.5, torque 50). An average across schemes is
neither helicopter. So the Mi-8 is represented here by ru_the_mi8amtsh: the same PR Mi-8, already in the new scheme.
"""
import math

MI8 = dict(mass=10000, grav=1., inertia=(1, 1, 1), arm=80, pitch=1.8, roll=1.8, headspeed=200, wing=2, wingx=1, wingy=-2, rudder=2, rudderz=-30, body=2, bodyrot=-10,
           tailT=80, tailD=40, tailz=-12.63, accel=15, maxrot=1100, minrot=-20, floater=1.6, gearup=.99, expl=400, upside=100)
H34 = dict(mass=11000, grav=1.5, inertia=(1.39, 1.39, 1.45), arm=20, pitch=5, roll=2, headspeed=50, wing=1, wingx=1.5, wingy=0, rudder=6, rudderz=-40, body=4, bodyrot=0,
           tailT=60, tailD=20, tailz=-10.48, accel=25, maxrot=1000, minrot=-10, floater=.6, gearup=.9, expl=350, upside=350,
           torque=50, diff=100, hsm=1.2, aoa=2, aoamax=85, attack=60)
MTSH = dict(mass=10000, grav=2.25, torque=45, diff=180, hsm=3., aoa=2, aoamax=80, attack=60)      # ru_the_mi8amtsh

offs = lambda p, k: p["arm"] * math.sin(math.radians(p[k]))                       # thrust offset, m
moment = lambda p, k, ax: offs(p, k) * p["grav"] / p["inertia"][ax]               # torque per unit of inertia in hover
yaw = lambda p: p["tailT"] * p["tailD"] * -p["tailz"] / (p["mass"] * p["inertia"][1])
lift = lambda p: p["torque"] * p["diff"] / (p["mass"] * p["grav"])


def blend(tail_z=-13.0):
    m = lambda k: (MI8[k] + H34[k]) / 2; n = lambda k: (MTSH[k] + H34[k]) / 2
    b = dict(mass=m("mass"), inertia=(1.2, 1.2, 1.22), grav=1.9, torque=round(n("torque")), hsm=n("hsm"), aoa=2, aoamax=round(n("aoamax")), attack=60, arm=40)
    b["diff"] = round((lift(MTSH) + lift(H34)) / 2 * b["mass"] * b["grav"] / b["torque"])
    for k, ax in (("pitch", 0), ("roll", 2)):
        want = (moment(MI8, k, ax) + moment(H34, k, ax)) / 2; b[k] = round(math.degrees(math.asin(want * b["inertia"][ax] / b["grav"] / b["arm"])), 1)
    b.update(headspeed=100, wing=m("wing"), wingx=m("wingx"), wingy=m("wingy") / 2, rudder=m("rudder"), rudderz=m("rudderz"), body=m("body"), bodyrot=m("bodyrot"), tailT=m("tailT"), tailz=tail_z,
             accel=m("accel"), maxrot=round(m("maxrot")), minrot=m("minrot"), floater=m("floater"), gearup=round(m("gearup"), 2), expl=m("expl"), upside=m("upside"))
    b["tailD"] = round((yaw(MI8) + yaw(H34)) / 2 * b["mass"] * b["inertia"][1] / b["tailT"] / -tail_z)
    return b


def table():
    b = blend(); r = []
    f = lambda v: ("%.3g" % v if abs(v) < 1000 else "%d" % v) if not isinstance(v, tuple) else "/".join("%.3g" % x for x in v)
    for n, k in (("Масса", "mass"), ("Инерция X/Y/Z", "inertia"), ("Тангаж, градусы на плече", "pitch"), ("Крен, градусы на плече", "roll"), ("Плечо, м", "arm"), ("Скорость ручки", "headspeed"), ("Боковые плоскости", "wing"), ("Киль", "rudder"),
                 ("Сопротивление борта", "body"), ("Рулевой винт: момент", "tailT"), ("Рулевой винт: дифференциал", "tailD"), ("Раскрутка", "accel"), ("Обороты макс.", "maxrot"), ("Взрыв, урон", "expl")): r.append((n, f(MI8[k]), f(H34[k]), f(b[k])))
    for n, k in (("Гравитация", "grav"), ("Момент несущего винта", "torque"), ("Дифференциал", "diff"), ("Усиление горизонтальной скорости", "hsm"), ("Угол атаки макс.", "aoamax"), ("Скорость атаки", "attack")): r.append((n, f(MTSH[k]) + " *", f(H34[k]), f(b[k])))
    r.append(("Итог: отзывчивость по тангажу", f(moment(MI8, "pitch", 0)), f(moment(H34, "pitch", 0)), f(moment(b, "pitch", 0)))); r.append(("Итог: отзывчивость по крену", f(moment(MI8, "roll", 2)), f(moment(H34, "roll", 2)), f(moment(b, "roll", 2))))
    r.append(("Итог: разворот на месте", f(yaw(MI8)), f(yaw(H34)), f(yaw(b)))); r.append(("Итог: запас тяги", f(lift(MTSH)) + " *", f(lift(H34)), f(lift(b)))); return r


if __name__ == "__main__":
    print(blend()); [print("%-38s %12s %12s %12s" % x) for x in table()]
