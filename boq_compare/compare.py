"""Compare priced BOQs line by line across bidders.

Items are matched by their normalised description, so small wording
differences do not split one item into two. For each matched item the
tool works out the median rate, how far each bidder sits from it, and
whether a rate is an outlier. Totals are ranked two ways: the plain total
and the like for like total, which only counts items every bidder priced,
so a bidder who left an item out does not look cheaper than they are.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from boq_compare.model import BidderBoq

DEFAULT_THRESHOLD = 0.25


@dataclass
class ItemComparison:
    key: str
    description: str
    trade: str
    unit: str
    quantities: dict[str, float]
    rates: dict[str, float | None]
    median_rate: float | None
    spread_pct: float | None
    deviations: dict[str, float]  # bidder -> (rate - median) / median
    flags: dict[str, str]  # bidder -> "", "HIGH", "LOW", "MISSING", "UNPRICED"
    bidder_count: int = 0

    @property
    def priced_by(self) -> list[str]:
        return [b for b, r in self.rates.items() if r is not None and r > 0]

    @property
    def priced_by_all(self) -> bool:
        return len(self.priced_by) == self.bidder_count


@dataclass
class Comparison:
    bidders: list[str]
    items: list[ItemComparison] = field(default_factory=list)
    threshold: float = DEFAULT_THRESHOLD

    @property
    def totals(self) -> dict[str, float]:
        return {name: self._totals[name] for name in self.bidders}

    @property
    def ranking(self) -> list[str]:
        return sorted(self.bidders, key=lambda b: self._totals[b])

    @property
    def like_for_like_totals(self) -> dict[str, float]:
        totals = {name: 0.0 for name in self.bidders}
        for item in self.items:
            if not item.priced_by_all:
                continue
            for name in self.bidders:
                totals[name] += item.quantities[name] * (item.rates[name] or 0.0)
        return totals

    @property
    def like_for_like_ranking(self) -> list[str]:
        totals = self.like_for_like_totals
        return sorted(self.bidders, key=lambda b: totals[b])

    @property
    def trade_totals(self) -> dict[str, dict[str, float]]:
        trades: dict[str, dict[str, float]] = {}
        for item in self.items:
            bucket = trades.setdefault(item.trade, {n: 0.0 for n in self.bidders})
            for name in self.bidders:
                rate = item.rates.get(name)
                if rate is not None:
                    bucket[name] += item.quantities[name] * rate
        return trades

    @property
    def trade_rankings(self) -> dict[str, list[str]]:
        return {
            trade: sorted(totals, key=lambda b: totals[b])
            for trade, totals in self.trade_totals.items()
        }

    @property
    def outliers(self) -> list[tuple[ItemComparison, str, float, float]]:
        """(item, bidder, rate, deviation) for every flagged rate."""
        found = []
        for item in self.items:
            for name in self.bidders:
                flag = item.flags.get(name, "")
                if flag in ("HIGH", "LOW"):
                    found.append((item, name, item.rates[name], item.deviations[name]))
        return found

    @property
    def missing(self) -> list[tuple[ItemComparison, str]]:
        return [
            (item, name)
            for item in self.items
            for name in self.bidders
            if item.flags.get(name) == "MISSING"
        ]

    @property
    def unpriced(self) -> list[tuple[ItemComparison, str]]:
        return [
            (item, name)
            for item in self.items
            for name in self.bidders
            if item.flags.get(name) == "UNPRICED"
        ]

    @property
    def only_one_bidder(self) -> list[ItemComparison]:
        return [item for item in self.items if len(item.priced_by) == 1]

    @property
    def quantity_mismatches(self) -> list[ItemComparison]:
        return [
            item
            for item in self.items
            if len(set(item.quantities.values())) > 1
        ]


def compare(boqs: list[BidderBoq], threshold: float = DEFAULT_THRESHOLD) -> Comparison:
    """Match the BOQs and compare every item across the bidders."""
    if len(boqs) < 2:
        raise ValueError("Need at least two BOQs to compare")
    names = [boq.name for boq in boqs]
    if len(set(names)) != len(names):
        raise ValueError(f"Bidder names must be unique, got: {', '.join(names)}")
    if not 0 < threshold < 1:
        raise ValueError("Threshold must be between 0 and 1, for example 0.25")

    matched: dict[str, dict[str, object]] = {}
    for boq in boqs:
        for item in boq.items:
            bucket = matched.setdefault(
                item.key,
                {
                    "description": item.description,
                    "trade": item.trade,
                    "unit": item.unit,
                    "quantities": {},
                    "rates": {},
                },
            )
            bucket["quantities"][boq.name] = item.quantity
            bucket["rates"][boq.name] = item.rate

    comparison = Comparison(bidders=names, threshold=threshold)
    comparison._totals = {boq.name: boq.total for boq in boqs}

    for key, bucket in matched.items():
        rates = bucket["rates"]
        priced = [r for r in rates.values() if r is not None and r > 0]
        median = statistics.median(priced) if len(priced) >= 2 else None
        spread = None
        if median and len(priced) >= 2:
            spread = (max(priced) - min(priced)) / median * 100
        deviations: dict[str, float] = {}
        flags: dict[str, str] = {}
        for name in names:
            rate = rates.get(name)
            if name not in rates:
                flags[name] = "MISSING"
            elif rate is None or rate == 0:
                flags[name] = "UNPRICED"
            elif median is not None:
                deviation = (rate - median) / median
                deviations[name] = deviation
                if deviation > threshold:
                    flags[name] = "HIGH"
                elif deviation < -threshold:
                    flags[name] = "LOW"
                else:
                    flags[name] = ""
        comparison.items.append(
            ItemComparison(
                key=key,
                description=bucket["description"],
                trade=bucket["trade"],
                unit=bucket["unit"],
                quantities=bucket["quantities"],
                rates=rates,
                median_rate=median,
                spread_pct=spread,
                deviations=deviations,
                flags=flags,
                bidder_count=len(names),
            )
        )
    comparison.items.sort(key=lambda i: (i.trade, i.description))
    return comparison
