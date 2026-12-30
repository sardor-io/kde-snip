# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 sardor-io
"""Belgilangan joydagi matnni ilovaning o'zidan (AT-SPI) olish - rasmdan o'qimasdan.

Kirish (stdin, JSON): {"sel": [x, y, w, h], "wins": [{"pid", "x", "y", "w", "h"}, ...]}
  sel  - belgilangan joy, ekran koordinatalarida;
  wins - KWin oynalari (ichki qismi, ramkasiz), eng ustdagisi oxirida.
Chiqish (stdout, JSON): {"cut": "...", "pool": ["...", ...]}
  cut  - joylashuv bo'yicha kesib olingan matn (ilova koordinatalari to'g'ri bo'lsa aniq);
  pool - belgilangan joyga tegib turgan elementlarning to'liq matni. Ko'p ilovalar
         (masalan Konsole) koordinatalarni noto'g'ri beradi, shuning uchun snip OCR
         qatorlarini shu to'plamdan qidirib, harflarni ilovaning o'zidan oladi.

Wayland'da ilova o'zining ekrandagi joyini bilmaydi: AT-SPI faqat oyna ichidagi
koordinatani beradi. Shuning uchun KWin'dan olingan oyna joyini qo'shib hisoblaymiz.
"""
import json
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi  # noqa: E402

MAX_NODES = 6000
MAX_POOL = 300_000  # pool'dagi jami belgilar chegarasi
DEADLINE = time.monotonic() + 2.0
# matn interfeysi bo'lmagan elementlardan faqat shu rollarning nomini olamiz
NAME_ROLES = {"label", "static", "heading", "link", "push button", "toggle button", "check box",
              "radio button", "menu item", "page tab", "list item", "tree item", "button"}
WIN = Atspi.CoordType.WINDOW


