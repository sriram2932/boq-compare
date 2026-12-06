# BOQ Compare

Comparing tenders is the part of the job nobody enjoys, and it is the part where a mistake costs the most. Three priced bills come back, each in its own format, each with its own wording, and the QS has to work out who is actually cheapest, line by line, before anyone signs an award. I used to do that in a spreadsheet, one item at a time, and it took an afternoon. This tool does the same comparison in a second, and it catches the things a tired eye misses: a rate that is far from the rest, an item someone forgot to price, and a total that only looks low because something is missing.

Give it two or more priced BOQs as CSV files, one file per bidder. It matches the items across the bidders, even when the wording differs slightly, and it reports the total for each bidder, the ranking by total and by trade, the rates that sit far from the median, and every item that was not priced by everyone.

## What it does

- **Matches items across bidders**: items are matched on their description, with the wording normalised first, so "Grade 30 concrete, foundations" and "grade 30 concrete foundations" are treated as the same item.
- **Ranks bidders by total**: the plain total for each bidder, lowest first.
- **Ranks bidders like for like**: the total over only the items every bidder priced. This is the number that matters, because a bidder who left an item out should not look cheaper than they are.
- **Ranks bidders by trade**: who is cheapest in preliminaries, in substructure, in finishes, and so on, so you can see where each bidder's price sits.
- **Flags outlier rates**: any rate more than 25% above or below the median rate for that item, adjustable with `--threshold`. A low outlier can mean a pricing error or a rate that will not hold. A high outlier can mean a bidder does not want the work.
- **Flags missing and unpriced items**: an item a bidder left out of their file, and an item they included with a blank or zero rate. Both are listed by name.
- **Flags items priced by only one bidder**: usually an extra item one bidder added, which the others never saw.
- **Flags quantity differences**: if two bidders priced different quantities for the same item, that is listed too, because the comparison is only fair on the same quantities.
- **Checks the amounts**: the amount is always quantity times rate. If the amount in the file disagrees, the tool warns and uses the recomputed figure.
- **Reports**: plain text on the screen, a Markdown report with `--markdown`, and the full comparison as JSON with `--json`.

## The results

These are the real numbers from the sample data in this repo. Three made up bidders priced the same 24 item bill for a made up 4-storey residential block: Apex Builders, Beacon Construction and Crestline Contractors.

### The headline

On plain totals, Apex is cheapest at SGD 1,344,050.00, Beacon is second at SGD 1,351,128.70, and Crestline is last at SGD 1,537,587.90. But that is not the whole story. Apex left the aluminium windows unpriced and Beacon left the paint out, so neither total is complete. On like for like totals, counting only the 22 items every bidder priced, Beacon is cheapest at SGD 1,279,014.70, then Apex at SGD 1,311,750.00, then Crestline at SGD 1,429,061.90. The ranking flips. That flip is the reason the tool reports both numbers: the plain total rewards whoever left the most out.

### The outliers

Two rates sit far from the rest:

| Item | Bidder | Rate | Median | Difference |
| --- | --- | --- | --- | --- |
| Ceramic floor tiling, 600x600 | Crestline Contractors | SGD 209.84 | SGD 87.72 | +139.2% |
| Grade 30 concrete, foundations | Beacon Construction | SGD 95.76 | SGD 168.00 | -43.0% |

Crestline's tiling rate is more than double the other two. On 980 m2 that adds about SGD 120,000 to their finishes total, which is most of why they are last overall. Beacon's foundation concrete is 43% below the median. At SGD 95.76 against SGD 168.00 and SGD 169.68, that reads like a pricing error, or a rate that will not survive the first pour. Either way it is worth a query to the bidder before any award, not a reason on its own to throw a tender out.

### Where each bidder is cheapest

| Trade | Cheapest | Most expensive |
| --- | --- | --- |
| Preliminaries | Crestline, SGD 78,468.00 | Beacon, SGD 79,140.00 |
| Substructure | Beacon, SGD 152,204.80 | Crestline, SGD 173,847.00 |
| Superstructure | Beacon, SGD 596,906.50 | Apex, SGD 611,950.00 |
| Finishes | Apex, SGD 253,620.00 | Crestline, SGD 450,174.40 |
| M&E | Crestline, SGD 183,516.00 | Beacon, SGD 184,902.00 |
| External works | Apex, SGD 42,300.00 | Beacon, SGD 42,525.00 |

