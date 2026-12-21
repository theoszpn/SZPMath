"""The checks of `assert_valid_trace` themselves."""

from conftest import LOCALE, wrapped_formulas


def test_plain_between_dollars_is_refused(monkeypatch):
    monkeypatch.setitem(LOCALE, "test.bad", "Entre ${{low}}$ et {{high}}.")
    node = {"key": "test.bad", "params": {"low": {"plain": 1}, "high": {"plain": 2}}}
    assert list(wrapped_formulas(node)) == ["test.bad: low"]


def test_plain_outside_dollars_is_accepted(monkeypatch):
    monkeypatch.setitem(LOCALE, "test.ok", "Entre {{low}} et $x = {{high}}$.")
    node = {"key": "test.ok", "params": {"low": {"plain": 1}, "high": {"latex": "2"}}}
    assert list(wrapped_formulas(node)) == ["test.ok: high"]
