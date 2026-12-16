"""
summarize.py - turn an accuracy CSV into the tables of the report.

    python eval/summarize.py eval/results/accuracy_en_phone.csv

Prints the tables and saves them as Markdown next to the CSV
(summary_<name>.md), ready to copy into the report.
"""
import sys
from pathlib import Path

import pandas as pd


def md(df, fmt="{:.1f}"):
    """DataFrame -> Markdown table (no extra package needed)."""
    df = df.reset_index()
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        cells = [fmt.format(v) if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def summarize(csv_path):
    csv_path = Path(csv_path)
    d = pd.read_csv(csv_path)
    d["cer_pct"], d["wer_pct"] = 100 * d.cer, 100 * d.wer
    order = list(dict.fromkeys(d.variant))           # keep the order of --variants
    out = []

    def add(title, table, fmt="{:.1f}"):
        table = table.reindex(order) if table.index.name == "variant" else table
        out.append(f"### {title}\n\n{md(table, fmt)}\n")

    add("Mean CER / WER (%) and time (s) by variant",
        d.groupby("variant")[["cer_pct", "wer_pct", "t_pre_s", "t_ocr_s"]].mean()
         .rename(columns={"cer_pct": "CER %", "wer_pct": "WER %"}), "{:.2f}")
    for col in ("angle_deg", "light", "led", "columns", "font_pt"):
        if col in d and d[col].notna().any() and d[col].astype(str).str.len().gt(0).any():
            add(f"Mean CER (%) by {col}", d.pivot_table(index="variant", columns=col,
                                                       values="cer_pct", aggfunc="mean"))

    # reading order on multi-column pages (target >= 90 %)
    if "order" in d and pd.to_numeric(d.order, errors="coerce").notna().any():
        d["order_pct"] = 100 * pd.to_numeric(d.order, errors="coerce")
        add("Reading order correct (% of paragraphs), multi-column pages",
            d[d.order_pct.notna()].pivot_table(index="variant", columns="columns",
                                               values="order_pct", aggfunc="mean"))
    # how much of the error is only about accents / tone marks?
    if "cer_nodia" in d and d.cer_nodia.notna().any():
        d["nodia_pct"] = 100 * d.cer_nodia
        t = d.groupby("variant")[["cer_pct", "nodia_pct"]].mean()
        t["diacritic part"] = t.cer_pct - t.nodia_pct
        add("CER with and without diacritics (%)",
            t.rename(columns={"cer_pct": "CER", "nodia_pct": "CER without diacritics"}))

    # targets of the project (roadmap, part 0)
    if "light" in d and d.light.notna().any():
        clean = d[(d.light == "L0") & (d.angle_deg == 0)]
        hard = d[(d.angle_deg >= 10) & (d.light != "L0")]
        t = pd.DataFrame({"clean page (L0, 0 deg)": clean.groupby("variant").cer_pct.mean(),
                          "skewed + uneven light": hard.groupby("variant").cer_pct.mean()})
        t.index.name = "variant"
        add("Targets: clean <= 3 % (en) / 5 % (vi), skewed + uneven <= 10 %", t)

    found = d[d.variant.str.startswith("v1")]
    if len(found) and found.page_found.notna().any():
        f1 = found[found.variant == found.variant.iloc[0]]
        n_ok = int(f1.page_found.astype(str).str.lower().eq("true").sum())
        out.append(f"Page found in {n_ok}/{len(f1)} images ({f1.variant.iloc[0]})\n")
        miss = f1[~f1.page_found.astype(str).str.lower().eq("true")].image.tolist()
        if miss:
            out.append("Page not found: " + ", ".join(miss) + "\n")

    text = "\n".join(out)
    print(text)
    md_path = csv_path.with_name(f"summary_{csv_path.stem}.md")
    md_path.write_text(text, encoding="utf-8")
    print(f"-> {md_path}")


if __name__ == "__main__":
    summarize(sys.argv[1])
