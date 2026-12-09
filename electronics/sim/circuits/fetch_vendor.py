#!/usr/bin/env python3
"""Fetch the vendor models these simulations run, unchanged, into vendor/ (git-ignored), and check their SHA-256.

TI's PSpice models (unencrypted):
  LM5050-1  SNVM010 (nested LM5050_PSPICE.zip, Library/LM5050-1.LIB, and TI's example FET SUM40N15-38 in
            Example/lm5050_Example.lib, the FET of the datasheet's Fig. 18-20)  https://www.ti.com/lit/zip/SNVM010
  LM2903B   SLCJ011 (lm2903b.lib)                                         https://www.ti.com/lit/zip/SLCJ011
  UCC27517  SLUM491 (UCC27517_TRANS.LIB)                                  https://www.ti.com/lit/zip/SLUM491
  TPS2490   SLIM246 (tps2490.lib; line 135 reads 'PARAMS: PARAMS:', a TI typo that ngspice rejects; vendor/tps2490_fixed.lib
            drops the second token and changes nothing else)          https://www.ti.com/lit/zip/SLIM246
            vendor/tps2490_pwl.lib, which Sim 7 runs, also writes TI's four TABLE sources as B-source pwl() with the
            same points (tables_to_pwl: ngspice rounds TABLE corners, PSpice does not). LM5050-1_pwl.LIB and
            UCC27517_TRANS_pwl.LIB do the same for those models' three and four tables; lm2903b.lib has none.
Infineon OptiMOS 5 100 V library (IPT015N10N5, the 100 V 1.5 mohm TOLL part the board used before the HYG015N10NS1TA):
  https://www.infineon.com/assets/row/public/documents/24/50/infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip
  The same archive's OptiMOS5_LinearFET_1st_gen_100V.lib (version 22072020) holds IPB017N10N5LF, the precharge
  transistor Q_PCH, with its thermal network (Sim 7).
ngspice XSPICE code models, which libngspice0 (KiCad's) ships without; the same version's Ubuntu ngspice .deb, unpacked
locally with apt-get download + dpkg-deb -x (no install, no root).
"""
import hashlib, io, json, re, subprocess, sys, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = HERE / 'vendor'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64)'}
FILES = {  # name in vendor/: (url, member path in the zip, nested zip member or None, sha256)
    'LM5050-1.LIB': ('https://www.ti.com/lit/zip/SNVM010', 'LM5050_PSPICE.zip', 'LM5050_Pspice_20110526/Library/LM5050-1.LIB',
                     '3b1282f19a01c53a46e9089e2129d012398273e95a710b2a3858d13f106b54af'),
    'lm5050_Example.lib': ('https://www.ti.com/lit/zip/SNVM010', 'LM5050_PSPICE.zip',
                           'LM5050_Pspice_20110526/Example/lm5050_Example.lib',
                           'c4c56be2340d018a6d5cb2939bd51c961806a53622411ac78c6f73da3193a5fb'),
    'lm2903b.lib': ('https://www.ti.com/lit/zip/SLCJ011', 'lm2903b.lib', None,
                    '2b679067d9b67ab593bc1005e7acee49cfebfc601acd403da0443084257e030c'),
    'UCC27517_TRANS.LIB': ('https://www.ti.com/lit/zip/SLUM491', 'UCC27517_TRANS.LIB', None,
                           'de6eb16646d140c62b3db8cab45611da6c45cf85c96d5f93da5069eacee6a827'),
    'tps2490.lib': ('https://www.ti.com/lit/zip/SLIM246', 'SLIM246A/TPS2490_PSPICE_TRANS/tps2490.lib', None,
                    '61d73f014a8b0342bd6e04a1e5bc4f67cd68f9c81858793f5e9a62501d8b67c5'),
    'OptiMOS5_LinearFET_1st_gen_100V.lib': ('https://www.infineon.com/assets/row/public/documents/24/50/'
                                            'infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip',
                                            'OptiMOS5/OptiMOS5_LinearFET_1st_gen_100V.lib', None,
                                            'cc342afe0645b49d446004ef6b2b010754ca44ddec80e534494a7682945da440'),
    'OptiMOS5_100V_Spice.lib': ('https://www.infineon.com/assets/row/public/documents/24/50/'
                                'infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip',
                                'OptiMOS5/OptiMOS5_100V_Spice.lib', None,
                                '1fd66eb6ea7385f2834c987f6d114ae357dac0cc9140bd988530f42820b9e32a'),
}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


