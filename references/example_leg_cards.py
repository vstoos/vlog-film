"""Animated card per leg: the leg drawn on the satellite map, numbers counting up, Ukrainian then Polish.

usage: python leg_cards.py [1-6 ...] [--still]   -> film/leg<i>_sdr.mkv (SDR 1080p30 ffv1, for ("anim", ...) items)
--still: only film_check/leg<i>.png (the finished card) to look at.
Numbers: ../trip_stats.md (TeslaFi drives D 6038-6042, car screen IMG_2187 for the last leg).
Average speed = km / driving time (TeslaFi drive start -> end), stops not counted.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "C:/Data/novigrad-video/route")
import make_route as mr  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
mr.HERE = HERE
OUT = "C:/Data/return2025-video/film"
CHECK = "C:/Data/return2025-video/film_check"
W, H, FPS = mr.W, mr.H, mr.FPS
LEN, SWITCH = 8.0, 4.2          # s on screen; Ukrainian -> Polish at SWITCH
AMBER, BLUE = mr.AMBER, mr.BLUE

# from, to, time, km, minutes driving, Wh/km, % from, % to, note uk, note pl
LEGS = [
    ("Supercharger Zadar", "Jastrebarsko", "08:45-11:00", 248.8, 135, 209, 89, 13, "", ""),
    ("Jastrebarsko", "Shell Gralla", "11:37-13:59", 161.3, 142, 207, 86, 45,
     "затори в Zagreb, черга на кордоні", "korki w Zagrzebiu, kolejka na granicy"),
    ("Shell Gralla", "Wien Stadlau", "14:21-16:38", 224.1, 137, 184, 70, 10, "через Wien у заторі", "przez Wiedeń w korku"),
    ("Wien Stadlau", "Ostrava", "17:22-20:07", 292.1, 165, 202, 89, 3, "з об'їздом через Břeclav", "z objazdem przez Břeclav"),
    ("Ostrava", "Łódź (GreenWay)", "20:59-23:17", 280.6, 138, 224, 95, 3, "A1, ніч", "A1, noc"),
    ("Łódź", "Starogard Gdański", "00:20-02:47", 288.8, 147, 203, 99, 4, "A1, ніч", "A1, noc"),
]
TOTAL_KM, TOTAL_MIN = 1495.67, 864

FB = lambda s: ImageFont.truetype(mr.FONT_B, s)   # noqa: E731
FR = lambda s: ImageFont.truetype(mr.FONT_R, s)   # noqa: E731


def hm(minutes):
    return "%d:%02d" % (minutes // 60, minutes % 60)


def labels(lang):
    if lang == "uk":
        return dict(leg="Ділянка %d з 6", km="км", time="за кермом", speed="середня швидкість", kmh="км/год",
                    use="витрата", unit="кВт·год/100 км", bat="батарея", h="год")
    return dict(leg="Odcinek %d z 6", km="km", time="za kierownicą", speed="średnia prędkość", kmh="km/h",
                use="zużycie", unit="kWh/100 km", bat="bateria", h="h")


def panel(d, i, lang, k, alpha):
    """Right-hand panel; k 0..1 = how far the numbers have counted."""
    a = int(255 * alpha)
    L = labels(lang)
    fr_, to, tm, km, mins, whkm, p0, p1, n_uk, n_pl = LEGS[i]
    note = n_uk if lang == "uk" else n_pl
    x, y = 1250, 120
    d.rounded_rectangle((x - 40, y - 40, W - 50, 1000), 24, fill=(10, 10, 10, int(190 * alpha)))
    d.text((x, y), L["leg"] % (i + 1), font=FR(30), fill=(200, 200, 200, a))
    d.text((x, y + 45), fr_, font=FB(40), fill=(255, 255, 255, a))
    d.text((x, y + 95), mr.AR + " " + to, font=FB(40), fill=(255, 255, 255, a))
    d.text((x, y + 150), tm + (("  ·  " + note) if note else ""), font=FR(26), fill=(215, 215, 215, a))
    rows = [("%.0f %s" % (km * k, L["km"]), L["time"] + " " + hm(int(round(mins * k))) + " " + L["h"]),
            ("%.0f %s" % (km / mins * 60 * k, L["kmh"]), L["speed"]),
            (("%.1f" % (whkm / 10 * k)).replace(".", ","), L["use"] + ", " + L["unit"]),
            ("%d %s %d %%" % (p0, mr.AR, round(p0 - (p0 - p1) * k)), L["bat"])]
    yy = y + 220
    for j, (big, small) in enumerate(rows):
        col = (255, 200, 90, a) if j == 1 else (255, 255, 255, a)
        d.text((x, yy), big, font=FB(64), fill=col)
        d.text((x, yy + 78), small, font=FR(26), fill=(200, 200, 200, a))
        yy += 150


def main():
    still = "--still" in sys.argv
    pick = [int(a) - 1 for a in sys.argv[1:] if a.isdigit()] or range(6)
    base = mr.backdrop().astype(np.float32)
    base = (base * 0.55).astype(np.uint8)                 # dimmer map: the numbers are the point
    pts, km, wp = mr.load_route("return.json")
    # TeslaFi legs (5 charges) vs OSRM waypoints (Breclav is an extra waypoint between Wien and Ostrava)
    bounds = [wp[0], wp[1], wp[2], wp[3], wp[5], wp[6], wp[7]]
    full = mr.line(base.copy(), pts, (150, 150, 150), 4)
    for i in pick:
        a, b = bounds[i], bounds[i + 1]
        done = mr.line(full.copy(), mr.upto(pts, km, a), BLUE, 6)
        for s in bounds[1:i + 1]:
            mr.stop_dot(done, mr.upto(pts, km, s)[-1])
        seg_i = (km >= a) & (km <= b)

        def frame(t):
            img = done.copy()
            k = mr.ease((t - 0.4) / 2.4)
            d_now = a + (b - a) * k
            part = mr.upto(pts, km, d_now)
            part = part[np.searchsorted(km, a):] if len(part) > np.searchsorted(km, a) else part[-1:]
            if seg_i.any():
                img = mr.line(img, part, AMBER, 8)
            mr.dot(img, mr.upto(pts, km, d_now)[-1], AMBER, 10)
            pil = Image.fromarray(img).convert("RGBA")
            layer = Image.new("RGBA", (W, H))
            d = ImageDraw.Draw(layer)
            al_uk = 1 - mr.ease((t - SWITCH) / 0.5)
            if al_uk > 0:
                panel(d, i, "uk", k, al_uk)
            if t > SWITCH:
                panel(d, i, "pl", 1.0, mr.ease((t - SWITCH) / 0.5))
            pil.alpha_composite(layer)
            return mr.fade(np.array(pil.convert("RGB")), t, LEN)

        if still:
            Image.fromarray(frame(SWITCH - 0.5)).save("%s/leg%d.png" % (CHECK, i + 1))
            print("still", i + 1)
            continue
        mr.OUT, mr.SUF = OUT, ""
        n = int(LEN * FPS)
        mr.encode("leg%d" % (i + 1), (frame(f / FPS) for f in range(n)), n)


if __name__ == "__main__":
    main()
