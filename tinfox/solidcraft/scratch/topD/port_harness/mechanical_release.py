"""Use stock thigh solids and the private release body in the harness checks."""
import argparse
import json

from installed import aft
from port_layout import DIR, HERE, placed_frame


def integrated_skins():
    names = ("ReleasePanIntegrated", "ReleaseRightGlandSkin", "ReleaseLeftGlandSkin")
    for name in names:
        mesh = DIR / f"{name}.stl"
        evidence = DIR / f"{name}Measure_out.json"
        if not mesh.exists() or not evidence.exists():
            return False
        if len(json.loads(evidence.read_text())[-1]["bodies"]) != 1:
            return False
    return True


def release_pan():
    if (DIR/"ReleasePanService.stl").exists():
        return "ReleasePanService"
    return "ReleasePanIntegrated" if integrated_skins() else "ReleasePan"


def stock_thighs(kin, old):
    world = dict(old)
    load = aft.sources()[0]["read_stl"]
    for name, (occ, _, _) in old.items():
        if not name.startswith("ThighInner"):
            continue
        corner = kin.occ[occ][:2]
        suffix = "_R" if corner[1] == "R" else ""
        v, f = load(HERE / f"MechanicalStock_thigh_inner{suffix}.stl")
        t = placed_frame(corner, "Knee")
        world[name] = occ, v @ t[:3, :3].T + t[:3, 3], f
    return world


def release_world(kin, old):
    world = stock_thighs(kin, old)
    load = aft.sources()[0]["read_stl"]
    if integrated_skins():
        skins = (("ExtendedPan",release_pan()),("CrownWithTail","ReleaseRightGlandSkin"),
                 ("CrownWithTail (2)","ReleaseLeftGlandSkin"))
        world = {n:item for n,item in world.items() if not n.startswith("ExtendedPan (")}
    else:
        skins = (("ExtendedPan","ReleasePan"),("CrownWithTail","ReleaseCrown"))
    for name, stem in skins:
        source = DIR / f"{stem}.stl"
        if source.exists():
            world[name] = 0, *load(source)
    return world


def main():
    from motion_check import check
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--slice", nargs=2, type=int)
    parser.add_argument("--no-nominal", action="store_true")
    parser.add_argument("--stock-only", action="store_true")
    args = parser.parse_args()
    change = stock_thighs if args.stock_only else release_world
    check(args.label, args.slice, not args.no_nominal, "anchors", world_transform=change)


if __name__ == "__main__":
    main()
