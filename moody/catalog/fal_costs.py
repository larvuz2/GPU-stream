# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What fal's models cost Moody, and what each plan and credit pack of `catalog.json` buys of them and earns on them.

The table is `fal_costs.json` beside this file: one entry per fal endpoint
that matters to Moody, with fal's unit and unit price (`unit`, `unit_price`,
as fal's pricing API gives them), a standard job of its kind (`job`, such as
one 1K image or a 5 s 720p clip with sound) and what that job costs Moody
(`job_usd`), the margin item a call of it is charged under (`item`, what
`service.fal_item` gives for its fal category), the day it was checked, the
page its price was read from, and whether the job's cost was read from fal
(`verified`) or derived from what fal does not state per job (a token-billed
model, a price only fal's API gives).

A call is charged as the control plane charges it (`service.Sessions.price`):
`cost_usd * (1 + percent / 100) / credit_usd` credits, the percent being the
margin item's (the catalog's default here; the operator's overrides live in the
database, so `--margin images=50` stands in for one). A pack's credits cost
the person `usd / credits` each. A plan gives credits a week (`week_credits`,
an allowance spent before any extra credits) for a monthly price, so its
credits cost `usd` over a month of them, a year's weeks over its months
(`month_credits`, the control plane's `offers.month_credits`), and what it
buys of a model is counted in a week. A job earns Moody
`1 - job_usd / (credits * usd_per_credit)` of what the person paid for the
credits it took, before card fees and before credits that are never spent.

```text
python moody/catalog/fal_costs.py               # headline models, as text
python moody/catalog/fal_costs.py --all --json  # every model, as JSON
python moody/catalog/fal_costs.py --margin videos=30 --margin images=50
FAL_KEY=... python moody/catalog/fal_costs.py --refresh
```

`--refresh` asks fal's pricing API (`GET https://api.fal.ai/v1/models/pricing`
with up to ten `endpoint_id` parameters a request, the key in `Authorization:
Key <FAL_KEY>`) for every endpoint of the table and writes what changed. Where
a job is a fixed count of fal's unit (`job_units`: images, seconds, thousands
of tokens or characters), its cost is recomputed from the new price. Where it
is not (a price by resolution tier, by tokens of an image, or with input fees),
fal's API gives only one base price, so a changed price marks the entry
unverified with the day it changed, and its job is read again by hand from the
model's page (`source`, the "Pricing" or "Your request will cost" text) before
`job_usd` and `verified` are set. A model fal no longer prices is reported and
left as it was. A new model joins the table by hand, from fal's listing
(`GET https://api.fal.ai/v1/models?category=<category>`, which needs no key)
and its page, with `headline` set where it belongs in the short table.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
TABLE = HERE / "fal_costs.json"
CATALOG = HERE.parent / "catalog.json"
PRICING_URL = "https://api.fal.ai/v1/models/pricing"
# fal's pricing API takes several endpoints a request; it refuses a key that asks too often (429)
PRICES_PER_REQUEST = 10
# The longest one wait for fal's pricing API is honored, and the most waits before a refresh gives up
RETRY_SECONDS = 30.0
RETRIES = 6
WEEKS_PER_YEAR = 52
MONTHS_PER_YEAR = 12


def month_credits(week_credits: float) -> float:
    """A week's credits as a month's: a year's weeks of them over its months, as the control plane reckons a plan."""
    return week_credits * WEEKS_PER_YEAR / MONTHS_PER_YEAR


@dataclass(frozen=True)
class Offer:
    """A plan or a credit pack: what the person pays for it, in dollars, and the credits it gives.

    A pack's `credits` are what it grants once for its `usd`; a plan's are
    its credits a week, for `usd` a month.
    """

    id: str
    name: str
    usd: float
    credits: float
    kind: str

    @property
    def usd_per_credit(self) -> float:
        """What one of its credits costs the person: a pack's price over its credits, a plan's over a month of its weeks."""
        return self.usd / (month_credits(self.credits) if self.kind == "plan" else self.credits)


def offers(catalog: dict[str, Any]) -> list[Offer]:
    """The catalog's plans, with their credits a week, then its credit packs, each as an `Offer`."""
    plans = [Offer(plan["id"], plan["name"], float(plan["usd"]), float(plan["week_credits"]), "plan") for plan in catalog["plans"]]
    packs = [
        Offer(pack["id"], f"{pack['credits']:,} credits", float(pack["usd"]), float(pack["credits"]), "pack")
        for pack in catalog["credit_packs"]
    ]
    return plans + packs


