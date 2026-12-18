"""Repaired version: every test receives its own Bookstore from a fixture,
so the result no longer depends on execution order."""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def store():
    return Bookstore({'A': 3})       # fresh object per test -> isolation


def test_initial_stock_is_three(store):
    assert store.stock['A'] == 3


def test_place_reduces_stock(store):
    store.place('O1', 'A', 2, 1000)
    assert store.stock['A'] == 1
