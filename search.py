def _intersect(sets):
    result = None
    for ids in sets:
        result = ids if result is None else result & ids
    return result or set()


def by_product(reg, value):
    return set(reg.by_product.get(value, ()))


def by_destination(reg, value):
    needle = value.strip()
    if not needle:
        return set()
    return {
        sid for sid, rec in reg.records.items()
        if needle in rec["destination"]
    }


def by_destination_exact(reg, value):
    return set(reg.by_destination.get(value, ()))


def by_status(reg, value):
    return set(reg.by_status.get(value, ()))


def by_date_range(reg, date_from, date_to):
    return {
        sid for sid, rec in reg.records.items()
        if date_from <= rec["date"] <= date_to
    }


def by_volume_range(reg, lo, hi):
    return {
        sid for sid, rec in reg.records.items()
        if lo <= rec["volume"] <= hi
    }


def multi(reg, *, product=None, destination=None, status=None,
          date_from=None, date_to=None, volume_lo=None, volume_hi=None):
    sets = []
    if product:
        sets.append(by_product(reg, product))
    if destination:
        sets.append(by_destination(reg, destination))
    if status:
        sets.append(by_status(reg, status))
    if date_from or date_to:
        sets.append(by_date_range(reg, date_from or "", date_to or "9999-12-31"))
    if volume_lo is not None or volume_hi is not None:
        lo = 0 if volume_lo is None else volume_lo
        hi = 100_000 if volume_hi is None else volume_hi
        sets.append(by_volume_range(reg, lo, hi))
    return _intersect(sets)