"""Look for personal information before any text leaves this computer.

Identity numbers are confirmed with their official check digits, so ordinary numbers are rarely flagged.
Names and addresses are not detected.
"""
import re


def _luhn(d):
    total = sum(d[-1::-2]) + sum(sum(divmod(2 * x, 10)) for x in d[-2::-2])
    return 13 <= len(d) <= 19 and total % 10 == 0


def _tfn(d):
    return len(d) == 9 and sum(x * w for x, w in zip(d, (1, 4, 3, 7, 5, 8, 6, 9, 10))) % 11 == 0


def _medicare(d):
    return len(d) in (10, 11) and 2 <= d[0] <= 6 and sum(x * w for x, w in zip(d, (1, 3, 7, 9, 1, 3, 7, 9))) % 10 == d[8]


NUMBER = r"(?<![\w.,-])\d(?:[ -]?\d){%s}(?![\w-]|[.,]\d)"
RULES = [
    ("email address", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), None),
    ("phone number", re.compile(r"(?<![\w])(?:\+61 ?|\(?0)[2-478]\)?(?:[ -]?\d){8}(?!\d)"), None),
    ("payment card", re.compile(NUMBER % "12,18"), _luhn),
    ("Medicare number", re.compile(NUMBER % "9,10"), _medicare),
    ("tax file number", re.compile(NUMBER % "8"), _tfn),
]


def find(text):
    """Returns [(kind, matched text)]. Each part of the text is reported once."""
    found, taken = [], []
    for kind, pattern, valid in RULES:
        for m in pattern.finditer(text):
            digits = [int(c) for c in m[0] if c.isdigit()]
            if (valid is None or valid(digits)) and not any(m.start() < e and s < m.end() for s, e in taken):
                taken.append(m.span())
                found.append((kind, m[0]))
    return found
