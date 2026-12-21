### Mean CER / WER (%) and time (s) by variant

| variant | CER % | WER % | t_pre_s | t_ocr_s |
|---|---|---|---|---|
| v1 | 1.72 | 3.66 | 0.10 | 2.13 |
| v1-clahe | 1.47 | 2.83 | 0.10 | 2.26 |

### Mean CER (%) by angle_deg

| variant | 0 | 10 | 20 |
|---|---|---|---|
| v1 | 1.0 | 1.8 | 2.3 |
| v1-clahe | 0.5 | 0.9 | 2.9 |

### Mean CER (%) by light

| variant | L0 | L1 | L2 |
|---|---|---|---|
| v1 | 0.7 | 2.0 | 2.1 |
| v1-clahe | 0.3 | 2.4 | 1.4 |

### Mean CER (%) by columns

| variant | 1 | 2 | 3 |
|---|---|---|---|
| v1 | 2.3 | 1.0 | 1.1 |
| v1-clahe | 2.2 | 0.5 | 0.4 |

### Mean CER (%) by font_pt

| variant | 10 | 12 | 14 |
|---|---|---|---|
| v1 | 2.7 | 1.4 | 2.0 |
| v1-clahe | 1.6 | 1.2 | 1.8 |

### Reading order correct (% of paragraphs), multi-column pages

| variant | 2 | 3 |
|---|---|---|
| v1 | 100.0 | 99.0 |
| v1-clahe | 100.0 | 100.0 |

### CER with and without diacritics (%)

| variant | CER | CER without diacritics | diacritic part |
|---|---|---|---|
| v1 | 1.7 | 1.3 | 0.4 |
| v1-clahe | 1.5 | 1.2 | 0.3 |

### Targets: clean <= 3 % (en) / 5 % (vi), skewed + uneven <= 10 %

| variant | clean page (L0, 0 deg) | skewed + uneven light |
|---|---|---|
| v1 | 2.3 | 2.7 |
| v1-clahe | 0.6 | 2.6 |

Page found in 70/71 images (v1)

Page not found: vi/vi_p04_L0_A10.jpg
