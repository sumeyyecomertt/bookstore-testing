"""Pricing tests derived from the authoritative requirements (R1-R4).

Traceability tags used in comments / ids:
  R1  negative subtotal -> ValueError, zero is valid
  R2  discount rules (premium 15%/10%, coupon 5%, no stacking)
  R3  shipping rules (free >= 15000, premium 500, express 1500, other 1000)
  R4  total = subtotal - floor(discount) + shipping (shipping on original subtotal)
  EP-Sx / BV-x   equivalence partitions and boundary values of the subtotal
  DT-D1..D8      complete discount decision table rules (reduced: D-R1..D-R4)
  DT-S1..S8      complete shipping decision table rules (reduced: S-R1..S-R4)
"""
import pytest

from bookstore.pricing import discount_rate, shipping_fee, order_total


# ---------------------------------------------------------------- R1
@pytest.mark.parametrize("func, args", [
    (discount_rate, (False, False)),
    (shipping_fee, (False, False)),
    (order_total, (False, False, False)),
], ids=["discount_rate", "shipping_fee", "order_total"])
@pytest.mark.parametrize("subtotal", [-1, -10000], ids=["BV-minus1", "EP-negative"])
def test_r1_negative_subtotal_raises(func, args, subtotal):
    with pytest.raises(ValueError):
        func(subtotal, *args)


def test_r1_zero_subtotal_is_valid():
    # BV-0: smallest valid subtotal
    assert discount_rate(0, True, False) == 10
    assert discount_rate(0, False, True) == 5
    assert shipping_fee(0, False, False) == 1000
    assert order_total(0, False, False, False) == 1000


# ---------------------------------------------------------------- R2
# Complete decision table: C1 = subtotal >= 10000, C2 = premium, C3 = coupon.
# The threshold condition is exercised exactly at its boundary (10000 / 9999).
@pytest.mark.parametrize("subtotal, premium, coupon, expected", [
    pytest.param(10000, True, True, 15, id="DT-D1 T,T,T"),
    pytest.param(10000, True, False, 15, id="DT-D2 T,T,F"),
    pytest.param(10000, False, True, 5, id="DT-D3 T,F,T"),
    pytest.param(10000, False, False, 0, id="DT-D4 T,F,F"),
    pytest.param(9999, True, True, 10, id="DT-D5 F,T,T"),
    pytest.param(9999, True, False, 10, id="DT-D6 F,T,F"),
    pytest.param(9999, False, True, 5, id="DT-D7 F,F,T"),
    pytest.param(9999, False, False, 0, id="DT-D8 F,F,F"),
])
def test_r2_discount_decision_table(subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected


@pytest.mark.parametrize("subtotal, expected", [
    pytest.param(0, 10, id="BV-0"),
    pytest.param(9999, 10, id="BV-9999"),
    pytest.param(10000, 15, id="BV-10000"),
    pytest.param(10001, 15, id="BV-10001"),
    pytest.param(50000, 15, id="EP-large"),
])
def test_r2_premium_discount_threshold_boundaries(subtotal, expected):
    assert discount_rate(subtotal, True, False) == expected


# ---------------------------------------------------------------- R3
# Complete decision table: C1 = subtotal >= 15000, C2 = premium, C3 = express.
@pytest.mark.parametrize("subtotal, premium, express, expected", [
    pytest.param(15000, True, True, 0, id="DT-S1 T,T,T"),
    pytest.param(15000, True, False, 0, id="DT-S2 T,T,F"),
    pytest.param(15000, False, True, 0, id="DT-S3 T,F,T"),
    pytest.param(15000, False, False, 0, id="DT-S4 T,F,F"),
    pytest.param(14999, True, True, 500, id="DT-S5 F,T,T"),
    pytest.param(14999, True, False, 500, id="DT-S6 F,T,F"),
    pytest.param(14999, False, True, 1500, id="DT-S7 F,F,T"),
    pytest.param(14999, False, False, 1000, id="DT-S8 F,F,F"),
])
def test_r3_shipping_decision_table(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


@pytest.mark.parametrize("subtotal, expected", [
    pytest.param(0, 1500, id="BV-0"),
    pytest.param(14999, 1500, id="BV-14999"),
    pytest.param(15000, 0, id="BV-15000"),
    pytest.param(15001, 0, id="BV-15001"),
])
def test_r3_shipping_threshold_boundaries(subtotal, expected):
    assert shipping_fee(subtotal, False, True) == expected


# ---------------------------------------------------------------- R4
@pytest.mark.parametrize("subtotal, premium, coupon, express, expected", [
    # 10000 - 1500 + 500
    pytest.param(10000, True, False, False, 9000, id="premium-15pct-at-10000"),
    # 9999 * 10% = 999.9 -> 999 ; 9999 - 999 + 500
    pytest.param(9999, True, False, False, 9500, id="floor-premium-10pct"),
    # 101 * 5% = 5.05 -> 5 ; 101 - 5 + 1000
    pytest.param(101, False, True, False, 1096, id="floor-coupon-5pct"),
    # 14999 * 5% = 749.95 -> 749 ; 14999 - 749 + 1500
    pytest.param(14999, False, True, True, 15750, id="coupon-express-below-free"),
    pytest.param(14999, False, False, False, 15999, id="no-discount-standard"),
    pytest.param(0, True, True, True, 500, id="zero-subtotal-premium"),
])
def test_r4_order_total(subtotal, premium, coupon, express, expected):
    assert order_total(subtotal, premium, coupon, express) == expected


@pytest.mark.parametrize("subtotal, premium, coupon, expected", [
    # 15000 - 2250 = 12750 (< 15000) but shipping stays free
    pytest.param(15000, True, False, 12750, id="premium"),
    # 15000 - 750 = 14250 (< 15000) but shipping stays free
    pytest.param(15000, False, True, 14250, id="coupon"),
])
def test_r4_shipping_based_on_original_subtotal(subtotal, premium, coupon, expected):
    assert order_total(subtotal, premium, coupon, True) == expected


def test_r4_premium_and_coupon_do_not_stack():
    # 20000 - 15% (3000) + free shipping; a stacked 20% would give 16000
    assert order_total(20000, True, True, False) == 17000
