#!/usr/bin/env python3
"""Check the fixed E roll station against the RS04 case and reaction torque."""
import json
import math
import sys

from model import CAD, bare_frame, build, c, insert
from check import inspect

OUTPUT_X = 171.75
HIP_Y = -68.0
PEAK_NMM = 120_000
DESIGN_NMM = 2 * PEAK_NMM
WALL_THICKNESS = 12.7


def motor(name, x):
    # The 39 mm case and 13.2 mm cap are from the October 2026 maker drawing
    # and STEP. The lead is omitted. Its inclusion can only reduce clearance.
    for suffix, z, depth, diameter in (("Barrel", -39.5, 39, 120), ("Cap", -52.7, 13.2, 94)):
        tag = name + suffix
        yield c("solid.cylinder", name=tag, body_name=tag,
                base=[x + z, HIP_Y, 0], axis="X", height=depth, diameter=diameter)


def fit():
    parts = {part: CAD / f"Edge_{part}.sc" for part in
             ("wall_front", "wall_rear", "floor", "deck", "spine", "stop")}
    commands = bare_frame(parts)
    commands.append(insert(CAD / "FrontRightLeg.sc", "InstalledLeg"))
    pairs = []
    for name, release, against in (
        ("Installed", 0, ("Wall", "TunnelFront", "Belly", "Lid", "Nose", "Logic", "RollHousing")),
        ("AfterSleeveRelease", 1.5, ("Wall", "TunnelFront", "Belly")),
    ):
        commands += list(motor(name, OUTPUT_X + release))
        pairs += [[name + section, obstacle] for section in ("Barrel", "Cap") for obstacle in against]
    design = build("RS04RollStudy", commands, CAD / "Pocket.sc")
    result = inspect(design, "inspect.clearance", {"pairs": pairs, "min_volume": .05})
    return {key: result[key] for key in ("pairs_checked", "pairs_pruned", "overlaps", "unchecked")}


def wall_stress(top_z):
    # Model the end wall as a plate strip supported at the two chord laps.
    # The opposed Y forces act at the original sleeve elevations ±25 mm.
    bottom_z = -47.325
    couple_force = DESIGN_NMM / 50
    reaction = DESIGN_NMM / (top_z - bottom_z)
    width_at_ears = 2 * (68 - math.sqrt(45.5**2 - 25**2)) - 2 * 3.3
    max_moment = max(abs(reaction * (z - bottom_z) - couple_force * (z + 25)) for z in (-25, 25))
    return max_moment / (WALL_THICKNESS * width_at_ears**2 / 6)


def numbers():
    force = DESIGN_NMM / 50
    clamp_force = 3750
    friction = .2 * 2 * clamp_force * 25
    stop_force = DESIGN_NMM / 47.2
    stop_shear = math.hypot(stop_force / 2, stop_force * 21.5 / 44)
    window = 61.5
    proposed_half_spacing = 38
    proposed_sleeve_radius = 5
    bore_edge_ligament = math.hypot(68 - 8, proposed_half_spacing) - window - proposed_sleeve_radius
    proposed_force = DESIGN_NMM / (2 * proposed_half_spacing)
    return {
        "new_window_diameter_mm": 2 * window,
        "present_sleeve_axis_radius_from_roll_mm": math.hypot(68 - 15, 25),
        "remaining_wall_web_mm": 2 * (68 - window),
        "roll_stator_depth_over_budget_mm": 52.7 + 1 - (OUTPUT_X - 119.65),
        "ear_couple_force_N": force,
        "old_sleeve_bearing_pressure_MPa": force / (8 * 1.15),
        "old_sleeve_pressure_after_friction_MPa": (DESIGN_NMM - friction) / (50 * 8 * 1.15),
        "m4_thread_section_shear_MPa_if_bolt_takes_load": force / 8.78,
        "existing_front_end_wall_nominal_bending_MPa": wall_stress(61.4),
        "existing_rear_end_wall_nominal_bending_MPa": wall_stress(49.25),
        "stop_contact_force_N": stop_force,
        "stop_fin_screen_MPa": stop_force * 12.5 / 735,
        "stop_force_friction_allowance_N": .2 * 2 * clamp_force,
        "stop_most_loaded_screw_shear_N_without_friction": stop_shear,
        "revised_seat_ligament_to_window_mm": bore_edge_ligament,
        "revised_seat_ligament_to_floor_lap_mm": 47.325 - proposed_half_spacing - proposed_sleeve_radius,
        "revised_sleeve_bearing_pressure_MPa": proposed_force / (2 * proposed_sleeve_radius * 4),
        "revised_sleeve_tearout_shear_MPa": proposed_force / (2 * bore_edge_ligament * 4),
    }


if __name__ == "__main__":
    result = {"dimensions_and_loads": numbers()}
    if "--fit" in sys.argv:
        result["geometry"] = fit()
    print(json.dumps(result, indent=2))
