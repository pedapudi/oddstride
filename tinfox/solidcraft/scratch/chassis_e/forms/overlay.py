#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Master sketches drawn over the assembly (form review): forms/masters_side.png, masters_plan.png, masters_sections.png.

Grey: the inner bounds (boards, fans, frames, structure, cans, packs) at the saved pose; light orange: the leg sweep
(698 kit poses); black: the master curves with their control polygons (dashed) and points; blue: the skin outline.
"""
import json, pathlib
import numpy as np, trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import masters as M

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / "build/fastcheck_cache/b6d69f1b80b22ab6-chord0.05"
INNER = ["Floor", "Deck", "Spine", "BellyFan", "Pdn2Booster", "Heatsink", "FanAdapter", "LogicSinkFan", "Core", "CoreCap", "CoreSink", "PDN2", "Logic",
         "LogicSink", "OrangePi", "BreakoutRear", "BreakoutFront", "EndFrame", "EndFrame (2)", "TTrack", "TTrack (TrackLeft:2)"]
FIXED = ["RollHousing", "RollRetainer", "RS06", "Pack"]

S = json.loads((CACHE / "scene.json").read_text()); Z = np.load(CACHE / "meshes.npz")
inner = []
for i, b in enumerate(S["bodies"]):
    base = b["name"].split(" (")[0]
    if b["name"] in INNER or base in FIXED or "Pack" in b["name"]:
        inner.append(Z[f"v{i}"].astype(float))
inner = np.vstack(inner)
sweep = np.load(HERE / "sweep_cloud.npz")["pts"].astype(float)
skin = trimesh.load(HERE / "skin.stl")


def curve_xyz(chain, n=60):
    pts = []
    for kind, *g in chain.segs:
        P = [g[0], g[1]] if kind == "line" else g[0]
        if kind == "line":
            pts += [P[0], P[1]]
        else:
            pts += [M.bez(P, t) for t in np.linspace(0, 1, n)]
    return np.array(pts)


def ctrl(chain):
    return [np.array(g[0]) for kind, *g in chain.segs if kind == "bez"]


def draw(ax, chain, i, j, label=None, color="k", z=None):
    """Plot a chain using coordinate indices i, j (2D chains are (x, z); 3D chains (x, y, z))."""
    c = curve_xyz(chain)
    ax.plot(c[:, i], c[:, j], color=color, lw=1.6, label=label)
    for P in ctrl(chain):
        ax.plot(P[:, i], P[:, j], "--", color=color, lw=.6, alpha=.6)
        ax.plot(P[:, i], P[:, j], "o", color=color, ms=3)


def background(ax, i, j, sel=None):
    v = inner if sel is None else inner[sel(inner)]
    s = sweep if sel is None else sweep[sel(sweep)]
    ax.scatter(s[::7, i], s[::7, j], s=.3, color="#f2b48a", alpha=.25, rasterized=True)
    ax.scatter(v[::3, i], v[::3, j], s=.2, color="#8a8a8a", alpha=.35, rasterized=True)


def side():
    fig, ax = plt.subplots(figsize=(16, 7))
    background(ax, 0, 2, lambda p: p[:, 1] > -200)
    sec = skin.section(plane_origin=[0, 0, 0], plane_normal=[0, 1, 0])
    if sec is not None:
        for e in sec.discrete:
            ax.plot(e[:, 0], e[:, 2], color="#2a6fdb", lw=.8)
    draw(ax, M.TOP, 0, 1, "top line (roof)")
    draw(ax, M.NECK_TOP, 0, 1)
    draw(ax, M.TAIL_TOP, 0, 1)
    draw(ax, M.BOTTOM, 0, 1, "belly line")
    draw(ax, M.NECK_BOTTOM, 0, 1, "neck underside / chin", color="#7a2")
    draw(ax, M.SIDE, 0, 2, "eave (plan master, height)", color="#b33")
    draw(ax, M.JUNCTION, 0, 2, "shoulder junction", color="#a6a")
    draw(ax, M.NECK_SIDE, 0, 2, color="#a6a")
    for x in M.BODY_STATIONS:
        ax.axvline(x, color="#2a6fdb", lw=.5, ls=":")
    ax.set_aspect("equal"); ax.set_xlim(-260, 400); ax.set_ylim(-130, 160); ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Side master (y = 0 section of the skin in blue), over the assembly and the leg sweep")
    fig.savefig(HERE / "masters_side.png", dpi=110, bbox_inches="tight"); plt.close(fig)


def plan():
    fig, ax = plt.subplots(figsize=(16, 7))
    background(ax, 0, 1, lambda p: p[:, 2] > 30)
    sec = skin.section(plane_origin=[0, 0, M.J_Z], plane_normal=[0, 0, 1])
    if sec is not None:
        for e in sec.discrete:
            ax.plot(e[:, 0], e[:, 1], color="#2a6fdb", lw=.8)
    for s in (1, -1):
        for ch, col, lab in ((M.SIDE, "#b33", "eave (widest point)"), (M.JUNCTION, "#a6a", "shoulder junction (z 64)"),
                             (M.NECK_SIDE, "#a6a", None), (M.TAIL_SIDE, "#a6a", None), (M.NECK_FLAT, "#555", "roof band edge")):
            c = curve_xyz(ch)
            ax.plot(c[:, 0], s * c[:, 1], color=col, lw=1.6, label=lab if s > 0 else None)
            for P in ctrl(ch):
                ax.plot(P[:, 0], s * P[:, 1], "--", color=col, lw=.6, alpha=.6); ax.plot(P[:, 0], s * P[:, 1], "o", color=col, ms=3)
    ax.plot([-M.FO, M.FO], [M.FLAT_Y, M.FLAT_Y], color="#555", lw=1); ax.plot([-M.FO, M.FO], [-M.FLAT_Y, -M.FLAT_Y], color="#555", lw=1)
    ax.set_aspect("equal"); ax.set_xlim(-260, 400); ax.set_ylim(-130, 130); ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Plan master (skin cut at z 64 in blue), over everything above z 30 and the leg sweep")
    fig.savefig(HERE / "masters_plan.png", dpi=110, bbox_inches="tight"); plt.close(fig)


def sections():
    xs = [("tail end", M.TAIL_X, M.tail_section(), None), ("rear face", -M.FO, M.body_section(-M.FO), None),
          ("waist", M.WAIST_X[1], M.body_section(M.WAIST_X[1]), None), ("front face", M.FO, M.body_section(M.FO), None),
          ("neck root", M.FO + 1.0, M.root_section(M.FO, M.NECK_UNDER)[0], None), ("neck x 250", 250.0, None, None),
          ("collar back", M.L2["back"][0], M.collar_section(), "collar")]
    fig, axs = plt.subplots(1, len(xs), figsize=(4 * len(xs), 5))
    for ax, (name, x, Sx, kind) in zip(axs, xs):
        band = lambda p: np.abs(p[:, 0] - x) < 3
        background(ax, 1, 2, band)
        sec = skin.section(plane_origin=[x - 0.5 * np.sign(x), 0, 0], plane_normal=[1, 0, 0])
        if sec is not None:
            for e in sec.discrete:
                ax.plot(e[:, 1], e[:, 2], color="#2a6fdb", lw=.8)
        if Sx is not None:
            for key, P in Sx.items():
                P = np.array(P, float)
                if kind == "collar":       # plane coordinates (u along y, v along n) -> world (y, z)
                    P = np.c_[P[:, 0], M.L2["back"][2] + P[:, 1] * M.L2["n"][2]]
                for s in (1, -1):
                    ax.plot(s * P[:, 0], P[:, 1], "k", lw=1.2) if len(P) == 2 else None
                    if len(P) == 4:
                        c = np.array([M.bez([tuple(p) for p in P], t) for t in np.linspace(0, 1, 40)])
                        ax.plot(s * c[:, 0], c[:, 1], "k", lw=1.2)
                        if s > 0:
                            ax.plot(P[:, 0], P[:, 1], "--o", color="k", lw=.5, ms=2.5, alpha=.6)
        ax.set_aspect("equal"); ax.set_xlim(-125, 125); ax.set_ylim(-100, 120); ax.set_title(f"{name}  x {x:.1f}", fontsize=9)
    fig.suptitle("Sections (black: master section curves, right half with control points; blue: skin; grey: parts "
                 "within 3 mm of the station; orange: leg sweep there)", fontsize=9)
    fig.savefig(HERE / "masters_sections.png", dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    side(); plan(); sections()
