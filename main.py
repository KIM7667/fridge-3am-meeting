#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib procedural illustration. Draws a 2048x2048 supersampled scene,
downscales 2x2 to 1024x1024, and encodes a PNG with zlib+struct.
Deterministic: no clock, no randomness, no environment input.
"""
import math
import os
import struct
import sys
import zlib

SS = 2
OUT = 1024
W = OUT * SS
H = OUT * SS

# Palette
NAVY = (10, 14, 36)
NAVY2 = (16, 22, 52)
STEEL = (150, 168, 188)
STEEL_D = (96, 112, 134)
CAVITY = (226, 238, 245)
CAVITY_D = (196, 216, 230)
SHELF = (172, 198, 216)
INK = (24, 26, 40)
WARM = (255, 214, 110)
WARM_PALE = (255, 238, 180)
WHITE = (252, 252, 250)
GREEN = (74, 176, 84)
GREEN_D = (44, 128, 58)
GREEN_L = (150, 220, 140)
BROWN = (122, 78, 44)
BROWN_D = (84, 52, 28)
CHOC = (96, 54, 32)
CHOC_D = (66, 36, 20)
FROST = (255, 170, 196)
FROST_D = (240, 120, 160)
YELLOW = (255, 196, 44)
YELLOW_D = (232, 150, 26)
BLUE = (70, 140, 230)
BLUE_L = (150, 205, 255)
RED = (226, 74, 74)
CREAM = (255, 244, 214)
GREY = (120, 130, 145)


def s(v):
    return int(round(v * SS))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, c):
        if y < 0 or y >= H:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= W:
            x1 = W - 1
        if x1 < x0:
            return
        i0 = (y * W + x0) * 3
        i1 = (y * W + x1) * 3 + 3
        self.px[i0:i1] = bytes(c) * (x1 - x0 + 1)

    def _span_alpha(self, y, x0, x1, c, a):
        if y < 0 or y >= H:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= W:
            x1 = W - 1
        px = self.px
        ia = 1.0 - a
        r, g, b = c
        base = y * W * 3
        for x in range(x0, x1 + 1):
            i = base + x * 3
            px[i] = int(px[i] * ia + r * a)
            px[i + 1] = int(px[i + 1] * ia + g * a)
            px[i + 2] = int(px[i + 2] * ia + b * a)

    def fill(self, c):
        self.px[:] = bytes(c) * (W * H)

    def rect(self, x, y, w, h, c, alpha=None):
        x0, x1 = s(x), s(x + w) - 1
        for yy in range(s(y), s(y + h)):
            if alpha is None:
                self._span(yy, x0, x1, c)
            else:
                self._span_alpha(yy, x0, x1, c, alpha)

    def rrect(self, x, y, w, h, r, c):
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, c)

    def ellipse(self, cx, cy, rx, ry, c, alpha=None):
        cyi, ryi = s(cy), max(1, s(ry))
        cxi, rxi = s(cx), max(1, s(rx))
        for dy in range(-ryi, ryi + 1):
            t = dy / ryi
            dx = int(rxi * math.sqrt(max(0.0, 1.0 - t * t)))
            if alpha is None:
                self._span(cyi + dy, cxi - dx, cxi + dx, c)
            else:
                self._span_alpha(cyi + dy, cxi - dx, cxi + dx, c, alpha)

    def circle(self, cx, cy, r, c, alpha=None):
        self.ellipse(cx, cy, r, r, c, alpha)

    def polygon(self, pts, c, alpha=None):
        sp = [(s(x), s(y)) for x, y in pts]
        ys = [p[1] for p in sp]
        y0, y1 = max(0, min(ys)), min(H - 1, max(ys))
        n = len(sp)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, yy1 = sp[i]
                x2, yy2 = sp[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self._span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), c)
                else:
                    self._span_alpha(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), c, alpha)

    def line(self, x1, y1, x2, y2, w, c):
        d = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(d * SS))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c)

    def oline(self, x1, y1, x2, y2, w, c, o=4):
        self.line(x1, y1, x2, y2, w + 2 * o, INK)
        self.line(x1, y1, x2, y2, w, c)

    def arc(self, cx, cy, r, a0, a1, w, c):
        steps = max(4, int(abs(a1 - a0) * r * SS / 2))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2.0, c)

    def oellipse(self, cx, cy, rx, ry, c, o=4):
        self.ellipse(cx, cy, rx + o, ry + o, INK)
        self.ellipse(cx, cy, rx, ry, c)

    def ocircle(self, cx, cy, r, c, o=4):
        self.oellipse(cx, cy, r, r, c, o)

    def opolygon(self, pts, c, o=4):
        self.polygon(pts, c)
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            self.line(x1, y1, x2, y2, o * 2, INK)


def eye(cv, cx, cy, r, dx=0, dy=0, shocked=False):
    cv.ocircle(cx, cy, r, WHITE, o=3)
    pr = r * (0.34 if shocked else 0.46)
    cv.circle(cx + dx, cy + dy, pr, INK)
    cv.circle(cx + dx - pr * 0.3, cy + dy - pr * 0.35, pr * 0.34, WHITE)


def sweat(cv, cx, cy, sc=1.0):
    cv.polygon([(cx - 9 * sc, cy + 12 * sc), (cx + 9 * sc, cy + 12 * sc),
                (cx, cy - 16 * sc)], BLUE)
    cv.circle(cx, cy + 12 * sc, 10 * sc, BLUE)
    cv.circle(cx - 3 * sc, cy + 9 * sc, 3.5 * sc, BLUE_L)


def jar(cv, cx, base, w, h, body, lid):
    cv.rrect(cx - w / 2, base - h, w, h, 8, INK)
    cv.rrect(cx - w / 2 + 3, base - h + 3, w - 6, h - 6, 6, body)
    cv.rrect(cx - w / 2 - 2, base - h - 12, w + 4, 14, 4, lid)
    cv.rect(cx - w / 2 + 8, base - h + 14, 7, h - 26, (255, 255, 255))


def draw_clock(cv):
    cx, cy, r = 512, 72, 56
    cv.ocircle(cx, cy, r, WHITE, o=5)
    for k in range(12):
        a = k * math.pi / 6
        big = (k % 3 == 0)
        r0 = r - (16 if big else 11)
        cv.line(cx + r0 * math.cos(a), cy + r0 * math.sin(a),
                cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a),
                5 if big else 3, INK)
    # minute hand to 12, hour hand to 3
    cv.line(cx, cy, cx, cy - r + 12, 7, INK)
    cv.line(cx, cy, cx + r - 20, cy, 10, RED)
    cv.circle(cx, cy, 7, INK)


def draw_fridge(cv):
    cv.fill(NAVY)
    # faint stars / wall dots in the dark room
    for (x, y) in ((60, 60), (950, 50), (40, 300), (975, 340), (70, 700), (960, 760)):
        cv.circle(x, y, 4, NAVY2)
    # fridge body
    cv.rrect(76, 118, 872, 866, 26, INK)
    cv.rrect(84, 126, 856, 850, 22, STEEL)
    cv.rrect(112, 154, 800, 796, 16, INK)
    cv.rrect(120, 162, 784, 780, 13, CAVITY)
    # side shading
    cv.rect(120, 162, 26, 780, CAVITY_D)
    cv.rect(878, 162, 26, 780, CAVITY_D)
    # top light fixture
    cv.rrect(462, 162, 100, 26, 8, INK)
    cv.rrect(468, 166, 88, 18, 6, WARM)
    cv.circle(512, 196, 16, WARM)
    cv.circle(512, 196, 30, WARM_PALE, alpha=0.55)
    # light cone down to the middle shelf
    cv.polygon([(486, 200), (538, 200), (780, 692), (244, 692)], WARM_PALE, alpha=0.30)
    cv.ellipse(512, 692, 320, 44, WARM_PALE, alpha=0.35)
    # shelves
    for sy in (352, 692, 872):
        cv.rect(120, sy, 784, 14, INK)
        cv.rect(124, sy + 3, 776, 8, SHELF)
    # top shelf background jars (quiet)
    jar(cv, 210, 352, 62, 96, (200, 120, 90), STEEL_D)
    jar(cv, 300, 352, 52, 76, (140, 180, 120), STEEL_D)
    jar(cv, 730, 352, 56, 84, (220, 190, 110), STEEL_D)
    jar(cv, 818, 352, 48, 68, (150, 160, 210), STEEL_D)
    # bottom shelf dim items
    jar(cv, 240, 872, 70, 110, (170, 150, 130), STEEL_D)
    jar(cv, 780, 872, 64, 96, (130, 150, 170), STEEL_D)
    cv.rrect(430, 800, 170, 72, 10, INK)
    cv.rrect(436, 806, 158, 60, 8, (180, 200, 190))
    cv.rect(120, 706, 784, 236, NAVY, alpha=0.16)


def shadow(cv, cx, cy, rx):
    cv.ellipse(cx, cy, rx, 13, INK, alpha=0.22)


def draw_milk(cv):
    cx, base = 208, 692
    shadow(cv, cx, base + 4, 62)
    # carton: gable top + body
    cv.opolygon([(cx - 52, base), (cx - 52, base - 168), (cx, base - 216),
                 (cx + 52, base - 168), (cx + 52, base)], WHITE, o=4)
    cv.polygon([(cx - 52, base - 168), (cx, base - 216), (cx + 52, base - 168)], BLUE)
    cv.rect(cx - 52, base - 118, 104, 26, BLUE)
    cv.rect(cx - 52, base - 40, 104, 40, BLUE_L)
    # face: stern guard, eyes toward the cake (right)
    eye(cv, cx - 22, base - 140, 14, dx=5)
    eye(cv, cx + 22, base - 140, 14, dx=5)
    cv.line(cx - 36, base - 162, cx - 10, base - 154, 6, INK)
    cv.line(cx + 36, base - 162, cx + 10, base - 154, 6, INK)
    cv.line(cx - 14, base - 104, cx + 14, base - 104, 6, INK)
    # left arm akimbo
    cv.oline(cx - 50, base - 96, cx - 82, base - 60, 13, BLUE, o=3)
    cv.ocircle(cx - 84, base - 58, 11, WHITE, o=3)
    # right arm reaching toward the cake; the torch itself is drawn later,
    # after the pickle, so neither torch nor beam gets covered by it
    cv.oline(cx + 50, base - 84, cx + 88, base - 72, 13, BLUE, o=3)


def draw_pickle(cv):
    cx, base = 386, 692
    shadow(cv, cx, base + 4, 58)
    # body
    cv.oellipse(cx, base - 108, 54, 112, GREEN, o=5)
    cv.ellipse(cx - 22, base - 150, 12, 44, GREEN_L)
    for (bx, by) in ((cx + 26, base - 60), (cx - 30, base - 96), (cx + 18, base - 170)):
        cv.circle(bx, by, 6, GREEN_D)
    # detective hat
    cv.ellipse(cx, base - 218, 46, 30, BROWN_D)
    cv.oellipse(cx, base - 214, 44, 30, BROWN, o=4)
    cv.ellipse(cx, base - 196, 72, 13, INK)
    cv.ellipse(cx, base - 198, 70, 12, BROWN)
    cv.rect(cx - 44, base - 206, 88, 10, BROWN_D)
    # face: accusing, eyes toward cake (right)
    eye(cv, cx - 20, base - 158, 15, dx=6)
    eye(cv, cx + 20, base - 158, 15, dx=6)
    cv.line(cx - 34, base - 182, cx - 8, base - 174, 6, INK)
    cv.line(cx + 34, base - 182, cx + 8, base - 174, 6, INK)
    cv.arc(cx + 4, base - 118, 16, math.pi * 1.05, math.pi * 1.95, 6, INK)
    # left arm pointing at cake
    cv.oline(cx + 48, base - 120, cx + 104, base - 140, 13, GREEN_D, o=3)
    cv.ocircle(cx + 110, base - 142, 12, GREEN, o=3)
    cv.oline(cx + 118, base - 146, cx + 140, base - 150, 7, GREEN, o=2)
    # right arm holding magnifying glass up
    cv.oline(cx - 48, base - 118, cx - 88, base - 168, 13, GREEN_D, o=3)
    mx, my = cx - 104, base - 222
    cv.line(cx - 88, base - 168, mx + 26, my + 30, 13, BROWN_D)
    cv.ocircle(mx, my, 44, BLUE_L, o=6)
    cv.circle(mx, my, 36, (220, 245, 255), alpha=0.55)
    cv.arc(mx - 8, my - 8, 22, math.pi * 0.9, math.pi * 1.5, 6, WHITE)
    cv.ocircle(cx - 90, base - 170, 11, GREEN, o=3)


def draw_flashlight(cv):
    # Drawn after the pickle so the torch and its beam stay readable:
    # the beam crosses the pickle's belly (below its face) and lands on the cake.
    # beam: wide warm cone + brighter core, from lens to the suspect
    cv.polygon([(344, 602), (344, 624), (610, 540), (610, 680)], WARM, alpha=0.46)
    cv.polygon([(344, 607), (344, 619), (600, 565), (600, 655)], WARM_PALE, alpha=0.48)
    cv.circle(346, 613, 24, WARM_PALE, alpha=0.40)
    # torch body with flared head, gripped by the milk carton's hand
    cv.opolygon([(282, 604), (320, 598), (320, 628), (282, 632)], STEEL_D, o=3)
    cv.opolygon([(320, 596), (338, 600), (338, 626), (320, 630)], (90, 100, 118), o=3)
    cv.line(312, 600, 312, 628, 4, INK)
    # bright lens
    cv.ellipse(340, 613, 7, 14, WARM)
    cv.ellipse(341, 613, 3.5, 8, WHITE)
    # gripping hand over the body
    cv.ocircle(293, 618, 11, WHITE, o=3)


def draw_cake_spot(cv):
    # pool of torchlight on the suspect's body, over the crumb evidence
    cv.ellipse(596, 618, 58, 46, WARM_PALE, alpha=0.30)
    cv.ellipse(596, 618, 34, 26, WARM_PALE, alpha=0.25)


def draw_cake(cv):
    cx, base = 600, 692
    shadow(cv, cx, base + 4, 78)
    # one hand behind back (drawn first, peeking at left side)
    cv.oline(cx - 66, base - 92, cx - 96, base - 44, 12, CHOC_D, o=3)
    cv.ocircle(cx - 98, base - 40, 10, CHOC, o=3)
    # cake slice body
    cv.rrect(cx - 78, base - 170, 156, 170, 18, INK)
    cv.rrect(cx - 72, base - 164, 144, 158, 14, CHOC)
    cv.rect(cx - 72, base - 96, 144, 14, CREAM)
    cv.rect(cx - 72, base - 44, 144, 12, CREAM)
    # frosting top with drips
    cv.rrect(cx - 78, base - 188, 156, 44, 16, INK)
    cv.rrect(cx - 72, base - 182, 144, 32, 12, FROST)
    for dx, dl in ((-58, 26), (-28, 38), (4, 24), (36, 34), (62, 22)):
        cv.circle(cx + dx, base - 150, 11, FROST)
        cv.rect(cx + dx - 11, base - 168, 22, dl, FROST)
    # THE BITE: scalloped chunk missing from top-right corner, pale crumb inside.
    # Crumb circles sit inward; cut circles sit outward, leaving a crumb crescent.
    bite_c = (235, 238, 226)  # cavity tinted by the light cone behind the cake
    cv.circle(cx + 56, base - 166, 24, CREAM)
    cv.circle(cx + 34, base - 178, 18, CREAM)
    cv.circle(cx + 68, base - 144, 16, CREAM)
    cv.circle(cx + 80, base - 182, 34, bite_c)
    cv.circle(cx + 50, base - 198, 27, bite_c)
    cv.circle(cx + 88, base - 148, 25, bite_c)
    cv.arc(cx + 56, base - 166, 24, math.pi * 0.45, math.pi * 1.65, 7, INK)
    cv.arc(cx + 34, base - 178, 18, math.pi * 0.45, math.pi * 1.75, 7, INK)
    cv.arc(cx + 68, base - 144, 16, math.pi * 0.35, math.pi * 1.55, 7, INK)
    # tooth marks in the exposed crumb
    cv.arc(cx + 50, base - 160, 7, math.pi * 0.6, math.pi * 1.5, 3, CHOC_D)
    cv.arc(cx + 62, base - 150, 6, math.pi * 0.6, math.pi * 1.5, 3, CHOC_D)
    # face: nervous, pupils glancing left toward detective
    eye(cv, cx - 30, base - 118, 16, dx=-9, dy=-3)
    eye(cv, cx + 28, base - 118, 16, dx=-9, dy=-3)
    cv.line(cx - 46, base - 142, cx - 16, base - 148, 6, INK)
    cv.line(cx + 44, base - 148, cx + 14, base - 142, 6, INK)
    # wobbly guilty mouth
    pts = [(cx - 22, base - 78), (cx - 11, base - 84), (cx, base - 78),
           (cx + 11, base - 84), (cx + 22, base - 78)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 6, INK)
    # crumbs + frosting smear around mouth = evidence
    for (dx, dy, r) in ((-30, -66, 6), (-18, -60, 5), (26, -64, 6), (36, -72, 4),
                        (-38, -76, 4), (16, -58, 4)):
        cv.circle(cx + dx, base + dy, r, CHOC_D)
    cv.ellipse(cx + 34, base - 84, 13, 7, FROST)
    cv.ellipse(cx - 36, base - 88, 10, 6, FROST)
    # sweat drops
    sweat(cv, cx + 94, base - 104, 1.0)
    sweat(cv, cx - 72, base - 212, 0.85)
    sweat(cv, cx + 40, base - 222, 0.7)
    # front hand fidgeting
    cv.oline(cx + 70, base - 84, cx + 92, base - 52, 12, CHOC_D, o=3)
    cv.ocircle(cx + 94, base - 48, 10, CHOC, o=3)


def draw_egg(cv):
    cx, base = 735, 692
    shadow(cv, cx, base + 4, 48)
    cv.oellipse(cx, base - 88, 52, 92, WHITE, o=5)
    cv.ellipse(cx - 20, base - 130, 11, 30, (240, 248, 255))
    # shocked face
    eye(cv, cx - 20, base - 112, 16, shocked=True)
    eye(cv, cx + 20, base - 112, 16, shocked=True)
    cv.arc(cx - 20, base - 138, 14, math.pi * 1.15, math.pi * 1.85, 5, INK)
    cv.arc(cx + 20, base - 138, 14, math.pi * 1.15, math.pi * 1.85, 5, INK)
    cv.ocircle(cx, base - 66, 13, CHOC_D, o=3)
    cv.ellipse(cx - 34, base - 84, 10, 7, FROST)
    cv.ellipse(cx + 34, base - 84, 10, 7, FROST)
    # hands on cheeks
    cv.oline(cx - 48, base - 70, cx - 44, base - 96, 11, (230, 225, 210), o=3)
    cv.ocircle(cx - 44, base - 100, 10, WHITE, o=3)
    cv.oline(cx + 48, base - 70, cx + 44, base - 96, 11, (230, 225, 210), o=3)
    cv.ocircle(cx + 44, base - 100, 10, WHITE, o=3)


def draw_cheese(cv):
    cx, base = 838, 692
    shadow(cv, cx, base + 4, 52)
    # wedge with the tall side on the right, fully inside the cavity
    pts = [(cx - 52, base), (cx + 52, base), (cx + 52, base - 162)]
    cv.opolygon(pts, YELLOW, o=4)
    cv.polygon([(cx - 52, base), (cx + 52, base), (cx + 52, base - 26),
                (cx - 26, base - 26)], YELLOW_D)
    for (hx, hy, hr) in ((cx + 28, base - 58, 10), (cx + 8, base - 34, 8),
                         (cx + 40, base - 140, 8)):
        cv.circle(hx, hy, hr, YELLOW_D)
    # face on the tall side, eyes toward cake (left)
    eye(cv, cx + 12, base - 112, 12, dx=-5)
    eye(cv, cx + 40, base - 112, 12, dx=-5)
    cv.arc(cx + 26, base - 80, 13, math.pi * 1.1, math.pi * 1.9, 6, INK)
    # short pointing arm toward the cake, stopping clear of the egg's face
    cv.oline(cx - 14, base - 42, cx - 56, base - 58, 12, YELLOW_D, o=3)
    cv.ocircle(cx - 62, base - 60, 11, YELLOW, o=3)
    cv.oline(cx - 70, base - 64, cx - 78, base - 67, 7, YELLOW, o=2)


def draw_plate(cv):
    cx, cy = 492, 716
    cv.oellipse(cx, cy, 118, 30, WHITE, o=5)
    cv.ellipse(cx, cy - 2, 88, 20, (225, 235, 242))
    # crumbs left on the empty plate
    for (dx, dy, r) in ((-52, -4, 7), (-28, 4, 5), (6, -6, 6), (30, 3, 5),
                        (52, -3, 7), (-8, 6, 4), (66, 2, 4)):
        cv.circle(cx + dx, cy + dy, r, CHOC)
    cv.ellipse(cx + 18, cy - 8, 16, 6, FROST)
    # a few crumbs trailing toward the cake
    for (dx, dy, r) in ((140, 2, 5), (168, 6, 4), (196, 0, 5)):
        cv.circle(cx + dx, cy + dy, r, CHOC)


def render():
    cv = Canvas()
    draw_fridge(cv)
    draw_clock(cv)
    draw_milk(cv)
    draw_pickle(cv)
    draw_flashlight(cv)
    draw_cake(cv)
    draw_cake_spot(cv)
    draw_egg(cv)
    draw_cheese(cv)
    draw_plate(cv)
    # downscale 2x2 average
    out = bytearray(OUT * OUT * 3)
    px = cv.px
    stride = W * 3
    for y in range(OUT):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        ob = y * OUT * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = ob + 3 * x
            out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    row = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    png = encode_png(render())
    if os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = os.path.join(os.getcwd(), "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    # read-back verification
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (OUT, OUT), "bad dimensions %dx%d" % (w, h)
    assert len(data) <= 1048576, "PNG too large: %d bytes" % len(data)
    sys.stdout.write("wrote %s (%d bytes, %dx%d)\n" % (path, len(data), w, h))


if __name__ == "__main__":
    main()
