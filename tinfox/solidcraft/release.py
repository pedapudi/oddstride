#!/usr/bin/env python3
"""Cut a release snapshot of the Tinfox SolidCraft model.

  ./release.py [--frame A|B] [--name LABEL] [--force]

Writes releases/<YYYY-MM-DD>[-LABEL]/ holding:
  step/        one STEP per built custom part of the frame (copied from build/step/, with
               right-hand _R variants); parts whose script name ends in _wip are skipped
  tinfox_<frame>.step   whole-robot assembly (from build/asm/tinfox.sc for B,
               build/asm_A/tinfox.sc for A; skipped with a warning if not built)
  dxf/         flat patterns from build/dxf/ that belong to the frame's parts
  params.json  sources.tar.gz (parts/ and frames/)  MANIFEST.json  SHA256SUMS
The CLI is reached only through bin/sc. Nothing is rebuilt: run build.py/assemble.py first.
"""
import argparse, datetime, hashlib, json, pathlib, shutil, subprocess, sys, tarfile

ROOT = pathlib.Path(__file__).resolve().parent
SC = str(ROOT / "bin" / "sc")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frame_parts(frame):
    """Part names for a frame: its own frames/<F>.json list plus parts no frame file lists
    (leg parts, purchased stand-ins); parts listed only by the other frame are left out."""
    listed = {}
    for f in (ROOT / "frames").glob("*.json"):
        listed[f.stem] = {e["part"] for e in json.loads(f.read_text())["parts"]}
    mine = listed.get(frame, set())
    anyframe = set().union(*listed.values()) if listed else set()
    names = {p.stem for p in (ROOT / "parts").glob("*.json")}
    return sorted(n for n in names if not n.endswith("_wip") and (n in mine or n not in anyframe))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frame", choices=["A", "B"], default="B")
    ap.add_argument("--name", help="label appended to the folder name")
    ap.add_argument("--force", action="store_true", help="replace an existing release folder")
    a = ap.parse_args()

    now = datetime.datetime.now()
    out = ROOT / "releases" / (now.strftime("%Y-%m-%d") + (f"-{a.name}" if a.name else ""))
    if out.exists():
        if not a.force:
            sys.exit(f"refusing to overwrite {out} (use --force)")
        shutil.rmtree(out)
    (out / "step").mkdir(parents=True)
    (out / "dxf").mkdir()

    ver = subprocess.run([SC, "--version"], capture_output=True, text=True).stdout.strip()
    parts = frame_parts(a.frame)
    warnings = []
    for n in parts:
        for suffix in ("", "_R"):
            s = ROOT / "build" / "step" / f"{n}{suffix}.step"
            if s.exists():
                shutil.copy2(s, out / "step" / s.name)
            elif suffix == "":
                warnings.append(f"no built STEP for part {n}")

    asm = ROOT / "build" / ("asm" if a.frame == "B" else "asm_A") / "tinfox.sc"
    if asm.exists():
        dest = out / f"tinfox_{a.frame}.step"
        r = subprocess.run([SC, "exec", "--in", str(asm), "file.export", json.dumps({"path": str(dest)})],
                           capture_output=True, text=True)
        if r.returncode:
            warnings.append(f"assembly export failed: {r.stderr.strip()[:200]}")
    else:
        warnings.append(f"assembly {asm.relative_to(ROOT)} missing; whole-robot STEP skipped")

    for d in sorted((ROOT / "build" / "dxf").glob("*.dxf")):
        if any(d.stem == n or d.stem.startswith(n + "_") for n in parts):
            shutil.copy2(d, out / "dxf" / d.name)

    shutil.copy2(ROOT / "params.json", out / "params.json")
    with tarfile.open(out / "sources.tar.gz", "w:gz") as t:
        for d in ("parts", "frames"):
            for f in sorted((ROOT / d).glob("*.json")):
                t.add(f, arcname=f"{d}/{f.name}")

    files = sorted(p for p in out.rglob("*") if p.is_file())
    entries = [{"path": str(p.relative_to(out)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in files]
    (out / "MANIFEST.json").write_text(json.dumps({
        "date": now.isoformat(timespec="seconds"), "solidcraft_cli": ver, "frame": a.frame,
        "name": a.name, "warnings": warnings, "parts": parts, "files": entries}, indent=1) + "\n")
    (out / "SHA256SUMS").write_text("".join(f"{e['sha256']}  {e['path']}\n" for e in entries))
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    total = sum(e["bytes"] for e in entries)
    print(f"{out.relative_to(ROOT)}: {len(entries)} files, {total / 1e6:.1f} MB (+ MANIFEST.json, SHA256SUMS)")


if __name__ == "__main__":
    main()
