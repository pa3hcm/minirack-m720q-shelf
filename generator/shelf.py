#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ernest Neijenhuis
# SPDX-License-Identifier: CC-BY-NC-4.0
"""
minirack-m720q-shelf - 1U shelf for a Lenovo ThinkCentre M720q Tiny in the minirack.

Same construction as minirack-raspberrypi-shelf: a 4 mm plywood front panel, floor
and two tapered side walls, glued. No printed parts and no screws:
  - The M720q lies flat, its front bezel just behind the front panel. A large window
    in the panel shows the whole port strip and the power button, whatever their
    exact positions.
  - Its rubber feet are removed, so it lies flat on the floor (37 mm with feet is too
    tall for 1U). Two low plywood guides along its sides and two small stops behind
    the outer 5 mm of its rear corners (clear of the rear ports) keep it in place,
    with tabs into the floor like the side walls.
  - The rear bottom tabs of the side walls reach 3 mm below the floor: these feet
    rest on a pair of the minirack's rear support brackets (grid column Y = 170).

Generates:
  ../laser/*.svg, *.dxf      cut files (each part + nested 600 x 400 sheets), kerf-compensated;
                             front-panel lettering as filled shapes (SVG black fill, DXF layer ENGRAVE)
  ../assembly/*.stl          the shelf assembled, with the M720q
  ../assembly/viewer.html    interactive 3D viewer
  ../assembly/fit_report.md  dimensions, design rules, fit in the minirack at every U

Requirements:  pip install manifold3d numpy ezdxf
Usage:         python3 shelf.py [--thickness 4.0] [--kerf 0.15] [--guide-h 8] ...

Unit coordinates (mm), same as the Pi shelf and minirack-topfan:
  x = width, 0 = rack centre line (+ = right when seen from the front)
  y = depth, 0 = rail mounting plane (back face of the front panel), + = backwards
  z = height, 0 = bottom edge of the front panel (= U boundary + 0.4 mm)
"""
import argparse
import importlib.util
import math
import os
import struct
import sys

import numpy as np
from manifold3d import CrossSection, FillRule, Manifold, OpType, JoinType

# --------------------------------------------------------------------------- #
# 10" rack standard and the minirack interface
# --------------------------------------------------------------------------- #
U = 44.45
PANEL_W, PANEL_H = 254.0, 43.66      # 1U front panel
HOLE_SPACING = 236.5                 # 10" rack hole centres
RAIL_OPENING = 220.5                 # minirack: clear width between the rails
U_TOP = U - 0.4                      # z of the next U boundary above
OPENING_MAX_X = 104.0                # front-panel cut-outs stay inside the rail opening
SHEET_W, SHEET_H, SHEET_MARGIN, SHEET_GAP = 600.0, 400.0, 10.0, 6.0
# minirack rear support bracket (minirack.py: part_bracket, BRACKET_REACH, grid_cols).
# Only used when ../minirack is missing; otherwise read from its generator.
BRACKET_REACH, BRACKET_L, BRACKET_Y0 = 30.0, 43.0, -9.0   # ledge reach from the side panel, length, start vs grid hole
RACK_INNER_X = 130.25                # minirack: side panel inner face, |x| from the rack centre
RACK_REAR_Y = 236.0                  # minirack: rear panel front face, behind the rail face
GRID_COLS = [95.0 + 25 * i for i in range(6)]   # minirack: bracket grid columns (global Y)
RAIL_FACE_Y = 8.0                    # minirack: rail face behind the cabinet front

DEFAULTS = dict(
    thickness=4.0,         # measured thickness of the 4 mm plywood        <-- MEASURE YOURS
    kerf=0.15,             # laser kerf for 4 mm ply
    slot_clear=0.15,       # extra play in mortises
    body_w=214.0,          # floor width (must pass between the rails: <= 218.5); same as the Pi shelf
    body_d=196.0,          # floor depth behind the rail plane: ends with the bracket ledge (column 4)
    floor_z=3.0,           # underside of the floor (3 mm of panel under the finger slots)
    wall_inset=2.0,        # side walls this far inside the floor edge (their feet stand on the bracket ledges)
    wall_h_front=28.0,     # side wall height above the floor, at the front
    wall_h_rear=16.0,      # ... and at the rear (16: 4 mm of wall above the rear stops' slots)
    bracket_col=3,         # minirack bracket grid column the shelf rests on (0-based: 3 = Y 170, as the minirack's shelf)
    # Lenovo ThinkCentre M720q Tiny (PSREF: 179 x 183 x 34.5 mm, 37 mm with rubber feet, 1.32 kg)
    pc_w=179.0,            # width
    pc_d=183.0,            # depth, bezel front to rear face
    pc_h=34.5,             # height without the rubber feet
    pc_x=0.0,              # centre x
    pc_front_gap=0.5,      # bezel front behind the panel back: the panel never presses on it
    # retention (owner: rubber feet removed, the case lies on the floor): plywood on edge,
    # tabs into floor mortises, glued. Side guides along the case, stops behind its rear corners.
    guide_h=8.0,           # side guides: height above the floor
    guide_play=0.5,        # case side -> guide, each side
    guide_y0=15.0,         # front end of the guides (behind the panel back)
    guide_tab=20.0,        # tab length into the floor (2 per guide, 1 per stop: stop_tab)
    stop_reach=5.0,        # rear stops: how far they reach in from the case's side, behind its rear face
                           # (the first rear feature is ~6 mm in: REAR_PORTS)
    stop_h=6.0,            # rear stops: height above the floor
    stop_play=0.5,         # case rear face -> stop
    stop_tab=6.0,          # rear stop tab length (into the floor)
    stop_h_out=10.0,       # rear stops: height outside the case, from the guide to the side wall
    wall_slot_z=4.0,       # the stop's tab through the side wall: bottom of the slot above the floor
    port_margin=1.5,       # rear stops keep this far from every rear port opening (plug overmould)
    # front panel window over the bezel
    win_w=172.0,           # width (the panel covers the case edges, 3.5 mm a side)
    win_z0=0.0,            # bottom; 0 = 4 mm of panel above the floor finger slots
    win_z1=38.5,           # top
    win_r=2.0,             # corner radius
    # floor
    vent_hex=10.0,         # floor vents: hexagon across the flats (as the minirack's top panel)
    vent_web=3.5,          # web between the hexagons
    vent_skip_front=1,     # vent rows left out nearest the front panel (as the Pi shelf)
    floor_tabs=4,          # floor fingers into the front panel, spread evenly between the side walls
    # engraving on the front panel: Poppins (SIL OFL 1.1, in generator/fonts/)
    font_bold="Poppins-Bold.ttf",
    font_italic="Poppins-Italic.ttf",
    brand_bold="HCM",      # top right: bold part ...
    brand_italic="rack",   # ... followed by the italic part
    title="ThinkCentre M720q Shelf",   # top left, italic
    engrave_h=2.4,         # cap height of the top line
    engrave_top=1.0,       # panel top edge -> top of the tallest letter
    frame_w=0.4,           # engraved lines: width
    frame_gap=1.5,         # gap in the line around the text
    frame_stub=3.0,        # line between the corner and the text
    frame_cut=0.4,         # lines -> nearest cut edge
    shelves=1,             # shelves to cut
)

