"""Plain text, Markdown and JSON reports for a BOQ comparison."""

from __future__ import annotations

import json

from boq_compare.compare import Comparison

MONEY = "SGD {:,.2f}"


def _money(value: float) -> str:
    return MONEY.format(value)


def to_dict(comparison: Comparison) -> dict:
    return {
        "bidders": comparison.bidders,
        "threshold": comparison.threshold,
        "totals": {b: round(v, 2) for b, v in comparison.totals.items()},
        "ranking": comparison.ranking,
        "like_for_like_totals": {
            b: round(v, 2) for b, v in comparison.like_for_like_totals.items()
        },
        "like_for_like_ranking": comparison.like_for_like_ranking,
        "trade_totals": {
            trade: {b: round(v, 2) for b, v in totals.items()}
            for trade, totals in comparison.trade_totals.items()
        },
        "trade_rankings": comparison.trade_rankings,
        "items": [
            {
                "description": item.description,
                "trade": item.trade,
                "unit": item.unit,
                "quantities": item.quantities,
                "rates": item.rates,
                "median_rate": item.median_rate,
                "spread_pct": (
                    round(item.spread_pct, 1)
                    if item.spread_pct is not None
                    else None
                ),
                "flags": item.flags,
            }
            for item in comparison.items
        ],
        "outliers": [
            {
                "description": item.description,
                "bidder": name,
                "rate": rate,
                "deviation_pct": round(deviation * 100, 1),
            }
            for item, name, rate, deviation in comparison.outliers
        ],
        "missing": [
            {"description": item.description, "bidder": name}
            for item, name in comparison.missing
        ],
        "unpriced": [
            {"description": item.description, "bidder": name}
            for item, name in comparison.unpriced
        ],
    }


def render_text(comparison: Comparison) -> str:
    lines = ["BOQ comparison", "", "Totals"]
    for name in comparison.ranking:
        lines.append(f"  {name}: {_money(comparison.totals[name])}")
    lines.append("")
    lines.append("Ranking by total (lowest first)")
    for place, name in enumerate(comparison.ranking, start=1):
        lines.append(f"  {place}. {name} ({_money(comparison.totals[name])})")
    lines.append("")
    lines.append("Like for like totals (only items every bidder priced)")
    for name in comparison.like_for_like_ranking:
        lines.append(f"  {name}: {_money(comparison.like_for_like_totals[name])}")
    lines.append("")
    lines.append("Ranking by trade (lowest first)")
    for trade in sorted(comparison.trade_totals):
        ranked = comparison.trade_rankings[trade]
        totals = comparison.trade_totals[trade]
        lines.append(
            f"  {trade}: "
            + ", ".join(f"{name} {_money(totals[name])}" for name in ranked)
        )
    lines.append("")
    lines.append("Outliers (rate more than "
                 f"{comparison.threshold * 100:.0f}% from the median)")
    if comparison.outliers:
        for item, name, rate, deviation in comparison.outliers:
            direction = "high" if deviation > 0 else "low"
            lines.append(
                f"  {item.description}: {name} {_money(rate)} "
                f"({deviation * 100:+.1f}% {direction}, "
                f"median {_money(item.median_rate)})"
            )
    else:
        lines.append("  None")
    lines.append("")
    lines.append("Items not priced by every bidder")
    problems = comparison.missing + comparison.unpriced
    if problems:
        for item, name in problems:
            lines.append(f"  {item.description}: {name} "
                         f"({item.flags[name].lower()})")
    else:
        lines.append("  None, every item was priced by every bidder")
    if comparison.only_one_bidder:
        lines.append("")
        lines.append("Items priced by only one bidder")
        for item in comparison.only_one_bidder:
            lines.append(f"  {item.description}: only {item.priced_by[0]}")
    if comparison.quantity_mismatches:
        lines.append("")
        lines.append("Quantities differ between bidders")
        for item in comparison.quantity_mismatches:
            qtys = ", ".join(
                f"{name} {qty:g}" for name, qty in item.quantities.items()
            )
            lines.append(f"  {item.description}: {qtys}")
    return "\n".join(lines) + "\n"


def render_markdown(comparison: Comparison) -> str:
    lines = ["# BOQ comparison", ""]
    lines.append("## Totals")
    lines.append("")
    lines.append("| Bidder | Total | Like for like |")
    lines.append("| --- | --- | --- |")
    for name in comparison.ranking:
        lines.append(
            f"| {name} | {_money(comparison.totals[name])} | "
            f"{_money(comparison.like_for_like_totals[name])} |"
        )
    lines.append("")
    lines.append("Lowest total: "
                 f"{comparison.ranking[0]}. Lowest like for like: "
                 f"{comparison.like_for_like_ranking[0]}.")
    lines.append("")
    lines.append("## Ranking by trade")
    lines.append("")
    lines.append("| Trade | " + " | ".join(comparison.bidders) + " |")
    lines.append("| --- | " + " | ".join("---" for _ in comparison.bidders) + " |")
    for trade in sorted(comparison.trade_totals):
        totals = comparison.trade_totals[trade]
        lines.append(
            "| " + trade + " | "
            + " | ".join(_money(totals[name]) for name in comparison.bidders)
            + " |"
        )
    lines.append("")
    lines.append(
        f"## Outliers (rate more than {comparison.threshold * 100:.0f}% "
        "from the median)"
    )
    lines.append("")
    if comparison.outliers:
        lines.append("| Item | Bidder | Rate | Median | Difference |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item, name, rate, deviation in comparison.outliers:
            lines.append(
                f"| {item.description} | {name} | {_money(rate)} | "
                f"{_money(item.median_rate)} | {deviation * 100:+.1f}% |"
            )
    else:
        lines.append("None.")
    lines.append("")
    lines.append("## Items not priced by every bidder")
    lines.append("")
    problems = comparison.missing + comparison.unpriced
    if problems:
        for item, name in problems:
            lines.append(
                f"- {item.description}: {name} "
                f"({item.flags[name].lower()})"
            )
    else:
        lines.append("None. Every item was priced by every bidder.")
    lines.append("")
    lines.append("## Line by line")
    lines.append("")
    header = "| Item | Trade | Unit | Qty | " + " | ".join(
        f"{name} rate" for name in comparison.bidders
    ) + " | Median | Spread |"
    lines.append(header)
    lines.append("| --- | --- | --- | --- | " + " | ".join(
        "---" for _ in comparison.bidders
    ) + " | --- | --- |")
    for item in comparison.items:
        rates = " | ".join(
            _money(item.rates[name])
            if item.rates.get(name) is not None
            else item.flags.get(name, "").lower() or "-"
            for name in comparison.bidders
        )
        median = _money(item.median_rate) if item.median_rate else "-"
        spread = (
            f"{item.spread_pct:.1f}%" if item.spread_pct is not None else "-"
        )
        qty = next(iter(item.quantities.values()))
        lines.append(
            f"| {item.description} | {item.trade} | {item.unit} | "
            f"{qty:g} | {rates} | {median} | {spread} |"
        )
    lines.append("")
    lines.append(
        "Like for like totals only count items every bidder priced, so a "
        "bidder who left an item out does not look cheaper than they are. "
        "Outliers are worth a query to the bidder before any award, not a "
        "reason on their own to throw a tender out."
    )
    return "\n".join(lines) + "\n"


def render_json(comparison: Comparison) -> str:
    return json.dumps(to_dict(comparison), indent=2) + "\n"
