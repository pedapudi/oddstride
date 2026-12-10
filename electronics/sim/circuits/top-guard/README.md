# Reproduce the core upper-pack guard checks

Run from the electronics directory with the tools virtual environment and the existing circuit models installed.

```sh
tools/.venv/bin/python sim/circuits/fetch_vendor.py
tools/.venv/bin/python -c 'import sys; sys.path.insert(0, "sim/circuits/revb"); import revb; revb.fetch()'
curl -fL https://www.diodes.com/spice/download/1519/BAV199.spice.txt -o sim/circuits/vendor/BAV199.spice.txt
tools/.venv/bin/python sim/circuits/top-guard/corners.py
tools/.venv/bin/python sim/circuits/top-guard/prove.py
```

The circuit harness uses the libngspice 45.2 wrapper in [spice.py](../spice.py). A full run writes
[results.json](results.json) and saves each deck in [decks](decks/). The saved decks use includes relative to
that directory. The report explains the device limits, the modeled boundary conditions and the checks that
depend on circuit analysis. [Report](REPORT.md)
