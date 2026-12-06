#!/usr/bin/env python3
"""Add the three logic-board fiducials; see layout/pdn/add_fiducials.py."""
import subprocess, sys
from pathlib import Path
sys.exit(subprocess.call([sys.executable, str(Path(__file__).resolve().parents[1] / 'pdn/add_fiducials.py'), 'logic', *sys.argv[1:]]))
