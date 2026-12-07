import pytest

import india_money as im


def test_gst_exclusive_intrastate():
    r = im.gst_breakdown(1000, 18)
    assert r["base_price"] == 1000
    assert r["gst_amount"] == 180
    assert r["cgst"] == 90 and r["sgst"] == 90 and r["igst"] == 0
    assert r["total_price"] == 1180


def test_gst_inclusive_interstate():
    r = im.gst_breakdown(1180, 18, inclusive=True, interstate=True)
    assert r["base_price"] == 1000
    assert r["igst"] == 180
    assert r["cgst"] == 0


def test_gst_odd_paise_split_adds_up():
    r = im.gst_breakdown(99.99, 5)
    assert round(r["cgst"] + r["sgst"], 2) == r["gst_amount"]


@pytest.mark.parametrize("bad", [(-1, 18), (100, 120)])
def test_gst_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        im.gst_breakdown(*bad)


def test_emi_known_value():
    # 10 lakh, 10% p.a., 10 years -> EMI ≈ ₹13,215.07
    r = im.emi(1_000_000, 10, 120)
    assert r["emi"] == pytest.approx(13215.07, abs=0.01)


def test_emi_zero_interest():
    assert im.emi(12000, 0, 12)["emi"] == 1000


def test_amortization_clears_balance():
    rows = im.amortization(500000, 9, 60)
    assert len(rows) == 60
    assert rows[-1]["balance"] == 0
    assert sum(r["principal"] for r in rows) == pytest.approx(500000, abs=0.01)


def test_sip():
    r = im.sip_future_value(5000, 12, 10)
    assert r["invested"] == 600000
    assert r["estimated_value"] == pytest.approx(1161695.38, abs=1)


def test_split_bill_leftover_paise():
    r = im.split_bill(100, 3)
    assert r["per_person"] == 33.33
    assert r["first_person_pays"] == 33.34


def test_split_bill_zero_people():
    with pytest.raises(ValueError):
        im.split_bill(100, 0)


@pytest.mark.parametrize(
    "amount,expected",
    [
        (0, "₹0.00"),
        (999, "₹999.00"),
        (1000, "₹1,000.00"),
        (123456, "₹1,23,456.00"),
        (1234567.5, "₹12,34,567.50"),
        (123456789, "₹12,34,56,789.00"),
        (-2500, "-₹2,500.00"),
    ],
)
def test_format_inr(amount, expected):
    assert im.format_inr(amount) == expected


@pytest.mark.parametrize(
    "amount,expected",
    [
        (0, "Rupees Zero Only"),
        (105, "Rupees One Hundred Five Only"),
        (1234567, "Rupees Twelve Lakh Thirty Four Thousand Five Hundred Sixty Seven Only"),
        (25000000, "Rupees Two Crore Fifty Lakh Only"),
        (1001.5, "Rupees One Thousand One and Fifty Paise Only"),
    ],
)
def test_amount_in_words(amount, expected):
    assert im.amount_in_words(amount) == expected
