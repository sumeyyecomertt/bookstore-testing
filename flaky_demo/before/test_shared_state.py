"""FLAKY (order-dependent) version - do NOT copy into the real suite.

Both tests share one module-level Bookstore. test_place_reduces_stock mutates
it, so test_initial_stock_is_three only passes when it happens to run first.
"""
from bookstore.orders import Bookstore

store = Bookstore({'A': 3})          # shared, mutable state -> cause of flakiness


def test_initial_stock_is_three():
    assert store.stock['A'] == 3


def test_place_reduces_stock():
    store.place('O1', 'A', 2, 1000)
    assert store.stock['A'] == 1