ENGRAVE_D = 0.3                      # 3D model only: depth of the engraved lettering
CABLE_ROOM_MIN = 40.0                # rear plugs + bend behind the M720q, to the rack's rear panel


class Cfg:
    def __init__(self, **kw):
        p = dict(DEFAULTS)
        p.update({k: v for k, v in kw.items() if v is not None})
        self.__dict__.update(p)
        T = self.T = self.thickness
        self.hw = self.body_w / 2
        self.wo = self.hw - self.wall_inset            # side wall outer face |x|
        self.wi = self.wo - T                          # side wall inner face |x|
        self.floor_top = self.floor_z + T
        # floor fingers (20 wide) into the front panel, evenly spread between the side walls
        pitch = 2 * self.wi / self.floor_tabs
        self.floor_front_tabs = [-self.wi + pitch * (i + 0.5) for i in range(self.floor_tabs)]
        # minirack rear bracket ledge in unit coordinates (column bracket_col)
        self.ledge_y0 = GRID_COLS[self.bracket_col] + BRACKET_Y0 - RAIL_FACE_Y
        self.ledge_y1 = self.ledge_y0 + BRACKET_L
        self.ledge_x = RACK_INNER_X - BRACKET_REACH    # inner edge of the ledges, |x|
        # wall bottom tabs; the rear one is the foot on the bracket ledge, inside the ledge
        self.wall_bottom_tabs = [(20.0, 50.0), (self.ledge_y0 + 3.0, min(self.ledge_y1, self.body_d) - 10.0)]
        self.wall_front_tab = (3.0, 13.0)              # z range above the floor top
        # M720q
        self.pc_x0, self.pc_x1 = self.pc_x - self.pc_w / 2, self.pc_x + self.pc_w / 2
        self.pc_y0 = self.pc_front_gap
        self.pc_y1 = self.pc_y0 + self.pc_d
        self.pc_z0 = self.floor_top                    # the case lies on the floor (rubber feet removed)
        self.pc_z1 = self.pc_z0 + self.pc_h
        # side guides (y, z parts at |x| gi ... go) and rear stops (x, z parts at y sy0 ... sy1)
        self.gi = self.pc_w / 2 + self.guide_play               # guide inner face, |x - pc_x|
        self.go = self.gi + T
        self.sy0 = self.pc_y1 + self.stop_play                  # rear stop front face
        self.sy1 = self.sy0 + T
        self.guide_y1 = self.sy0                                # guides end against the stops' front face
        gt = self.guide_tab
        self.guide_tabs = [(self.guide_y0 + 10.0, self.guide_y0 + 10.0 + gt), (self.guide_y1 - 10.0 - gt, self.guide_y1 - 10.0)]
        # stops: behind the guide's end, from its outer face to stop_reach in from the case's side
        # stops: from the side wall's outer face (a tab through the wall, flush) to stop_reach
        # in from the case's side; 10 mm high outside the case, stop_h behind it
        self.stops = [(-self.wo, self.pc_x0 + self.stop_reach), (self.pc_x1 - self.stop_reach, self.wo)]
        self.stop_w = self.stops[0][1] - self.stops[0][0]
        self.stop_low = self.stop_reach + self.guide_play       # low part, behind the case corner
        # floor tab under the part between the guide's outer face and the case corner
        fc = self.pc_x0 - self.guide_play - T + (T + self.stop_low) / 2
        self.stop_tabs = [(fc - self.stop_tab / 2, fc + self.stop_tab / 2),
                          (2 * self.pc_x - fc - self.stop_tab / 2, 2 * self.pc_x - fc + self.stop_tab / 2)]
        self.wall_slot = (self.floor_top + self.wall_slot_z, self.floor_top + self.stop_h_out)   # z range
        # window: 4 mm of panel above the finger slots
        if not self.win_z0:
            self.win_z0 = math.ceil((self.floor_top + 4.0) * 2) / 2


# --------------------------------------------------------------------------- #
# 2D helpers
# --------------------------------------------------------------------------- #

def union(items):
    items = [i for i in items if i is not None]
    return CrossSection.batch_boolean(items, OpType.Add) if items else CrossSection()


def rect(x0, y0, x1, y1):
    return CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))


def circle(cx, cy, d, seg=None):
    return CrossSection.circle(d / 2, seg or max(24, int(d * 5))).translate((cx, cy))


def stadium(cx, cy, length, width, angle=0.0):
    c = CrossSection.circle(width / 2, 24)
    off = (length - width) / 2
    return CrossSection.batch_hull([c.translate((-off, 0)), c.translate((off, 0))]).rotate(angle).translate((cx, cy))


def rrect(cx, cy, w, h, r):
    r = min(r, w / 2 - 0.001, h / 2 - 0.001)
    c = CrossSection.circle(r, 32)
    dx, dy = w / 2 - r, h / 2 - r
    return CrossSection.batch_hull([c.translate((sx * dx + cx, sy * dy + cy)) for sx in (-1, 1) for sy in (-1, 1)])


def polygon(pts):
    return CrossSection([pts])


def mortise(x0, y0, x1, y1, c: Cfg):
    k = c.slot_clear / 2
    return rect(x0 - k, y0 - k, x1 + k, y1 + k)


# --------------------------------------------------------------------------- #
# Laser parts (all 4 mm plywood)
# --------------------------------------------------------------------------- #

def window(c: Cfg):
    return rrect(c.pc_x, (c.win_z0 + c.win_z1) / 2, c.win_w, c.win_z1 - c.win_z0, c.win_r)


def front_panel(c: Cfg):
    """(x, z), seen from the front."""
    s = rrect(0, PANEL_H / 2, PANEL_W, PANEL_H, 2.0)
    cuts = [stadium(sx * HOLE_SPACING / 2, U / 2 - 0.4, 10.0, 6.6) for sx in (-1, 1)]
    cuts.append(window(c))
    for x in c.floor_front_tabs:
        cuts.append(mortise(x - 10, c.floor_z, x + 10, c.floor_top, c))
    for sx in (-1, 1):
        a, b = sorted((sx * c.wi, sx * c.wo))
        cuts.append(mortise(a, c.floor_top + c.wall_front_tab[0], b, c.floor_top + c.wall_front_tab[1], c))
    return s - union(cuts)


# Rear ports of the M720q, scaled from Lenovo's rear-view drawing (User Guide and
# Hardware Maintenance Manual, Figure 2; schematic, about +/- 1-2 mm). Lying flat, the
# port row runs along the bottom. (name, from one side a0, a1, above the case's
# underside z0, z1), mm. The other side is checked mirrored, so the orientation of the
# drawing doesn't matter.
REAR_PORTS = [
    ("Wi-Fi antenna slot", 6.3, 12.4, 9.0, 15.8),
    ("Ethernet", 16.2, 31.5, 3.6, 14.6),
    ("USB 3.1 Gen 2", 34.9, 48.4, 8.1, 14.6),
    ("USB 3.1 Gen 2", 51.8, 65.3, 8.1, 14.6),
    ("USB 3.1 Gen 1", 69.4, 82.2, 8.1, 14.6),
    ("HDMI", 85.6, 100.2, 8.1, 14.6),
    ("USB 3.1 Gen 1", 107.7, 120.5, 8.1, 14.6),
    ("DisplayPort", 127.9, 145.3, 8.1, 13.7),
    ("power", 150.5, 162.6, 7.9, 13.7),
    ("cover screw", 170.0, 175.7, 11.3, 17.1),
]


