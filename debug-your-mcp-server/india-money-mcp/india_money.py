"""Pure calculation helpers for the India Money Tools MCP server.

Everything here is plain Python with no MCP code, so it is easy to unit test.
Money is handled with Decimal and rounded to 2 places (paise), never float maths.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

PAISE = Decimal("0.01")

# Main GST slabs after the GST 2.0 reform (effective 22 Sep 2025).
# Special rates (3% gold, 0.25% rough diamonds) still exist for a few goods.
GST_SLABS: dict[str, dict[str, object]] = {
    "0": {
        "rate": 0,
        "label": "Nil / exempt",
        "examples": ["fresh milk", "fresh vegetables", "individual health & life insurance"],
    },
    "5": {
        "rate": 5,
        "label": "Merit rate",
        "examples": ["packaged food staples", "medicines", "toothpaste", "bicycles"],
    },
    "18": {
        "rate": 18,
        "label": "Standard rate",
        "examples": ["most services", "electronics", "small cars", "ACs and TVs"],
    },
    "40": {"rate": 40, "label": "Demerit / luxury rate", "examples": ["aerated drinks", "luxury cars", "pan masala"]},
}


def money(value: float | str | Decimal) -> Decimal:
    """Convert any number to a Decimal rounded to paise."""
    return Decimal(str(value)).quantize(PAISE, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------- GST
def gst_breakdown(amount: float, rate: float, inclusive: bool = False, interstate: bool = False) -> dict:
    """Split an amount into base price + GST.

    inclusive=False -> `amount` is the price before tax (GST is added on top).
    inclusive=True  -> `amount` already contains GST (GST is extracted from it).
    interstate=True -> whole tax is IGST; otherwise CGST + SGST, half each.
    """
    if amount < 0:
        raise ValueError("amount cannot be negative")
    if not 0 <= rate <= 100:
        raise ValueError("rate must be between 0 and 100")

    amt = Decimal(str(amount))
    r = Decimal(str(rate))
    if inclusive:
        base = amt * 100 / (100 + r)
    else:
        base = amt
    base = money(base)
    total = money(amt) if inclusive else money(base * (100 + r) / 100)
    tax = total - base

    if interstate:
        cgst = sgst = Decimal("0.00")
        igst = tax
    else:
        cgst = money(tax / 2)
        sgst = tax - cgst  # keeps cgst + sgst == tax exactly
        igst = Decimal("0.00")

    return {
        "rate_percent": float(r),
        "base_price": float(base),
        "gst_amount": float(tax),
        "cgst": float(cgst),
        "sgst": float(sgst),
        "igst": float(igst),
        "total_price": float(total),
    }


# ---------------------------------------------------------------- Loans
def emi(principal: float, annual_rate: float, months: int) -> dict:
    """Monthly EMI using the standard reducing-balance formula."""
    if principal <= 0:
        raise ValueError("principal must be greater than 0")
    if months <= 0:
        raise ValueError("months must be greater than 0")
    if annual_rate < 0:
        raise ValueError("annual_rate cannot be negative")

    p = Decimal(str(principal))
    if annual_rate == 0:
        monthly = p / months
    else:
        r = Decimal(str(annual_rate)) / 12 / 100
        factor = (1 + r) ** months
        monthly = p * r * factor / (factor - 1)

    monthly = money(monthly)
    total = monthly * months
    return {
        "emi": float(monthly),
        "months": months,
        "total_payment": float(total),
        "total_interest": float(money(total - p)),
    }


def amortization(principal: float, annual_rate: float, months: int) -> list[dict]:
    """Month-by-month split of each EMI into interest and principal."""
    monthly = Decimal(str(emi(principal, annual_rate, months)["emi"]))
    r = Decimal(str(annual_rate)) / 12 / 100
    balance = Decimal(str(principal))
    rows = []
    for m in range(1, months + 1):
        interest = money(balance * r)
        principal_part = monthly - interest
        if m == months:  # last month clears any rounding leftover
            principal_part = balance
        balance = money(balance - principal_part)
        rows.append(
            {
                "month": m,
                "emi": float(interest + principal_part),
                "interest": float(interest),
                "principal": float(principal_part),
                "balance": float(max(balance, Decimal(0))),
            }
        )
    return rows


# ---------------------------------------------------------------- SIP
def sip_future_value(monthly_investment: float, annual_return: float, years: int) -> dict:
    """Future value of a monthly SIP (investment at the start of each month)."""
    if monthly_investment <= 0 or years <= 0:
        raise ValueError("monthly_investment and years must be greater than 0")
    n = years * 12
    p = Decimal(str(monthly_investment))
    i = Decimal(str(annual_return)) / 12 / 100
    if i == 0:
        fv = p * n
    else:
        fv = p * (((1 + i) ** n - 1) / i) * (1 + i)
    invested = p * n
    return {
        "invested": float(money(invested)),
        "estimated_value": float(money(fv)),
        "estimated_gain": float(money(fv - invested)),
    }


# ---------------------------------------------------------------- Bill split
def split_bill(total: float, people: int, tip_percent: float = 0) -> dict:
    """Split a bill equally. Any leftover paise go to the first person."""
    if people < 1:
        raise ValueError("people must be at least 1")
    if total < 0 or tip_percent < 0:
        raise ValueError("total and tip_percent cannot be negative")
    grand = money(Decimal(str(total)) * (100 + Decimal(str(tip_percent))) / 100)
    share = (grand / people).quantize(PAISE, rounding="ROUND_DOWN")
    leftover = grand - share * people
    return {
        "grand_total": float(grand),
        "per_person": float(share),
        "first_person_pays": float(share + leftover),
    }


# ---------------------------------------------------------------- Indian number format
def format_inr(amount: float) -> str:
    """Format with Indian digit grouping: 1234567.5 -> '₹12,34,567.50'."""
    value = money(amount)
    sign = "-" if value < 0 else ""
    rupees, paise = f"{abs(value):.2f}".split(".")
    if len(rupees) > 3:
        head, tail = rupees[:-3], rupees[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        rupees = ",".join(groups + [tail])
    return f"{sign}₹{rupees}.{paise}"


_ONES = [
    "",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Eleven",
    "Twelve",
    "Thirteen",
    "Fourteen",
    "Fifteen",
    "Sixteen",
    "Seventeen",
    "Eighteen",
    "Nineteen",
]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _two_digits(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return (_TENS[n // 10] + " " + _ONES[n % 10]).strip()


def _three_digits(n: int) -> str:
    hundred, rest = divmod(n, 100)
    parts = []
    if hundred:
        parts.append(_ONES[hundred] + " Hundred")
    if rest:
        parts.append(_two_digits(rest))
    return " ".join(parts)


def amount_in_words(amount: float) -> str:
    """Indian-system words, as written on cheques: 'Rupees Twelve Lakh ... Only'."""
    value = money(amount)
    if value < 0:
        raise ValueError("amount cannot be negative")
    rupees = int(value)
    paise = int((value - rupees) * 100)

    parts = []
    crore, rupees = divmod(rupees, 10_000_000)
    lakh, rupees = divmod(rupees, 100_000)
    thousand, rupees = divmod(rupees, 1000)
    if crore:
        # crores above 99 are read with the same system, e.g. "One Hundred Twenty Crore"
        parts.append(amount_in_words(crore).removeprefix("Rupees ").removesuffix(" Only") + " Crore")
    if lakh:
        parts.append(_two_digits(lakh) + " Lakh")
    if thousand:
        parts.append(_two_digits(thousand) + " Thousand")
    if rupees:
        parts.append(_three_digits(rupees))

    words = " ".join(parts) if parts else "Zero"
    if paise:
        words += f" and {_two_digits(paise)} Paise"
    return f"Rupees {words} Only"
