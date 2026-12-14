import argparse

from models import DICTS, PRODUCTS, STATUSES, TRANSPORT
from models import add_reference, check_date, make_shipment
from report import export_summary, summary, table
from search import multi
from sorting import sort_by_keys
from storage import Registry


def seed(reg):
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for row in demo:
        reg.add(make_shipment(reg.next_id(), *row))


def ask(prompt):
    return input(prompt).strip()


def number(text):
    try:
        return float(text.replace(",", "."))
    except ValueError:
        raise ValueError("объём должен быть числом") from None


def ask_id():
    try:
        return int(ask("ID записи: "))
    except ValueError:
        raise ValueError("ID должен быть целым числом") from None


def cmd_add(reg):
    rec = make_shipment(
        reg.next_id(),
        ask("Дата (ГГГГ-ММ-ДД): "),
        ask(f"Продукт {sorted(PRODUCTS)}: "),
        number(ask("Объём, т: ")),
        ask("Пункт назначения: "),
        ask(f"Транспорт {sorted(TRANSPORT)}: "),
        ask(f"Статус {sorted(STATUSES)}: "),
    )
    reg.add(rec)
    print(f"добавлено id={rec['id']}")


def cmd_delete(reg):
    print("удалено" if reg.delete(ask_id()) else "такого ID нет")


def cmd_list_all(reg):
    ids = sort_by_keys(reg, reg.all_ids(), "date")
    print(table(reg, ids) if ids else "реестр пуст")
    print(f"записей: {len(ids)}")


def cmd_search(reg):
    print("Пустой критерий = не учитывать.")
    product = ask("Продукт: ")
    dest = ask("Пункт назначения (подстрока): ")
    status = ask("Статус: ")
    start = ask("Дата с: ")
    end = ask("Дата по: ")
    lo = ask("Объём от: ")
    hi = ask("Объём до: ")

    ids = multi(
        reg,
        product=product,
        destination=dest,
        status=status,
        date_from=check_date(start) if start else None,
        date_to=check_date(end) if end else None,
        volume_lo=number(lo) if lo else None,
        volume_hi=number(hi) if hi else None,
    )
    ids = sort_by_keys(reg, ids, "date")
    print(table(reg, ids) if ids else "ничего не найдено")
    print(f"записей: {len(ids)}")


def cmd_sort(reg):
    print("Ключи: id, date, product, volume, destination, transport, status")
    first = ask("Первый ключ [date]: ") or "date"
    second = ask("Второй ключ (Enter = нет): ")
    direction = ask("Направление asc/desc [asc]: ") or "asc"

    if direction not in ("asc", "desc"):
        raise ValueError("введите asc или desc")

    keys = [first]
    if second:
        keys.append(second)

    ids = sort_by_keys(reg, reg.all_ids(), *keys, reverse=direction == "desc")
    print(table(reg, ids) if ids else "реестр пуст")


def cmd_summary(reg):
    if not reg.records:
        print("реестр пуст")
        return

    data = summary(reg, reg.all_ids())
    print("Объём по продуктам, т:")
    for product, tons in sorted(data["volume_by_product"].items()):
        print(f"  {product}: {tons}")

    print("Объём по статусам, т:")
    for status, tons in sorted(data["volume_by_status"].items()):
        print(f"  {status}: {tons}")

    print("Итого по продуктам:", sum(data["volume_by_product"].values()))
    print("Итого по статусам:", sum(data["volume_by_status"].values()))
    print("Уникальных пунктов назначения:", data["unique_destinations"])
    print("Записей:", data["shipments"])


def ask_reference():
    name = ask(f"Справочник ({'/'.join(DICTS)}): ")
    if name not in DICTS:
        raise ValueError("нет такого справочника")
    return name, ask("Значение: ")


def cmd_add_ref(reg):
    name, value = ask_reference()
    print("добавлено" if add_reference(name, value) else "уже есть")


def cmd_remove_ref(reg):
    name, value = ask_reference()
    ok, reason = reg.remove_reference(name, value)
    print("удалено" if ok else f"отказ: {reason}")


def cmd_edit(reg):
    sid = ask_id()
    rec = reg.get(sid)
    if rec is None:
        print("запись не найдена")
        return

    print("Enter оставляет старое значение.")
    prompts = {
        "date": "Дата",
        "product": "Продукт",
        "volume": "Объём",
        "destination": "Пункт назначения",
        "transport": "Транспорт",
        "status": "Статус",
    }
    fields = {}
    for key, label in prompts.items():
        value = ask(f"{label} [{rec[key]}]: ")
        if value:
            fields[key] = number(value) if key == "volume" else value

    reg.edit(sid, **fields)
    print("запись обновлена" if fields else "изменений нет")


def cmd_export(reg):
    if export_summary(reg, reg.all_ids()):
        print("сводка записана в summary.json")
    else:
        print("реестр пуст — экспорт отклонён")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--file", default="shipments.json")
    args = parser.parse_args()

    reg = Registry(args.file)
    if args.demo and not reg.records:
        seed(reg)

    menu = {
        "1": ("Добавить отгрузку", cmd_add),
        "2": ("Удалить по ID", cmd_delete),
        "3": ("Показать реестр", cmd_list_all),
        "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort),
        "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник", cmd_add_ref),
        "8": ("Удалить значение из справочника", cmd_remove_ref),
        "9": ("Изменить отгрузку", cmd_edit),
        "0": ("Экспорт сводки в summary.json", cmd_export),
        "q": ("Выход", None),
    }

    while True:
        print()
        for key, (title, action) in menu.items():
            print(f"{key}. {title}")

        choice = ask("> ").lower()
        if choice == "q":
            break
        if choice not in menu:
            print("нет такой команды")
            continue

        try:
            menu[choice][1](reg)
        except (ValueError, KeyError) as error:
            print(f"ошибка: {error}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Ошибка работы с данными: {error}")