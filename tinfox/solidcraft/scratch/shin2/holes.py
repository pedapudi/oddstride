#!/usr/bin/env python3
"""Compact hole list from an inspect.holes json: centre, diameter, depth, cb."""
import json, sys
for f in sys.argv[1:]:
    d = json.load(open(f)); print(f)
    for h in d["holes"]:
        c = [round(v, 3) for v in h["center"]]
        print(f"  {c}  ax {[round(a,3) for a in h['axis']]}  d {h['diameter']}  depth {round(h.get('depth',0),3)}  through {h.get('through')}  cb {h.get('counterbore')}")