NUM = r'[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?[a-z]*'


def tables_to_pwl(lines, expect):
    """Rewrite PSpice TABLE controlled sources as ngspice B sources with the same points.

    PSpice's E/G TABLE interpolates linearly between the points and holds the end values outside them. ngspice's own
    TABLE does neither: it rounds each corner over a wide span. In TI's TPS2490 model the gate amplifier's table ends
    at (1 mV, +22 uA), and ngspice returned -4.2 mA there, so the gate sank current at every sense voltage (tested
    2026-12-08, Sim 7). The B source pwl() is exact between points but extrapolates, so its input is clamped to the
    table's first and last x. The points are read as a list of numbers taken in pairs, so both TI spellings parse:
    '(0 0) (3.5 0)' (LM5050-1) and '(0,0)(4.5,48m)' (UCC27517, whose G_U3_G1 also lacks one '(' before 6,58m).
    Every number is TI's; only the syntax changes. expect is the number of TABLE sources in the file."""
    out, i, n = [], 0, 0
    while i < len(lines):
        m = re.match(r'^([EG])(\S*)\s+(\S+)\s+(\S+)\s+TABLE\s*\{(.*)\}\s*=?\s*(.*)$', lines[i], re.I)
        if not m:
            out.append(lines[i]); i += 1; continue
        kind, name, a, b, expr, rest = m.groups()
        body = [rest]
        while i + 1 < len(lines) and lines[i + 1].startswith('+'):
            i += 1; body.append(lines[i][1:])
        nums = re.findall(NUM, ' '.join(body).replace(',', ' '), re.I)
        assert len(nums) >= 4 and len(nums) % 2 == 0, lines[i]
        pts = list(zip(nums[0::2], nums[1::2]))
        flat = ', '.join(f'{x},{y}' for x, y in pts)
        q = 'V' if kind.upper() == 'E' else 'I'
        out.append(f'B{kind}{name} {a} {b} {q} = pwl(min(max({expr}, {pts[0][0]}), {pts[-1][0]}), {flat})')
        i += 1; n += 1
    assert n == expect, f'expected {expect} TABLE sources, found {n}'
    return out


PWL = {'LM5050-1.LIB': ('LM5050-1_pwl.LIB', 3), 'UCC27517_TRANS.LIB': ('UCC27517_TRANS_pwl.LIB', 4)}  # lm2903b.lib: none


def main():
    V.mkdir(exist_ok=True)
    cache, manifest = {}, {}
    for name, (url, member, nested, sha) in FILES.items():
        dst = V / name
        if not dst.exists():
            z = cache.get(url) or zipfile.ZipFile(io.BytesIO(get(url))); cache[url] = z
            data = z.read(member)
            if nested:
                data = zipfile.ZipFile(io.BytesIO(data)).read(nested)
            dst.write_bytes(data)
        h = hashlib.sha256(dst.read_bytes()).hexdigest(); manifest[name] = dict(url=url, sha256=h)
        if sha and h != sha:
            sys.exit(f'{name}: sha256 {h} differs from the one these results were made with ({sha})')
        print(f'{name:28s} {h}')
    src = (V / 'tps2490.lib').read_text(errors='replace').split('\n')
    fixed = [l.replace('PARAMS: PARAMS:', 'PARAMS:') for l in src]
    assert sum(a != b for a, b in zip(src, fixed)) == 1, 'expected exactly one PARAMS: PARAMS: line'
    (V / 'tps2490_fixed.lib').write_text('\n'.join(fixed))
    (V / 'tps2490_pwl.lib').write_text('\n'.join(tables_to_pwl(fixed, 4)))
    for name, (out, n) in PWL.items():
        (V / out).write_text('\n'.join(tables_to_pwl((V / name).read_text(errors='replace').split('\n'), n)))
    cm = V / 'ngspice-root/usr/lib/x86_64-linux-gnu/ngspice'
    if not (cm / 'analog.cm').exists():
        subprocess.run(['apt-get', 'download', 'ngspice'], cwd=V, check=True)
        deb = sorted(V.glob('ngspice_*.deb'))[-1]
        subprocess.run(['dpkg-deb', '-x', str(deb), str(V / 'ngspice-root')], check=True)
    print('code models:', ' '.join(p.name for p in sorted(cm.glob('*.cm'))))
    (HERE / 'inputs' / 'vendor-manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')


if __name__ == '__main__':
    main()
