"""Pure stats calculation helpers for GitHub contribution calendars."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")


def compute_ist_window(today_ist: date | None = None) -> tuple[str, str, str]:
    """Return (from_iso, to_iso, today_str) for the last 365 days ending today in IST."""
    end_date = today_ist or datetime.now(IST).date()
    start_date = end_date - timedelta(days=364)

    from_dt = datetime.combine(start_date, time(0, 0, 0), tzinfo=IST)
    to_dt = datetime.combine(end_date, time(23, 59, 59), tzinfo=IST)
    return from_dt.isoformat(), to_dt.isoformat(), end_date.isoformat()


def _quantile(sorted_vals: list[int], q: float) -> int:
    """Compute a simple inclusive integer quantile on a sorted non-empty list."""
    if not sorted_vals:
        return 0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = (len(sorted_vals) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return int(sorted_vals[lo])
    val = sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)
    return max(1, int(round(val)))


def compute_quartiles(counts: list[int]) -> list[int]:
    """Return [q1, q2, q3] thresholds computed from non-zero contribution days."""
    nonzero = sorted(c for c in counts if c > 0)
    if not nonzero:
        return [1, 2, 3]
    q1 = _quantile(nonzero, 0.25)
    q2 = max(q1 + 1, _quantile(nonzero, 0.50))
    q3 = max(q2 + 1, _quantile(nonzero, 0.75))
    return [q1, q2, q3]


def _last_12_months(end_date: date) -> list[tuple[int, int]]:
    """Return the most recent 12 (year, month) pairs in ascending chronological order."""
    y, m = end_date.year, end_date.month
    months: list[tuple[int, int]] = []
    for _ in range(12):
        months.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    months.reverse()
    return months


def compute_stats(
    calendar: dict,
    public_repo_count: int,
    today_str: str | None = None,
) -> dict:
    """Compute derived metrics from a GraphQL contributionCalendar payload."""
    weeks = calendar.get("weeks") or []
    day_map: dict[str, int] = {}
    for week in weeks:
        for d in week.get("contributionDays") or []:
            ds = d.get("date")
            if ds:
                day_map[ds] = int(d.get("contributionCount") or 0)

    if not day_map:
        raise ValueError("Contribution calendar contains no days.")

    sorted_dates = sorted(day_map.keys())
    end_str = today_str or sorted_dates[-1]
    end_date = date.fromisoformat(end_str)

    # Filter to dates up to end_str
    ordered = [(ds, day_map[ds]) for ds in sorted_dates if ds <= end_str]
    counts = [c for _, c in ordered]

    total_contributions = int(calendar.get("totalContributions", sum(counts)))
    active_days = sum(1 for c in counts if c > 0)
    total_days = len(ordered)

    # Longest streak across window
    longest_streak = 0
    longest_start = None
    longest_end = None
    run = 0
    run_start = None
    prev_date: date | None = None

    for ds, c in ordered:
        cur = date.fromisoformat(ds)
        if c > 0:
            if prev_date is not None and (cur - prev_date).days == 1 and run > 0:
                run += 1
            else:
                run = 1
                run_start = ds
            if run > longest_streak:
                longest_streak = run
                longest_start = run_start
                longest_end = ds
        else:
            run = 0
            run_start = None
        prev_date = cur

    # Current streak: if today (IST) has 0 contributions, start from yesterday
    # so the 06:00 IST morning Action never resets the streak to 0.
    anchor = end_date
    if day_map.get(anchor.isoformat(), 0) == 0:
        anchor = anchor - timedelta(days=1)

    current_streak = 0
    while day_map.get(anchor.isoformat(), 0) > 0:
        current_streak += 1
        anchor = anchor - timedelta(days=1)

    # Busiest day
    busiest_date, busiest_count = max(ordered, key=lambda item: (item[1], item[0]))

    # Monthly totals for strictly the most recent 12 calendar months
    month_sums: dict[tuple[int, int], int] = defaultdict(int)
    for ds, c in ordered:
        d = date.fromisoformat(ds)
        month_sums[(d.year, d.month)] += c

    last_12 = _last_12_months(end_date)
    monthly_totals = []
    for idx, (y, m) in enumerate(last_12):
        label = date(y, m, 1).strftime("%b")
        monthly_totals.append({
            "month": f"{y:04d}-{m:02d}",
            "label": label,
            "count": int(month_sums.get((y, m), 0)),
            "is_current": idx == len(last_12) - 1,
        })

    quartiles = compute_quartiles(counts)

    return {
        "updated_at": datetime.now(IST).isoformat(),
        "window_end": end_str,
        "public_repo_count": int(public_repo_count),
        "total_contributions": total_contributions,
        "active_days": active_days,
        "total_days": total_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "longest_streak_start": longest_start,
        "longest_streak_end": longest_end,
        "busiest_day": {"date": busiest_date, "count": busiest_count},
        "heatmap_quartiles": quartiles,
        "monthly_totals": monthly_totals,
        "weeks": weeks,
    }
