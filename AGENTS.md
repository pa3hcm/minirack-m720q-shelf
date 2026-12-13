# AGENTS.md: minirack-m720q-shelf design rules

Instructions for anyone (human or AI agent) changing this project. [README.md](README.md) is the builder's guide.

This is a **separate project** from `../minirack` and `../minirack-raspberrypi-shelf`. Never modify anything in those; this project only *reads* `../minirack/generator/minirack.py` for the fit check (with `sys.dont_write_bytecode`, so not even a `__pycache__` is written there). The generator infrastructure (helpers, engraving, writers, nesting, viewer, renderer) was copied from the Pi shelf; keep the two in the same style.

## 1. Sources of truth

| What | Source | Output |
|---|---|---|
| Geometry, laser files, assembly, viewer, fit report | [generator/shelf.py](generator/shelf.py) + [generator/viewer_template.html](generator/viewer_template.html) | `laser/`, `assembly/` |
| README pictures | [generator/render_png.py](generator/render_png.py) | `docs/img/*.png` |

- **Never hand-edit generated files.** Regenerate:
  ```bash
  cd generator && .venv/bin/python shelf.py && .venv/bin/python render_png.py ../assembly ../docs/img
  ```
- **Dependencies:** only `manifold3d` (< 4: 4.0 dropped `FillRule`, which the engraving uses; the minirack and Pi shelf use 3.5.5), `numpy`, `ezdxf` and the standard library.
- **Parameters:** builder measurements and preferences go in `DEFAULTS`, each with a CLI flag. Derived values are computed in `Cfg`.
- **License:** CC BY-NC 4.0, as the other minirack projects. `LICENSE` is the official legal code, unedited; the copyright line is in README §6. Hand-written source files start with `SPDX-FileCopyrightText` / `SPDX-License-Identifier: CC-BY-NC-4.0`.

## 2. Requirements and decisions

