#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/../.."
work="$PWD/tools/.work/logic-cuts"
out="$PWD/layout/logic/owner-cuts-checks"
pcb="$PWD/tools/out/logic/logic.kicad_pcb"
py="$PWD/tools/.venv/bin/python"
lock=/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/layout/heavy.lock
mkdir -p "$work" "$out"
export TMPDIR="$work" XDG_CONFIG_HOME="$PWD/tools/.work/config"
export XDG_CACHE_HOME="$PWD/tools/.cache" XDG_DATA_HOME="$PWD/tools/.work/data"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1

git show HEAD:./tools/out/logic/logic.kicad_pro > "$work/check-head.kicad_pro"
git show HEAD:./tools/out/logic/logic.kicad_dru > "$work/check-head.kicad_dru"
cmp "$work/check-head.kicad_pro" tools/out/logic/logic.kicad_pro || exit 2
cmp "$work/check-head.kicad_dru" tools/out/logic/logic.kicad_dru || exit 2

kicad-cli pcb drc --schematic-parity --severity-all --format json -o "$out/final-drc.json" "$pcb" > "$out/drc.log" 2>&1
drc_exit=$?
"$py" logic/verify.py "$pcb" > "$out/verify.log" 2>&1
verify_exit=$?
"$py" logic/pair_check.py "$pcb" > "$out/pair.log" 2>&1
pair_exit=$?
flock "$lock" "$py" logic/power_check.py "$pcb" --json "$out/power.json" > "$out/power.log" 2>&1
power_exit=$?
"$py" tools/post.py logic --spec layout/logic/post-spec.json --no-map --out "$out/post.json" > "$out/post.log" 2>&1
post_exit=$?
"$py" layout/logic/audit_cuts.py > "$out/audit.log" 2>&1
audit_exit=$?
printf 'KiCad CLI %s\nverify %s\npair %s\npower %s\npost %s\naudit %s\n'     "$drc_exit" "$verify_exit" "$pair_exit" "$power_exit" "$post_exit" "$audit_exit" > "$out/check-exits.txt"
cat "$out/check-exits.txt"