def rear_port_clearance(c: Cfg):
    """Smallest gap between a rear stop (0 ... stop_reach from the case side, 0 ...
    stop_h above the case's underside) and a rear port grown by port_margin, over
    both ports lists (as drawn and mirrored). Returns (gap, nearest port text, note);
    gap < 0 means overlap."""
    best = None
    for name, a0, a1, z0, z1 in REAR_PORTS:
        for b0, b1 in ((a0, a1), (c.pc_w - a1, c.pc_w - a0)):
            m = c.port_margin
            dx = (b0 - m) - c.stop_reach                     # port zone right of the stop
            dz = (z0 - m) - (c.floor_top - c.pc_z0 + c.stop_h)
            gap = max(dx, dz)                                # separated along x or along z
            if best is None or gap < best[0]:
                best = (gap, f"{name} at {b0:.1f} ... {b1:.1f} mm in, {z0:.1f} ... {z1:.1f} mm up")
    return best[0], best[1], "Lenovo's rear-view drawing, +/- 1-2 mm"


def retention_mortises(c: Cfg):
    """Floor mortises (x0, y0, x1, y1) for the side guides and the rear stops."""
    out = []
    for sx in (-1, 1):
        a, b = sorted((c.pc_x + sx * c.gi, c.pc_x + sx * c.go))
        out += [(a, y0, b, y1) for y0, y1 in c.guide_tabs]
    out += [(x0, c.sy0, x1, c.sy1) for x0, x1 in c.stop_tabs]
    return out


def floor_vents(c: Cfg):
    """Hexagon vents (honeycomb, like the minirack's top/bottom panels) over the
    floor, minus every hexagon that comes too close to an edge, a side wall, a
    guide or a rear stop."""
    inner = rect(-c.hw + 6, 6, c.hw - 6, c.body_d - 6)                  # 6 mm from the edges
    keep = []
    for sx in (-1, 1):
        a, b = sorted((sx * c.wi, sx * c.wo))
        keep.append(rect(a - 3, 0, b + 3, c.body_d))                     # 3 mm from the side walls
    for sx in (-1, 1):                                                   # 3 mm from the guides (full length)
        a, b = sorted((c.pc_x + sx * c.gi, c.pc_x + sx * c.go))
        keep.append(rect(a - 3, c.guide_y0 - 3, b + 3, c.guide_y1 + 3))
    keep += [rect(x0 - 3, c.sy0 - 3, x1 + 3, c.sy1 + 3) for x0, x1 in c.stops]
    keep = union(keep)
    r = c.vent_hex / math.sqrt(3)
    px = c.vent_hex + c.vent_web
    py = px * math.sqrt(3) / 2
    gd = c.body_d
    ny = int((gd - 2 * r) // py) + 1
    y_first = (gd - (ny - 1) * py) / 2
    rows = []
    for j in range(ny):
        y = y_first + j * py
        off = px / 2 if j % 2 else 0.0
        k = int(c.hw // px) + 1
        row = []
        for i in range(-k, k + 1):
            h = CrossSection.circle(r, 6).rotate(30).translate((i * px + off, y))
            if (h - inner).area() < 0.01 and (h ^ keep).area() < 0.01:
                row.append(h)
        if row:
            rows.append(row)
    return [h for row in rows[c.vent_skip_front:] for h in row]


def floor_plate(c: Cfg):
    """(x, y). Front fingers into the panel, mortises for the walls, the side
    guides and the rear stops, and the vents."""
    T = c.T
    s = union([rect(-c.hw, 0, c.hw, c.body_d)] + [rect(x - 10, -T, x + 10, 0.01) for x in c.floor_front_tabs])
    cuts = []
    for sx in (-1, 1):
        a, b = sorted((sx * c.wi, sx * c.wo))
        for y0, y1 in c.wall_bottom_tabs:
            cuts.append(mortise(a, y0, b, y1, c))
    cuts += [mortise(*m, c) for m in retention_mortises(c)]
    cuts += floor_vents(c)
    return s - union(cuts)


def side_wall(c: Cfg):
    """(y, z). Tapered gusset; same part for both sides (flip one over). The rear
    bottom tab reaches down to z = 0: the foot that rests on the bracket ledge."""
    T = c.T
    z0 = c.floor_top
    body = polygon([(0, z0), (c.body_d, z0), (c.body_d, z0 + c.wall_h_rear), (0, z0 + c.wall_h_front)])
    (a0, a1), (b0, b1) = c.wall_bottom_tabs
    tabs = [rect(a0, c.floor_z, a1, z0 + 0.01), rect(b0, 0.0, b1, z0 + 0.01)]
    tabs.append(rect(-T, z0 + c.wall_front_tab[0], 0.01, z0 + c.wall_front_tab[1]))
    slot = mortise(c.sy0, c.wall_slot[0], c.sy1, c.wall_slot[1], c)    # the rear stop's tab goes through
    return union([body] + tabs) - slot


def side_guide(c: Cfg):
    """(y, z). Low strip on edge along the case side, two tabs into the floor;
    same part for both sides. The top front corner is chamfered as a lead-in."""
    z0, z1 = c.floor_top, c.floor_top + c.guide_h
    body = polygon([(c.guide_y0, z0), (c.guide_y1, z0), (c.guide_y1, z1), (c.guide_y0 + 3, z1), (c.guide_y0, z1 - 3)])
    return union([body] + [rect(a, c.floor_z, b, z0 + 0.01) for a, b in c.guide_tabs])


def rear_stop(c: Cfg):
    """(x, z), local x from 0 (outer end, flush with the side wall's outer face) to
    stop_w (stop_reach in behind the case corner). A tab through the side wall's slot,
    stop_h_out high between the wall and the case, stop_h behind the case corner (clear
    of the rear ports), and one tab into the floor."""
    z0, T = c.floor_top, c.T
    xi = c.stop_w - c.stop_low                       # case side - guide_play
    tc = (c.stop_tabs[0][0] + c.stop_tabs[0][1]) / 2 - c.stops[0][0]
    return union([rect(0, c.wall_slot[0], T + 0.01, c.wall_slot[1]),                  # through the wall
                  rect(T, z0, xi + 0.01, z0 + c.stop_h_out),                           # wall ... case side
                  rect(xi, z0, c.stop_w, z0 + c.stop_h),                               # behind the case corner
                  rect(tc - c.stop_tab / 2, c.floor_z, tc + c.stop_tab / 2, z0 + 0.01)])


# --------------------------------------------------------------------------- #
# Engraving: text outlines from the font files (fontTools comes with ezdxf)
# --------------------------------------------------------------------------- #

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")   # Poppins + its OFL.txt


def find_font(name):
    for p in (os.path.join(FONT_DIR, name), name):
        if name and os.path.isfile(p):
            return p
    return None


_FONTS = {}


def load_font(path):
    from fontTools.ttLib import TTFont
    if path not in _FONTS:
        _FONTS[path] = TTFont(path)
    return _FONTS[path]


def cap_ratio(font):
    upm = font["head"].unitsPerEm
    cap = getattr(font["OS/2"], "sCapHeight", 0) if "OS/2" in font else 0
    if not cap:
        from fontTools.pens.boundsPen import BoundsPen
        gs = font.getGlyphSet()
        bp = BoundsPen(gs)
        gs[font.getBestCmap()[ord("H")]].draw(bp)
        cap = bp.bounds[3]
    return cap / upm


def text_outline(runs, em):
    """[(font, text), ...] set one after the other at em size (mm): CrossSection,
    baseline at y = 0, pen starting at x = 0. Curves flattened to 0.05 mm steps."""
    from fontTools.pens.basePen import BasePen

    class Flat(BasePen):
        def __init__(self, gs, k, dx):
            super().__init__(gs)
            self.k, self.dx, self.polys, self.cur = k, dx, [], []

        def _pt(self, p):
            self.cur.append((p[0] * self.k + self.dx, p[1] * self.k))

        def _moveTo(self, p):
            self.cur = []
            self._pt(p)

        def _lineTo(self, p):
            self._pt(p)

        def _curveToOne(self, p1, p2, p3):
            p0 = self._getCurrentPoint()
            n = max(4, int(math.dist(p0, p3) * self.k / 0.05))
            for i in range(1, n + 1):
                t = i / n
                u = 1 - t
                self._pt(tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * cc + t**3 * d
                               for a, b, cc, d in zip(p0, p1, p2, p3)))

        def _qCurveToOne(self, p1, p2):
            p0 = self._getCurrentPoint()
            n = max(4, int(math.dist(p0, p2) * self.k / 0.05))
            for i in range(1, n + 1):
                t = i / n
                u = 1 - t
                self._pt(tuple(u * u * a + 2 * u * t * b + t * t * d for a, b, d in zip(p0, p1, p2)))

        def _closePath(self):
            if len(self.cur) >= 3:
                self.polys.append(self.cur)
            self.cur = []

        _endPath = _closePath

    polys, x = [], 0.0
    for font, txt in runs:
        k = em / font["head"].unitsPerEm
        gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
        for ch in txt:
            g = cmap.get(ord(ch), ".notdef")
            pen = Flat(gs, k, x)
            gs[g].draw(pen)
            polys += pen.polys
            x += hmtx[g][0] * k
    return CrossSection(polys, FillRule.NonZero) if polys else CrossSection()


def place_text(cs, x=None, x1=None, xc=None, zb=None, zc=None):
    b = cs.bounds()
    dx = (x - b[0]) if x is not None else (x1 - b[2]) if x1 is not None else xc - (b[0] + b[2]) / 2
    dz = zb if zb is not None else zc - (b[1] + b[3]) / 2
    return cs.translate((dx, dz))


def engraving(c: Cfg):
    items = engraving_items(c)
    return union([cs for _, cs in items]) if items else None


def engraving_items(c: Cfg):
    """[(name, outline)]: brand top right (bold + italic), shelf title top left
    (italic), and the frame as on the Pi shelf: vertical lines just outside the side
    walls, joined by a horizontal line at the top line's mid-height with gaps around
    the text. [] without the fonts."""
    fb, fi = find_font(c.font_bold), find_font(c.font_italic)
    if not fb or not fi:
        return []
    b, i = load_font(fb), load_font(fi)
    em = c.engrave_h / cap_ratio(b)
    brand = text_outline([(b, c.brand_bold), (i, c.brand_italic)], em)
    title = text_outline([(i, c.title)], em)
    top = max(brand.bounds()[3], title.bounds()[3])
    zb = PANEL_H - c.engrave_top - top
    xs = c.wo + c.slot_clear / 2 + c.frame_cut + c.frame_w / 2
    ex = xs - c.frame_w / 2 - c.frame_stub - c.frame_gap
    out = [("brand", place_text(brand, x1=ex, zb=zb)), ("title", place_text(title, x=-ex, zb=zb))]
    w = c.frame_w
    zl = zb + c.engrave_h / 2
    tb, bb = out[1][1].bounds(), out[0][1].bounds()
    segs = [(-xs, tb[0] - c.frame_gap), (tb[2] + c.frame_gap, bb[0] - c.frame_gap), (bb[2] + c.frame_gap, xs)]
    lines = [rect(a - w / 2, zl - w / 2, b2 + w / 2, zl + w / 2) for a, b2 in segs if b2 > a]
    lines += [rect(sx * xs - w / 2, 0, sx * xs + w / 2, zl + w / 2) for sx in (-1, 1)]
    cuts = rect(-PANEL_W, -PANEL_H, PANEL_W, 2 * PANEL_H) - front_panel(c)
    out.append(("frame", union(lines) - cuts.offset(c.frame_cut, JoinType.Miter, 2.0)))
    return out


# --------------------------------------------------------------------------- #
# 3D helpers
# --------------------------------------------------------------------------- #

def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(d, h, seg=40):
    return Manifold.cylinder(h, d / 2, d / 2, seg)


def munion(items):
    return Manifold.batch_boolean([i for i in items if i is not None], OpType.Add)


def ext_xy(cs, z0, z1):
    return Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def ext_xz(cs, y0, y1):
    """CrossSection in (x, z) extruded along y from y0 to y1."""
    return Manifold.extrude(cs, y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def ext_yz(cs, x0, x1):
    """CrossSection in (y, z) extruded along x from x0 to x1."""
    return Manifold.extrude(cs, x1 - x0).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])


