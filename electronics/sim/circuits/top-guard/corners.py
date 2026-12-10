#!/usr/bin/env python3
"""Closed-form P62 threshold corners, including the two P64 clamp currents."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'pdn'))
from top_guard_limits import INPUT_CLAMP_LEAKAGE, threshold_windows

if __name__ == '__main__':
    result = {'fitted': threshold_windows(10000, 0, 10e-9),
              'input_clamp_only': threshold_windows(39000, INPUT_CLAMP_LEAKAGE, 10e-9),
              'candidate': threshold_windows(39000, INPUT_CLAMP_LEAKAGE, 90e-9)}
    print(json.dumps(result, indent=2))
    Path(__file__).with_name('corners.json').write_text(json.dumps(result, indent=2) + '\n')
