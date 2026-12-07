"""Parts the owner solders by hand (2026-12-07).

JLC charges a loading fee for every Extended part type in an order, so through-hole parts with few joints are left to
the owner. Each board lists them in HAND-FIT.md, in a table whose first cell is the reference in backticks. They carry
populate 0 in parts.csv, so fab.py's JLC BOM and placement leave them out; they are still on every assembled board,
so the electrical checks count them as fitted."""
import os, re


def listed(board_dir):
    path = os.path.join(board_dir, 'HAND-FIT.md')
    if not os.path.exists(path): return set()
    return set(re.findall(r'^\| `([A-Z0-9_]+)`', open(path).read(), re.M))


def fitted(part, hand):
    """On the assembled board: fitted by JLC, or by the owner from HAND-FIT.md."""
    return part['populate'] == '1' or part['ref'] in hand