# --------------------------------------------------------------------------- #
# Assembly
# --------------------------------------------------------------------------- #

def pc_model(c: Cfg):
    """M720q envelope (rubber feet removed): the case and a slightly recessed bezel
    face. The port positions are not modelled (Lenovo publishes no drawing)."""
    x0, x1, y0, y1, z0, z1 = c.pc_x0, c.pc_x1, c.pc_y0, c.pc_y1, c.pc_z0, c.pc_z1
    case = box(x0, y0 + 1.0, z0, x1, y1, z1) + box(x0 + 1.5, y0, z0 + 1.5, x1 - 1.5, y0 + 1.01, z1 - 1.5)
    return case


def assemble(c: Cfg):
    """{key: Manifold} in unit coordinates."""
    T = c.T
    A = {}
    A["front_panel"] = ext_xz(front_panel(c), -T, 0)
    e = engraving(c)
    if e is not None:   # lettering: dark fill in a shallow recess in the panel face (flush)
        A["front_panel"] -= ext_xz(e, -T - 1, -T + ENGRAVE_D)
        A["engraving"] = ext_xz(e, -T, -T + ENGRAVE_D)
    A["floor"] = ext_xy(floor_plate(c), c.floor_z, c.floor_top)
    w = side_wall(c)
    A["side_walls"] = munion([ext_yz(w, -c.wo, -c.wi), ext_yz(w, c.wi, c.wo)])
    g = side_guide(c)
    A["guides"] = munion([ext_yz(g, c.pc_x - c.go, c.pc_x - c.gi), ext_yz(g, c.pc_x + c.gi, c.pc_x + c.go)])
    st = rear_stop(c)
    A["rear_stops"] = munion([ext_xz(st.translate((x0, 0)), c.sy0, c.sy1) if i == 0 else
                              ext_xz(st.mirror((1, 0)).translate((x1, 0)), c.sy0, c.sy1)
                              for i, (x0, x1) in enumerate(c.stops)])
    A["m720q"] = pc_model(c)
    return A


BOUGHT = ("m720q",)
TOUCHING = {("front_panel", "engraving")}


# --------------------------------------------------------------------------- #
# Output writers (same formats as minirack / the Pi shelf)
# --------------------------------------------------------------------------- #

