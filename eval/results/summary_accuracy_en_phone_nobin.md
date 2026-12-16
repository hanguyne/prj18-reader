### Mean CER / WER (%) and time (s) by variant

| variant | CER % | WER % | t_pre_s | t_ocr_s |
|---|---|---|---|---|
| v1 | 29.84 | 50.94 | 0.08 | 1.85 |
| v1-binarize | 0.70 | 1.52 | 0.06 | 2.29 |
| v1-clahe | 4.10 | 6.54 | 0.08 | 1.94 |
| v1-clahe-binarize | 0.73 | 1.38 | 0.05 | 2.40 |

### Mean CER (%) by angle_deg

| variant | 0 | 10 | 20 |
|---|---|---|---|
| v1 | 40.3 | 28.9 | 21.2 |
| v1-binarize | 0.4 | 1.3 | 0.4 |
| v1-clahe | 2.8 | 4.1 | 5.3 |
| v1-clahe-binarize | 0.1 | 1.1 | 1.0 |

### Mean CER (%) by light

| variant | L0 | L1 | L2 |
|---|---|---|---|
| v1 | 19.0 | 38.1 | 32.6 |
| v1-binarize | 0.1 | 0.1 | 2.0 |
| v1-clahe | 3.5 | 4.8 | 4.1 |
| v1-clahe-binarize | 0.1 | 0.0 | 2.1 |

### Mean CER (%) by columns

| variant | 1 | 2 | 3 |
|---|---|---|---|
| v1 | 22.8 | 41.4 | 24.1 |
| v1-binarize | 1.0 | 0.3 | 0.1 |
| v1-clahe | 4.0 | 4.2 | 3.9 |
| v1-clahe-binarize | 1.2 | 0.1 | 0.1 |

### Mean CER (%) by font_pt

| variant | 10 | 12 | 14 |
|---|---|---|---|
| v1 | 22.1 | 33.5 | 34.5 |
| v1-binarize | 1.3 | 0.3 | 0.5 |
| v1-clahe | 2.7 | 5.0 | 4.6 |
| v1-clahe-binarize | 1.1 | 0.2 | 1.1 |

### Targets: clean <= 3 % (en) / 5 % (vi), skewed + uneven <= 10 %

| variant | clean page (L0, 0 deg) | skewed + uneven light |
|---|---|---|
| v1 | 39.1 | 32.8 |
| v1-binarize | 0.1 | 1.2 |
| v1-clahe | 2.7 | 5.2 |
| v1-clahe-binarize | 0.1 | 1.5 |

Page found in 32/32 images (v1)
