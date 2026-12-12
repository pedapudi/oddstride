"""Export the cut list and measured radii from the archived motion check."""
import argparse
import csv
import json
from pathlib import Path

from port_layout import DIR, ROOT


def combine(files, target):
    chunks = [json.loads(path.read_text()) for path in files]
    indices = [i for chunk in chunks for i in range(*chunk["sweep_range"])]
    assert sorted(indices) == list(range(698))
    assert sum(chunk["nominal"] for chunk in chunks) == 1
    first = next(chunk for chunk in chunks if chunk["nominal"])
    result = dict(first, poses=sum(chunk["poses"] for chunk in chunks), sweep_range=[0,698])
    assert result["poses"] == 701
    for chunk in chunks:
        assert chunk["power_lengths_mm"] == first["power_lengths_mm"]
        assert chunk["solid_count"] == first["solid_count"]
        result["maximum_anchor_mismatch"] = max(result["maximum_anchor_mismatch"],
                                                  chunk["maximum_anchor_mismatch"],key=lambda row:row[0])
    for category in ("hardware", "between_runs"):
        column = result[category] = dict(worst={}, failures={}, counts={})
        for chunk in chunks:
            for pose, row in chunk[category]["worst"].items():
                before = column["worst"].setdefault(pose,row)
                if row[0] < before[0]:
                    column["worst"][pose] = row
            for pose, pairs in chunk[category]["failures"].items():
                out = column["failures"].setdefault(pose,{})
                for pair, row in pairs.items():
                    before = out.setdefault(pair,row)
                    if (row[0],not row[2]) < (before[0],not before[2]):
                        out[pair] = row
            for pose, row in chunk[category]["counts"].items():
                count = column["counts"].setdefault(pose,[0,0])
                count[0] += row[0]
                count[1] += row[1]
    for name, row in result["segments"].items():
        present = [chunk["segments"][name]["min_radius_mm"] for chunk in chunks]
        row["min_radius_mm"] = min((r for r in present if r is not None),default=None)
    target.write_text(json.dumps(result,indent=1)+"\n")


def route_link(segment, conductors):
    if "CAN-H/L twisted pair" not in conductors:
        return ""
    if "LogicHeader" in segment:
        return "Logic breakout → roll input"
    if any(name in segment for name in ("UpperHip", "PitchFixed", "PitchMoving", "KneeCAN")):
        return "Hip output → knee input"
    return "Roll output → hip input"


def export(source):
    report = json.loads(source.read_text())
    assert report["poses"] == 701
    target = ROOT / "scratch/delegate/harness-astra/segments.csv"
    if target.exists():
        import time
        archive = target.parent / "superseded" / str(time.time_ns())
        archive.mkdir(parents=True)
        target.rename(archive / target.name)
    with target.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("corner", "segment", "start anchor", "end anchor", "conductors",
                         "CAN link", "packing fraction", "bundle OD (mm)", "radius limit (mm)",
                         "measured minimum radius (mm)", "centreline length (mm)",
                         "standing start XYZ (mm)", "standing end XYZ (mm)"))
        for name, r in sorted(report["segments"].items()):
            coordinates = (r["start_standing"], r["end_standing"])
            writer.writerow((name[:2], name, r["start_anchor"], r["end_anchor"], " / ".join(r["conductors"]),
                             route_link(name,r["conductors"]), f'{r["packing"]:.2f}', f'{r["diameter_mm"]:.3f}',
                             f'{r["required_radius_mm"]:.2f}',
                             f'{r["min_radius_mm"]:.3f}' if r["min_radius_mm"] is not None else "straight",
                             f'{r["length_mm"]:.2f}', *(" ".join(f"{x:.3f}" for x in xyz) for xyz in coordinates)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("measurement", type=Path)
    parser.add_argument("--combine", nargs="+", type=Path)
    args = parser.parse_args()
    if args.combine:
        combine(args.combine,args.measurement)
    export(args.measurement)
