"""Load priced bills of quantities from CSV files.

One file per bidder. Each row is one priced item: a description, a trade,
a unit, a quantity and a rate. The amount is always quantity times rate;
if the file also gives an amount and it disagrees, the tool warns and uses
the recomputed figure, because a tender comparison has to compare like
with like.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

HEADER_ALIASES = {
    "code": {"code", "item", "item no", "item no.", "ref", "reference"},
    "description": {"description", "desc", "item description", "work description"},
    "trade": {"trade", "section", "element", "package"},
    "unit": {"unit", "uom"},
    "quantity": {"quantity", "qty", "qty."},
    "rate": {"rate", "unit rate", "price"},
    "amount": {"amount", "total", "sum"},
}

REQUIRED = ("description", "unit", "quantity", "rate")


def normalise_description(text: str) -> str:
    """Make two wordings of the same item match.

    Lower case, drop punctuation, collapse spaces. So "Grade 30 concrete,
    foundations" and "grade 30 concrete foundations" are the same item.
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_number(raw, field: str, row_no: int):
    """Parse a number that may carry $, commas, SGD or brackets for negatives."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text == "":
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.replace("$", "").replace("SGD", "").replace(",", "")
    text = text.strip("()").strip()
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"Row {row_no}: {field} {raw!r} is not a number")
    return -value if negative else value


@dataclass
class BoqItem:
    code: str
    description: str
    trade: str
    unit: str
    quantity: float
    rate: float | None
    amount: float

    @property
    def key(self) -> str:
        return normalise_description(self.description)


@dataclass
class BidderBoq:
    name: str
    items: list[BoqItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def total(self) -> float:
        return sum(item.amount for item in self.items)


def _map_headers(fieldnames, path: Path) -> dict[str, str]:
    mapping = {}
    for raw in fieldnames or []:
        name = raw.strip().lower()
        for field, aliases in HEADER_ALIASES.items():
            if name in aliases and field not in mapping:
                mapping[field] = raw
    missing = [f for f in REQUIRED if f not in mapping]
    if missing:
        raise ValueError(
            f"{path}: missing required column(s): {', '.join(missing)}. "
            f"Found columns: {', '.join(fieldnames or [])}"
        )
    return mapping


def load_boq(path: str | Path, bidder: str | None = None) -> BidderBoq:
    """Load one bidder's priced BOQ from a CSV file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No such file: {path}")
    name = bidder or path.stem.replace("_", " ").replace("-", " ").title()
    boq = BidderBoq(name=name)
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        mapping = _map_headers(reader.fieldnames, path)
        for row_no, row in enumerate(reader, start=2):
            raw_desc = (row.get(mapping["description"]) or "").strip()
            if not raw_desc:
                continue
            quantity = parse_number(row.get(mapping["quantity"]), "quantity", row_no)
            rate = parse_number(row.get(mapping["rate"]), "rate", row_no)
            if quantity is None:
                raise ValueError(f"{path} row {row_no}: quantity is blank")
            if quantity <= 0:
                raise ValueError(f"{path} row {row_no}: quantity must be above zero")
            supplied = None
            if "amount" in mapping:
                supplied = parse_number(row.get(mapping["amount"]), "amount", row_no)
            amount = quantity * rate if rate is not None else 0.0
            if supplied is not None and rate is not None:
                if abs(supplied - amount) > max(0.05, 0.001 * abs(amount)):
                    boq.warnings.append(
                        f"Row {row_no} ({raw_desc}): amount in file "
                        f"SGD {supplied:,.2f} does not match quantity x rate "
                        f"SGD {amount:,.2f}; using the recomputed figure"
                    )
            boq.items.append(
                BoqItem(
                    code=(row.get(mapping["code"]) or "").strip()
                    if "code" in mapping
                    else "",
                    description=raw_desc,
                    trade=(row.get(mapping["trade"]) or "").strip()
                    if "trade" in mapping
                    else "Unclassified",
                    unit=(row.get(mapping["unit"]) or "").strip(),
                    quantity=quantity,
                    rate=rate,
                    amount=amount,
                )
            )
    if not boq.items:
        raise ValueError(f"{path}: no priced items found")
    return boq
