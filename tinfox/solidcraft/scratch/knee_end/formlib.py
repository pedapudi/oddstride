"""Shared helpers for the leg-form generators: command builders and rounded (superellipse) section sampling.

A section is four superellipse quadrants about a centre (xc, rail): front-up, rear-up (exponent nu, height bu),
rear-down, front-down (exponent nd, depth bd); front half-width af, rear half-width ar. Points are spaced evenly
by arc length, k per quadrant, starting at the front extreme (xf, rail) and running counter-clockwise in the
sketch (x, y). Every section of a loft gets the same count and the same start, so the loft pairs them evenly."""
import math


def C(command, **params):
    return {"command": command, "params": params}


def P(name, expr, unit=None, comment=None):
    p = {"name": name, "expression": expr}
    if unit is not None:
        p["unit"] = unit
    if comment:
        p["comment"] = comment
    return C("parameters.add", **p)


def f4(v):
    return f"{v:.4f}"


def mm(v):
    return f"{v:.4f} mm"


def _quad_dense(a, b, n, m=600):
    pts = []
    for i in range(m + 1):
        t = math.pi / 2 * i / m
        c, s = math.cos(t), math.sin(t)
        pts.append((a * abs(c) ** (2 / n), b * abs(s) ** (2 / n)))
    L = [0.0]
    for i in range(1, len(pts)):
        L.append(L[-1] + math.dist(pts[i], pts[i - 1]))
    return pts, L


def quad_unit(a, b, n, k, include_end=False):
    """k (or k+1) points of the quadrant from (a, 0) toward (0, b), evenly by arc length, as unit fractions (xi, eta)."""
    pts, L = _quad_dense(a, b, n)
    out, j = [], 0
    cnt = k + 1 if include_end else k
    for i in range(cnt):
        s = L[-1] * i / k
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        f = (s - L[j]) / (L[j + 1] - L[j])
        x = pts[j][0] + f * (pts[j + 1][0] - pts[j][0])
        y = pts[j][1] + f * (pts[j + 1][1] - pts[j][1])
        out.append((x / a, y / b))
    return out


def section_points(xc, af, ar, bu_num, bd_num, nu, nd, rail, bu_expr, bd_expr, k=6):
    """Closed section as [[x, y_expr], ...]. x numeric (mm), y = rail +- b_expr * eta."""
    pts = []
    # front-up: from (af, 0) to (0, bu)
    for xi, eta in quad_unit(af, bu_num, nu, k):
        pts.append([mm(xc + af * xi), f"{rail} + ({bu_expr}) * {f4(eta)}"])
    # rear-up: from (0, bu) to (-ar, 0)
    for xi, eta in quad_unit(bu_num, ar, nu, k):      # swapped: xi along b, eta along a
        pts.append([mm(xc - ar * eta), f"{rail} + ({bu_expr}) * {f4(xi)}"])
    # rear-down: from (-ar, 0) to (0, -bd)
    for xi, eta in quad_unit(ar, bd_num, nd, k):
        pts.append([mm(xc - ar * xi), f"{rail} - ({bd_expr}) * {f4(eta)}"])
    # front-down: from (0, -bd) to (af, 0)
    for xi, eta in quad_unit(bd_num, af, nd, k):
        pts.append([mm(xc + af * eta), f"{rail} - ({bd_expr}) * {f4(xi)}"])
    return pts


def section_numeric(xc, af, ar, bu, bd, nu, nd, rail, k=6):
    return [[float(x.split()[0]), None] for x, _ in section_points(xc, af, ar, bu, bd, nu, nd, rail, "b", "b", k)]


def profile_quarter(r_expr, a_num, b_num, n, rail, b_expr, k=8, up=True):
    """Revolve-profile quarter from (a, rail) to (0, rail +- b), including both ends: [[r_expr*xi, y_expr], ...]."""
    out = []
    sign = "+" if up else "-"
    for xi, eta in quad_unit(a_num, b_num, n, k, include_end=True):
        out.append([f"({r_expr}) * {f4(xi)}", f"{rail} {sign} ({b_expr}) * {f4(eta)}"])
    out[-1][0] = "0 mm"
    return out


def cyl(name, d=None, r=None, base=(0, 0, 0), h=None, op="cut", axis="Y", body=None, targets=None):
    p = {"height": h, "base": list(base), "axis": axis, "operation": op, "name": name}
    if d is not None:
        p["diameter"] = d
    else:
        p["radius"] = r
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    return C("solid.cylinder", **p)
