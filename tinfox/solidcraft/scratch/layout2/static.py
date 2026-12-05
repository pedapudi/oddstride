"""One native clearance query per candidate against the fixed and posed hip parts."""
import json
import math
import sys
from model import D, ROOT, insert, matrix, op, box, sc, write

def rx(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((1, 0, 0), (0, c, -s), (0, s, c))

def ry(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))

def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def tf(r, t):
    return [q for i,row in enumerate(r) for q in (*row, t[i])]

def joints():
    for leg, sx, sy, r0 in (("FL", 1, 1, rx(0)), ("FR", 1, -1, rx(180)),
                            ("RL", -1, 1, ry(180)), ("RR", -1, -1, mul(rx(180), ry(180)))):
        origin = sx*221.9, sy*68, 0
        for stock in ("roll_housing", "roll_retainer"):
            yield insert(ROOT / f"build/{stock}.sc", f"{leg}_{stock}", tf(r0, origin))
        for label, roll, hip in (("RollP", 62, 30), ("RollN", -62, 30),
                                  ("TuckP", 62, 80), ("TuckN", -62, 80),
                                  ("Tucked", 10*sy, 80), ("Stand", 0, 30)):
            roll_tf = rx(roll)
            if not label.startswith("Tuck") or label != "Tucked":
                yield insert(ROOT / "build/carrier.sc", f"{leg}_Carrier_{label}", tf(mul(roll_tf, r0), origin))
            suf = "" if sy == 1 else "_R"
            for part in ("thigh_inner", "thigh_outer", "thigh_fork_plate"):
                actual_origin = origin
                if part == "thigh_fork_plate":
                    # Outer plate extends farther toward the opposite leg at inward roll.
                    actual_origin = (origin[0], origin[1] + roll_tf[1][1]*sy*39, roll_tf[2][1]*sy*39)
                yield insert(ROOT / f"build/{part}{suf}.sc", f"{leg}_{part}_{label}",
                             tf(mul(roll_tf, ry(hip)), actual_origin))

def probe():
    # Mated plug envelope extends 10 mm from the PCB edge.
    for idx, x in enumerate((32.08, 55.58, 79.08)):
        for row, y in enumerate((-10, 68.5)):
            yield box(f"PlugEnvelope{row}_{idx}", [x-8, y, 1.6], [16, 10.5, 14])

def run(tag):
    name = f"static_{tag}"
    steps = list(joints())
    for end, label in ((1, "F"), (-1, "R")):
        placement = matrix(tag, end)
        for part in (f"base_{tag}", "cap", "mated"):
            steps.append(insert(D / f"{part}.sc", f"{label}_{part}", placement))
    path = D / f"{name}.sc"
    sc("run", write(name, steps), "--quiet", "--save", path, log=name)
    # Read actual occurrence selectors before generating the one clearance request.
    with (D / f"{name}_bodies.json").open("w") as out:
        import subprocess
        from model import SC, ENV
        subprocess.run([SC, "exec", "--in", path, "inspect.measure", "{}"], env=ENV,
                       stdout=out, check=True, timeout=50)
    all_bodies = json.loads((D / f"{name}_bodies.json").read_text())["bodies"]
    additions = [b["name"] for b in all_bodies if b["name"].startswith(("Base", "Cap", "PlugEnvelope"))]
    legs = [b["name"] for b in all_bodies if b["name"] not in additions]
    args = {"bodies": additions, "against": legs, "clearance": 30, "nearest": 1}
    sc("exec", "--in", path, "inspect.clearance", json.dumps(args), log=f"{name}_result", timeout=100)

if __name__ == "__main__":
    if sys.argv[1] == "mated":
        sc("run", write("mated", list(probe())), "--save", D / "mated.sc", "--quiet", log="mated")
    else:
        run(sys.argv[1])
