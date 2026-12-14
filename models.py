import json
from datetime import datetime
from pathlib import Path


FIELDS = ("id", "date", "product", "volume", "destination", "transport", "status")
DATE_FMT = "%Y-%m-%d"
DICT_PATH = "dicts.json"

_DEFAULTS = {
    "products": [
        "АИ-92", "АИ-95", "АИ-100", "ДТ", "мазут М-100",
        "бензин-растворитель", "СУГ",
    ],
    "statuses": ["план", "погрузка", "в пути", "доставлено", "отменено"],
    "transports": ["жд", "авто", "труба", "вода"],
}


def _load_dicts():
    data = _DEFAULTS
    if Path(DICT_PATH).exists():
        with open(DICT_PATH, encoding="utf-8") as file:
            data = json.load(file)
    return {name: set(values) for name, values in data.items()}


DICTS = _load_dicts()

# Это ссылки на те же множества, которые находятся в DICTS.
PRODUCTS = DICTS["products"]
STATUSES = DICTS["statuses"]
TRANSPORT = DICTS["transports"]


def _save_dicts():
    data = {name: sorted(values) for name, values in DICTS.items()}
    path = Path(DICT_PATH)
    temp = path.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    temp.replace(path)


def add_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    value = value.strip()
    if not value:
        raise ValueError("пустое значение")
    if value in DICTS[name]:
        return False

    DICTS[name].add(value)
    try:
        _save_dicts()
    except OSError:
        DICTS[name].remove(value)
        raise
    return True


def remove_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    if value not in DICTS[name]:
        return False

    DICTS[name].remove(value)
    try:
        _save_dicts()
    except OSError:
        DICTS[name].add(value)
        raise
    return True


def check_date(value):
    try:
        parsed = datetime.strptime(value, DATE_FMT).date()
        if parsed.isoformat() != value:
            raise ValueError
    except ValueError:
        raise ValueError("нужна существующая дата в формате ГГГГ-ММ-ДД") from None
    return value


def make_shipment(shipment_id, date, product, volume, destination, transport, status):
    check_date(date)
    if product not in PRODUCTS:
        raise ValueError(f"нефтепродукт не из справочника: {product!r}")
    if transport not in TRANSPORT:
        raise ValueError(f"транспорт не из справочника: {transport!r}")
    if status not in STATUSES:
        raise ValueError(f"статус не из справочника: {status!r}")

    volume = float(volume)
    if not 0 < volume <= 100_000:
        raise ValueError(f"объём вне диапазона (0; 100000]: {volume}")

    return {
        "id": int(shipment_id),
        "date": date,
        "product": product,
        "volume": volume,
        "destination": destination.strip(),
        "transport": transport,
        "status": status,
    }