def kerf_comp(cs, c: Cfg):
    return cs.offset(c.kerf / 2, JoinType.Miter, 2.0) if c.kerf > 0 else cs


def _paths(items, h):
    out = []
    for cs, dx, dy in items:
        d = []
        for poly in cs.translate((dx, dy)).to_polygons():
            d.append("M" + " L".join(f"{x:.3f},{h - y:.3f}" for x, y in np.asarray(poly)) + " Z")
        out.append(f'<path d="{" ".join(d)}"/>')
    return out


def write_svg(path, placed, w, h, title="", engrave=()):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
           f'<title>{title}</title>',
           f'<rect x="0" y="0" width="{w}" height="{h}" fill="none" stroke="#0000ff" stroke-width="0.1" '
           'id="sheet-outline-DO-NOT-CUT"/>',
           '<g id="cut" fill="none" stroke="#ff0000" stroke-width="0.1">'] + _paths(placed, h) + ["</g>"]
    if engrave:
        out += ['<g id="engrave" fill="#000000" stroke="none" fill-rule="evenodd">'] + _paths(engrave, h) + ["</g>"]
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))


def write_dxf(path, placed, engrave=()):
    import ezdxf
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.layers.add("CUT", color=1)
    if engrave:
        doc.layers.add("ENGRAVE", color=7)
    msp = doc.modelspace()
    for layer, items in (("CUT", placed), ("ENGRAVE", engrave)):
        for cs, dx, dy in items:
            for poly in cs.translate((dx, dy)).to_polygons():
                msp.add_lwpolyline([(float(x), float(y)) for x, y in np.asarray(poly)], close=True,
                                   dxfattribs={"layer": layer})
    doc.saveas(path)


def write_stl(path, m: Manifold):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(mesh.tri_verts)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(ln > 0, n / np.maximum(ln, 1e-12), 0).astype(np.float32)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as f:
        f.write(b"minirack-m720q-shelf".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())


def nest(items, margin=SHEET_MARGIN, gap=SHEET_GAP):
    """Shelf packing on 600 x 400 sheets; parts may turn 90 degrees."""
    def cands(cs):
        out = []
        for t, cc in ((False, cs), (True, cs.rotate(90))):
            x0, y0, x1, y1 = cc.bounds()
            out.append((cc, x1 - x0, y1 - y0, x0, y0, t))
        return out

    def area(cs):
        x0, y0, x1, y1 = cs.bounds()
        return (x1 - x0) * (y1 - y0)

    sheets, misfits = [], []
    xmax, ymax = SHEET_W - margin, SHEET_H - margin
    for name, cs in sorted(items, key=lambda it: -area(it[1])):
        done = False
        for sh in sheets:
            for shelf in sh["shelves"]:
                for cc, w, h, x0, y0, t in cands(cs):
                    if h <= shelf[1] and shelf[2] + w <= xmax:
                        sh["parts"].append((name, cc, shelf[2] - x0, shelf[0] - y0, t))
                        shelf[2] += w + gap
                        done = True
                        break
                if done:
                    break
            if not done:
                for cc, w, h, x0, y0, t in cands(cs):
                    y = sh["next_y"]
                    if y + h <= ymax and margin + w <= xmax:
                        sh["shelves"].append([y, h, margin + w + gap])
                        sh["next_y"] = y + h + gap
                        sh["parts"].append((name, cc, margin - x0, y - y0, t))
                        done = True
                        break
            if done:
                break
        if not done:
            for cc, w, h, x0, y0, t in cands(cs):
                if margin + h <= ymax and margin + w <= xmax:
                    sheets.append({"shelves": [[margin, h, margin + w + gap]], "next_y": margin + h + gap,
                                   "parts": [(name, cc, margin - x0, margin - y0, t)]})
                    done = True
                    break
        if not done:
            misfits.append(name)
    return [s["parts"] for s in sheets], misfits


# --------------------------------------------------------------------------- #
# Fit check inside the minirack (read-only import of ../../minirack)
# --------------------------------------------------------------------------- #

MINIRACK_FITOUTS = ("shelf_1u", "vent_1u", "blank_1u", "laser_blank_1u", "laser_vent_1u", "brackets")


