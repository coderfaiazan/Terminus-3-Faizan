"""Ordering, deduplication, step classification, and the smoothed-loss curve."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_EVEN

DECAY = Decimal("0.9")
_Q6 = Decimal("0.000001")


def round6(value: Decimal) -> Decimal:
    """Round the smoothed loss to 6 decimal places."""
    return value.quantize(_Q6, rounding=ROUND_HALF_EVEN)


def order_events(events: list[dict]) -> list[dict]:
    """Put the collector stream into trainer order."""
    return sorted(
        events,
        key=lambda e: (e["run"], e["ts"], e["seq"]),
    )


def dedup_events(events: list[dict]) -> tuple[list[dict], int]:
    """Collapse retransmissions of the same collector record."""
    seen = set()
    kept = []
    dropped = 0
    for ev in events:
        key = (ev["run"], ev["kind"], ev["step"], ev["ts"])
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        kept.append(ev)
    return kept, dropped


def classify_step(step: int, cut: int | None, boundary: int) -> str:
    """Split an attempt's steps into replayed, orphaned, and valid work."""
    if step < boundary:
        return "replayed"
    if cut is not None and step >= cut:
        return "orphaned"
    return "valid"


def ema_series(pairs: list[tuple[object, float]]) -> list[tuple[object, Decimal]]:
    """Exponential moving average over the reconciled loss curve."""
    ema = Decimal("0")
    out = []
    for key, loss in pairs:
        d = Decimal(repr(loss))
        ema = round6(DECAY * ema + (Decimal("1") - DECAY) * d)
        out.append((key, ema))
    return out
