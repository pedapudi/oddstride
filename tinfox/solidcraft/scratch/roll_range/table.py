#!/usr/bin/env python3
import json, sys
d = json.load(open(sys.argv[1]))
def f(o):
    if o.get("by") is None:
        return f"free{'' if not o.get('budget') else '(budget!)'}"
    b = o["by"]
    if isinstance(b, str):
        return f"{o['stopped_at']} {b}"
    a = b[2][0].split(":")[0] if b[2][0].split(":")[0].startswith(("F", "R")) else b[2][1].split(":")[0]
    other = b[2][1] if a == b[2][0].split(":")[0] else b[2][0]
    return f"{o['stopped_at']} {a}/{other.split(':')[0]}@{','.join(str(round(x)) for x in o.get('at', []))}"
for r in d["rows"]:
    if "error" in r:
        print(r["id"], r["leg"], "ERROR", r["error"][:200]); continue
    print(f'{r["id"]:6} {r["leg"]} {r["group"]:8} h{r["hip"]:>7} k{r["knee"]:>8} used{str(r["roll_used"]):14} OUT {f(r["body_out"]):42} IN {f(r["body_in"]):42} legsOUT {f(r["legs_out"]):30} legsIN {f(r["legs_in"])}')