def inter(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return (x1, y1, x2 - x1, y2 - y1) if x2 > x1 and y2 > y1 else None


def ext(acc):
    e = acc.get_extents(WIN)
    return (e.x, e.y, e.width, e.height)


class Collector:
    def __init__(self, sel):
        self.sel = sel  # oyna koordinatalarida
        self.frags = []  # (y, x, h, matn)
        self.nodes = 0
        self.pool = []
        self.pool_size = 0

    def add_pool(self, t):
        if t and self.pool_size < MAX_POOL:
            self.pool.append(t)
            self.pool_size += len(t)

    def text_in_sel(self, acc, r):
        """Matnli element: faqat belgilangan joyga tushgan qismini olamiz."""
        n = Atspi.Text.get_character_count(acc)
        if not n:
            return False
        inside = inter(r, self.sel)
        if inside or r[2] <= 0:
            self.add_pool(Atspi.Text.get_text(acc, 0, min(n, 100_000)))
        if inside == r:  # butunlay ichida
            parts = [(r, Atspi.Text.get_text(acc, 0, n))]
        else:
            parts = self.lines_in_sel(acc, n)
            # qatorlarini bera olmaydigan ilovalar: element yarmidan ko'pi ichida bo'lsa - butunini
            if parts is None:
                parts = []
                if inside and inside[2] * inside[3] * 2 >= r[2] * r[3]:
                    parts = [(r, Atspi.Text.get_text(acc, 0, n))]
        got = False
        for br, t in parts:
            t = t.replace("￼", "").strip()
            if t:
                self.frags.append((br[1], br[0], br[3], t))
                got = True
        return got

    def lines_in_sel(self, acc, n):
        """Qisman tushgan matn: qatorma-qator yuramiz, belgilangan joyga tushgan qatorlarni
        chap/o'ng chegarasi bo'yicha kesib olamiz. Qatorlarni bera olmasa - None."""
        sx, sy, sw, sh = self.sel
        parts, off, steps = [], 0, 0
        while off < n and steps < 3000 and time.monotonic() < DEADLINE:
            steps += 1
            ln = Atspi.Text.get_string_at_offset(acc, off, Atspi.TextGranularity.LINE)
            if ln is None or ln.end_offset <= off:
                return parts or None
            b = Atspi.Text.get_range_extents(acc, ln.start_offset, ln.end_offset, WIN)
            if b.height <= 0:
                return parts or None
            if b.y >= sy + sh:  # belgilangan joydan pastga o'tdik
                break
            if b.y + b.height > sy:
                mid = b.y + b.height // 2
                a, z = ln.start_offset, ln.end_offset
                if b.x < sx:
                    o = Atspi.Text.get_offset_at_point(acc, sx, mid, WIN)
                    a = o if o >= 0 else a
                if b.x + b.width > sx + sw:
                    o = Atspi.Text.get_offset_at_point(acc, sx + sw - 1, mid, WIN)
                    z = o + 1 if o >= 0 else z
                if z > a:
                    t = Atspi.Text.get_text(acc, a, z).rstrip("\n")
                    if t.strip():
                        parts.append(((b.x, b.y, b.width, b.height), t))
            off = ln.end_offset
        return parts

    def walk(self, acc):
        """Pastdan yuqoriga: bolalarida matn bo'lsa, otaning o'zinikini olmaymiz (takror bo'lmasin)."""
        if self.nodes >= MAX_NODES or time.monotonic() > DEADLINE:
            return False
        self.nodes += 1
        try:
            st = acc.get_state_set()
            if not st.contains(Atspi.StateType.SHOWING):
                return False
            r = ext(acc)
            if r[2] > 0 and r[3] > 0 and not inter(r, self.sel):
                return False  # butunlay tashqarida - ichiga kirmaymiz
            got = False
            for i in range(acc.get_child_count()):
                c = acc.get_child_at_index(i)
                if c is not None and self.walk(c):
                    got = True
            if got:
                return True
            if acc.get_text_iface() is not None:
                return self.text_in_sel(acc, r)
            name = (acc.get_name() or "").strip()
            if name and acc.get_role_name() in NAME_ROLES and r[2] > 0 and inter(r, self.sel):
                self.frags.append((r[1], r[0], r[3], name))
                self.add_pool(name)
                return True
        except Exception:
            pass
        return False

    def result(self):
        """Bo'laklarni qatorlarga yig'amiz: yuqoridan pastga, chapdan o'ngga."""
        lines = []
        for y, x, h, t in sorted(self.frags):
            if lines and abs(lines[-1][0] - y) <= max(4, h // 2) and "\n" not in t:
                lines[-1][1].append((x, t))
            else:
                lines.append([y, [(x, t)]])
        return "\n".join(" ".join(t for _, t in sorted(parts)) for _, parts in lines).strip()


def find_frame(app, w):
    """Ilovaning shu KWin oynasiga mos keladigan oynasi (o'lchami bo'yicha)."""
    best, best_d = None, None
    for i in range(app.get_child_count()):
        f = app.get_child_at_index(i)
        try:
            st = f.get_state_set()
            if not st.contains(Atspi.StateType.SHOWING):
                continue
            r = ext(f)
            d = abs(r[2] - w["w"]) + abs(r[3] - w["h"])
            if st.contains(Atspi.StateType.ACTIVE):
                d -= 1
            if best_d is None or d < best_d:
                best, best_d = f, d
        except Exception:
            continue
    return best if best_d is not None and best_d < 80 else None


def main():
    data = json.load(sys.stdin)
    sel = data["sel"]
    Atspi.set_timeout(800, 800)
    desktop = Atspi.get_desktop(0)
    apps = {}
    for i in range(desktop.get_child_count()):
        a = desktop.get_child_at_index(i)
        try:
            apps.setdefault(a.get_process_id(), []).append(a)
        except Exception:
            pass
    out, pool, covered = [], [], []
    for w in reversed(data["wins"]):  # eng ustdagi oynadan boshlab
        wr = (w["x"], w["y"], w["w"], w["h"])
        part = inter(wr, sel)
        if not part or any(inter(part, c) == part for c in covered):
            continue  # belgilangan joyga tushmaydi yoki ustidagi oyna yopib turibdi
        covered.append(wr)
        for app in apps.get(w["pid"], []):
            frame = find_frame(app, w)
            if frame is None:
                continue
            col = Collector((part[0] - w["x"], part[1] - w["y"], part[2], part[3]))
            col.walk(frame)
            t = col.result()
            pool += col.pool
            if t or col.pool:
                if t:
                    out.append(t)
                break
    json.dump({"cut": "\n".join(out), "pool": pool}, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
