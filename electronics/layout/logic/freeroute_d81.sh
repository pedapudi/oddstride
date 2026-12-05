#!/usr/bin/env bash
# Run from electronics. The settings directory and DSN/SES stay in the workspace.
set -euo pipefail
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/layout/logic:$PWD/tools"
checks="$PWD/layout/logic/d81-checks"
work="$PWD/tools/.work/logic-d81"
mkdir -p "$work/freerouting-settings"
"$logic_python" - <<'PY'
import json
import freeroute_cuts as f
from route_d81 import WORK, RESULT, Contract, E
f.WORK = WORK
f.RESULT = RESULT
f.DSN = WORK/'protected.dsn'
f.SES = WORK/'protected.ses'
f.BASE = RESULT/'before-fallback.kicad_pcb'
f.PROTECTED = RESULT/'fallback-locked.json'
r = json.loads((RESULT/'close-drc.json').read_text())
if len(r['unconnected_items']) <= 20:
    raise ValueError('The bulk pass applies only above 20 opens.')
if (WORK/'freerouting.started').exists() or f.SES.exists():
    raise ValueError('The authorized bulk pass already started.')
f.export(Contract(E/'logic'), isolated=False)
PY
(
    cd "$work"
    export XDG_STATE_HOME="$work/freerouting-settings" FREEROUTING__USER_DATA_PATH="$work/freerouting-settings"
    flock "$logic_lock" sh -c '
        set -C
        printf "Single Freerouting pass\n" > freerouting.started
        exec timeout --signal=TERM --kill-after=8s 29m java -XX:ActiveProcessorCount=2 -Xmx5g \
            -Djava.awt.headless=true -Djava.io.tmpdir="$PWD" \
            -jar ../../.cache/freerouting/freerouting-2.6.0.jar -de protected.dsn -do protected.ses \
            --router.job_timeout=00:24:00 --router.autorouter.max_passes=1 \
            --router.optimizer.enabled=false --router.fanout.enabled=false \
            --usage_and_diagnostic_data.disable_analytics=true --logging.file.enabled=false
    '
) > "$checks/freerouting.log" 2>&1
"$logic_python" - <<'PY'
import freeroute_cuts as f
from route_d81 import WORK, RESULT, Contract, E
f.RESULT = RESULT
f.SES = WORK/'protected.ses'
f.BASE = RESULT/'before-fallback.kicad_pcb'
f.PROTECTED = RESULT/'fallback-locked.json'
f.import_session(Contract(E/'logic'))
PY
