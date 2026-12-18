"""
progress.py - read docs/cong-viec-con-lai.md, count the ticked boxes and show where the team is.

    python tools/progress.py            # print the summary and refresh the table in the file
    python tools/progress.py --dry      # only print, do not touch the file

A task ("Việc N") is DONE only when every box "N.k" under it is ticked.
Tick a box by changing "- [ ]" to "- [x]" in the file.
The table between <!-- PROGRESS:START --> and <!-- PROGRESS:END --> is rewritten by this script:
do not edit it by hand.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "cong-viec-con-lai.md"
START, END = "<!-- PROGRESS:START -->", "<!-- PROGRESS:END -->"
HEAD = re.compile(r"^## Việc (\d+)\. (.+)$")
BOX = re.compile(r"^- \[( |x|X)\] \*\*(\d+)\.(\d+)\*\* (.+)$")


def parse(text):
    tasks, cur = {}, None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = int(m[1])
            tasks[cur] = {"title": m[2].strip(), "items": []}
            continue
        m = BOX.match(line)
        if m and cur is not None and int(m[2]) == cur:
            tasks[cur]["items"].append((f"{cur}.{m[3]}", m[1] in "xX", m[4].strip()))
    return tasks


def status(items):
    done = sum(1 for _, ok, _ in items if ok)
    if items and done == len(items):
        return "✅ Xong"
    return "🔶 Đang làm" if done else "⬜ Chưa"


def render(tasks):
    lines = ["| Việc | Tên | Ô đã tick | Trạng thái |", "|---|---|---|---|"]
    req_done = req_total = 0
    for n, t in tasks.items():
        items = t["items"]
        done = sum(1 for _, ok, _ in items if ok)
        optional = "tuỳ chọn" in t["title"].lower()
        if not optional:
            req_done, req_total = req_done + done, req_total + len(items)
        lines.append(f"| {n} | {t['title']} | {done}/{len(items)} | {status(items)} |")
    pct = 100 * req_done // req_total if req_total else 0
    lines += ["", f"**Tổng (không tính việc tuỳ chọn): {req_done}/{req_total} ô = {pct}%**", ""]
    started = [(n, t) for n, t in tasks.items() if status(t["items"]) == "🔶 Đang làm"]
    lines.append("**Vị trí hiện tại:**")
    if not started:
        lines.append("- Chưa việc nào đang làm dở.")
    for n, t in started:
        nxt = next((i for i in t["items"] if not i[1]), None)
        short = nxt[2].replace("**", "").replace("`", "")
        short = short if len(short) <= 90 else short[:87].rstrip() + "..."
        lines.append(f"- Việc {n} ({t['title'].replace('`', '')}): ô tiếp theo là **{nxt[0]}** – {short}")
    fresh = next((n for n, t in tasks.items()
                  if status(t["items"]) == "⬜ Chưa" and "tuỳ chọn" not in t["title"].lower()), None)
    if fresh is not None:
        lines.append(f"- Việc chưa bắt đầu đầu tiên: **Việc {fresh}** ({tasks[fresh]['title']})")
    return "\n".join(lines)


def main():
    text = DOC.read_text(encoding="utf-8")
    block = render(parse(text))
    print(block)
    if "--dry" in sys.argv or START not in text or END not in text:
        return
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    DOC.write_text(f"{head}{START}\n{block}\n{END}{tail}", encoding="utf-8")
    print("\n(đã cập nhật bảng trong", DOC.relative_to(ROOT), ")")


if __name__ == "__main__":
    main()
