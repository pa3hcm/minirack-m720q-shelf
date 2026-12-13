# minirack-m720q-shelf

[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)

A 1U shelf for the [minirack](https://github.com/pa3hcm/minirack) that holds a Lenovo ThinkCentre M720q Tiny. It is built like the [Raspberry Pi shelf](https://github.com/pa3hcm/minirack-raspberrypi-shelf): a 4 mm plywood front panel, floor and two tapered side walls, glued together. There are no printed parts and no screws in the shelf itself.

![The shelf with the M720q](docs/img/shelf_iso.png)

**Status:** designed; laser files generated; fit check PASS in every U of every minirack height. Nothing built yet. Check the rear port positions on your M720q before cutting (§2).

## 1. How it works

![The empty shelf](docs/img/shelf_empty_iso.png)

- **Front:** the M720q lies flat, its front bezel 0.5 mm behind the front panel. A 172 × 27.5 mm window in the panel shows the whole bezel strip: power button, USB-A, USB-C, both audio jacks and the bezel's grille. Lenovo publishes no drawing of the front, so the window doesn't depend on exact port positions. The panel covers the case's left and right edges by 3.5 mm, its bottom 4 mm and its top 3 mm.
- **Holding it in place:** the M720q's rubber feet are removed (37 mm with feet would end 0.05 mm under the next U), so the case lies flat on the floor, its top 2.5 mm below the next U. Four small plywood parts stand on edge on the floor, with tabs into floor mortises, glued like the side walls:
  - two **side guides**, 8 mm high, along the case's left and right sides (0.5 mm play each side), from 15 mm behind the panel to the case's rear face; their top front corner is chamfered as a lead-in;
  - two **rear stops** across the rear corners. Each runs from the side wall, where a tab goes through a 4 × 6 mm slot in the wall (flush with its outside face), past the end of the guide, to only **5 mm** in behind the case's rear corner (0.5 mm play). Between the wall and the case it is 10 mm high; behind the case it is 6 mm high. So it is held by the side wall and by a tab in the floor. Every rear port starts further in (the Wi-Fi antenna slot at about 6 mm, Ethernet and power at about 16 mm), so the 169 mm between the stops is free and no plug is blocked. The side walls are 16 mm high at the rear, so 4 mm of wall stays above and below each slot.

  The front panel stops it moving forwards, the stops backwards, the guides sideways. Gravity and the U above (2.5 mm) keep it down.
- **Rear support:** the M720q is 183 mm deep and weighs 1.3 kg, past the minirack's guideline for rear brackets (> 150 mm). The rear bottom tab of each side wall reaches 3 mm below the floor, so it forms a foot. Each foot rests on a minirack rear support bracket in **grid column 4 (Y = 170 mm)**, the same column the minirack's own 1U shelf uses. The feet stay inside the shelf's own U (z ≥ 0) and sit 0.4 mm above the ledge, as the minirack's shelf does. Without brackets the shelf still hangs from the front rails, but the brackets take the load off the plywood joints.
- **Airflow:** the M720q pulls air in at the front and blows it out at the rear. The window leaves the front bezel open, and the floor has the same 10 mm honeycomb vents as the Pi shelf and the rack.
- **Cables:** all the M720q's other ports (power, Ethernet, video, USB) are at the rear. 52.5 mm is left between its rear face and the rack's rear panel for the plugs and cable bends. Route them down through the rack's rear cable notch.

![Side view: the wall's foot under the rear](docs/img/shelf_side.png)

![In the 8U minirack, U3, on brackets in column 4](docs/img/in_rack.png)

| | |
|---|---|
| Front panel | 254 × 43.66 × 4 mm |
| Floor | 214 × 196 mm (depth incl. panel 200 mm, same as the minirack's 1U shelf) |
| Window | x −86 … +86, z 11 … 38.5 mm (z from the panel's bottom edge) |
| M720q | 179 × 183 × 34.5 mm, top at z 41.5 (next U at 44.05) |
| Side guides | 2 × on edge at \|x\| 90 … 94, y 15 … 188, 8 mm high |
| Rear stops | 2 × on edge at x ±84.5 … ±105 (through the side walls), y 184 … 188; 10 mm high outside the case, 6 mm behind it (5 mm behind each rear corner) |
| Rear support | 2 minirack rear support brackets, grid column 4, in the top of the U below |

![Front panel](docs/img/shelf_front.png)

## 2. Before you cut: check the rear ports and the case size

- **Rear ports:** the rear stops cover the bottom 6 mm of the rear face, 5 mm in from each side. The generator checks them against the rear ports scaled from Lenovo's rear-view drawing ([User Guide and HMM](https://download.lenovo.com/pccbbs/thinkcentre_pdf/m720q_ughmm_en.pdf), Figure 2), keeping 1.5 mm extra for plug bodies (`--port-margin`). That drawing is schematic (±1–2 mm), so check on your machine: lying flat, measure along the bottom edge of the rear face from each side to the nearest port opening. It must be more than 6.5 mm. If it isn't, lower `--stop-reach` (≥ 3).
- **Case size:** the guides and stops are placed from Lenovo's size (179 × 183 mm, `--pc-w`, `--pc-d`) with 0.5 mm play (`--guide-play`, `--stop-play`). Measure your case; if it differs, set the real size and regenerate (§5). For a looser or tighter fit, change the play.
- **Side vents:** the guides cover the bottom 8 mm of each side (`--guide-h`, ≥ 5). Keep any side vent grille above that.

If your M720q has a different bezel or you'd rather have a smaller window, `--win-w`, `--win-z0` and `--win-z1` set it; the fit report checks it stays on the bezel and keeps enough panel round it.

## 3. Files

To open the 3D model, open [assembly/viewer.html](assembly/viewer.html) in a browser. It has an exploded view and an "In 8U rack" view that also shows the brackets.

| Part | Qty | Material | File |
|---|---|---|---|
| Front panel (window + engraving) | 1 | 4 mm plywood | `laser/part_front_panel.*` |
| Floor (mortises, vents) | 1 | 4 mm plywood | `laser/part_floor.*` |
| Side wall (tapered gusset with the rear foot and the stop's slot) | 2 | 4 mm plywood | `laser/part_side_wall.*` |
| Side guide (along the M720q) | 2 | 4 mm plywood | `laser/part_side_guide.*` |
| Rear stop (through the side wall, behind the M720q's rear corners) | 2 | 4 mm plywood | `laser/part_rear_stop.*` |

All eight parts are nested on one 600 × 400 sheet: `laser/sheet_4mm_1.svg` / `.dxf` (kerf-compensated). The SVGs use red 0.1 mm hairlines for cuts, black fill for the lettering (**engrave, don't cut**) and a blue sheet outline (**don't cut**); the DXFs use layers `CUT` and `ENGRAVE`. [assembly/fit_report.md](assembly/fit_report.md) lists every dimension and design-rule check.

**Lettering (engraved, Poppins):** top left "*ThinkCentre M720q Shelf*" (`--title`), top right "**HCM***rack*", and the same frame of lines as the Pi shelf: just outside the side walls, joined at the top line's height.

### Hardware

| Qty | Part | For |
|---|---|---|
| | wood glue | front panel, floor and side walls |
| 2 | minirack `print/rear_support_bracket.stl` (PETG) | rear support, grid column 4, in the U below the shelf |
| 4 | M4 × 12 button head + M4 nut | brackets to the side panels (as in the minirack README) |
| 2 | M6 cage nut + M6 × 16 with plastic washer | front panel to the rails (as any 1U panel) |

## 4. Assembly

1. **Cut and test-fit** the laser parts. Put each rear stop's side tab through the slot at the rear of a side wall first, so the stop's end is flush with the wall's outside face. The wall's long foot tab and the slot go at the rear; flip one wall over for the other side.
2. **Glue:** the floor's four front fingers go into the front panel. Lower each wall, with its stop hooked in, onto the floor: the wall's tabs and the stop's floor tab drop into their mortises together, and the wall's front tab goes into the panel. Push the two side guides into their mortises, chamfered end to the front, so their rear ends touch the stops. Before the glue sets, lay the M720q in to check that it drops in without force and sits against the front panel. Then lift it out, check that the panel is square to the floor, and let the glue set.
3. **Brackets:** bolt a pair of minirack rear support brackets to the side panels at **grid column 4 (Y = 170)**, in the row of the U **below** the shelf. Their ledges then sit in the top 3 mm of that U, at the shelf's U boundary.
   - The U below must have room for them: they reach 30 mm in from each side panel. A device under the shelf should be narrower than 196 mm, shorter than 153 mm, or absent, as for any minirack bracket.
   - In **U1** there's no U below for brackets; the shelf then hangs from the front rails only.
4. **Put the M720q in** (rubber feet removed) while the shelf is out of the rack: lower it between the guides, front against the panel.
5. **Slide the shelf in** from the front, over the bracket ledges, and fix the panel to the rails with M6 cage nuts and screws.
6. **Connect the cables** at the rear and route them down to the rack's rear cable notch.

## 5. Regenerate

```bash
cd generator && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python shelf.py && .venv/bin/python render_png.py ../assembly ../docs/img
```

The generator writes `laser/`, `assembly/` (STLs, `viewer.html`, `fit_report.md`) and exits with code 1 if any rule fails. The fit check reads `../minirack/generator/minirack.py` (read-only), so clone [minirack](https://github.com/pa3hcm/minirack) next to this repository. It places the shelf in every U of every rack height (4–12U), together with the brackets under it and those of a shelf in the U above. Run `.venv/bin/python shelf.py --help` for every parameter.

## 6. License

Copyright © 2026 Ernest Neijenhuis.

This project is licensed under the [Creative Commons Attribution-NonCommercial 4.0 International License](https://creativecommons.org/licenses/by-nc/4.0/) (CC BY-NC 4.0). The full legal text is in [LICENSE](LICENSE). The license covers everything in this repository: the design, the generator code, the cut files, the 3D models, the renders and the documentation.

In short, you may share and adapt it, as long as you give credit (name the author, link to this repository and the license, say if you made changes) and don't use it commercially. This summary is not a substitute for the [license itself](LICENSE).

**Poppins font:** [generator/fonts/](generator/fonts/) holds Poppins Bold and Italic, copyright 2020 The Poppins Project Authors, under the SIL Open Font License 1.1 ([OFL.txt](generator/fonts/OFL.txt)), not CC BY-NC.

Lenovo and ThinkCentre are trademarks of Lenovo; this project is not affiliated with Lenovo. Third-party software is not part of this repository: the 3D viewer loads [three.js](https://threejs.org/) (MIT) from a CDN at runtime, and the generator's Python dependencies (`manifold3d`, `numpy`, `ezdxf`) are installed separately.
