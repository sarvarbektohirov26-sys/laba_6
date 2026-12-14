import json
from collections import defaultdict
from pathlib import Path

from models import FIELDS


def table(reg, ids, widths=(4, 10, 16, 8, 20, 9, 11)):
    headers = ("ID", "Дата", "Продукт", "Тонны", "Пункт назначения", "Трансп.", "Статус")
    rows = [headers]

    for sid in ids:
        rec = reg.records[sid]
        rows.append([str(rec[field]) for field in FIELDS])

    lines = []
    for row in rows:
        cells = [text.ljust(width) for text, width in zip(row, widths)]
        lines.append(" | ".join(cells).rstrip())

    return "\n".join(lines)


def summary(reg, ids):
    by_product = defaultdict(float)
    by_status = defaultdict(float)
    destinations = set()

    for sid in ids:
        rec = reg.records[sid]
        by_product[rec["product"]] += rec["volume"]
        by_status[rec["status"]] += rec["volume"]
        destinations.add(rec["destination"])

    return {
        "volume_by_product": dict(by_product),
        "volume_by_status": dict(by_status),
        "unique_destinations": len(destinations),
        "shipments": len(ids),
    }


def export_summary(reg, ids, path=None):
    if not ids:
        return False
    if path is None:
        path = Path(reg.path).with_name("summary.json")
    if Path(path).resolve() == Path(reg.path).resolve():
        raise ValueError("файлы реестра и сводки должны различаться")

    data = summary(reg, ids)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    return True