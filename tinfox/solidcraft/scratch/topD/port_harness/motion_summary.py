"""Combine disjoint pose checks and retain their worst measured pairs."""
import argparse
import json

from port_layout import DIR
from motion_check import LIMITS


def order(row):
    return row[0],not row[3],row[1]


def collect(prefix,standing=None):
    samples=[json.loads((DIR/f"{prefix}_{i}.json").read_text()) for i in range(1,5)]
    poses=[p for bundle in samples for p in bundle["poses"]]
    assert sorted(p for p in poses if isinstance(p,int))==list(range(698))
    assert sorted(p for p in poses if isinstance(p,str))==["Stand0","Tuck-62","Tuck62"]
    assert all(s["power_lengths_mm"]==samples[0]["power_lengths_mm"] for s in samples)
    if standing is not None:
        nominal=json.loads((DIR/f"{standing}.json").read_text())
        for rule,rows in nominal["rules"].items():
            samples[0]["rules"][rule]["Stand0"]=rows["Stand0"]
    measurements={}
    for rule in LIMITS:
        cases=measurements[rule]={}
        for sample in samples:
            for case,row in sample["rules"].get(rule,{}).items():
                if case not in cases:
                    cases[case]=dict(worst=row["worst"],failures={},near_pairs=set())
                record=cases[case]
                record["worst"]=min(record["worst"],row["worst"],key=order)
                record["near_pairs"].update(row["near_pairs"])
                for pair,observation in row["failures"].items():
                    before=record["failures"].setdefault(pair,observation)
                    record["failures"][pair]=min(before,observation,key=order)
        for row in cases.values():
            row["near_pairs"]=sorted(row["near_pairs"])
    radii={}
    for sample in samples:
        for name,value in sample["min_radius_mm"].items():
            before=radii.setdefault(name,value)
            radii[name]=min(before,value,key=lambda r:r[0])
    return dict(poses=poses,rules=measurements,power_lengths_mm=samples[0]["power_lengths_mm"],
                minimum_bend_mm=radii)


def summary(record,rule):
    rows=record["rules"][rule].values()
    failures=set().union(*(row["failures"].keys() for row in rows))
    nearest=min((row["worst"] for row in rows),default=None,key=order)
    return len(failures),nearest


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--before",default="motion_baseline")
    parser.add_argument("--after",default="motion_checked")
    parser.add_argument("--output",default="motion_comparison.json")
    args=parser.parse_args()
    standing="motion_baseline_standing" if args.before=="motion_baseline" else None
    before=collect(args.before,standing)
    after=collect(args.after)
    result={"before":before,"after":after}
    (DIR/args.output).write_text(json.dumps(result,indent=1)+"\n")
    for rule in LIMITS:
        print(rule,summary(before,rule),summary(after,rule))


if __name__=="__main__":
    main()
