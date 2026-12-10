"""Availability extraction: when is the flat free to move in?"""
import re


def _clean_date(s: str) -> str:
    s = s.strip().lower()
    for m in ("january", "february", "march", "april", "may", "june", "july",
              "august", "september", "october", "november", "december",
              "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec"):
        s = re.sub(r"\b" + m + r"\b", m.capitalize(), s)
    return s


def find_availability(text: str) -> str | None:
    """Return 'Immediately', '20 December', '1st Jan 2026', etc., or None."""
    t = " ".join((text or "").split())
    low = t.lower()

    if re.search(r"available\s+immediately|immediate\s+(?:possession|availability|shifting)|"
                 r"ready\s+to\s+move|ready\s+for\s+possession|vacant\s+now|available\s+now|"
                 r"immediate\s+occupancy", low):
        return "Immediately"

    m = re.search(r"available\s+from\s+([0-9]{1,2}(?:st|nd|rd|th)?\s+"
                  r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
                  r"(?:\s*,?\s*20\d{2})?)", low)
    if m:
        return _clean_date(m.group(1))

    m = re.search(r"available\s+from\s+(\d{1,2}[./-]\d{1,2}(?:[./-]\d{2,4})?)", low)
    if m:
        return m.group(1).strip()

    m = re.search(r"(?:possession|vacant)\s+(?:from|date|by)\s+"
                  r"([0-9]{1,2}(?:st|nd|rd|th)?\s+"
                  r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
                  r"(?:\s*,?\s*20\d{2})?)", low)
    if m:
        return _clean_date(m.group(1))

    m = re.search(r"from\s+(\d{1,2}(?:st|nd|rd|th)?\s+"
                  r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)", low)
    if m:
        return _clean_date(m.group(1))

    return None


def selfcheck() -> None:
    cases = [
        ("2BHK flat, available immediately, rent 18000", "Immediately"),
        ("Available from 20th December, 2BHK Wakad", "20th December"),
        ("Available from 1st Jan 2026", "1st Jan 2026"),
        ("Ready to move, 3BHK Hinjewadi", "Immediately"),
        ("Possession from 15th November", "15th November"),
        ("2BHK flat for rent, 18000, Wakad", None),
        ("Available from 01/12/2026", "01/12/2026"),
    ]
    for text, expected in cases:
        got = find_availability(text)
        assert got == expected, f"{got!r} != {expected!r} for {text!r}"
    print("selfcheck ok")


if __name__ == "__main__":
    selfcheck()
