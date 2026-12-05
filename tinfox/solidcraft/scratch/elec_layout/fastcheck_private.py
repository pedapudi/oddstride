"""Use the existing checker and tolerances with task-private output/cache."""
import os
import sys
from pathlib import Path

from layout import ROOT, WORK

sys.path.insert(0, str(ROOT / "checks"))
import fastcheck

fastcheck.ROOT = WORK / "private"
fastcheck.CPUS = os.environ.get("ELEC_CHECK_CPUS", fastcheck.CPUS)
fastcheck.K.kit_sha256 = lambda: None
original_sc_run = fastcheck.sc_run


def complete_stl(path):
    if not path.is_file() or path.stat().st_size < 84:
        return False
    with path.open("rb") as stream:
        stream.seek(80)
        triangles = int.from_bytes(stream.read(4), "little")
    return triangles > 0 and path.stat().st_size == 84 + 50 * triangles


def resume_export(asm, commands, tag):
    # STL paths are inside a cache keyed by assembly hash and mesh chord.
    if tag == "export-stl":
        commands = [c for c in commands if not complete_stl(Path(c["params"]["path"]))]
        if not commands:
            return []
    return original_sc_run(asm, commands, tag)


fastcheck.sc_run = resume_export
fastcheck.main()
