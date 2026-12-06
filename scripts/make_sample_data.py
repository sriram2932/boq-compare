"""Generate the three sample bidder BOQs.

This script is only used to build the sample data in data/. It is not part
of the tool. Rates are made up for a made up project. The deliberate
features are: Beacon prices foundation concrete far below the other two,
Crestline prices floor tiling far above the other two, Beacon leaves the
paint item out, Apex leaves the window rate blank, and Crestline adds a
double door nobody else priced.
"""

import csv
from pathlib import Path

ITEMS = [
    ("P01", "Preliminaries", "Site establishment and hoarding", "lot", 1, 45000),
    ("P02", "Preliminaries", "Temporary water and power", "month", 12, 1800),
    ("P03", "Preliminaries", "Site safety and signage", "lot", 1, 12000),
    ("S01", "Substructure", "Excavation, basement", "m3", 850, 42),
    ("S02", "Substructure", "Grade 30 concrete, foundations", "m3", 320, 168),
    ("S03", "Substructure", "Reinforcement bar, high yield, substructure", "tonne", 48, 1250),
    ("S04", "Substructure", "Waterproofing membrane, basement", "m2", 640, 38),
    ("F01", "Superstructure", "Grade 35 concrete, columns and beams", "m3", 410, 185),
    ("F02", "Superstructure", "Reinforcement bar, high yield, superstructure", "tonne", 62, 1250),
    ("F03", "Superstructure", "Formwork, columns and beams", "m2", 2900, 46),
    ("F04", "Superstructure", "Precast concrete facade panels", "m2", 780, 320),
    ("F05", "Superstructure", "Structural steel, roof frame", "tonne", 18, 4200),
    ("N01", "Finishes", "Cement sand screed, 50mm", "m2", 1450, 28),
    ("N02", "Finishes", "Ceramic floor tiling, 600x600", "m2", 980, 86),
    ("N03", "Finishes", "Plaster, internal walls", "m2", 3200, 22),
    ("N04", "Finishes", "Paint, emulsion, 2 coats", "m2", 3400, 9.50),
    ("N05", "Finishes", "Timber door, single leaf", "nr", 42, 620),
    ("N06", "Finishes", "Aluminium windows, sliding", "m2", 210, 340),
    ("M01", "M&E", "Electrical wiring, points", "nr", 260, 95),
    ("M02", "M&E", "Air conditioning, split units", "nr", 24, 2850),
    ("M03", "M&E", "Plumbing, sanitary fittings", "nr", 36, 1450),
    ("M04", "M&E", "Fire alarm system", "lot", 1, 38500),
    ("E01", "External works", "Precast concrete drain, 300mm", "m", 180, 145),
    ("E02", "External works", "Turfing and landscaping", "m2", 900, 18),
]

# Small per-bidder variation on each base rate, so the totals are close
# but not identical. Factors are (Apex, Beacon, Crestline).
FACTORS = {
    "P01": (1.00, 1.02, 0.98), "P02": (1.00, 1.00, 1.03), "P03": (1.00, 0.97, 1.01),
    "S01": (1.00, 1.04, 0.99), "S02": (1.00, 0.57, 1.01), "S03": (1.00, 1.01, 0.99),
    "S04": (1.00, 0.98, 1.02), "F01": (1.00, 1.03, 0.97), "F02": (1.00, 0.99, 1.02),
    "F03": (1.00, 1.02, 0.98), "F04": (1.00, 0.92, 0.99), "F05": (1.00, 1.01, 1.04),
    "N01": (1.00, 1.03, 0.97), "N02": (1.00, 1.02, 2.44), "N03": (1.00, 0.98, 1.01),
    "N04": (1.00, None, 0.99), "N05": (1.00, 1.02, 0.98), "N06": (None, 1.01, 0.99),
    "M01": (1.00, 1.02, 1.00), "M02": (1.00, 0.99, 1.03), "M03": (1.00, 1.01, 0.97),
    "M04": (1.00, 1.02, 0.98), "E01": (1.00, 0.99, 1.02), "E02": (1.00, 1.03, 0.98),
}

BIDDERS = ["apex_builders", "beacon_construction", "crestline_contractors"]
EXTRA = ("X01", "Finishes", "Timber door, double leaf", "nr", 6, 980)

out_dir = Path(__file__).resolve().parent.parent / "data"
out_dir.mkdir(exist_ok=True)

for index, bidder in enumerate(BIDDERS):
    rows = []
    for code, trade, desc, unit, qty, base in ITEMS:
        factor = FACTORS[code][index]
        if factor is None:
            if code == "N06" and bidder == "apex_builders":
                rows.append([code, trade, desc, unit, qty, "", ""])
                continue
            continue  # Beacon skips the paint item entirely
        rate = round(base * factor, 2)
        rows.append([code, trade, desc, unit, qty, rate, round(qty * rate, 2)])
    if bidder == "crestline_contractors":
        code, trade, desc, unit, qty, rate = EXTRA
        rows.append([code, trade, desc, unit, qty, rate, round(qty * rate, 2)])
    with (out_dir / f"{bidder}.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Item", "Trade", "Description", "Unit", "Quantity", "Rate", "Amount"])
        writer.writerows(rows)
    print(f"Wrote {bidder}.csv with {len(rows)} rows")