def margins(catalog: dict[str, Any], overrides: dict[str, float]) -> dict[str, float]:
    """Each margin item's percent: the catalog's default, unless overridden."""
    percents = {item["id"]: float(item["percent"]) for item in catalog["margins"]}
    unknown = set(overrides) - set(percents)
    if unknown:
        raise SystemExit(f"No such margin item: {', '.join(sorted(unknown))} (the catalog has {', '.join(percents)})")
    return {**percents, **overrides}


def job_credits(job_usd: float, percent: float, credit_usd: float) -> float:
    """What a job that cost Moody `job_usd` is charged, in credits to three decimals, as `Sessions.price` charges it."""
    return round(job_usd * (1 + percent / 100) / credit_usd, 3)


def gross_margin(job_usd: float, credits: float, offer: Offer) -> float:
    """The share of what the person paid for a job's credits on this offer that Moody keeps after fal's cost."""
    paid = credits * offer.usd_per_credit
    return 1 - job_usd / paid


def report(table: dict[str, Any], catalog: dict[str, Any], percents: dict[str, float], every: bool) -> dict[str, Any]:
    """The per-offer economics: what each offer pays per dollar of fal cost by item, and each model's jobs and margin."""
    credit_usd = float(catalog["credit_usd"])
    sold = offers(catalog)
    per_dollar = {
        item: {
            offer.id: {
                "usd_paid": round((1 + percent / 100) / credit_usd * offer.usd_per_credit, 4),
                "margin": round(1 - credit_usd / ((1 + percent / 100) * offer.usd_per_credit), 4),
            }
            for offer in sold
        }
        for item, percent in percents.items()
    }
    rows = []
    for model in table["models"]:
        if model["job_usd"] is None or not (every or model["headline"]):
            continue
        credits = job_credits(model["job_usd"], percents[model["item"]], credit_usd)
        rows.append({
            "id": model["id"],
            "kind": model["kind"],
            "item": model["item"],
            "job": model["job"],
            "job_usd": model["job_usd"],
            "verified": model["verified"],
            "credits": credits,
            "offers": {
                offer.id: {"jobs": math.floor(offer.credits / credits), "margin": round(gross_margin(model["job_usd"], credits, offer), 4)}
                for offer in sold
            },
        })
    return {
        "checked": table["checked"],
        "credit_usd": credit_usd,
        "margins": percents,
        "offers": [{**offer.__dict__, "usd_per_credit": round(offer.usd_per_credit, 6)} for offer in sold],
        "per_dollar_of_cost": per_dollar,
        "models": rows,
    }


def text(result: dict[str, Any]) -> str:
    """The report as plain text: the offers, what each pays per dollar of fal cost, and each model's jobs and margin."""
    sold = result["offers"]
    lines = [f"fal prices checked {result['checked']}; a credit is ${result['credit_usd']} at list", ""]
    lines.append("Offers: " + "; ".join(
        f"{o['name']} ${o['usd']:g}{' a month' if o['kind'] == 'plan' else ''} = {o['credits']:,.0f} credits"
        f"{' a week' if o['kind'] == 'plan' else ''} (${o['usd_per_credit']:.5f} each)"
        for o in sold
    ))
    lines += ["", "Paid per $1 of fal cost, and Moody's gross margin, by margin item:"]
    lines.append(f"{'item':<11}{'%':>5}  " + "".join(f"{o['id']:>16}" for o in sold))
    for item, by_offer in result["per_dollar_of_cost"].items():
        cells = "".join(f"{'$%.3f %4.1f%%' % (by_offer[o['id']]['usd_paid'], 100 * by_offer[o['id']]['margin']):>16}" for o in sold)
        lines.append(f"{item:<11}{result['margins'][item]:>5g}  {cells}")
    lines += ["", "Jobs each offer's credits buy, a plan's in a week (margin on plans); * = cost derived, not read from fal:"]
    plans = [o for o in sold if o["kind"] == "plan"]
    header = f"{'model':<48}{'job $':>8}{'credits':>9}" + "".join(f"{o['id']:>11}" for o in sold)
    header += "".join(f"{'m ' + o['id']:>9}" for o in plans)
    lines.append(header)
    for row in result["models"]:
        name = ("" if row["verified"] else "*") + row["id"]
        cells = "".join(f"{row['offers'][o['id']]['jobs']:>11,}" for o in sold)
        cells += "".join(f"{100 * row['offers'][o['id']]['margin']:>8.1f}%" for o in plans)
        lines.append(f"{name[:47]:<48}{row['job_usd']:>8.3f}{row['credits']:>9.1f}{cells}")
        lines.append(f"    {row['kind']}, {row['item']}: {row['job']}")
    return "\n".join(lines)


