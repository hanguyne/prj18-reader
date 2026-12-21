### Mean CER / WER (%) and time (s) by variant

| variant | CER % | WER % | t_pre_s | t_ocr_s |
|---|---|---|---|---|
| v1 | 0.18 | 0.58 | 0.11 | 2.36 |
| v1-clahe | 0.09 | 0.37 | 0.11 | 2.51 |

### Mean CER (%) by angle_deg

| variant | 0 | 10 | 20 |
|---|---|---|---|
| v1 | 0.4 | 0.1 | 0.1 |
| v1-clahe | 0.1 | 0.1 | 0.1 |

### Mean CER (%) by light

| variant | L0 | L1 | L2 |
|---|---|---|---|
| v1 | 0.1 | 0.1 | 0.4 |
| v1-clahe | 0.1 | 0.1 | 0.1 |

### Mean CER (%) by columns

| variant | 1 | 2 | 3 |
|---|---|---|---|
| v1 | 0.1 | 0.2 | 0.2 |
| v1-clahe | 0.1 | 0.1 | 0.1 |

### Mean CER (%) by font_pt

| variant | 10 | 12 | 14 |
|---|---|---|---|
| v1 | 0.1 | 0.3 | 0.2 |
| v1-clahe | 0.1 | 0.1 | 0.0 |

### Reading order correct (% of paragraphs), multi-column pages

| variant | 2 | 3 |
|---|---|---|
| v1 | 100.0 | 97.0 |
| v1-clahe | 100.0 | 100.0 |

### CER with and without diacritics (%)

| variant | CER | CER without diacritics | diacritic part |
|---|---|---|---|
| v1 | 0.2 | 0.2 | 0.0 |
| v1-clahe | 0.1 | 0.1 | 0.0 |

### Targets: clean <= 3 % (en) / 5 % (vi), skewed + uneven <= 10 %

| variant | clean page (L0, 0 deg) | skewed + uneven light |
|---|---|---|
| v1 | 0.1 | 0.1 |
| v1-clahe | 0.1 | 0.1 |

Page found in 32/32 images (v1)
