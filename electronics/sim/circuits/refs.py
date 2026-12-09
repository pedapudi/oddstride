"""Primary sources for every input and validation reference in electronics/sim/circuits.

Each entry: document (maker, number, revision, date), URL, and the SHA-256 of the copy that was read. cite(key, where)
gives the string used in the `source` column of the inputs tables; REPORT.md lists the same documents as references.
Vendor model files are listed with their hashes in inputs/vendor-manifest.json (fetch_vendor.py checks them).
"""

REFS = {
    'HYG': ('Huayi (HUAYI / hymexa) HYG015N10NS1TA datasheet V1.0',
            'https://datasheet.lcsc.com/datasheet/pdf/70adae2f0aecbb595bf9bb7d68a56173.pdf',
            'e77f27e63adbb30070e6f6ea49a49e2627d6f5eaf2523aaebb4aee1d01f35dcf'),
    'IPT': ('Infineon IPT015N10N5 datasheet Rev. 2.4, 2023-05-04',
            'https://www.infineon.com/part/IPT015N10N5',
            '2f4a45447ae543c9202acbf012dd3859d784d8ae64348617bdc63eeadc142e3c'),
    'IFXLIB': ('Infineon OptiMOS 100 V N-channel SPICE models, OptiMOS5_100V_Spice.lib (model IPT015N10N5_L1)',
               'https://www.infineon.com/assets/row/public/documents/24/50/'
               'infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip',
               '1fd66eb6ea7385f2834c987f6d114ae357dac0cc9140bd988530f42820b9e32a'),
    'LM5050': ('TI LM5050-1 datasheet SNVS629F, rev. F, December 2019',
               'https://www.ti.com/lit/ds/symlink/lm5050-1.pdf',
               '00307f8047d1baa2290b43fc2ceadfd64dc069efc5a664d777c40b7270769447'),
    'LM5050LIB': ('TI LM5050-1 PSpice model SNVM010, LM5050-1.LIB (and Example/lm5050_Example.lib)',
                  'https://www.ti.com/lit/zip/SNVM010',
                  '3b1282f19a01c53a46e9089e2129d012398273e95a710b2a3858d13f106b54af'),
    'TPS4811': ('TI TPS4811-Q1 datasheet SLUSEE5E, rev. E, April 2026',
                'https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf',
                '3cfe41fef1407b85abaaee1e27a95ac3cf2cb1bdf218209b8578a835c4c9497f'),
    'UCC': ('TI UCC27517 datasheet SLUSAY4D, rev. D, December 2014',
            'https://www.ti.com/lit/ds/symlink/ucc27517.pdf',
            '6b7b8c088746010dfbce36367a03de3e971a91bd6fb705adad0c6258d44bf90c'),
    'UCCLIB': ('TI UCC27517 PSpice transient model SLUM491, UCC27517_TRANS.LIB',
               'https://www.ti.com/lit/zip/SLUM491',
               'de6eb16646d140c62b3db8cab45611da6c45cf85c96d5f93da5069eacee6a827'),
    'LM2903B': ('TI LM2903B datasheet SLCS005AH, rev. AH, April 2025',
                'https://www.ti.com/lit/ds/symlink/lm2903b.pdf',
                '74258554e577e5163ac52d2359c3c6c1e4458033fc74be9411005438fc82c5ba'),
    'LM2903BLIB': ('TI LM2903B PSpice model SLCJ011, lm2903b.lib',
                   'https://www.ti.com/lit/zip/SLCJ011',
                   '2b679067d9b67ab593bc1005e7acee49cfebfc601acd403da0443084257e030c'),
    'TPS2490': ('TI TPS2490 datasheet SLVS503F, rev. F, February 2020',
                'https://www.ti.com/lit/ds/symlink/tps2490.pdf',
                'ab762534fb26006d17b1949afdc6ae1269cef9391a20399f7121013da1333f59'),
    'TPS2490LIB': ('TI TPS2490 PSpice transient model SLIM246, tps2490.lib',
                   'https://www.ti.com/lit/zip/SLIM246',
                   '61d73f014a8b0342bd6e04a1e5bc4f67cd68f9c81858793f5e9a62501d8b67c5'),
    'IPB017': ('Infineon IPB017N10N5LF datasheet Rev. 2.3, 2022-09-09',
               'https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf',
               '08dc0bc383e45b96d2dbeb17604e668f302b28a69fbd989dc70c3d550b8d99e5'),
    'IFXLF': ('Infineon OptiMOS 100 V N-channel SPICE models, OptiMOS5_LinearFET_1st_gen_100V.lib, version 22072020 '
              '(model IPB017N10N5LF, level 3 with thermal nodes)',
              'https://www.infineon.com/assets/row/public/documents/24/50/'
              'infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip',
              'cc342afe0645b49d446004ef6b2b010754ca44ddec80e534494a7682945da440'),
    'PAC': ('Vishay Draloric PAC.. Series datasheet, document 28731, revision 14-Mar-17',
            'https://xonstorage.z8.web.core.windows.net/pdf/vishay_pac500005601fac000_xondec20_20_link.pdf',
            '7b1eb7fabefdd5c33aab4be6b033773fa8e66d898b957e31b05bf47a3d8a1a7f'),
    'MBRB_BC': ('Shandong Baocheng MBRB30100CT-MBRB30200CT datasheet (the fitted maker, LCSC C3874016), 4 pp., undated',
                'https://datasheet.lcsc.com/datasheet/pdf/f536c8bfadfff1fca0f870cf94ab0dd0.pdf',
                'fe223fc2989c1868ca48d68ac3dd938fe7f7493298020db74c9b88e4295f4795'),
    'MBRB_KEC': ('MBR30150CT/MBRF30150CT/MBRB30150CT technical data, Revision No. 0, 2015-03-05 (a second maker; '
                 'gives the only capacitance figure found for this part number)',
                 'https://www.qdatasheet.com/pdf-view/MBR30150CT-FS.pdf',
                 '6d93518c36f1d9bb49819abb98e0d06ad7c2bc5ed97b279ec4cdaed4f314af19'),
    'VISHAY_D2PAK': ('Vishay IRF540S/SiHF540S (D2PAK, TO-263) datasheet, S20-0683-Rev. E, 07-Sep-2020, document 91022',
                     'https://www.vishay.com/docs/91022/sihf540s.pdf',
                     'd03fa59ad954e6b13c40072c89faec5f2dcef43f791fe8610da3a3fe4ab847e5'),
    'POZAR': ('D. M. Pozar, Microwave Engineering, 4th ed., Wiley 2012, section 3.8, eq. 3.197 (microstrip Z0)', '', ''),
    'RUEHLI': ('A. E. Ruehli, "Inductance calculations in a complex integrated circuit environment", IBM J. Res. Dev. '
               '16(5), 470-481, 1972', '', ''),
    'PAUL': ('C. R. Paul, Inductance: Loop and Partial, Wiley-IEEE Press 2010', '', ''),
    'GROVER': ('F. W. Grover, Inductance Calculations, Dover 2004 (1946), square of round wire', '', ''),
    'BQ76920': ('TI BQ769x0 (bq76920/30/40) battery monitor datasheet SLUSBK2I, rev. I, March 2022: Electrical '
                'Characteristics, UVDELAY options 1, 4, 8 and 16 s (0.7 s minimum)',
                'https://www.ti.com/lit/ds/symlink/bq76920.pdf',
                '0bcf18b1f0baa6fd22e200365795006a28a656c29d37ca054cd8ef2f4586a12b'),
    'NETLIST': ('Ours: electronics/pdn/netlist.csv and parts.csv (board netlist and fitted values), this commit', '', ''),
    'SIMPY': ('Ours: electronics/pdn/sim.py (board-level SPICE checks)', '', ''),
    'BRAKE': ('Ours: electronics/layout/pdn/brake_edge.py and tools/out/pdn/brake-edge.json (decision P55)', '', ''),
    'DEC': ('Ours: electronics/pdn/DECISIONS.md', '', ''),
    'SOFT': ('Ours: electronics/pdn/soft_power.py and soft_power_round2.py (precharge current, timer and SOA bounds)', '', ''),
    'RIPPLE': ('Ours: electronics/pdn/distributed_ripple.py (rail capacitance BOARD_NOMINAL)', '', ''),
}


def cite(key, where=''):
    doc, url, _ = REFS[key]
    return f"{doc}{', ' + where if where else ''}{'; ' + url if url else ''}"
