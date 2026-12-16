# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `fal_costs` decides without the network: the table's consistency, a job's credits and margin, and a refresh."""

from __future__ import annotations

import copy
import json
import sys

import pytest

import fal_costs

TABLE = json.loads(fal_costs.TABLE.read_text())
CATALOG = json.loads(fal_costs.CATALOG.read_text())
FIELDS = {
    "id", "name", "kind", "fal_category", "item", "released", "unit", "unit_price", "job", "job_units", "job_usd",
    "headline", "verified", "source", "checked", "note",
}


def test_every_entry_has_its_fields_and_its_fal_page():
    ids = [model["id"] for model in TABLE["models"]]
    assert len(ids) == len(set(ids))
    for model in TABLE["models"]:
        assert set(model) == FIELDS, model["id"]
        assert model["source"] == f"https://fal.ai/models/{model['id']}"


def test_a_job_counted_in_fals_unit_costs_its_units_at_fals_price():
    for model in TABLE["models"]:
        if model["job_units"] is not None:
            assert model["job_usd"] == pytest.approx(model["unit_price"] * model["job_units"], abs=0.006), model["id"]


def test_every_entry_is_charged_under_the_item_the_control_plane_gives_its_category():
    pytest.importorskip("httpx")
    sys.path.insert(0, str(fal_costs.HERE.parent / "control"))
    service = pytest.importorskip("service")
    for model in TABLE["models"]:
        assert model["item"] == service.fal_item(model["fal_category"]), model["id"]


def test_a_job_is_charged_its_cost_plus_its_items_margin_at_the_credits_price():
    assert fal_costs.job_credits(0.15, 40, 0.01) == 21.0
    assert fal_costs.job_credits(2.311, 15, 0.01) == pytest.approx(265.765)


def test_a_plans_bonus_credits_come_out_of_its_margin():
    lite, plus, ultra = fal_costs.offers(CATALOG)[:3]
    margins = [fal_costs.gross_margin(1.0, fal_costs.job_credits(1.0, 15, 0.01), offer) for offer in (lite, plus, ultra)]
    assert margins == sorted(margins, reverse=True)
    assert margins[0] == pytest.approx(1 - 1 / 1.15, abs=0.002), "the smallest plan sells its credits at about the list price"


def test_a_plans_credits_are_a_week_and_its_price_a_month_of_them_as_the_control_plane_reckons():
    plus = next(offer for offer in fal_costs.offers(CATALOG) if offer.id == "plus")
    assert plus.credits == 2423 and plus.usd_per_credit == pytest.approx(100 / (2423 * 52 / 12))
    jobs = fal_costs.report(TABLE, CATALOG, fal_costs.margins(CATALOG, {}), every=False)["models"][0]
    assert jobs["offers"]["plus"]["jobs"] == int(2423 // jobs["credits"]), "what a plan buys is counted in a week"
    pytest.importorskip("httpx")
    sys.path.insert(0, str(fal_costs.HERE.parent / "control"))
    offers = pytest.importorskip("offers")
    assert all(fal_costs.month_credits(week) == offers.month_credits(week) for week in (1, 462, 2423, 5077))


def test_the_report_lists_the_headline_models_unless_asked_for_all():
    percents = fal_costs.margins(CATALOG, {})
    short = fal_costs.report(TABLE, CATALOG, percents, every=False)
    full = fal_costs.report(TABLE, CATALOG, percents, every=True)
    assert {row["id"] for row in short["models"]} == {m["id"] for m in TABLE["models"] if m["headline"]}
    assert len(full["models"]) == sum(1 for m in TABLE["models"] if m["job_usd"] is not None)


def test_an_unknown_margin_item_is_refused():
    with pytest.raises(SystemExit):
        fal_costs.margins(CATALOG, {"pictures": 50})


def test_a_refresh_recomputes_a_counted_job_and_marks_a_tiered_one_for_rereading():
    table = copy.deepcopy(TABLE)
    counted = next(m for m in table["models"] if m["id"] == "fal-ai/nano-banana-pro")
    tiered = next(m for m in table["models"] if m["id"] == "alibaba/happy-wan/reference-to-video")
    prices = {
        counted["id"]: {"endpoint_id": counted["id"], "unit": counted["unit"], "unit_price": 0.12},
        tiered["id"]: {"endpoint_id": tiered["id"], "unit": tiered["unit"], "unit_price": tiered["unit_price"] * 2},
    }
    table, changes = fal_costs.refreshed(table, prices, "2027-01-01")
    assert counted["job_usd"] == pytest.approx(0.12 * counted["job_units"])
    assert tiered["job_units"] is None and tiered["job_usd"] == 0.5
    assert tiered["verified"] is False and "2027-01-01" in tiered["note"]
    assert table["checked"] == "2027-01-01"
    assert sum("fal gave no price" in line for line in changes) == len(table["models"]) - 2
