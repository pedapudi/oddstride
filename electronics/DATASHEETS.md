# Datasheet sources

This table lists the vendor documents that the electronics notes, reviews and
audits cite as local files. Agents read datasheets from local copies, and those
copies live in work folders outside git, so a citation such as
`ds/iso1042.pdf#page=41` cannot be followed from the repository alone. Each row
gives the vendor source, an Internet Archive snapshot where one exists, and the
SHA-256 of the copy that was read, so a reader can fetch the document and
confirm it is the same revision.

The PDFs themselves are not committed. This repository is public, and the
vendors (TI, Infineon, Amass, Espressif, Seeed and others) do not license their
datasheets for redistribution. Vendors replace documents under the same URL, so
the revision column and the hash identify which version an audit used; the
archived copy is the fallback when a vendor link moves.

Collected 2026-12-11 from the citations in tracked files. Revision is the TI
literature number or the revision printed on the first two pages, where the
retained copy shows one. "Not retained" means the cited copy no longer exists;
its revision is unknown, and the current vendor revision may differ from the one
the citing review read. A vendor URL taken from a part number pattern (TI
`symlink`, LCSC product page) is marked as the source but was not opened.

## Parts on the current boards

Parts in the logic, pdn, pdn2 or breakout6 BOMs, plus the hand-fitted XT30 and
JST GH connectors.

