from datetime import date

import pytest

from medrec.dates import PartialDate, parse_date


def test_month():
    d = parse_date("2026-02")
    assert d == PartialDate("2026-02", date(2026, 2, 1), date(2026, 2, 28))


def test_leap_month():
    assert parse_date("2024-02").latest == date(2024, 2, 29)


def test_year_int():
    d = parse_date(2026)
    assert (d.text, d.earliest, d.latest) == ("2026", date(2026, 1, 1), date(2026, 12, 31))


def test_full_date_and_date_object():
    assert parse_date("2026-05-10").earliest == date(2026, 5, 10)
    d = parse_date(date(2026, 5, 10))
    assert (d.text, d.earliest, d.latest) == ("2026-05-10", date(2026, 5, 10), date(2026, 5, 10))


@pytest.mark.parametrize("bad", ["2026-13", "May 2026", "2026-02-30", "26", "", True, 3.5, None,
                                 "\uff12\uff10\uff12\uff16-07-01", "\u0662\u0660\u0662\u0666",
                                 "2026-\u0660\u0667"])
def test_bad(bad):
    with pytest.raises(ValueError):
        parse_date(bad)
