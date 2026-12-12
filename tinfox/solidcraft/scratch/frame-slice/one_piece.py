#!/usr/bin/env python3
"""One-piece bent top: twist and side-plane sag against the current deck and spine.

Reuses the wall and plate model in sculpt_loads (via cradle_m6's M6 walls with the
thicker front waist) and the joggle geometry and side-plane beam in top_study.
"""
from copy import deepcopy
import json
import math
import sys

import cradle_m6
import sculpt_loads as structure
import sculpt_profiles as p
import top_study as top

torsion = structure.torsion


def current_frame():
    """Chords and walls of the committed M6 frame with the thicker front waist."""
    chords, walls, baseline_k, *_ = structure.twist_inputs()
    for side, part, z in (('F', 'wall_front', 61.4), ('R', 'wall_rear', 49.25)):
        old = structure.section('Pocketed', part, 0, 172.5)
        new = structure.section('M6', f'{part}_rt', 0, p.WALL_OUTLINE_X)
        t = p.WALL_THICKNESS[part]
        old_c = structure.wall_compliance(old, z, t, pocketed=True)
        limits = {k: v for k, v in cradle_m6.KEY_CHANGES.items() if hasattr(structure, k)}
        with cradle_m6.temporary(structure, limits):
            structure.pocket_torsion_ratio.cache_clear()
            new_c = structure.wall_compliance(new, z, t, pocketed=True,
                                              rib=p.FRONT_WAIST if part == 'wall_front' else None)
        structure.pocket_torsion_ratio.cache_clear()
        lower, column, upper = walls[side]
        walls[side] = (lower, column * old_c / new_c, upper)
    return chords, walls, baseline_k


def one_piece(chords, strip_half=None):
    """Replace the spine and tongue lap with the single 3.175 mm sheet.

    The top chord bends in its own plane under body twist, so EI = t w^3 / 12:
    halving the thickness over the old spine halves its stiffness, and the lap
    spring at X = 28 disappears with the lap. strip_half, if given, widens the
    narrow strip ahead of the joggle to that half-width (in-plane EI grows as w^3).
    """
    folded = deepcopy(chords)
    sheet = folded[1]
    loss = top.THICKNESS / 6.35
    sheet.segs = [(a, b, ei * (loss if a >= 46 else 1)) for a, b, ei in sheet.segs]
    sheet.segs = [(a, b, torsion.EI(top.CONSOLE_WIDTH, top.THICKNESS) if 28 <= a < 46 else ei)
                  for a, b, ei in sheet.segs]
    if strip_half:
        sheet.segs = [(a, b, max(ei, torsion.EI(2 * strip_half, top.THICKNESS)) if a >= -30 else ei)
                      for a, b, ei in sheet.segs]
    sheet.springs = {-48.4: torsion.k_strip(top.CONSOLE_WIDTH, top.THICKNESS, top.FRONT_Z - top.REAR_Z)}
    sheet.zf = top.FRONT_Z + top.THICKNESS / 2
    return folded


def lap_walls(walls):
    """Top laps of the one-piece sheet: both dowels 9.2 mm inside the edge (2.85 mm
    behind the screw row), front screws spread to +/-2.5 and +/-14.5."""
    out = dict(walls)
    for end, ys, dy in (('F', (-14.5, -2.5, 2.5, 14.5), 8.5), ('R', (-16, -4, 4, 16), 10)):
        lower, column, _ = out[end]
        out[end] = (lower, column, torsion.lap_k([(0, y) for y in ys], 2, math.hypot(2.85, dy)))
    return out


def degrees(chords, walls):
    k, moments = torsion.solve(chords, walls, n_sub=3)
    return math.degrees(torsion.T_CASE / k), moments


def report():
    chords, walls, baseline_k = current_frame()
    now, _ = degrees(chords, walls)
    old_laps, _ = degrees(one_piece(chords), walls)
    new_walls = lap_walls(walls)
    single, moments = degrees(one_piece(chords), new_walls)
    widened = {str(h): degrees(one_piece(chords, h), new_walls)[0] for h in (22, 25)}
    # Dowel couple with no friction credit: both dowels 9.2 mm from the sheet edge.
    span = 173.8 - (-174.2)
    shear = sum(moments[f'{end} top joint'] for end in ('F', 'R')) / span
    pins = {}
    for end, pitch in (('F', 17.0), ('R', 20.0)):
        force = moments[f'{end} top joint'] / pitch + shear / 2
        pins[end] = {"dowel_force_N": force, "bearing_MPa": force / (4 * top.THICKNESS),
                     # Shear-out toward the edge: two planes of t x (e - D/2), 6061-T6 ~207 MPa shear ultimate.
                     "shear_out_capacity_N": 2 * top.THICKNESS * (9.2 - 2) * 207}
    return {"previous_chassis_E_deg": math.degrees(torsion.T_CASE / baseline_k),
            "current_pair_deg": now, "one_piece_old_lap_holes_deg": old_laps, "one_piece_deg": single,
            "one_piece_strip_widened_deg": widened,
            "one_piece_dowels_no_friction": pins,
            "top_joint_moments_Nmm": {e: moments[f'{e} top joint'] for e in ('F', 'R')},
            "side_plane": {"current_pair": top.rail_vertical(False), "one_piece": top.rail_vertical(True)}}


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
