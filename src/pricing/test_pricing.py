"""PRX-01 boundaries, in integer millimes per selling unit."""

import pytest

from . import InvalidQuantity, quote

TOMATO = {
    "base_millimes": 2500,
    "floor_millimes": 2350,
    "available": 200,
    "step": 10,
    "tiers": ((50, 400), (100, 800)),
}


@pytest.mark.parametrize(
    ("kg", "unit", "total"),
    [
        (40, 2500, 100000),
        (50, 2400, 120000),
        (60, 2400, 144000),
        (90, 2400, 216000),
        (100, 2350, 235000),
        (110, 2350, 258500),
        (200, 2350, 470000),
    ],
)
def test_PRX_01_tomato(kg, unit, total):
    assert quote(kg, **TOMATO) == (unit, total)


@pytest.mark.parametrize("quantity", [0, -10, 13, 210, 50.0, "50", None, True])
def test_invalid_quantity(quantity):
    with pytest.raises(InvalidQuantity, match="^invalid_quantity$"):
        quote(quantity, **TOMATO)


def test_bool_is_not_one_unit():
    with pytest.raises(InvalidQuantity):
        quote(True, **(TOMATO | {"step": 1}))


def test_highest_eligible_tier_alone_applies_to_every_unit():
    assert quote(100, **(TOMATO | {"floor_millimes": 0})) == (2300, 230000)


def test_second_vendor_exact_limit_and_shortfall():
    vendor = {
        "base_millimes": 2400,
        "floor_millimes": 2250,
        "step": 10,
        "available": 150,
    }
    assert quote(150, **vendor) == (2400, 360000)
    with pytest.raises(InvalidQuantity):
        quote(160, **vendor)


def test_oil_by_litre_without_weight_conversion():
    oil = {"base_millimes": 12000, "floor_millimes": 0, "step": 5, "available": 40}
    assert quote(5, **oil) == (12000, 60000)
    assert quote(40, **oil) == (12000, 480000)
    with pytest.raises(InvalidQuantity):
        quote(6, **oil)


@pytest.mark.parametrize(
    ("base", "bps", "net"),
    [(101, 5001, 50), (101, 5000, 51), (101, 4999, 51), (1, 9999, 1)],
)
def test_round_unit_half_up_before_multiplication(base, bps, net):
    result = quote(
        10,
        base_millimes=base,
        floor_millimes=0,
        available=10,
        step=1,
        tiers=((1, bps),),
    )
    assert result == (net, net * 10)
    assert all(type(value) is int for value in result)


@pytest.mark.parametrize(
    "change",
    [
        {"base_millimes": 0},
        {"base_millimes": 2500.0},
        {"floor_millimes": -1},
        {"floor_millimes": 2501},
        {"floor_millimes": True},
        {"available": -1},
        {"available": 200.0},
        {"step": 0},
        {"step": False},
        {"tiers": None},
        {"tiers": ((10,),)},
        {"tiers": ((0, 200),)},
        {"tiers": ((True, 200),)},
        {"tiers": ((10, 0),)},
        {"tiers": ((10, 10000),)},
        {"tiers": ((10, -1),)},
        {"tiers": ((10, 12.5),)},
        {"tiers": ((100, 400), (50, 800))},
        {"tiers": ((50, 400), (50, 800))},
        {"tiers": ((50, 800), (100, 400))},
    ],
)
def test_bad_configuration_does_not_disclose_private_values(change):
    with pytest.raises(ValueError, match="^invalid_pricing$"):
        quote(50, **(TOMATO | change))
