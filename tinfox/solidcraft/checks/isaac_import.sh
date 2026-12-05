#!/bin/sh
# Convert the URDF export to USD with the installed Isaac Sim's own example script (headless).
# The install is not modified: Isaac's caches, logs and config are kept under isaac/home by
# running with HOME pointed there. Output: isaac/usd/. Log: isaac/logs/urdf_import.log
HERE="$(cd "$(dirname "$0")/.." && pwd)"
: "${ISAAC_SIM:=$HOME/.local/share/isaac-sim/current}"
mkdir -p "$HERE/isaac/home" "$HERE/isaac/usd" "$HERE/isaac/logs"
cd "$ISAAC_SIM" || exit 1
HOME="$HERE/isaac/home" ./python.sh standalone_examples/api/isaacsim.asset.importer.urdf/urdf_import.py \
  --urdf "$HERE/export/urdf/tinfox.urdf" --usd-path "$HERE/isaac/usd" "$@" > "$HERE/isaac/logs/urdf_import.log" 2>&1
echo "exit $?"; tail -5 "$HERE/isaac/logs/urdf_import.log"; ls -la "$HERE/isaac/usd" | head
