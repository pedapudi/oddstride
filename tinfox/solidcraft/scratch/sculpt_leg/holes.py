#!/usr/bin/env python3
"""Compare inspect.holes (centre line, diameter, counterbore) of two designs. usage: holes.py old.sc new.sc"""
import json, subprocess, sys
SC = "/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc"
def holes(p):
    r = subprocess.run([SC, "exec", "--in", p, "inspect.holes", "{}"], capture_output=True, text=True)
    d = json.loads(r.stdout); out = []
    for h in d["holes"]:
        c, a = h["center"], h["axis"]
        # project the entry point onto the plane through the origin normal to the axis -> axis line key
        dot = sum(ci * ai for ci, ai in zip(c, a)); foot = [round(ci - dot * ai, 2) + 0.0 for ci, ai in zip(c, a)]
        ax = [round(abs(x), 3) for x in a]
        out.append((tuple(ax), tuple(foot), round(h["diameter"], 2), (round(h["counterbore"]["diameter"], 2), round(h["counterbore"]["depth"], 2)) if h.get("counterbore") else None,
                    [round(x, 2) for x in c], round(h["depth"], 2)))
    return out
a, b = holes(sys.argv[1]), holes(sys.argv[2])
ka = {(x[0], x[1], x[2]) for x in a}; kb = {(x[0], x[1], x[2]) for x in b}
print(f"{sys.argv[1]}: {len(a)} holes, {sys.argv[2]}: {len(b)} holes")
for x in sorted(ka - kb): print("  only old:", x)
for x in sorted(kb - ka): print("  only new:", x)
print("  same axis+diameter:", len(ka & kb))
if "-v" in sys.argv:
    for x in b: print("   ", x)
