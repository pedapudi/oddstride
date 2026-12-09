# Runtime against the loaded undervoltage cutoff

This folder answers one question with published cell data: how much charge and energy Tinfox's M18 FORGE 8.0 packs deliver when the motor core cuts off at 3.0, 2.9, 2.8, 2.7, 2.6 or 2.5 V per cell, measured under load. The findings, method and sources are in `REPORT.md`. The numbers in it come from `results.md` and `results.json`, which `cutoff_runtime.py` writes.

## Files

| File | What it is |
|---|---|
| `REPORT.md` | Findings, the main table, method, confidence and sources |
| `cutoff_runtime.py` | Reads the cell curves and the robot's battery power, writes `results.json`, `results.md` and `figures/knee.png` |
| `robot_current.py` | Runs Tinfox's MuJoCo scenarios through the RS06 battery-power model of `electronics/sim/scenarios` and writes `data/robot_power.json` |
| `digitize_p45b_vector.py` | Reads Molicel's P45B 23 °C discharge curves (0.9–54 A) and its pulse resistance out of the vector charts in Molicel's characteristics deck |
| `digitize_p45b_tempmap.py` | Reads Molicel's P45B 4.5 A discharge at 60 to −40 °C from the deck's bitmap chart, by colour, with by-eye readings where colours overlap |
| `digitize_40t_cold.py` | Reads Samsung's 40T −20 °C, 20 A discharge from Samsung's 2020 deck |
| `data/*.csv`, `data/robot_power.json` | The digitised curves and the robot's battery power; committed so the analysis reruns without the downloads |
| `results.md`, `results.json` | Every table the analysis produces |
| `figures/knee.png` | The end of discharge for the P45B at 23 °C, and the cold curves |

## Rerunning

The analysis alone needs Python with numpy and matplotlib:

    cd electronics/reviews/cutoff-runtime
    python cutoff_runtime.py

The digitisers need PyMuPDF and Pillow and the source PDFs, which are third-party copies of maker documents (URLs in `REPORT.md`, section "Sources"). Put each download in its own empty folder, then:

    python digitize_p45b_vector.py <Molicel P45B characteristics deck.pdf>
    pdfimages -f 15 -l 15 -j <same deck.pdf> tmap        # the chart is the second image
    python digitize_p45b_tempmap.py tmap-001.jpg overlay.png
    pdfimages -f 11 -l 11 -png <Samsung New 40T deck.pdf> s11   # the chart is the last image
    python digitize_40t_cold.py s11-009.png

`robot_current.py` needs numpy and mujoco (the Tinfox CAD environment, `tinfox/solidcraft/.venv`) and a Tinfox MJCF export with its STL meshes, which are not committed:

    /home/sunil/git/oddstride/tinfox/solidcraft/.venv/bin/python robot_current.py --mjcf <dir with tinfox_sim.xml and the STLs>

Its traces reproduce the committed `electronics/sim/scenarios/results/tinfox/checks.json` work figures exactly. Some exports lack the five `*-collision.stl` visual meshes. Those geoms do not collide (`contype="0"`) and every body has an explicit `<inertial>`, so the script drops them from a temporary copy of the XML.