def load_minirack():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.normpath(os.path.join(here, "..", "..", "minirack", "generator", "minirack.py"))
    if not os.path.exists(path):
        return None
    sys.dont_write_bytecode = True     # never write into ../minirack
    spec = importlib.util.spec_from_file_location("minirack_gen", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def place_in_rack(m: Manifold, mr, rc, u):
    """Unit coordinates -> minirack global coordinates for U number u (1 = bottom)."""
    z0 = rc.rail_z0 + (u - 1) * mr.U + 0.4
    return m.translate((rc.W_OUT / 2, rc.rail_face_y, z0))


def rack_brackets(c: Cfg, mr, rc, u):
    """The pair of minirack rear support brackets that carry the shelf in U u
    (global coordinates, placed as minirack.assemble() does)."""
    zb = rc.rail_z0 + (u - 1) * mr.U
    col = rc.grid_cols[c.bracket_col]
    br = mr.part_bracket(rc)
    return munion([br.translate((rc.XL, col - 9.0, zb)), br.mirror((1, 0, 0)).translate((rc.XR, col - 9.0, zb))])


def check_interface(c: Cfg, mr):
    """Compare the bracket / rack constants used here with the minirack generator."""
    rc = mr.Cfg(units=8)
    got = dict(reach=mr.BRACKET_REACH, inner=rc.W_IN / 2, rail_face=rc.rail_face_y,
               col=rc.grid_cols[c.bracket_col], rear=rc.rp_y - rc.rail_face_y)
    want = dict(reach=BRACKET_REACH, inner=RACK_INNER_X, rail_face=RAIL_FACE_Y,
                col=GRID_COLS[c.bracket_col], rear=RACK_REAR_Y)
    return [k for k in got if abs(got[k] - want[k]) > 0.01], got


def fit_check(c: Cfg, A):
    """The shelf in every U of every minirack height, together with the brackets that
    carry it and the brackets of a shelf in the U above (their ledges sit in the top
    3 mm of our U)."""
    mr = load_minirack()
    if mr is None:
        return ["- minirack project not found next to this folder: fit check skipped"], [], None
    lines, problems, sample = [], [], None
    whole = munion(list(A.values()))
    for n in mr.ALLOWED_UNITS:
        rc = mr.Cfg(units=n)
        R = {k: v for k, v in mr.assemble(rc).items() if k not in MINIRACK_FITOUTS}
        bad = []
        for u in range(1, n + 1):
            pm = place_in_rack(whole, mr, rc, u)
            others = dict(R)
            if u > 1:   # the shelf rests on brackets in the top of the U below
                others["brackets (own)"] = rack_brackets(c, mr, rc, u)
            if u < n:
                others["brackets (U above)"] = rack_brackets(c, mr, rc, u + 1)
            for rk, rm in others.items():
                v = Manifold.batch_boolean([pm, rm], OpType.Intersect).volume()
                if v > 0.5:
                    bad.append(f"U{u} x {rk}: {v:.1f} mm3")
        ok = not bad
        lines.append(f"- {n}U rack: " + ("OK in every U (U1-U%d); from U2 with its brackets under it, below U%d with the "
                                         "brackets of a shelf in the U above" % (n, n)
                                         if ok else "PROBLEM"))
        lines += [f"  - overlap {h}" for h in bad]
        if not ok:
            problems.append(f"does not fit the {n}U minirack")
        if n == 8:
            sample = (mr, rc, R)
    return lines, problems, sample


# --------------------------------------------------------------------------- #
# Interactive viewer (self-contained HTML, three.js)
# --------------------------------------------------------------------------- #

VIEW_PARTS = [  # key, label, colour, source, explode vector (mm), metallic
    ("front_panel", "Front panel", "#c99a66", "laser", (0, -80, 0), False),
    ("engraving", "Engraved lettering", "#2b1d12", "laser", (0, -80, 0), False),
    ("floor", "Floor", "#d8b48a", "laser", (0, 0, -40), False),
    ("side_walls", "Side walls", "#cfa77a", "laser", (0, 0, -15), False),
    ("m720q", "Lenovo M720q Tiny", "#2c2f33", "buy", (0, 0, 60), False),
    ("guides", "Side guides", "#b98d5c", "laser", (0, 0, -25), False),
    ("rear_stops", "Rear stops", "#b98d5c", "laser", (0, 25, -25), False),
]
RACK_PARTS = [
    ("side_left", "Side panel L", "#d8b48a"), ("side_right", "Side panel R", "#d8b48a"),
    ("top", "Top panel", "#e2c29b"), ("bottom", "Bottom panel", "#e2c29b"), ("rear", "Rear panel", "#cfa77a"),
    ("rail_left", "Rail L", "#2b2d2f"), ("rail_right", "Rail R", "#2b2d2f"),
    ("clips", "Rear panel clips", "#3d7fb8"), ("feet", "Feet", "#3d7fb8"),
    ("brackets", "Rear support brackets (column 4)", "#3d7fb8"),
]
VIEW_U = 3   # the shelf is shown in U3 of the 8U minirack, on brackets in U2's top


def _encode(m: Manifold):
    import base64
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    t = np.asarray(mesh.tri_verts).astype(np.uint32).ravel()
    lo = v.min(axis=0)
    ext = np.maximum(v.max(axis=0) - lo, 1e-6)
    q = np.round((v - lo) / ext * 65535).astype("<u2")
    idx = t.astype("<u2") if len(v) < 65536 else t.astype("<u4")
    return dict(s=[float(x) / 65535 for x in ext], n=int(len(v)), w=2 if idx.dtype.itemsize == 2 else 4,
                v=base64.b64encode(q.tobytes()).decode(), i=base64.b64encode(idx.tobytes()).decode()), \
        [float(x) for x in lo]


def write_viewer(c: Cfg, A, sample, path, depth):
    import json
    geos, parts = {}, []

    def add(key, m, **kw):
        rec, off = _encode(m)
        gid = f"g{len(geos)}"
        geos[gid] = rec
        parts.append(dict(key=key, g=gid, o=off, **kw))
    for key, label, colour, src, ex, metal in VIEW_PARTS:
        if key in A:
            add(key, A[key], name=label, color=colour, src=src, explode=ex, metal=metal, group="unit")
    rack_center = [0, 125, 22]
    if sample:
        mr, rc, R = sample
        R = dict(R)
        R["brackets"] = rack_brackets(c, mr, rc, VIEW_U)
        z0 = rc.rail_z0 + (VIEW_U - 1) * mr.U + 0.4
        to_unit = (-rc.W_OUT / 2, -rc.rail_face_y, -z0)
        for key, label, colour in RACK_PARTS:
            if key in R:
                add("rack_" + key, R[key].translate(to_unit), name=label, color=colour, src="minirack",
                    explode=(0, 0, 0), metal=key.startswith("rail"), group="rack")
        rack_center = [0, rc.D / 2 - rc.rail_face_y, rc.H_SIDE / 2 - z0]
    data = dict(
        unit_center=[0, c.body_d / 2 - 10, PANEL_H / 2], rack_center=rack_center,
        dims=[["front", f"{PANEL_W:g} x {PANEL_H:g}"], ["depth", f"{depth:.0f}"],
              ["floor", f"{c.body_w:g} x {c.body_d:g}"], ["ply", f"{c.T:g} mm"]],
        parts=parts, geos=geos)
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer_template.html")
    with open(tpl) as f:
        body = f.read().replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
    with open(path, "w") as f:
        f.write('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
                '</head><body>\n' + body + "\n</body></html>\n")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def build(c: Cfg, root):
    laser, asm = (os.path.join(root, d) for d in ("laser", "assembly"))
    for d in (laser, asm):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.startswith(("sheet_", "asm_", "rack_")):
                os.remove(os.path.join(d, f))
    problems = []

    parts = {
        "front_panel": (front_panel(c), c.shelves),
        "floor": (floor_plate(c), c.shelves),
        "side_wall": (side_wall(c), 2 * c.shelves),
        "side_guide": (side_guide(c), 2 * c.shelves),
        "rear_stop": (rear_stop(c), 2 * c.shelves),
    }
    engr = {"front_panel": engraving(c)}
    engr = {k: v for k, v in engr.items() if v is not None}
    for name, (cs, _) in parts.items():
        k = kerf_comp(cs, c)
        x0, y0, x1, y1 = k.bounds()
        placed = [(k, -x0 + 5, -y0 + 5)]
        eng = [(engr[name], -x0 + 5, -y0 + 5)] if name in engr else []
        write_svg(os.path.join(laser, f"part_{name}.svg"), placed, round(x1 - x0 + 10, 2), round(y1 - y0 + 10, 2), name, eng)
        write_dxf(os.path.join(laser, f"part_{name}.dxf"), placed, eng)
    items = [(n, kerf_comp(cs, c)) for n, (cs, q) in parts.items() for _ in range(q)]
    sheets, misfits = nest(items)
    sheet_lines = []
    for i, ps in enumerate(sheets, 1):
        sname = f"sheet_4mm_{i}"
        placed = [(cs, dx, dy) for _, cs, dx, dy, _ in ps]
        eng = [(engr[n].rotate(90) if t else engr[n], dx, dy) for n, _, dx, dy, t in ps if n in engr]
        write_svg(os.path.join(laser, f"{sname}.svg"), placed, SHEET_W, SHEET_H, sname, eng)
        write_dxf(os.path.join(laser, f"{sname}.dxf"), placed, eng)
        names = [n for n, *_ in ps]
        sheet_lines.append(f"- {sname}: " + ", ".join(f"{names.count(n)} x {n}" for n in dict.fromkeys(names)))
    for n in misfits:
        sheet_lines.append(f"- {n}: DOES NOT FIT a 600 x 400 sheet")
        problems.append(f"{n} does not fit the laser")

    A = assemble(c)
    for k, m in A.items():
        write_stl(os.path.join(asm, f"asm_{k}.stl"), m)
    allm = munion(list(A.values()))
    write_stl(os.path.join(asm, "shelf_assembly.stl"), allm)
    bb = allm.bounding_box()
    depth = bb[4] - bb[1]

    # internal interference
    internal = []
    keys = list(A)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if (keys[i], keys[j]) in TOUCHING or (keys[j], keys[i]) in TOUCHING:
                continue
            v = Manifold.batch_boolean([A[keys[i]], A[keys[j]]], OpType.Intersect).volume()
            if v > 0.5:
                internal.append(f"{keys[i]} x {keys[j]}: {v:.1f} mm3")
    problems += [f"internal overlap {p}" for p in internal]

    # design rules
    checks = []

    def rule(ok, text):
        checks.append(("PASS" if ok else "FAIL") + ": " + text)
        if not ok:
            problems.append(text)
    T = c.T
    rule(c.body_w <= RAIL_OPENING - 2, f"floor {c.body_w:g} mm passes between the rails ({RAIL_OPENING} mm, 1 mm per side)")
    rule(bb[2] >= -0.01 and bb[5] <= U_TOP, f"everything inside its own U: z {bb[2]:.2f} ... {bb[5]:.2f} (0 ... {U_TOP:.2f})")
    rule(c.floor_z >= 3.0, f"{c.floor_z:g} mm of panel under the floor finger slots (>= 3)")
    # the M720q
    head = U_TOP - c.pc_z1
    rule(head >= 1.5, f"M720q top at z {c.pc_z1:.2f}: {head:.2f} mm below the next U (>= 1.5); rubber feet removed, "
                      "the case lies on the floor")
    side = min(c.pc_x0 + c.wi, c.wi - c.pc_x1)
    rule(side >= 2.0, f"M720q between the side walls ({side:.1f} mm each side, >= 2)")
    rule(c.pc_front_gap >= 0.3, f"bezel {c.pc_front_gap:g} mm behind the panel (>= 0.3): the panel never presses on it")
    over = c.body_d - c.sy1
    rule(over >= 5.0, f"floor reaches {over:.1f} mm past the rear stops (>= 5)")
    # retention: guides and stops
    rule(0.3 <= c.guide_play <= 1.0 and 0.3 <= c.stop_play <= 1.0,
         f"play: {c.guide_play:g} mm to each side guide, {c.stop_play:g} mm to the rear stops (0.3 ... 1)")
    gw = min(c.wi - (c.pc_x + c.go), (c.pc_x - c.go) + c.wi)
    rule(gw >= 3.0, f"side guides {gw:.1f} mm inside the side walls (>= 3)")
    rule(5.0 <= c.guide_h <= c.pc_h / 2, f"side guides {c.guide_h:g} mm high (>= 5, at most half the case)")
    rule(c.stop_h >= 4.0 and c.stop_reach >= 3.0,
         f"rear stops {c.stop_h:g} mm high (>= 4), reaching {c.stop_reach:g} mm behind each rear corner (>= 3); "
         f"{c.pc_w - 2 * c.stop_reach:.0f} mm of the rear face free between them")
    rule(c.stop_tabs[0][1] <= c.stops[0][1] - 1.5, f"rear stop floor tab {c.stop_tab:g} mm, inside the stop")
    hw_slot = c.wall_h_rear + (c.wall_h_front - c.wall_h_rear) * (1 - c.sy1 / c.body_d)   # wall height at the slot
    above = hw_slot - c.stop_h_out
    rule(c.wall_slot_z >= 4.0 and above >= 4.0 and c.stop_h_out - c.wall_slot_z >= 4.0,
         f"rear stops through the side walls: slot {c.stop_h_out - c.wall_slot_z:g} mm high (>= 4), "
         f"{c.wall_slot_z:g} mm of wall below and {above:.1f} mm above it (>= 4)")
    rule(c.stop_h_out >= c.stop_h, f"rear stops {c.stop_h_out:g} mm high between the wall and the case, "
                                   f"{c.stop_h:g} mm behind the case corner")
    # rear ports (Lenovo's rear-view drawing, both orientations): every stop clear of every
    # port opening grown by port_margin for the plug's overmould
    port_gap, port_near, port_note = rear_port_clearance(c)
    rule(port_gap >= 0.0,
         f"rear stops clear every rear port, with {c.port_margin:g} mm for the plug bodies "
         f"(nearest: {port_near}; {port_gap:.1f} mm to spare)")
    rule(c.guide_y1 <= c.pc_y1 + c.stop_play + 0.01 and c.gi > c.pc_w / 2,
         "side guides beside the case only: never behind its rear face")
    rule(c.guide_tabs[0][1] <= c.guide_tabs[1][0] - 10, "guide tabs apart (>= 10 mm)")
    # the new mortises (guides, stops) in solid floor: >= 4 mm from the floor edges and from every other mortise
    rm = [rect(*m) for m in retention_mortises(c)]
    walls_m = [rect(a2, y0, b2, y1) for sx in (-1, 1) for a2, b2 in [sorted((sx * c.wi, sx * c.wo))]
               for y0, y1 in c.wall_bottom_tabs]
    outside = rect(-500, -500, 500, 500) - rect(-c.hw, 0, c.hw, c.body_d)
    edge = min(min(m.bounds()[0] + c.hw, c.hw - m.bounds()[2], m.bounds()[1], c.body_d - m.bounds()[3]) for m in rm)
    gap = min(math.dist((0, 0), (max(0, max(q.bounds()[0] - m.bounds()[2], m.bounds()[0] - q.bounds()[2])),
                                 max(0, max(q.bounds()[1] - m.bounds()[3], m.bounds()[1] - q.bounds()[3]))))
              for i, m in enumerate(rm) for j, q in enumerate(rm + walls_m) if j != i)
    rule(edge >= 4.0 and gap >= 4.0,
         f"guide and stop mortises {edge:.1f} mm from the floor edges and {gap:.1f} mm from other mortises (>= 4)")
    rule(c.guide_y0 >= 4.0, "guides start behind the floor fingers")
    # front panel
    rule(c.win_z0 - c.floor_top >= 4.0, f"{c.win_z0 - c.floor_top:.1f} mm of panel between the floor finger slots and the window (>= 4)")
    rule(PANEL_H - c.win_z1 >= 5.0, f"{PANEL_H - c.win_z1:.1f} mm of panel above the window (>= 5)")
    wx0, wx1 = c.pc_x - c.win_w / 2, c.pc_x + c.win_w / 2
    rule(max(-wx0, wx1) <= OPENING_MAX_X, f"window inside the rail opening (x {wx0:.1f} ... {wx1:.1f}, |x| <= {OPENING_MAX_X:g})")
    rule(min(c.wi + wx0, c.wi - wx1) >= 4.0, f"{min(c.wi + wx0, c.wi - wx1):.1f} mm of panel between the window and the side-wall mortises (>= 4)")
    cover = min(wx0 - c.pc_x0, c.pc_x1 - wx1)
    rule(cover >= 1.0, f"the panel covers the case's left and right edges by {cover:.1f} mm (>= 1)")
    rule(c.win_z0 >= c.pc_z0 and c.win_z1 <= c.pc_z1,
         f"window z {c.win_z0:g} ... {c.win_z1:g} lies on the bezel (z {c.pc_z0:g} ... {c.pc_z1:g}): "
         f"{c.win_z0 - c.pc_z0:.1f} mm of the bezel's bottom and {c.pc_z1 - c.win_z1:.1f} mm of its top are behind the panel")
    pitches = [b - a for a, b in zip(c.floor_front_tabs, c.floor_front_tabs[1:])]
    rule(max(pitches) - min(pitches) < 0.01 and abs(c.floor_front_tabs[0] + c.floor_front_tabs[-1]) < 0.01,
         f"floor fingers evenly spread: x = {', '.join(f'{x:.3f}' for x in c.floor_front_tabs)}")
    # rear support: the wall feet on the minirack bracket ledges
    (b0, b1) = c.wall_bottom_tabs[1]
    rule(c.wi >= c.ledge_x + 0.5 and c.wo <= RACK_INNER_X - 12.0,
         f"side-wall feet (|x| {c.wi:g} ... {c.wo:g}) over the bracket ledges (|x| {c.ledge_x:g} ... {RACK_INNER_X:g}), "
         "clear of the bracket's upright and fillet")
    rule(b0 >= c.ledge_y0 and b1 <= c.ledge_y1 and b1 <= c.body_d,
         f"side-wall feet (y {b0:g} ... {b1:g}) on the ledges of grid column {c.bracket_col + 1} "
         f"(y {c.ledge_y0:g} ... {c.ledge_y1:g}); 0.4 mm above them, as the minirack's own shelf")
    rule(c.ledge_y0 < c.body_d, f"floor ({c.body_d:g} deep) reaches over the bracket ledges")
    # vents
    vents = floor_vents(c)
    va = sum(v.area() for v in vents)
    rule(c.vent_web >= 3.0, f"floor vents: {len(vents)} hexagons of {c.vent_hex:g} mm, {va / 100:.0f} cm2 open; web {c.vent_web:g} mm (>= 3)")
    # lettering
    rule(bool(engr), f"front-panel lettering (fonts {c.font_bold}, {c.font_italic} in generator/fonts/)")
    if engr:
        e, panel, items = engr["front_panel"], front_panel(c), engraving_items(c)
        gp = 0.0
        txt = union([t for n, t in items if n != "frame"])
        for i in range(30, 0, -1):
            if (txt.offset(i / 10, JoinType.Round, 2.0, 24) - panel).area() < 0.001:
                gp = i / 10
                break
        frame = dict(items)["frame"]
        fg = 0.0
        for i in range(30, 0, -1):
            if (frame.offset(i / 20, JoinType.Miter, 2.0) - panel).area() < 0.001:
                fg = i / 20
                break
        rule(fg >= c.frame_cut - 0.01, f"engraved lines {fg:.2f} mm from every cut edge (>= {c.frame_cut:g})")
        close = [f"{a} / {b}" for n, (a, ea) in enumerate(items) for b, eb_ in items[n + 1:]
                 if (ea.offset(0.5, JoinType.Round, 2.0, 24) ^ eb_.offset(0.5, JoinType.Round, 2.0, 24)).area() > 0]
        rule(not close, "lettering items >= 1 mm apart" + (f" (too close: {', '.join(close)})" if close else ""))
        eb = e.bounds()
        rule(gp >= 0.6 and max(-eb[0], eb[2]) <= RAIL_OPENING / 2 - 1,
             f"lettering {gp:.1f} mm from every cut edge (>= 0.6), inside the rail opening "
             f"(x {eb[0]:.1f} ... {eb[2]:.1f}, z {eb[1]:.1f} ... {eb[3]:.1f})")

    fit_lines, fit_problems, sample = fit_check(c, A)
    problems += fit_problems
    cable = RACK_REAR_Y - c.pc_y1
    if sample:
        mr, rc, R = sample
        bad, got = check_interface(c, mr)
        rule(not bad, "bracket and rack constants match ../minirack" + (f" (differ: {bad}; minirack: {got})" if bad else ""))
        cable = rc.rp_y - rc.rail_face_y - c.pc_y1
        for k, m in R.items():
            write_stl(os.path.join(asm, f"rack_{k}.stl"), m)
        write_stl(os.path.join(asm, "rack_brackets.stl"), rack_brackets(c, mr, rc, VIEW_U))
        for k, m in A.items():
            write_stl(os.path.join(asm, f"rack_unit_{k}.stl"), place_in_rack(m, mr, rc, VIEW_U))
    rule(cable >= CABLE_ROOM_MIN, f"{cable:.1f} mm between the M720q's rear face and the rack's rear panel "
                                  f"for the plugs and cable bends (>= {CABLE_ROOM_MIN:g})")

    write_viewer(c, A, sample, os.path.join(asm, "viewer.html"), depth)

    rep = ["# minirack-m720q-shelf - dimensions and fit report\n",
           "Generated by `generator/shelf.py`. Do not edit; re-run the generator.\n",
           "## Parameters\n", "| parameter | value |", "|---|---|"]
    rep += [f"| `{k}` | {getattr(c, k)} |" for k in DEFAULTS]
    rep += ["\n## Shelf\n", "| | mm |", "|---|---|",
            f"| Front panel | {PANEL_W} x {PANEL_H} x {T:g} |",
            f"| Floor (W x D) | {c.body_w:g} x {c.body_d:g}, underside at z {c.floor_z:g} |",
            f"| Overall incl. the M720q (W x D x H) | {bb[3]-bb[0]:.1f} x {depth:.1f} x {bb[5]-bb[2]:.1f} |",
            f"| Window (x0, z0, x1, z1) | {wx0:.1f}, {c.win_z0:g}, {wx1:.1f}, {c.win_z1:g} |",
            f"| M720q (x, y, z) | x {c.pc_x0:.1f} ... {c.pc_x1:.1f}, y {c.pc_y0:.1f} ... {c.pc_y1:.1f}, z {c.pc_z0:.1f} ... {c.pc_z1:.1f} |",
            f"| Side guides (on edge, 2 tabs each) | |x| {c.gi:.1f} ... {c.go:.1f}, y {c.guide_y0:g} ... {c.guide_y1:.1f}, {c.guide_h:g} high |",
            "| Rear stops (on edge, 1 tab each) | " + "; ".join(f"x {a:.1f} ... {b:.1f}" for a, b in c.stops) +
            f", y {c.sy0:.1f} ... {c.sy1:.1f}, {c.stop_h:g} high; {c.stop_reach:g} mm behind each rear corner |",
            f"| Rear ports nearest the stops (from the case side, {port_note}) | {port_near} |",
            f"| Side-wall feet (rest on the brackets) | y {b0:g} ... {b1:g}, z 0 ... {c.floor_z:g} |",
            f"| Rear support | minirack brackets in grid column {c.bracket_col + 1} (Y = {GRID_COLS[c.bracket_col]:g}), in the U below |",
            f"| Room behind the M720q (to the rack's rear panel) | {cable:.1f} |",
            f"| Front-panel lettering (engrave) | " + (f"cap height {c.engrave_h:g}; fonts "
              f"{os.path.basename(find_font(c.font_bold))} / {os.path.basename(find_font(c.font_italic))} |"
              if engr else "left out: font files not found |"),
            "\n## Laser sheets (4 mm plywood, 600 x 400)\n"] + sheet_lines
    rep += ["\n## Internal fit\n"] + ([f"- {p}" for p in internal] or ["- no overlapping parts"])
    rep += ["\n## Design rules\n"] + [f"- {x}" for x in checks]
    rep += ["\n## Fit in the minirack (every U, rack fit-outs removed, the shelf's own brackets added)\n"] + fit_lines
    rep += ["\n## Result\n", "- " + ("PASS" if not problems else "FAIL: " + "; ".join(problems))]
    with open(os.path.join(asm, "fit_report.md"), "w") as f:
        f.write("\n".join(rep) + "\n")
    print("\n".join(rep))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=type(v), default=None)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    a = vars(ap.parse_args())
    out = os.path.abspath(a.pop("out"))
    problems = build(Cfg(**a), out)
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
