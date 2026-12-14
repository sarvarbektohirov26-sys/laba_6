from models import FIELDS


KEYS = set(FIELDS)


def check_key(key):
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")


def sort_ids(reg, ids, key="date", reverse=False):
    return sort_by_keys(reg, ids, key, reverse=reverse)


def sort_by_keys(reg, ids, *keys, reverse=False):
    for key in keys:
        check_key(key)

    if "id" not in keys:
        keys = keys + ("id",)

    def sort_key(sid):
        return tuple(reg.records[sid][key] for key in keys)

    return sorted(ids, key=sort_key, reverse=reverse)


def binary_search(reg, sorted_ids, key, target):
    check_key(key)
    left = 0
    right = len(sorted_ids) - 1

    while left <= right:
        middle = (left + right) // 2
        sid = sorted_ids[middle]
        value = reg.records[sid][key]

        if value == target:
            return sid
        if value < target:
            left = middle + 1
        else:
            right = middle - 1

    return None