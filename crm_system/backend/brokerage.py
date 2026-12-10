"""Brokerage extraction: is a fee charged, and how much?"""
import re


def find_brokerage(text: str) -> str | None:
    """Return 'None', '1 month', '15 days', 'Half month', 'X%', 'Applicable', or None."""
    t = " ".join((text or "").split())
    low = t.lower()

    # explicit "no brokerage"
    if re.search(r"no\s+brokerage|zero\s+brokerage|without\s+brokerage|no\s+broker\b|"
                 r"brokerage\s*[:=]?\s*(?:no|none|na|n/?a|not\s+applicable|0\b)", low):
        return "None"

    # half month
    if re.search(r"half\s*(?:a\s*)?month(?:'?s)?\s*brokerage|brokerage\s*[:=]?\s*half", low):
        return "Half month"

    # percentage
    m = re.search(r"(\d+)\s*%\s*brokerage|brokerage\s*[:=]?\s*(\d+)\s*%", low)
    if m:
        n = m.group(1) or m.group(2)
        return f"{n}%"

    # days
    m = re.search(r"brokerage\s*[:=]?\s*-?\s*(\d+)\s*days?|(\d+)\s*days?\s*brokerage", low)
    if m:
        n = m.group(1) or m.group(2)
        return f"{n} days"

    # months
    m = re.search(r"brokerage\s*[:=]?\s*-?\s*(\d+)\s*months?|(\d+)\s*months?\s*brokerage|"
                  r"(\d+)\s*month(?:'?s)?\s*brokerage", low)
    if m:
        n = m.group(1) or m.group(2) or m.group(3)
        return f"{n} month" + ("s" if n != "1" else "")

    if re.search(r"brokerage\s*(?:applicable|charged|extra|payable)", low):
        return "Applicable"

    if "brokerage" in low:
        return "Applicable"

    return None


def selfcheck() -> None:
    cases = [
        ("No brokerage. 2BHK flat in Wakad, rent 18000", "None"),
        ("Without brokerage, fully furnished 1RK", "None"),
        ("Brokerage: 1 month. 2BHK available", "1 month"),
        ("Brokerage 15 days applicable", "15 days"),
        ("Brokerage:-1 month /20 days/15 days applicable", "1 month"),
        ("Half month brokerage, rent 12000", "Half month"),
        ("50% brokerage charged", "50%"),
        ("Brokerage applicable, contact owner", "Applicable"),
        ("2BHK flat for rent, 18000, Wakad", None),
        ("Brokerage: 2 months", "2 months"),
    ]
    for text, expected in cases:
        got = find_brokerage(text)
        assert got == expected, f"{got!r} != {expected!r} for {text!r}"
    print("selfcheck ok")


if __name__ == "__main__":
    selfcheck()