| Document | Revision | Source | Archived copy | Copy read (not in git): date, SHA-256 | Cited in |
|---|---|---|---|---|---|
| Amass XT30PW-M connector specification (`xt30pw-m`; figures transcribed in [XT30.md](XT30.md)) | — | [LCSC page](https://www.lcsc.com/product-detail/C431092.html) | none found | 2026-12-05, `db3ebbe3384b13e0…` | [PIN-AUDIT-logic.csv](reviews/readiness/PIN-AUDIT-logic.csv), [XT30PW-M30.G.Y.csv](reviews/readiness/pins/XT30PW-M30.G.Y.csv) |
| JST GH connector catalogue (`jst-gh`) | — | [vendor](https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf) | [Wayback](https://web.archive.org/web/20260519125218/https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf) | 2026-12-04, `3668db675930dace…` | [SM03B-GHS-TB_LF__SN_.csv](reviews/readiness/pins/SM03B-GHS-TB_LF__SN_.csv), [SM04B-GHS-TB_LF__SN_.csv](reviews/readiness/pins/SM04B-GHS-TB_LF__SN_.csv), [SM05B-GHS-TB_LF__SN_.csv](reviews/readiness/pins/SM05B-GHS-TB_LF__SN_.csv) |
| TI LM2903B comparator (`lm2903b`) | SLCS005AH, revised April 2025 | [vendor](https://www.ti.com/lit/ds/symlink/lm2903b.pdf) | [Wayback](https://web.archive.org/web/20261202130705/https://www.ti.com/lit/ds/symlink/lm2903b.pdf) | 2026-12-05, `2dd0d4fd07490932…` | [report-4.md](layout/pdn/report-4.md), [report-noiso.md](layout/pdn2/report-noiso.md), [CHANGES.md](pdn2/CHANGES.md) +6 |
| TI LM5146 buck controller (`lm5146`) | SNVSBV0A, revised June 2021 | [vendor](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) | [Wayback](https://web.archive.org/web/20240712100307/https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) | 2026-12-05, `cff88d58fb2236c2…` | [parts-availability.md](layout/pdn2/parts-availability.md), [review-isolation-neon.md](layout/reviews/review-isolation-neon.md), [SUPPLY-2026-12-10.md](reviews/readiness/SUPPLY-2026-12-10.md) +3 |
| TI LM5146-Q1 buck controller (`lm5146-q1`) | SNVSB32B, revised June 2021 | [vendor](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) | [Wayback](https://web.archive.org/web/20240712100307/https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) | 2026-12-05, `12f8be37350023c3…` | [AUDIT.md](layout/logic/availability-dec05/AUDIT.md), [NOTES.md](layout/pdn2/NOTES.md), [parts-availability.md](layout/pdn2/parts-availability.md) +5 |
| TI TLV1117LV LDO regulator (`tlv1117lv`) | — | [vendor](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf) | [Wayback](https://web.archive.org/web/20261023063905/https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf) | not retained | [AUDIT.md](layout/logic/availability-dec05/AUDIT.md), [CONTACTS-2026-12-10.md](logic/CONTACTS-2026-12-10.md), [placement_notes.md](logic/placement_notes.md) +4 |
| TI TPS2490 hot-swap controller (`tps2490`) | SLVS503F, revised February 2020 | [vendor](https://www.ti.com/lit/ds/symlink/tps2490.pdf) | [Wayback](https://web.archive.org/web/20250503041108/https://www.ti.com/lit/ds/symlink/tps2490.pdf) | 2026-12-05, `ab762534fb26006d…` | [NOTES.md](layout/pdn/NOTES.md), [report-4.md](layout/pdn/report-4.md), [TPS2490DGSR.csv](reviews/readiness/pins/TPS2490DGSR.csv) +3 |
| TI TPS25947 eFuse (`tps25947`) | SLVSFC9C, revised May 2026 | [vendor](https://www.ti.com/lit/ds/symlink/tps25947.pdf) | [Wayback](https://web.archive.org/web/20260921143831/https://www.ti.com/lit/ds/symlink/tps25947.pdf) | 2026-12-05, `8f96de3899030916…` | [NOTES.md](layout/logic/NOTES.md), [report-noiso.md](layout/pdn2/report-noiso.md), [CHANGES.md](logic/CHANGES.md) +6 |
| TI TPS25982 eFuse (`tps25982`) | SLVSEI3D, revised May 2026 | [vendor](https://www.ti.com/lit/ds/symlink/tps25982.pdf) | [Wayback](https://web.archive.org/web/20261210185609/https://www.ti.com/lit/ds/symlink/tps25982.pdf) | 2026-12-05, `655c21dbf6b91a3c…` | [report-noiso.md](layout/pdn2/report-noiso.md), [review-isolation-neon.md](layout/reviews/review-isolation-neon.md), [PROVENANCE.csv](reviews/readiness/pins/PROVENANCE.csv) +1 |
| WCH CH334R USB hub (LCSC C4154405) (`c4154405`) | — | [vendor](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2403131142_WCH-Jiangsu-Qin-Heng-CH334R_C4154405.pdf) | none found | not retained | [candidate-stock.json](layout/logic/availability-dec05/candidate-stock.json), [installed-stock.json](layout/logic/availability-dec05/installed-stock.json), [logic-codex.md](reviews/logic-codex.md) |

## Parts cited by earlier review rounds and studies

Most of these parts were candidates or belong to superseded board rounds
(`reviews/*-codex.md`, `*-neon.md`, `simplify-astra.md`). The reviews stay as
the record of what was checked at the time.

| Document | Revision | Source | Archived copy | Copy read (not in git): date, SHA-256 | Cited in |
|---|---|---|---|---|---|
| Chipanalog CA-IS302x isolated CAN transceiver, v1.02 (`ca-is302x`) | — | not recorded | none found | not retained | [pdn-codex.md](reviews/pdn-codex.md) |
| Codaca CSBX2212 power inductor (`csbx2212`) | — | [vendor](https://www.codaca.com/Private/pdf/CSBX2212.pdf) | [Wayback](https://web.archive.org/web/20240913054310/https://www.codaca.com/Private/pdf/CSBX2212.pdf) | 2026-12-05, `5680add4fe8919a1…` | [parts-availability.md](layout/pdn2/parts-availability.md), [thermal-parts.md](layout/pdn2/thermal-parts.md) |
| Coilcraft SER2900 inductor (`ser2900`) | — | [vendor](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf) | none found | 2026-12-05, `346c1a3574307a84…` | [candidate-stock.json](layout/logic/availability-dec05/candidate-stock.json), [NOTES.md](layout/pdn2/NOTES.md), [report-noiso.md](layout/pdn2/report-noiso.md) |
| Hi-Link HLK-B_S-2WR3 isolated DC-DC (LCSC C5365300) (`c5365300`) | — | [LCSC page](https://www.lcsc.com/product-detail/C5365300.html) | [Wayback](https://web.archive.org/web/20261121211001/https://www.lcsc.com/product-detail/C5365300.html) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Infineon IPT025N15NM6 MOSFET (`ipt025-datasheet`) | Revision 2.0 | [vendor](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt025n15nm6-datasheet-en.pdf) | none found | 2026-12-05, `fadbb40c35ef3d4c…` | [thermal.json](sim/scenarios/results/thermal.json), [thermal.py](sim/scenarios/thermal.py) |
| ISMARTWARE SW3526 USB PD controller, DS058 (`sw3526`) | — | not recorded | none found | not retained | [pdn-codex.md](reviews/pdn-codex.md) |
| JSCJ MMBT5551 transistor (`cj-mmbt5551`) | — | not recorded | none found | 2026-12-05, `c7f3241f56687ad0…` | [parts-availability.md](layout/pdn2/parts-availability.md) |
| LCSC C44479 part document (`c44479`) | — | [LCSC page](https://www.lcsc.com/product-detail/C44479.html) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| LCSC C492408 part document (`c492408`) | — | [LCSC page](https://www.lcsc.com/product-detail/C492408.html) | [Wayback](https://web.archive.org/web/20260116123024/https://www.lcsc.com/product-detail/C492408.html) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| LCSC C52917434 part document (`c52917434`) | — | [LCSC page](https://www.lcsc.com/product-detail/C52917434.html) | [Wayback](https://web.archive.org/web/20261127033334/https://www.lcsc.com/product-detail/C52917434.html) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| LCSC C70110 part document (`c70110`) | — | [LCSC page](https://www.lcsc.com/product-detail/C70110.html) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| LCSC C75176 part document (`c75176`) | — | [LCSC page](https://www.lcsc.com/product-detail/C75176.html) | [Wayback](https://web.archive.org/web/20260810012821/https://www.lcsc.com/product-detail/C75176.html) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| LCSC C97855 part document (`c97855`) | — | [LCSC page](https://www.lcsc.com/product-detail/C97855.html) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Microchip MCP2518FD CAN FD controller (`mcp2518fd`) | — | [vendor](https://ww1.microchip.com/downloads/en/DeviceDoc/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf) | [Wayback](https://web.archive.org/web/20261203014940/https://ww1.microchip.com/downloads/en/DeviceDoc/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Mornsun URF4812QB-150WHR3, current page (`urf4812-current`) | — | [vendor](https://www.mornsun-power.com/index/sitesearch/partlink/keyword/URF4812QB-150WHR3.html) | [Wayback](https://web.archive.org/web/20230811094428/https://www.mornsun-power.com/index/sitesearch/partlink/keyword/URF4812QB-150WHR3.html) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Mornsun URF48_QB-150W DC-DC module (`mornsun`) | — | [vendor](https://www.mornsun.cn/public/uploads/pdf/URF48_QB-150W%28F%29%28H%29R3%28A5%29%28A6%29.pdf) | none found | not retained | [pdn-codex.md](reviews/pdn-codex.md) |
| onsemi LP2950 LDO regulator (`lp2950`) | Rev. 35 | [vendor](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf) | [Wayback](https://web.archive.org/web/20261202185302/https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf) | 2026-12-05, `1fb1e2095f33b910…` | [review-pdn2-neon.md](layout/reviews/review-pdn2-neon.md) |
| RobStride RS02 CAN-FD manual (`rs02-canfd`) | — | [vendor](https://raw.githubusercontent.com/RobStride/Product_Information/main/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CANFD/RS02-CANFD/RS02CANFD%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6260826.pdf) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Seeed Studio XIAO ESP32C6 (`xiao-c6`) | — | not recorded | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Seeed Studio XIAO ESP32S3 (`xiao-s3`) | — | not recorded | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Seeed Studio XIAO STM32C5 (`xiao-stm32c5`) | — | [vendor](https://files.seeedstudio.com/wiki/XIAO_STM32C5/res/Seeed-Studio-XIAO-STM32C5-v1.0.pdf) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| SK12D07VG3 slide switch (LCSC C431547) (`c431547`) | — | [LCSC page](https://www.lcsc.com/product-detail/C431547.html) | [Wayback](https://web.archive.org/web/20260306233435/https://www.lcsc.com/product-detail/C431547.html) | not retained | [logic-codex.md](reviews/logic-codex.md), [pdn-codex.md](reviews/pdn-codex.md) |
| Sunlord GZ1608D601TF ferrite bead (`sunlord`) | — | [vendor](https://www.lcsc.com/datasheet/lcsc_datasheet_2310301640_Sunlord-GZ1608D601TF_C1015773.pdf) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |
| Sunlord MWSA power inductor series (`sunlord-mwsa`) | — | not recorded | none found | not retained | [pdn-codex.md](reviews/pdn-codex.md) |
| TI CSD19537Q3 MOSFET (`csd19537q3`) | SLPS549B, revised November 2022 | [vendor](https://www.ti.com/lit/ds/symlink/csd19537q3.pdf) | [Wayback](https://web.archive.org/web/20261005101313/https://www.ti.com/lit/ds/symlink/csd19537q3.pdf) | 2026-12-05, `d74d65b7815d46d6…` | [NOTES.md](layout/pdn/NOTES.md) |
| TI ISO1042 isolated CAN transceiver (`iso1042`) | — | [vendor](https://www.ti.com/lit/ds/symlink/iso1042.pdf) | [Wayback](https://web.archive.org/web/20240721201504/https://www.ti.com/lit/ds/symlink/iso1042.pdf) | not retained | [logic-codex.md](reviews/logic-codex.md), [logic-neon.md](reviews/logic-neon.md), [logic-round2-codex.md](reviews/logic-round2-codex.md) +1 |
| TI LM5069 hot-swap controller (`lm5069`) | — | [vendor](https://www.ti.com/lit/ds/symlink/lm5069.pdf) | [Wayback](https://web.archive.org/web/20261005180623/https://www.ti.com/lit/ds/symlink/lm5069.pdf) | not retained | [CAPABILITIES.md](CAPABILITIES.md), [logic-codex.md](reviews/logic-codex.md), [pdn-codex.md](reviews/pdn-codex.md) +1 |
| TI LM74700-Q1 ideal-diode controller (`lm74700-q1`) | — | [vendor](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf) | [Wayback](https://web.archive.org/web/20261118115146/https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf) | not retained | [pdn-neon.md](reviews/pdn-neon.md), [simplify-astra.md](reviews/simplify-astra.md) |
| TI LM76005 synchronous buck converter (`lm76005`) | — | [vendor](https://www.ti.com/lit/ds/symlink/lm76005.pdf) | [Wayback](https://web.archive.org/web/20250713134825/https://www.ti.com/lit/ds/symlink/lm76005.pdf) | not retained | [CAPABILITIES.md](CAPABILITIES.md), [logic-codex.md](reviews/logic-codex.md), [logic-neon.md](reviews/logic-neon.md) +3 |
| TI LMV331 comparator (`lmv331`) | SLCS136V, revised May 2025 | [vendor](https://www.ti.com/lit/ds/symlink/lmv331.pdf) | [Wayback](https://web.archive.org/web/20250109000334/https://www.ti.com/lit/ds/symlink/lmv331.pdf) | 2026-12-05, `6a63e3fae296ec24…` | [review-pdn2-neon.md](layout/reviews/review-pdn2-neon.md) |
| TI SN74LVC1G17 Schmitt-trigger buffer (`sn74lvc1g17`) | — | [vendor](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) | [Wayback](https://web.archive.org/web/20260623063217/https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) | not retained | [candidate-stock.json](layout/logic/availability-dec05/candidate-stock.json), [logic-round2-codex.md](reviews/logic-round2-codex.md) |
| TI TCA9517 I2C repeater (`tca9517`) | SCPS242D, revised July 2017 | [vendor](https://www.ti.com/lit/ds/symlink/tca9517.pdf) | [Wayback](https://web.archive.org/web/20261116010337/https://www.ti.com/lit/ds/symlink/tca9517.pdf) | 2026-12-05, `3affd28ba6c0ba3a…` | [NOTES.md](layout/pdn2/NOTES.md) |
| TI TPL5110 timer (`tpl5110`) | SNAS650A, revised September 2018 | [vendor](https://www.ti.com/lit/ds/symlink/tpl5110.pdf) | [Wayback](https://web.archive.org/web/20261111135357/https://www.ti.com/lit/ds/symlink/tpl5110.pdf) | 2026-12-05, `1f1b280beedd2447…` | [report-4.md](layout/pdn/report-4.md) |
| TI TPS2597 eFuse (`tps2597`) | SLVSGG5D, revised May 2025 | [vendor](https://www.ti.com/lit/ds/symlink/tps2597.pdf) | [Wayback](https://web.archive.org/web/20251027005816/https://www.ti.com/lit/ds/symlink/tps2597.pdf) | 2026-12-05, `7775b948396dd9fa…` | [report-noiso.md](layout/pdn2/report-noiso.md) |
| TI TPS25981 eFuse (`tps25981`) | SLVSGG6D, revised September 2026 | [vendor](https://www.ti.com/lit/ds/symlink/tps25981.pdf) | [Wayback](https://web.archive.org/web/20240520002134/https://www.ti.com/lit/ds/symlink/tps25981.pdf) | 2026-12-05, `8609249da4eb65da…` | [AUDIT.md](layout/logic/availability-dec05/AUDIT.md), [candidate-stock.json](layout/logic/availability-dec05/candidate-stock.json), [installed-stock.json](layout/logic/availability-dec05/installed-stock.json) +3 |
| TI TPS3701 window voltage supervisor (`tps3701`) | — | [vendor](https://www.ti.com/lit/ds/symlink/tps3701.pdf) | [Wayback](https://web.archive.org/web/20241016190128/https://www.ti.com/lit/ds/symlink/tps3701.pdf) | not retained | [CAPABILITIES.md](CAPABILITIES.md), [logic-codex.md](reviews/logic-codex.md), [pdn-neon.md](reviews/pdn-neon.md) +1 |
| TI TUSB320 USB Type-C configuration channel controller (`tusb320`) | — | [vendor](https://www.ti.com/lit/ds/symlink/tusb320.pdf) | [Wayback](https://web.archive.org/web/20261103235442/https://www.ti.com/lit/ds/symlink/tusb320.pdf) | not retained | [logic-codex.md](reviews/logic-codex.md) |
| TOGIALED TJ-S1615SW6TGLCRK-A5 bicolour LED (LCSC C273608) (`c273608`) | — | [vendor](https://www.lcsc.com/datasheet/lcsc_datasheet_1810181831_TOGIALED-TJ-S1615SW6TGLCRK-A5_C273608.pdf) | none found | not retained | [installed-stock.json](layout/logic/availability-dec05/installed-stock.json), [logic-codex.md](reviews/logic-codex.md), [pdn-codex.md](reviews/pdn-codex.md) |
| YXC YSX321SC 40 MHz crystal (LCSC C3294354) (`c3294354`) | — | [LCSC page](https://www.lcsc.com/product-detail/C3294354.html) | none found | not retained | [logic-codex.md](reviews/logic-codex.md) |

## Full hashes of the retained copies

```text
jst-gh  3668db675930dace9ea4ed5c10702ecd522d0de377e2ca6d9e531245fc0e12e7  110472  electronics/tools/.work/logic-group1/jst-gh.pdf
tps2597  7775b948396dd9fa8c527ac4f133555c4db5eb7857a456b9fea1da2087b9b033  2411495  electronics/tools/out/pdn2/sequence-work/tps2597.pdf
tps25982  655c21dbf6b91a3c98b7ab26cd3bf0020d3eb7d765f411c71030d22fa4b6bc1f  5000955  electronics/tools/out/pdn2/sequence-work/tps25982.pdf
lm5146  cff88d58fb2236c2c6b1aa701bfae9713b41a6a1dacd0c26bb24b0da74f85062  3446765  electronics/tools/out/pdn2/sequence-work/lm5146.pdf
tps25981  8609249da4eb65da1d5398a4cbd5bc3ace4ca1f1f0205e41fbf3873d8e3f8e91  5496432  electronics/tools/out/pdn2/sequence-work/tps25981.pdf
tps25947  8f96de389903091650d4f462dcfad3210071c3ae7093623a7978f34baf8a65b4  5316794  electronics/tools/out/pdn2/sequence-work/tps25947.pdf
lm2903b  2dd0d4fd07490932c5d0405f6e216a7d01358390e56563c5e9812c7280c02956  3290142  electronics/tools/out/pdn2/thermal-work/lm2903b.pdf
lp2950  1fb1e2095f33b910747830525a461cb5207c4ec81e7882c203c12f963170902a  1098820  electronics/tools/out/pdn2/bay-work/lp2950.pdf
ser2900  346c1a3574307a841079713b9b52e42d2946916bdb22943a41fa071ed0be9df2  200498  electronics/tools/out/pdn2/bay-work/ser2900.pdf
lmv331  6a63e3fae296ec245a285ad44dc10c129943ba66cd6a0e011e4b99e802040a55  2690098  electronics/tools/out/pdn2/bay-work/lmv331.pdf
xt30pw-m  db3ebbe3384b13e0b8d856a1d80261bb44a959c89a5d599e6523ba7868bc5523  3877059  electronics/tools/out/pdn2/ext-work/ds/xt30pw-m.pdf
tca9517  3affd28ba6c0ba3abf3bc58481efcd6518738b2d3d3547e1267508747b1681cd  722351  electronics/tools/out/pdn2/superseded/work/tca9517.pdf
csbx2212  5680add4fe8919a19421fbc654b88db7de72ce9e6e37fbb7f22e2c60889992f3  866697  electronics/tools/out/pdn2/superseded/work/csbx2212.pdf
tps2490  ab762534fb26006d17b1949afdc6ae1269cef9391a20399f7121013da1333f59  1700501  electronics/tools/out/pdn/.work/d91/tps2490.pdf
ipt025-datasheet  fadbb40c35ef3d4c85856a7e8f7720531f9e2fae5f104bc970cab7b80a1496a5  1194188  electronics/tools/out/pdn/.work/pisi-round3/ipt025-datasheet.pdf
csd19537q3  d74d65b7815d46d642a11c89834ee71245ae6d3541595df2b4fcfa21dfbd4903  979540  electronics/tools/out/pdn/.work/aux-feed/CSD19537Q3.pdf
tpl5110  1f1b280beedd244762edca079316e22ebd62f7f02cdbf0ce91ecee2820246f18  597864  electronics/tools/out/pdn/.work/hold-ripple/tpl5110.pdf
cj-mmbt5551  c7f3241f56687ad0169dd5e4f4157d39a32d968d95ca45f8936a5846d639c8e1  902029  electronics/tools/out/pdn2/availability/superseded/research/cj-mmbt5551.pdf
lm5146-q1  12f8be37350023c37cc8477719c5ba86e0c42cf129e8430018f7b357a766b2b5  3298443  electronics/tools/out/pdn2/availability/superseded/research/lm5146-q1.pdf
```
