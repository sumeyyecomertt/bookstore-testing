"""Tests added after the mutation experiment (mutants M19 and M20).

The expanded suite never checked the total of an order placed without the
coupon or express flag, so changing a default value from False to True survived.
"""
from bookstore.orders import Bookstore


def test_r6_coupon_is_off_by_default():
    # R2: no coupon -> 0% discount; 1000 + 1000 standard shipping
    shop = Bookstore({'A': 5})
    assert shop.place('O1', 'A', 1, 1000, express=False) == 2000


def test_r6_express_is_off_by_default():
    # R3: not express -> 1000 shipping; 1000 - 5% coupon (50) + 1000
    shop = Bookstore({'A': 5})
    assert shop.place('O1', 'A', 1, 1000, coupon=True) == 1950
