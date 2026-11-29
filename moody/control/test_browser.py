# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An engine in the person's browser: how one is named, and what is taken of the manifest its page keeps.

What is held here is what needs no page and no store: which ids and which
inputs name such an engine, that a manifest is read as a stranger's file, and
that the build the catalog names for the browser is the one the cloud engine
is built from. How a request crosses to the page and back, and what each tool
makes of the answer, is held over the fakes of `test_api.py`, through the
routes a page takes. Run with `pytest moody/control`.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import browser
from service import Catalog

MOODY = Path(__file__).resolve().parent.parent
MARA = "00000000-0000-0000-0000-0000000000aa"


def test_an_engine_in_the_browser_is_named_by_its_apps_id_and_a_call_names_one_by_an_id_or_the_tier():
    assert browser.engine_id("filmcraft") == "browser:filmcraft" and browser.app_of("browser:filmcraft") == "filmcraft"
    session = "7f3c1f2e-8d0a-4c57-9f0b-2f2a3a1b4c5d"
    assert [browser.app_of(given) for given in (session, "browser:", "filmcraft", "", None, 7)] == [None] * 6
    for named in ({"engine_id": "browser:filmcraft"}, {"from_engine_id": "browser:filmcraft", "to_engine_id": session},
                  {"from_engine_id": session, "to_engine_id": "browser:filmcraft"}, {"app": "filmcraft", "tier": "browser"}):
        assert browser.names_engine(named), named
    for other in ({}, {"engine_id": session}, {"app": "filmcraft", "tier": "cpu"}, {"path": "browser:filmcraft"},
                  {"media": [{"engine_id": "browser:filmcraft"}]}):
        assert not browser.names_engine(other), other


def test_a_manifest_is_read_as_a_strangers_file():
    kept = {
        "document": "My-Film.fcp",
        "media": [
            {"name": "take one.mp4", "asset": MARA},
            {"name": "score.wav", "asset": "not an id"},
            {"name": "take one.mp4", "asset": "00000000-0000-0000-0000-0000000000bb"},
            {"name": "../../etc/passwd", "asset": MARA},
            {"name": "folder/clip.mp4", "asset": MARA},
            {"name": "back\\slash.mp4", "asset": MARA},
            {"name": "line\nbreak.mp4", "asset": MARA},
            {"name": "..", "asset": MARA},
            {"name": "", "asset": MARA},
            {"name": "x" * 256, "asset": MARA},
            {"name": 7, "asset": MARA},
            {"asset": MARA},
            "take two.mp4",
            None,
        ],
    }
    assert browser.manifest(json.dumps(kept)) == ("My-Film.fcp", [{"name": "take one.mp4", "asset": MARA}, {"name": "score.wav", "asset": None}])
    assert browser.manifest(json.dumps(kept).encode())[0] == "My-Film.fcp", "as the bucket hands it over"

    # A document that is no plain file name is none, and so is anything that is not a manifest at all
    for document in (None, "", "../other/film.fcp", "a/b.fcp", 3, ["film.fcp"]):
        assert browser.manifest(json.dumps({"document": document, "media": []})) == (None, []), document
    for nothing in ("", "not json", "[]", '"film.fcp"', "null", '{"media": {"name": "a.mp4"}}'):
        assert browser.manifest(nothing) == (None, []), nothing

    # However many it lists, no more than the bound are read
    many = {"document": None, "media": [{"name": f"clip-{number}.mp4", "asset": MARA} for number in range(browser.MANIFEST_MEDIA + 50)]}
    assert len(browser.manifest(json.dumps(many))[1]) == browser.MANIFEST_MEDIA


def test_the_build_the_catalog_names_for_the_browser_is_the_one_the_cloud_engine_is_built_from():
    """Every app's browser build and its Debian package are one release, so a project saved in one opens in the other.

    The launcher's module imports Modal, which a machine that runs these
    tests need not have, so each app's version is read from its source
    (`<APP>_VERSION`).
    """
    launcher = ast.parse((MOODY.parent / "addons" / "modal" / "sandbox.py").read_text())
    pinned = {
        target.id: ast.literal_eval(node.value)
        for node in launcher.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name) and target.id.endswith("_VERSION")
    }
    catalog = Catalog(MOODY / "catalog.json")
    assert "filmcraft" in catalog.browser_apps
    for app in catalog.browser_apps:
        built = catalog.apps[app]["browser"]
        assert built["version"] == pinned.get(f"{app.upper()}_VERSION"), (
            f"the catalog's browser build of {app} and addons/modal/sandbox.py name different releases"
        )
        assert len(built["sha256"]) == 64 and int(built["sha256"], 16) >= 0


def test_every_app_with_measured_limits_in_the_browser_is_one_the_catalog_runs_there():
    catalog = Catalog(MOODY / "catalog.json")
    assert set(browser.MEASURED) <= set(catalog.browser_apps)
