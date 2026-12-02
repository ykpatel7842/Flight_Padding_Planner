"""Helpers for 'YYYY-MM' period strings."""


def add_months(period: str, n: int) -> str:
    y, m = map(int, period.split("-"))
    idx = y * 12 + (m - 1) + n
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def window(as_of: str, months: int) -> tuple[str, str]:
    """Trailing window of `months` months ending at (and including) as_of."""
    return add_months(as_of, -(months - 1)), as_of


def period_range(start: str, end: str) -> list[str]:
    out, p = [], start
    while p <= end:
        out.append(p)
        p = add_months(p, 1)
    return out
