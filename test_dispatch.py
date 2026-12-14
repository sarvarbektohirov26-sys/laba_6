import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def raises(error, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except error:
        return
    raise AssertionError(f"ожидалась ошибка {error.__name__}")


def run_tests():
    from main import seed
    from models import PRODUCTS, add_reference, make_shipment
    from report import export_summary, summary
    from search import by_destination, by_destination_exact, by_product, by_status, multi
    from sorting import binary_search, sort_by_keys, sort_ids
    from storage import Registry

    reg = Registry("shipments_test.json")
    seed(reg)
    fuel = "Керосин ТС-1"

    def t01_multi_empty():
        assert multi(reg) == set()
        assert multi(reg, product="", status=None) == set()

    def t02_multi_filters():
        assert multi(reg, status="в пути", date_from=None) == {2}
        assert multi(reg, status="в пути", volume_lo=5000) == {2}
        assert multi(reg, product="ДТ", status="в пути", volume_lo=1000) == {2}
        assert multi(reg, product="ДТ", status="план", volume_lo=1000) == set()
        assert multi(reg, volume_hi=0) == set()
        assert multi(reg, date_from="2026-11-18", date_to="2026-11-20") == {3, 4}
        assert multi(reg, destination="Омск") == {1, 3}

    def t03_copy_not_link():
        ids = by_product(reg, "АИ-92")
        ids.add(999)
        assert reg.by_product["АИ-92"] == {1}

    def t04_add_reference_twice():
        assert add_reference("products", fuel) is True
        assert fuel in PRODUCTS
        path = Path("dicts.json")
        assert fuel in json.loads(path.read_text(encoding="utf-8"))["products"]

        os.utime(path, (1000000000, 1000000000))
        before = path.stat().st_mtime_ns
        assert add_reference("products", fuel) is False
        assert path.stat().st_mtime_ns == before
        raises(KeyError, add_reference, "no_such", "x")

    def t05_shipment_after_refill():
        assert by_product(reg, fuel) == set()
        rec = make_shipment(
            reg.next_id(), "2026-11-30", fuel, 1200, " НПЗ Омск ", "жд", "план"
        )
        assert rec["destination"] == "НПЗ Омск"
        reg.add(rec)
        assert by_product(reg, fuel) == {6}
        raises(
            ValueError, make_shipment, 7, "2026-11-30", "Керосин ТС-2",
            100, "Омск", "жд", "план",
        )

    def t06_destination_substring():
        # После добавления керосина у Омска три отгрузки.
        assert by_destination(reg, "Омск") == {1, 3, 6}
        assert by_destination_exact(reg, "НПЗ Омск") == {1, 3, 6}
        assert by_destination_exact(reg, "Омск") == set()
        assert by_destination(reg, "Войновка") == {2}
        assert by_destination(reg, "zzz") == set()

    def t07_delete_last_id():
        assert reg.delete(6) is True
        assert fuel not in reg.by_product
        assert by_product(reg, fuel) == set()
        assert reg.by_destination["НПЗ Омск"] == {1, 3}
        assert 6 not in by_status(reg, "план")
        assert reg.delete(999) is False

    def t08_volume_bounds():
        def create(volume):
            return make_shipment(
                99, "2026-11-30", "АИ-92", volume, "НПЗ Омск", "жд", "план"
            )

        raises(ValueError, create, 0)
        raises(ValueError, create, 100001)
        assert create(100000)["volume"] == 100000

    def t09_summary_full():
        ids = reg.all_ids()
        data = summary(reg, ids)
        assert data["shipments"] == 6
        assert data["unique_destinations"] == 4
        assert sum(data["volume_by_product"].values()) == 18700
        assert sum(data["volume_by_status"].values()) == 18700
        assert export_summary(reg, ids) is True
        assert json.loads(Path("summary.json").read_text(encoding="utf-8")) == data

        empty = Registry("empty.json")
        assert export_summary(empty, set(), "empty_summary.json") is False
        assert not Path("empty_summary.json").exists()

    def t10_persistence():
        other = Registry(reg.path)
        assert other.records == reg.records
        assert other.indexes == reg.indexes
        assert other.by_product[fuel] == {6}

    def t11_new_ops():
        assert reg.edit(5, status="погрузка")
        assert 5 not in by_status(reg, "план")
        assert by_status(reg, "погрузка") == {3, 5}
        assert summary(reg, reg.all_ids())["volume_by_status"]["погрузка"] == 2700

        raises(ValueError, reg.edit, 5, volume=0)
        assert reg.get(5)["volume"] == 900
        assert Registry(reg.path).indexes == reg.indexes

        ok, reason = reg.remove_reference("statuses", "доставлено")
        assert not ok and "by_status" in reason
        assert not reg.remove_reference("transports", "жд")[0]
        assert not reg.remove_reference("products", "АИ-92")[0]
        assert add_reference("products", "Тест-маркер")
        assert reg.remove_reference("products", "Тест-маркер")[0]
        assert "Тест-маркер" not in PRODUCTS

        assert sort_by_keys(reg, {3, 5}, "transport", "volume") == [5, 3]
        assert sort_by_keys(reg, [5, 3], "transport") == [3, 5]
        assert sort_ids(reg, set()) == []
        raises(ValueError, sort_by_keys, reg, set(), "product ")

        ids = sort_by_keys(reg, reg.all_ids(), "date")
        assert binary_search(reg, ids, "date", "2026-11-20") == 4
        assert binary_search(reg, ids, "date", "2026-12-31") is None

    # Сводку и чтение файла проверяем до удаления шестой записи.
    tests = [
        t01_multi_empty, t02_multi_filters, t03_copy_not_link,
        t04_add_reference_twice, t05_shipment_after_refill,
        t06_destination_substring, t08_volume_bounds, t09_summary_full,
        t10_persistence, t07_delete_last_id, t11_new_ops,
    ]
    passed = 0
    for test in tests:
        try:
            test()
            passed += 1
            print("ok", test.__name__)
        except Exception as error:
            print(f"FAIL {test.__name__} — {type(error).__name__}: {error}")

    print(f"пройдено {passed} из {len(tests)}")
    if passed != len(tests):
        raise SystemExit(1)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Запустите без -O, чтобы работали assert")

    original = Path.cwd()
    with TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            run_tests()
        finally:
            os.chdir(original)