Beacon is cheapest in substructure only because of that low concrete rate, and Crestline is most expensive in finishes only because of the tiling rate. Take those two rates out and the three bidders sit within a few thousand of each other on most trades. That is the pattern a tender report needs to show: not just who is cheapest, but why.

### Items not priced by everyone

- Paint, emulsion, 2 coats: Beacon Construction did not include it in their file at all.
- Aluminium windows, sliding: Apex Builders included the row but left the rate blank.
- Timber door, double leaf: only Crestline Contractors priced it, 6 nr at SGD 980.00. Nobody else saw the item, so it is not in the other two totals.

## Sample data

- `data/apex_builders.csv`, `data/beacon_construction.csv` and `data/crestline_contractors.csv` hold the three priced bills: 24 items across 6 trades, with the same quantities in each file.
- `examples/comparison.md` is the Markdown report the tool writes for the sample data, and `examples/comparison.json` is the same comparison as JSON.
- `scripts/make_sample_data.py` is the script that built the sample CSVs. It is only used to build the sample data, it is not part of the tool.
- All three bidders, the project and the rates are made up, to show the tool working. Nothing here is a real tender or a real price.

## How to run it

```bash
pip install -r requirements-dev.txt
python -m boq_compare compare data/apex_builders.csv data/beacon_construction.csv data/crestline_contractors.csv --names "Apex Builders" "Beacon Construction" "Crestline Contractors"
```

Your own files work the same way. Each CSV needs columns for description, unit, quantity and rate. The column names are flexible: `Description` or `Item description`, `Unit` or `UoM`, `Quantity` or `Qty`, `Rate` or `Unit rate`. Trade, item code and amount are optional. If you give an amount, the tool checks it against quantity times rate and warns if they disagree.

```bash
python -m boq_compare compare bidder-a.csv bidder-b.csv bidder-c.csv --names "Bidder A" "Bidder B" "Bidder C" --markdown report.md --json report.json
```

If you leave out `--names`, the bidder name comes from the file name. A tighter or looser outlier threshold:

```bash
python -m boq_compare compare a.csv b.csv --threshold 0.15
```

## How the numbers work

**Matching.** Each description is normalised before matching: lower case, punctuation dropped, extra spaces collapsed. Two wordings of the same item match. Two different items with the same wording do not stay separate, so keep your descriptions distinct.

**Median.** The median rate for an item is the middle rate of the bidders who priced it. With two bidders it is the average of the two. The median is used instead of the average because one wild rate should not move the centre.

**Outliers.** A rate is flagged when it sits more than the threshold from the median, 25% by default. With only two bidders, that means the two rates have to differ by more than 50% before either is flagged, because each one sits half the spread from the median. With three or more bidders the flag is sharper, which is why a tender comparison works best with three prices or more.

**Like for like.** The like for like total only counts items every bidder priced, with a rate above zero. An item anyone missed or left blank is left out of every bidder's like for like total, so the comparison stays fair.

**Trade totals.** A trade total is the sum of the priced items in that trade. A bidder who missed an item in a trade has a lower trade total, which is another reason to read the like for like ranking alongside the trade table.

## Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

35 tests, covering the CSV loader and its error cases, the median and spread maths, the outlier flags, missing and unpriced items, the like for like totals and the ranking flip they produce, the reports, and the CLI, including its error exit codes. Two bugs were found and fixed while building: the like for like total counted an item as priced by all when a bidder had no row for it at all, and the trade totals crashed on the same missing row. Both are covered by regression tests now.

## Scope, honestly

This is a portfolio tool, not tender advice. It compares priced bills and writes down what the numbers say. It does not read the contract, it does not know about qualifications, exclusions, alternative offers or the bidders' track records, and it cannot tell you who should win the job. A real tender evaluation needs those alongside this comparison, and the outlier flags are a prompt to ask the bidder a question, not a verdict.

It also compares rates, not value. The cheapest bidder on paper is not always the best choice, and a low rate that looks like an error can become a claim later. What is real here is the method: match the items, compare like for like, flag what sits far from the rest, and say plainly what was not priced. That is the analysis a QS does before the award recommendation gets written, and it is the piece I built because tender-compare already covers the same comparison as a web app, while this is the version that runs from the command line and drops straight into a report.