| Requirement | How it is met |
|---|---|
| 10" rack, 1U, fits the minirack | 254 × 43.66 mm panel; fit check in **every U** of 4/6/8/10/12U |
| Comparable to the Pi shelf (owner) | same construction: 4 mm plywood panel, floor and tapered side walls, glued; floor fingers into the panel; same lettering style and frame; same honeycomb floor vents |
| Front holes for the M720q (owner) | one window over the bezel (`win_*`), because Lenovo publishes no front drawing: all ports, the power button and the grille stay usable whatever their positions. No OLED or buttons: the M720q has its own power button and no GPIO |
| Keep the M720q in place (owner; its rubber feet were eroded and are removed, 2026-12-13) | plywood on edge with tabs into floor mortises, glued: 2 side guides (`guide_*`, 8 mm high, 0.5 mm play) and 2 rear stops reaching only `stop_reach` (5 mm) behind the rear corners, `stop_h` (6) high there, 0.5 mm play (owner, 2026-12-13: the first 20 mm stops blocked the Ethernet port and came within ~1 mm of the power plug). For strength (owner) each stop runs outwards to the side wall, `stop_h_out` (10) high outside the case, with a tab through a slot in the side wall (`wall_slot_z` … `stop_h_out` above the floor, flush outside) plus one floor tab; `wall_h_rear` is 16 for 4 mm of wall above the slot. The stops hook into the walls before the walls go into the floor. The guides end at the case's rear face. The panel stops it forwards; gravity and the U above hold it down. No printed parts, no screws. The earlier design (feet in floor holes) is gone |
| Fits in 1U | without feet the M720q (34.5 mm) lies on the floor; its top is ≥ 1.5 mm below the next U (checked). With feet (37 mm) it would end 0.05 mm under the next U |
| Rear support (minirack: brackets for devices > 150 mm deep) | the rear bottom tab of each side wall reaches down to z = 0 and rests on a minirack rear support bracket in grid column `bracket_col` (3 → Y = 170, as the minirack's shelf); 0.4 mm gap to the ledge, as the minirack's shelf. The floor (196) ends with the ledge |

## 3. Coordinates and interface

- Unit coordinates as the Pi shelf: x 0 = rack centre line; y 0 = back face of the front panel, + backwards; z 0 = bottom edge of the front panel, 0.4 mm above the U boundary.
- In the minirack: global = (`W_OUT/2 + x`, `rail_face_y + y`, `rail_z0 + (u−1)·U + 0.4 + z`).
- Interface constants (`BRACKET_*`, `RACK_INNER_X`, `RACK_REAR_Y`, `GRID_COLS`, `RAIL_FACE_Y`) are checked against `../minirack` on every run (rule "bracket and rack constants match").
- Nothing below z = 0 or above z = 44.05.

## 4. Design rules (all in the fit report)

- Floor ≤ 218.5 wide; ≥ 3 mm of panel under the floor finger slots (`floor_z`).
- M720q: ≥ 1.5 mm under the next U; ≥ 2 mm from the side walls; bezel ≥ 0.3 mm behind the panel; floor ≥ 5 mm past the rear stops.
- Guides and stops: play 0.3 … 1 mm; guides ≥ 3 mm inside the side walls, 5 mm … half the case high; stops ≥ 4 mm high and reach ≥ 3 mm; the wall slot is ≥ 4 mm high with ≥ 4 mm of wall below and above it; stops clear every port in `REAR_PORTS` (both orientations) by `port_margin` (1.5 mm, plug overmould); guides never behind the rear face; their mortises ≥ 4 mm from the floor edges and from every other mortise; guides start behind the floor fingers.
- Window: ≥ 4 mm of panel above the finger slots and ≥ 5 mm below the panel top; inside the rail opening (|x| ≤ 104); ≥ 4 mm from the side-wall mortises; covers ≥ 1 mm of each case side; lies on the bezel (z).
- Side-wall feet over the bracket ledges in x (and clear of the bracket's upright and fillet) and in y.
- ≥ 40 mm (`CABLE_ROOM_MIN`) between the M720q's rear face and the rack's rear panel.
- Floor vents: as the Pi shelf (10 mm hexagons, 3.5 mm web, 6 mm from the edges, 3 mm from the walls, first row left out), and ≥ 3 mm from the guides and stops. Never place vents by hand.
- Lettering: ≥ 0.6 mm from every cut, frame lines `frame_cut` from every cut, items ≥ 1 mm apart, inside the rail opening; missing fonts are a FAIL.
- Fit check: every U of every rack height, with the brackets carrying the shelf (from U2) and the brackets of a shelf in the U above. Internal overlaps only for pairs in `TOUCHING`.

## 5. Output rules

As the Pi shelf: SVG with red 0.1 mm cuts, black-filled `engrave` group and a blue do-not-cut outline; DXF R2010 in mm, layers `CUT` / `ENGRAVE`; kerf applied once at export; parts auto-nested on 600 × 400 sheets (`shelves` sets the quantity). The viewer is self-contained and loads only three.js r128 (cdnjs) and OrbitControls 0.128.0 (jsDelivr); it shows the shelf alone and in U3 of the 8U minirack with its brackets.

## 6. Verification checklist

1. `.venv/bin/python shelf.py` exits 0 and `assembly/fit_report.md` says **PASS**.
2. Re-render and look at `docs/img/*.png` and `laser/sheet_4mm_1.svg`.
3. Screenshot `assembly/viewer.html` in a WebGL-capable headless browser.
4. Update README.md and this file if a decision changed.

## 7. Open assumptions (MEASURE)

- **Case size:** 179 × 183 × 34.5 mm from PSREF, not measured; the guides and stops depend on it.
- **Rear ports:** `REAR_PORTS` is scaled from Lenovo's rear-view drawing (User Guide and HMM, Figure 2; schematic, ±1–2 mm), assuming the port row runs along the bottom when the M720q lies flat. Not measured on the machine. Nearest to a stop: the Wi-Fi antenna slot, about 6.3 mm in and 9 mm up.
- **Bezel:** assumed flat over the full 179 × 34.5 front, ports within the window's z range (4 … 31.5 mm above the case's underside).
- **4 mm plywood:** not measured yet (`thickness`).
