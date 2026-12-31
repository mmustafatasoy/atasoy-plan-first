"""Compare paired totals as reported by a provider. No implicit token estimates."""
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

HEADER = "model,task,run,mode,total_tokens,success".split(",")
MODES = ("baseline", "planfirst")
MAX_BYTES = 4*1024*1024
MAX_ROWS = 20_000


def _two_places(value):
    # Match the offline panel's Number.toFixed(2), including exact ties.
    return float(Decimal.from_float(float(value)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))


def summarize(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Başlık / Header · " + ",".join(HEADER))
    pairs = defaultdict(dict)
    for n, row in enumerate(reader,1):
        if n>MAX_ROWS:
            raise ValueError("En fazla 20000 satır / Maximum 20000 rows.")
        if not row:
            continue
        if len(row)!=6:
            raise ValueError(f"Satır / Row {reader.line_num} · 6 sütun / columns")
        model, task, run, mode, total, success = (s.strip() for s in row)
        if (not all(v and len(v)<=100 and v.isprintable() for v in (model, task, run))
                or mode not in MODES or success not in ("0","1")
                or not (total.isascii() and total.isdecimal() and len(total)<=11 and int(total)>0)):
            raise ValueError(f"Geçersiz satır / Invalid row {reader.line_num}")
        pair = pairs[model,task,run]
        if mode in pair:
            raise ValueError(f"Tekrarlanan satır / Duplicate run {reader.line_num}")
        pair[mode] = (int(total),int(success))
    if not pairs or any(len(pair)!=2 for pair in pairs.values()):
        raise ValueError("Eksik koşu çifti / Missing baseline or planfirst.")
    groups = defaultdict(list)
    for (model,task,_),pair in pairs.items():
        groups[model,task].append(pair)
    if len(groups)>250:
        raise ValueError("En fazla 250 grup / Maximum 250 groups.")
    out = []
    for (model,task),items in sorted(groups.items()):
        entry = {"model":model,"task":task,"pairs":len(items)}
        for mode in MODES:
            values = [p[mode][0] for p in items]
            wins = sum(p[mode][1] for p in items)
            entry[mode] = {"wins":wins,"total":sum(values),"median":median(values),
                           "per_success":_two_places(sum(values)/wins) if wins else None}
        before,after = [entry[k]["median"] for k in MODES]
        entry["median_saving_pct"] = _two_places((before-after)*100/before)
        entry["regressions"] = sum(p["baseline"][1]>p["planfirst"][1] for p in items)
        out.append(entry)
    return out


def load_usage(path: Path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:
        raise ValueError("Yerel CSV gerekli / Select a local CSV ≤4 MiB.")
    try:
        with path.open(encoding="utf-8-sig",newline="") as stream:
            return summarize(stream)
    except csv.Error as exc:
        raise ValueError("CSV okunamadı / Malformed CSV.") from exc


def dashboard(output: Path, groups: list, *, demo=False):
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    blob = json.dumps(groups,ensure_ascii=True,allow_nan=False).replace("<",r"\u003c")
    page = template.replace("__DEMO__",json.dumps(demo)).replace("__GROUPS__",blob)
    with output.open("x",encoding="utf-8") as dest:
        dest.write(page)


def display(items, lang="tr"):
    lines = ["baseline → planfirst"]
    for group in items:
        a,b = group["baseline"],group["planfirst"]
        n=group["pairs"]
        text = (f"{group['model']} / {group['task']} · "
                f"{a['median']} → {b['median']} token · "
                f"{'azalma' if lang=='tr' else 'reduction'} {group['median_saving_pct']:.2f}% · "
                f"{'başarı' if lang=='tr' else 'success'} {a['wins']}/{n} → {b['wins']}/{n}")
        lines.append(text)
        if group["regressions"]:
            lines.append(f"  UYARI · {group['regressions']} gerileme" if lang=="tr" else
                         f"  WARNING · {group['regressions']} lost successes")
        if n<3:
            lines.append("  UYARI · Üçten az çift" if lang=="tr" else "  WARNING · Fewer than three pairs")
    return "\n".join(lines)
