import json
from pathlib import Path

import models


class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}
        self.by_product = {}
        self.by_destination = {}
        self.by_status = {}
        self.indexes = {
            "product": self.by_product,
            "destination": self.by_destination,
            "status": self.by_status,
        }
        self.load()

    def _index_add(self, rec):
        for field, index in self.indexes.items():
            index.setdefault(rec[field], set()).add(rec["id"])

    def _index_remove(self, rec):
        for field, index in self.indexes.items():
            value = rec[field]
            if value in index:
                index[value].discard(rec["id"])
                if not index[value]:
                    del index[value]

    def _rebuild_indexes(self):
        for index in self.indexes.values():
            index.clear()
        for rec in self.records.values():
            self._index_add(rec)

    def load(self):
        if Path(self.path).exists():
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
            # В JSON ключи всегда строки. Возвращаем числовые ID.
            self.records = {int(key): rec for key, rec in data.items()}
        self._rebuild_indexes()

    def save(self):
        path = Path(self.path)
        temp = path.with_suffix(path.suffix + ".tmp")
        with temp.open("w", encoding="utf-8") as file:
            json.dump(self.records, file, ensure_ascii=False, indent=2)
        temp.replace(path)

    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
        sid = rec["id"]
        if sid in self.records:
            raise ValueError("такой ID уже есть")
        self.records[sid] = rec
        self._index_add(rec)
        self.save()

    def delete(self, shipment_id):
        rec = self.records.pop(shipment_id, None)
        if rec is None:
            return False
        self._index_remove(rec)
        self.save()
        return True

    def get(self, shipment_id):
        return self.records.get(shipment_id)

    def all_ids(self):
        return set(self.records)

    def remove_reference(self, name, value):
        if name not in models.DICTS:
            raise KeyError(f"нет такого справочника: {name!r}")
        indexes = {
            "products": ("by_product", self.by_product),
            "statuses": ("by_status", self.by_status),
            "destinations": ("by_destination", self.by_destination),
        }
        if name in indexes:
            source, index = indexes[name]
            count = len(index.get(value, ()))
        elif name == "transports":
            source = "records"
            count = sum(rec["transport"] == value for rec in self.records.values())
        else:
            count = 0

        if count:
            return False, f"значение используется — {source}: {count} записей"
        if not models.remove_reference(name, value):
            return False, "значения нет в справочнике"
        return True, ""

    def edit(self, shipment_id, **fields):
        old = self.get(shipment_id)
        if old is None:
            return False
        if not fields:
            return True
        if not set(fields).issubset(models.FIELDS[1:]):
            raise ValueError("можно менять только поля отгрузки, кроме ID")

        data = old.copy()
        del data["id"]
        data.update(fields)
        new = models.make_shipment(shipment_id, **data)

        self._index_remove(old)
        self.records[shipment_id] = new
        self._index_add(new)
        self.save()
        return Trueы