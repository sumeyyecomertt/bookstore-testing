"""Inventory and order-lifecycle tests derived from requirements R5-R8.

Traceability tags:
  R5  order validation (unique ID, existing SKU, qty > 0, price > 0,
      sufficient stock, exact stock allowed; invalid -> ValueError, no change)
  R6  successful order: stock decreased, total stored, status PLACED
  R7  only PLACED can be shipped/cancelled; ship keeps stock;
      cancel restores stock exactly once
  R8  SHIPPED/CANCELLED terminal; invalid transition -> ValueError, no change;
      unknown order ID -> KeyError
  ST-n  row n of the state-transition table
"""
import copy

import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    """A fresh, independent store for every test (stock S = 5 for 'A')."""
    return Bookstore({'A': 5, 'B': 10, 'Z': 0})


def snapshot(store):
    return copy.deepcopy(store.stock), copy.deepcopy(store.orders)


# ---------------------------------------------------------------- R5 valid
@pytest.mark.parametrize("qty", [
    pytest.param(1, id="BV-qty-1"),
    pytest.param(4, id="BV-stock-minus-1"),
    pytest.param(5, id="BV-exact-stock"),
])
def test_r5_valid_quantities_accepted(shop, qty):
    shop.place('O1', 'A', qty, 100)
    assert shop.stock['A'] == 5 - qty
    assert shop.orders['O1']['status'] == 'PLACED'


def test_r5_minimum_unit_price_accepted(shop):
    # BV: unit price 1 is the smallest positive price
    shop.place('O1', 'A', 1, 1)
    assert 'O1' in shop.orders


# ---------------------------------------------------------------- R5 invalid
@pytest.mark.parametrize("sku, qty, price", [
    pytest.param('X', 1, 100, id="EP-unknown-sku"),
    pytest.param('A', 0, 100, id="BV-qty-0"),
    pytest.param('A', -1, 100, id="BV-qty-minus-1"),
    pytest.param('A', 1, 0, id="BV-price-0"),
    pytest.param('A', 1, -1, id="BV-price-minus-1"),
    pytest.param('A', 6, 100, id="BV-stock-plus-1"),
    pytest.param('Z', 1, 100, id="EP-zero-stock-item"),
])
def test_r5_invalid_order_raises_and_changes_nothing(shop, sku, qty, price):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', sku, qty, price)
    assert snapshot(shop) == before


def test_r5_duplicate_order_id_rejected_without_change(shop):
    shop.place('O1', 'A', 1, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'B', 1, 100)
    assert snapshot(shop) == before


def test_r5_cancelled_order_id_cannot_be_reused(shop):
    shop.place('O1', 'A', 1, 100)
    shop.cancel('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 100)
    assert snapshot(shop) == before


def test_r5_st9_shipped_order_id_cannot_be_reused(shop):
    # ST9: an ID stays used after shipping, even for an otherwise valid order
    shop.place('O1', 'A', 1, 100)
    shop.ship('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'B', 1, 100)
    assert snapshot(shop) == before


# ---------------------------------------------------------------- R6
def test_r6_successful_order_updates_stock_total_and_status(shop):
    # subtotal 2 * 5000 = 10000, premium -> 15% discount, 500 shipping
    total = shop.place('O1', 'A', 2, 5000, premium=True)
    assert total == 9000
    assert shop.stock == {'A': 3, 'B': 10, 'Z': 0}
    assert shop.orders['O1'] == {'sku': 'A', 'quantity': 2,
                                 'total': 9000, 'status': 'PLACED'}


def test_r6_total_uses_all_flags(shop):
    # subtotal 3 * 1000 = 3000, coupon 5% = 150, express 1500
    total = shop.place('O1', 'B', 3, 1000, coupon=True, express=True)
    assert total == 4350
    assert shop.orders['O1']['total'] == 4350


def test_r6_successive_orders_consume_stock(shop):
    shop.place('O1', 'A', 3, 100)
    shop.place('O2', 'A', 2, 100)   # exactly the remaining stock
    assert shop.stock['A'] == 0
    with pytest.raises(ValueError):
        shop.place('O3', 'A', 1, 100)


def test_r6_new_store_does_not_alias_input_dict():
    initial = {'A': 5}
    store = Bookstore(initial)
    store.place('O1', 'A', 1, 100)
    assert initial == {'A': 5}


# ---------------------------------------------------------------- R7
def test_r7_st2_ship_placed_order(shop):
    shop.place('O1', 'A', 2, 100)
    shop.ship('O1')
    assert shop.orders['O1']['status'] == 'SHIPPED'
    assert shop.stock['A'] == 3


def test_r7_st3_cancel_placed_order_restores_stock(shop):
    shop.place('O1', 'A', 2, 100)
    shop.cancel('O1')
    assert shop.orders['O1']['status'] == 'CANCELLED'
    assert shop.stock['A'] == 5


# ---------------------------------------------------------------- R8
@pytest.mark.parametrize("first, second", [
    pytest.param('ship', 'ship', id="ST4-shipped-ship"),
    pytest.param('ship', 'cancel', id="ST5-shipped-cancel"),
    pytest.param('cancel', 'ship', id="ST6-cancelled-ship"),
    pytest.param('cancel', 'cancel', id="ST7-cancelled-cancel"),
])
def test_r8_terminal_states_reject_transitions(shop, first, second):
    shop.place('O1', 'A', 2, 100)
    getattr(shop, first)('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        getattr(shop, second)('O1')
    assert snapshot(shop) == before


def test_r8_stock_restored_exactly_once(shop):
    shop.place('O1', 'A', 2, 100)
    shop.cancel('O1')
    with pytest.raises(ValueError):
        shop.cancel('O1')
    assert shop.stock['A'] == 5


@pytest.mark.parametrize("action", ['ship', 'cancel'])
def test_r8_st8_unknown_order_raises_key_error(shop, action):
    shop.place('O1', 'A', 1, 100)
    before = snapshot(shop)
    with pytest.raises(KeyError):
        getattr(shop, action)('NOPE')
    assert snapshot(shop) == before