def ask_prices(endpoints: list[str], key: str) -> dict[str, dict[str, Any]]:
    """fal's price of each of these endpoints that it prices, by endpoint, asked ten at a time.

    A batch fal refuses (one of its endpoints is not priced) is asked again
    one endpoint at a time, so the rest are still priced.

    Raises:
        SystemExit: fal kept asking to be asked later past `RETRIES` waits.
    """

    def get(batch: list[str]) -> dict[str, Any] | None:
        url = PRICING_URL + "?" + urllib.parse.urlencode([("endpoint_id", endpoint) for endpoint in batch])
        for _ in range(RETRIES):
            request = urllib.request.Request(url, headers={"Authorization": f"Key {key}", "User-Agent": "fal-costs"})
            try:
                with urllib.request.urlopen(request, timeout=60) as answer:
                    return json.load(answer)
            except urllib.error.HTTPError as error:
                if error.code != 429:
                    return None
                said = error.headers.get("retry-after") or ""
                time.sleep(min(float(said) if said.replace(".", "", 1).isdigit() else 5.0, RETRY_SECONDS))
        raise SystemExit("fal's pricing API kept answering 429; try again later")

    prices: dict[str, dict[str, Any]] = {}
    for start in range(0, len(endpoints), PRICES_PER_REQUEST):
        batch = endpoints[start:start + PRICES_PER_REQUEST]
        answers = [get(batch)]
        if answers[0] is None:
            answers = [get([endpoint]) for endpoint in batch]
        for answer in answers:
            for price in (answer or {}).get("prices") or []:
                prices[str(price["endpoint_id"])] = price
    return prices


def refreshed(table: dict[str, Any], prices: dict[str, dict[str, Any]], today: str) -> tuple[dict[str, Any], list[str]]:
    """The table with fal's new prices applied, and a line for each change, per `--refresh` in the module docblock."""
    changes = []
    for model in table["models"]:
        price = prices.get(model["id"])
        if price is None:
            changes.append(f"{model['id']}: fal gave no price; left as it was")
            continue
        unit, usd = str(price["unit"]), float(price["unit_price"])
        if (unit, usd) != (model["unit"], model["unit_price"]):
            changes.append(f"{model['id']}: ${model['unit_price']} per {model['unit']} -> ${usd} per {unit}")
            if model["job_units"] is not None and unit == model["unit"]:
                model["job_usd"] = round(usd * model["job_units"], 6)
            else:
                model["verified"] = False
                model["note"] = f"fal's price changed on {today}: read the job's cost again from its page. " + model["note"]
            model["unit"], model["unit_price"] = unit, usd
        model["checked"] = today
    table["checked"] = today
    return table, changes


def main(argv: list[str] | None = None) -> None:
    """Print the report, or refresh the table's prices from fal's pricing API with `--refresh`."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--all", action="store_true", help="every model of the table, not only the headline ones")
    parser.add_argument("--margin", action="append", default=[], metavar="ITEM=PERCENT", help="a margin item's percent, for a what-if")
    parser.add_argument("--catalog", type=Path, default=CATALOG, help="the catalog whose plans and packs are priced")
    parser.add_argument("--table", type=Path, default=TABLE, help="the table of fal costs")
    parser.add_argument("--refresh", action="store_true", help="update the table's prices from fal (needs FAL_KEY)")
    arguments = parser.parse_args(argv)
    table = json.loads(arguments.table.read_text())
    if arguments.refresh:
        key = os.environ.get("FAL_KEY")
        if not key:
            raise SystemExit("--refresh needs FAL_KEY")
        today = datetime.date.today().isoformat()
        table, changes = refreshed(table, ask_prices([model["id"] for model in table["models"]], key), today)
        arguments.table.write_text(json.dumps(table, indent=1, ensure_ascii=False) + "\n")
        print("\n".join(changes) or "No price changed.", file=sys.stderr)
    catalog = json.loads(arguments.catalog.read_text())
    overrides = {}
    for given in arguments.margin:
        item, _, percent = given.partition("=")
        overrides[item] = float(percent)
    result = report(table, catalog, margins(catalog, overrides), arguments.all)
    print(json.dumps(result, indent=1) if arguments.json else text(result))


if __name__ == "__main__":
    main()
