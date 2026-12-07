# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the map style: the Natural Earth converter and lookups, the projection, the sheet, and where names go.

The converter runs on a tiny raw folder these tests write (squares named
after real places), never on the real files, which are the image build's to
convert and check in its `verify` step. Every lookup passes that folder as
its root, so the real data a machine may hold is never read and the lookups'
caches never mix the two. The map draws with NumPy, OpenCV, and Pillow; a
machine without one skips these tests, saying which is missing. Fonts fall
back to the system's where the motion fonts are not installed, which changes
the size of a name but not what these tests hold.
"""

from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the map draws with NumPy")
pytest.importorskip("cv2", reason="the map draws with OpenCV")
pytest.importorskip("PIL", reason="the map draws with Pillow")
ne = pytest.importorskip("motionkit.naturalearth")
eg = pytest.importorskip("motionkit.engrave")
mp = pytest.importorskip("motionkit.styles.map")
core = pytest.importorskip("motionkit.core")

STORY = (-74.0, 37.0, -1.5, 55.0)
"""A region the width of the North Atlantic, from New York to Cornwall."""


def square(lon0: float, lat0: float, lon1: float, lat1: float) -> list[list[float]]:
    """A closed GeoJSON ring round a box, counterclockwise, ending on its first point."""
    return [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]


def polygons(*rings: list[list[float]]) -> dict:
    """A GeoJSON MultiPolygon of one outer ring per polygon."""
    return {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}


def feature(geometry: dict | None, **props) -> dict:
    """A GeoJSON feature."""
    return {"type": "Feature", "properties": props, "geometry": geometry}


def write(raw: Path, stem: str, features: list[dict]) -> None:
    """One raw layer as Natural Earth's GeoJSON is laid out."""
    (raw / f"{stem}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")


FRANCE = square(-1.5, 43.5, 7.5, 50.5)
GUIANA = square(-54.5, 2.5, -51.5, 5.5)
COUNTRIES = [
    feature(polygons(FRANCE, GUIANA), NAME="France", ADMIN="France", ADM0_A3="FRA", ISO_A3="FRA", ISO_A2="FR", LABEL_X=2.5, LABEL_Y=46.5, POP_EST=67000000),
    feature(polygons(square(-8.5, 4.5, -2.5, 10.5)), NAME="Côte d'Ivoire", ADM0_A3="CIV", ISO_A3="CIV", ISO_A2="CI", LABEL_X=-5.5, LABEL_Y=7.5, POP_EST=27000000),
    feature(polygons(square(-124.0, 25.0, -67.0, 49.0)), NAME="United States of America", ADMIN="United States of America", ADM0_A3="USA", ISO_A3="USA", ISO_A2="US", LABEL_X=-97.0, LABEL_Y=39.5, POP_EST=330000000),
    feature(polygons(square(-6.0, 50.0, 2.0, 56.0)), NAME="United Kingdom", ADMIN="United Kingdom", ADM0_A3="GBR", ISO_A3="GBR", ISO_A2="GB", LABEL_X=-2.1, LABEL_Y=54.4, POP_EST=67000000),
    feature(polygons(square(43.4, 38.8, 46.6, 41.3)), NAME="Armenia", ADM0_A3="ARM", ISO_A3="ARM", ISO_A2="AM", LABEL_X=44.8, LABEL_Y=40.2, POP_EST=2957731),
    feature(polygons(square(40.0, 41.0, 46.7, 43.6)), NAME="Georgia", ADM0_A3="GEO", ISO_A3="GEO", ISO_A2="GE", LABEL_X=43.5, LABEL_Y=42.2, POP_EST=3720382),
    feature(polygons(square(-79.0, 21.0, -72.7, 27.3)), NAME="Bahamas", ADM0_A3="BHS", ISO_A3="BHS", ISO_A2="BS", LABEL_X=-77.1, LABEL_Y=26.4, POP_EST=389482),
    feature(polygons(square(34.2, 31.2, 35.6, 32.6)), NAME="Palestine", ADM0_A3="PSX", ISO_A3="PSE", ISO_A2="PS", LABEL_X=35.3, LABEL_Y=32.0, POP_EST=4685306),
    feature(polygons(square(30.2, -26.9, 40.9, -10.5)), NAME="Mozambique", ADM0_A3="MOZ", ISO_A3="MOZ", ISO_A2="MZ", LABEL_X=37.8, LABEL_Y=-13.9, POP_EST=30366036),
]
STATES = [
    feature(polygons(square(-4.2, 50.35, -4.0, 50.45)), name="Plymouth", adm0_a3="GBR", admin="United Kingdom", geonunit="England", longitude=-4.11, latitude=50.4, scalerank=8),
    feature(polygons(square(-73.5, 41.2, -69.9, 42.9)), name="Massachusetts", adm0_a3="USA", admin="United States of America", iso_3166_2="US-MA", longitude=-71.8, latitude=42.3, scalerank=2),
    feature(polygons(square(-85.6, 30.4, -80.8, 35.0)), name="Georgia", adm0_a3="USA", admin="United States of America", iso_3166_2="US-GA", longitude=-83.4, latitude=32.9, scalerank=2),
    feature(polygons(square(-124.7, 45.5, -116.9, 49.0)), name="Washington", adm0_a3="USA", iso_3166_2="US-WA", longitude=-120.4, latitude=47.5, scalerank=2),
    feature(polygons(square(-77.1, 38.8, -76.9, 39.0)), name="District of Columbia", name_en="Washington", adm0_a3="USA", iso_3166_2="US-DC", longitude=-77.0, latitude=38.9, scalerank=2),
    feature(polygons(square(35.5, 17.0, 38.6, 22.0)), name="Red Sea", adm0_a3="SDN", longitude=36.5, latitude=19.5, scalerank=3),
    feature(polygons(square(-4.8, 47.7, -3.4, 48.8)), name="Finistère", name_alt="Bretaña|Brittany", region="Bretagne", adm0_a3="FRA", longitude=-3.9, latitude=48.3, scalerank=3),
    feature(polygons(square(-3.4, 47.3, -2.0, 48.2)), name="Morbihan", name_alt="Bretaña|Brittany", region="Bretagne", adm0_a3="FRA", longitude=-2.8, latitude=47.8, scalerank=3),
    feature(polygons(square(-1.2, 48.8, 0.4, 49.4)), name="Calvados", name_alt="Lower Normandy", region="Normandie", adm0_a3="FRA", longitude=-0.3, latitude=49.1, scalerank=3),
    feature(polygons(square(0.3, 49.3, 1.8, 50.1)), name="Seine-Maritime", name_alt="Upper Normandy", region="Normandie", adm0_a3="FRA", longitude=1.0, latitude=49.7, scalerank=3),
    feature(polygons(square(-3.4, 51.4, -3.1, 51.6)), name="Cardiff", admin="United Kingdom", geonunit="Wales", adm0_a3="GBR", longitude=-3.2, latitude=51.5, scalerank=8),
    feature(polygons(square(-4.8, 52.6, -3.5, 53.3)), name="Gwynedd", admin="United Kingdom", geonunit="Wales", adm0_a3="GBR", longitude=-4.0, latitude=52.9, scalerank=8),
    feature(polygons(square(-6.6, 36.0, -5.3, 37.0)), name="Cádiz", adm0_a3="ESP", longitude=-5.8, latitude=36.5, scalerank=3),
    feature(polygons(square(31.3, -25.4, 34.0, -21.0)), name="Gaza", adm0_a3="MOZ", longitude=33.0, latitude=-23.3, scalerank=4),
    feature(polygons(square(34.2, 31.2, 34.6, 31.6)), name="Gaza Strip", name_en="Gaza", geonunit="Gaza", adm0_a3="PSX", longitude=34.37, latitude=31.43, scalerank=10),
    feature(polygons(square(-75.4, 22.8, -74.8, 23.7)), name="Long Island", adm0_a3="BHS", longitude=-75.1, latitude=23.2, scalerank=10),
    feature(polygons(square(-0.11, 51.51, -0.07, 51.52)), name="City", name_alt="City of London|Greater London|London", region="Greater London", adm0_a3="GBR", longitude=-0.09, latitude=51.515, scalerank=10),
    feature(polygons(square(-0.22, 51.48, -0.11, 51.53)), name="Westminster", name_alt="Greater London", region="Greater London", adm0_a3="GBR", longitude=-0.16, latitude=51.5, scalerank=10),
]
SEAS = [
    feature(polygons(square(-60.0, 0.0, -10.0, 60.0)), name="North Atlantic Ocean", featurecla="ocean", scalerank=0),
    feature(polygons(square(-40.0, -50.0, 10.0, 0.0)), name="SOUTH ATLANTIC OCEAN", featurecla="ocean", scalerank=0),
    feature(polygons(square(-9.0, 43.5, -1.5, 48.0)), name="Bay of Biscay", featurecla="bay", scalerank=3),
    feature(polygons(square(33.0, 13.0, 43.0, 28.0)), name="Red Sea", featurecla="sea", scalerank=1),
    feature(polygons(square(-94.0, 51.0, -77.0, 64.0)), name="Hudson Bay", featurecla="bay", scalerank=1),
]
LAKES = [
    feature(polygons(square(31.6, -3.0, 34.9, 0.5)), name="Lake Victoria", featurecla="Lake", scalerank=0),
    feature(polygons(square(6.2, 46.2, 6.9, 46.5)), name="Lake Geneva", name_en="Geneva", name_alt="Lac Léman", featurecla="Lake", scalerank=1),
]
POINTS = [
    feature({"type": "Point", "coordinates": [-67.27, -55.98]}, name="Cabo de Hornos", name_en="Cape Horn", featurecla="cape", scalerank=3, long_x=-67.27, lat_y=-55.98),
    feature({"type": "Point", "coordinates": [-74.49, 24.05]}, name="San Salvador", name_en="San Salvador Island", featurecla="island", scalerank=5, long_x=-74.49, lat_y=24.05),
    feature({"type": "Point", "coordinates": [-14.36, -7.93]}, name="Ascension", name_en="Ascension", featurecla="island", scalerank=7, long_x=-14.36, lat_y=-7.93),
]


def town(name: str, a3: str, adm1: str, lon: float, lat: float, pop: int, rank: int, **props) -> dict:
    """A populated place as Natural Earth lists one, with its `scalerank`."""
    return feature(None, **{"name": name, "nameascii": name, "adm0_a3": a3, "adm1name": adm1, "longitude": lon, "latitude": lat, "pop_max": pop, "scalerank": rank, **props})


PLACES = [
    town("Paris", "USA", "Texas", -95.555, 33.661, 25000, 8),
    town("Geneva", "CHE", "Genève", 6.14, 46.21, 1240000, 2),
    town("London", "GBR", "Westminster", -0.119, 51.502, 8567000, 0, featurecla="Admin-0 capital"),
    town("Paris", "FRA", "Ile-de-France", 2.333, 48.867, 11000000, 0, featurecla="Admin-0 capital"),
    town("Montréal", "CAN", "Québec", -73.585, 45.502, 3700000, 1, nameascii="Montreal"),
    town("Armenia", "COL", "Quindío", -75.681, 4.534, 315328, 7),
    town("Wales", "USA", "Alaska", -168.088, 65.61, 99, 7),
    town("Hudson Bay", "CAN", "Saskatchewan", -102.383, 52.85, 2157, 7),
    town("Ascension", "BOL", "Santa Cruz", -63.08, -15.7, 14429, 7),
    town("San Salvador", "SLV", "San Salvador", -89.205, 13.712, 1433000, 3, featurecla="Admin-0 capital"),
    town("Cadiz", "PHL", "Negros Occidental", 123.309, 10.959, 283157, 7),
    town("Cádiz", "ESP", "Andalucía", -6.225, 36.535, 283157, 6, nameascii="Cadiz"),
    town("Gaza City", "PSX", "", 34.445, 31.53, 505700, 4, nameascii="Gaza", namealt="Gaza"),
    town("Jamestown", "USA", "New York", -79.236, 42.097, 45756, 7),
    town("Jamestown", "USA", "North Dakota", -98.703, 46.906, 15081, 7),
    town("Lexington", "USA", "Kentucky", -84.5, 38.05, 264578, 6),
]


@pytest.fixture(scope="module")
def root(tmp_path_factory: pytest.TempPathFactory) -> str:
    """A tiny Natural Earth, converted: countries, states, seas, a lake, capes and islands, and places whose names meet."""
    base = tmp_path_factory.mktemp("earth")
    raw = base / "raw"
    raw.mkdir()
    land = [feature(polygons(*(r for f in COUNTRIES for r in [ring[0] for ring in f["geometry"]["coordinates"]])), scalerank=0)]
    write(raw, "ne_10m_land", land)
    write(raw, "ne_10m_admin_0_countries", COUNTRIES)
    write(raw, "ne_50m_admin_0_countries", COUNTRIES)
    write(raw, "ne_10m_admin_1_states_provinces", STATES)
    write(raw, "ne_50m_geography_marine_polys", SEAS)
    write(raw, "ne_10m_lakes", LAKES)
    write(raw, "ne_10m_geography_regions_points", POINTS)
    write(raw, "ne_10m_populated_places_simple", PLACES)
    ne.build(raw, base / "naturalearth")
    return str(base)


def test_the_converter_writes_the_layers_it_was_given_and_names_the_ones_it_was_not(tmp_path: Path):
    raw = tmp_path / "raw"
    raw.mkdir()
    write(raw, "ne_10m_land", [feature(polygons(FRANCE))])
    summary = ne.build(raw, tmp_path / "naturalearth")
    assert set(summary["layers"]) == {"land10"}
    assert "ne_10m_rivers_lake_centerlines" in summary["missing"]
    assert ne.PLACES in summary["missing"]
    assert (tmp_path / "naturalearth" / "land10.npz").exists()
    assert (tmp_path / "naturalearth" / "index.json").exists()
    assert summary["bytes"] > 0


def test_a_converted_ring_keeps_every_corner_and_splits_its_long_sides(root: str):
    land = ne.layer("land10", root)
    france = land.ring(int(land.rings_of([0])[0]))
    corners = np.array(FRANCE[:-1])
    nearest = np.abs(france[None, :, :] - corners[:, None, :]).max(axis=2).min(axis=1)
    assert (nearest <= ne.QUANTUM).all()
    steps = np.abs(np.diff(np.vstack([france, france[:1]]), axis=0)).max(axis=1)
    assert steps.max() <= ne.MAX_STEP * ne.QUANTUM + ne.QUANTUM
    assert len(france) > len(corners)


def test_a_place_is_the_most_populous_of_its_name_unless_qualified(root: str):
    assert ne.locate("Paris", root).country == "FRA"
    assert ne.locate("Paris, Texas", root).country == "USA"
    assert ne.locate("Paris, United States", root).country == "USA"
    assert ne.locate("Paris, Côte d'Ivoire", root) is None


def test_a_qualifier_that_names_no_country_matches_no_state_of_another(root: str):
    assert ne.locate("Plymouth", root).what == "state"
    assert ne.locate("Plymouth, United Kingdom", root).country == "GBR"
    assert ne.locate("Plymouth, Massachusetts", root) is None
    assert ne.locate("US-MA", root).name == "Massachusetts"


def test_names_match_without_accents_case_or_punctuation(root: str):
    assert ne.locate("Cote d'Ivoire", root).country == "CIV"
    assert ne.locate("CÔTE DIVOIRE", root).country == "CIV"
    assert ne.locate("Ivory Coast", root).country == "CIV"
    assert ne.locate("fr", root).country == "FRA"
    assert ne.locate("montreal", root).name == "Montréal"


def test_an_ocean_is_found_by_its_whole_name_its_bare_name_and_both_its_halves(root: str):
    north = ne.area("North Atlantic Ocean", root)
    assert north is not None and len(north.features) == 1
    both = ne.area("Atlantic Ocean", root)
    assert both is not None and len(both.features) == 2
    assert set(ne.area("Atlantic", root).features) == set(both.features)
    assert ne.area("South Atlantic Ocean", root).name == "South Atlantic Ocean"
    assert ne.area("Bay of Biscay", root).features == (2,)


def test_a_name_means_the_country_sea_or_island_before_a_namesake_town_or_district_elsewhere(root: str):
    assert ne.locate("Armenia", root).what == "country"
    assert ne.locate("Red Sea", root).what == "sea"
    assert ne.area("Red Sea", root).what == "sea"
    assert ne.locate("Hudson Bay", root).what == "sea"
    assert ne.locate("Ascension", root).what == "point"
    assert ne.locate("San Salvador", root).what == "point"
    assert ne.locate("Wales", root).what == "group"
    assert ne.locate("Cadiz", root).country == "ESP"
    assert ne.area("Gaza", root).country == "PSX"
    assert ne.locate("Gaza", root).what == "place"


def test_a_name_that_may_mean_several_places_is_doubted_with_a_spelling_that_means_each_alone(root: str):
    for name in ("Armenia", "Red Sea", "Hudson Bay", "Ascension", "Wales", "Cadiz", "Paris", "Massachusetts", "Paris, Texas"):
        assert ne.doubt(name, root) is None, name
        assert ne.doubt(name, root, painted=True) is None, name
    for name in ("Georgia", "San Salvador", "Jamestown", "Lexington", "Long Island", "Gaza"):
        said = ne.doubt(name, root)
        assert said is not None and said.startswith(f'"{name}"'), name
        spelled = re.findall(r'"([^"]+)"', said)[1:]
        assert spelled, said
        assert ne.locate(spelled[0], root) == ne.locate(name, root), said
        for other in spelled:
            assert ne.locate(other, root) is not None and ne.doubt(other, root) is None, (said, other)
    assert len({ne.locate(s, root) for s in re.findall(r'"([^"]+)"', ne.doubt("Jamestown", root))[1:]}) == 2


def test_a_region_named_by_several_states_is_all_of_them_unless_one_is_named_so(root: str):
    brittany = ne.area("Brittany", root)
    assert brittany.what == "group" and len(brittany.features) == 2
    assert ne.area("Washington", root).features == (3,)


def test_london_paints_greater_london_and_the_city_only_by_its_own_name(root: str):
    assert ne.locate("London", root).what == "place"
    assert len(ne.area("London", root).features) == 2
    assert len(ne.area("City of London", root).features) == 1
    assert ne.doubt("London", root, painted=True) is None


def test_lakes_capes_and_regions_are_found_by_their_english_names(root: str):
    assert ne.area("Lake Victoria", root).what == "lake"
    assert ne.locate("Lac Leman", root).name == "Lake Geneva"
    assert ne.locate("Geneva", root).what == "place"
    assert ne.locate("Cape Horn", root).lon == pytest.approx(-67.27)
    assert len(ne.area("Normandy", root).features) == 2


def test_check_reads_every_name_a_scene_leaves_to_natural_earth_and_none_of_its_own():
    scene = {
        "world": {"region": "Georgia", "places": [{"name": "Jamestown", "at": [-76.78, 37.21]}, "Lexington"], "views": {"bay": {"area": "Massachusetts"}}},
        "camera": [{"at": "start", "view": "bay"}, {"at": {"frame": 9}, "view": {"at": "Jamestown", "zoom": 4}}],
        "elements": [
            {"id": "Long Island", "kind": "pin", "place": [-72.9, 40.8]},
            {"id": "voyage", "kind": "route", "path": ["Long Island", "Paris", "Georgia"]},
            {"id": "ma", "kind": "region", "area": "Massachusetts"},
        ],
    }
    assert mp.names_used(scene) == [
        ("world.region", "Georgia", True),
        ("world.places[1]", "Lexington", False),
        ("world.views.bay.area", "Massachusetts", True),
        ('elements[1] (id "voyage").path[1]', "Paris", False),
        ('elements[1] (id "voyage").path[2]', "Georgia", False),
        ('elements[2] (id "ma").area', "Massachusetts", True),
    ]


def test_an_area_is_never_a_city_and_an_unknown_name_is_reported_as_itself(root: str):
    assert ne.locate("France", root).what == "country"
    assert ne.area("Paris", root) is None
    with pytest.raises(KeyError, match="Atlantis"):
        ne.lonlat("Atlantis", root)
    assert ne.lonlat([-70.5, 41.9], root) == (-70.5, 41.9)


def test_a_country_box_leaves_out_its_islands_across_an_ocean(root: str):
    lon0, lat0, lon1, lat1 = ne.area_box(ne.area("France", root), root)
    assert lon0 > GUIANA[1][0]
    assert lon0 <= FRANCE[0][0] + ne.QUANTUM and lon1 >= FRANCE[1][0] - ne.QUANTUM
    assert lat0 <= FRANCE[0][1] + ne.QUANTUM and lat1 >= FRANCE[2][1] - ne.QUANTUM


def test_a_distance_prints_whole_under_100_then_to_10_then_to_100():
    assert mp.distance_text("{km} km", 87.4) == "87 km"
    assert mp.distance_text("{km} km", 1234.5678) == "1,230 km"
    assert mp.distance_text("{km} km", 12_345.6) == "12,300 km"
    assert mp.distance_text("{km} km, {mi} mi", 5000) == "5,000 km, 3,110 mi"


@pytest.mark.parametrize("box", [STORY, (-180.0, -60.0, 180.0, 80.0), (170.0, -50.0, -170.0, -30.0)])
def test_a_point_projected_onto_the_sheet_comes_back_where_it_was(box: tuple[float, float, float, float]):
    proj = eg.choose_projection(box)
    sheet = eg.plan_sheet(proj, box, (1080, 1920))
    lon0, lat0, lon1, lat1 = box
    if lon1 < lon0:
        lon1 += 360.0
    rng = np.random.default_rng(7)
    lon = rng.uniform(lon0, lon1, 200)
    lat = rng.uniform(lat0, lat1, 200)
    back_lon, back_lat = sheet.to_lonlat(*sheet.to_px(lon, lat))
    assert np.allclose((back_lon - lon + 180.0) % 360.0 - 180.0, 0.0, atol=1e-7)
    assert np.allclose(back_lat, lat, atol=1e-7)


@pytest.mark.parametrize("size", [(1080, 1920), (1920, 1080)])
def test_the_sheet_holds_every_frame_the_camera_shows(size: tuple[int, int]):
    scene = {
        "world": {"region": list(STORY), "views": {"cape": {"at": [-70.15, 42.06], "zoom": 30}}},
        "elements": [{"id": "home", "kind": "pin", "place": [-4.14, 50.37]}],
        "camera": [
            {"at": "start", "view": {"at": "home", "zoom": 22}},
            {"at": "start", "view": "cape"},
            {"at": "start", "view": {"at": [-30.0, 46.0], "zoom": 0.6}},
            {"at": "start", "view": {"at": [-73.5, 54.5], "zoom": 2}},
        ],
    }
    gazetteer = mp.Gazetteer(scene)
    box = mp.region_of(scene, gazetteer)
    proj = eg.choose_projection(box)
    scale = eg.plan_sheet(proj, box, size).scale
    keys = mp.camera_keys(scene, gazetteer, proj, scale, size)
    assert len(keys) == 4
    sheet = eg.plan_sheet(proj, box, size, keys)
    w, h = size
    x_lo, y_lo, x_hi, y_hi = eg.box_extent(proj, box)
    home = ((x_lo + x_hi) / 2 - sheet.x0) * sheet.scale, (sheet.y0 - (y_lo + y_hi) / 2) * sheet.scale
    frames = [(*home, 1.0)] + [(*(float(v) for v in sheet.to_px(lon, lat)), zoom) for lon, lat, zoom in keys]
    for x, y, zoom in frames:
        half_w, half_h = w / 2 / zoom, h / 2 / zoom
        assert x - half_w >= 0 and x + half_w <= sheet.width
        assert y - half_h >= 0 and y + half_h <= sheet.height


def overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    """The area two boxes `(x0, y0, x1, y1)` share."""
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def test_names_never_overlap_one_another_or_a_route_at_any_zoom():
    rng = np.random.default_rng(3)
    towns = [eg.Label(f"Town {i}", 500 + float(x), 400 + float(y), "place", priority=float(i), dot=True) for i, (x, y) in enumerate(rng.uniform(-40, 40, (8, 2)))]
    areas = [
        eg.Label("Province", 520.0, 420.0, "state", priority=10.0, extent=160.0),
        eg.Label("Inland Sea", 460.0, 380.0, "sea", priority=11.0, extent=220.0),
        eg.Label("Kingdom", 500.0, 400.0, "country", priority=12.0, extent=600.0),
    ]
    route = (470.0, 395.0, 560.0, 402.0)
    laid = eg.layout_labels(towns + areas, [route])
    assert len(laid) >= 6
    size = (1080, 1920)
    for zoom in (0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 13.0, 21.0, 34.0):
        shown = [lab for lab in laid if eg.label_alpha(lab, zoom) > 0]
        boxes = [eg.label_box(lab, zoom, (500.0, 400.0), size) for lab in shown]
        for a, b in itertools.combinations(boxes, 2):
            assert overlap(a, b) < 1.0, f"two names overlap at zoom {zoom}"
        on_screen = ((route[0] - 500) * zoom + size[0] / 2, (route[1] - 400) * zoom + size[1] / 2, (route[2] - 500) * zoom + size[0] / 2, (route[3] - 400) * zoom + size[1] / 2)
        for a in boxes:
            assert overlap(a, on_screen) < 1.0, f"a name lies on the route at zoom {zoom}"


def test_a_name_leaves_a_side_another_marker_covers_and_crosses_over_as_it_runs_off():
    safe = core.Box(60.0, 190.0, 1020.0, 1540.0)

    def at(x: float):
        return lambda side: {"right": core.Box(x + 20, 500, x + 220, 540), "left": core.Box(x - 220, 500, x - 20, 540), "above": core.Box(x - 100, 440, x + 100, 480)}[side]

    marker = core.Box(560.0, 490.0, 600.0, 550.0)

    def covered(box: core.Box) -> float:
        return overlap((box.x0, box.y0, box.x1, box.y1), (marker.x0, marker.y0, marker.x1, marker.y1)) / ((marker.x1 - marker.x0) * (marker.y1 - marker.y0))

    assert mp.label_sides("", at(500.0), safe, covered, ("right", "left", "above")) == [("left", 1.0)]
    assert mp.label_sides("", at(300.0), safe, covered) == [("right", 1.0)]
    assert mp.label_sides("right", at(500.0), safe, covered) == [("right", 1.0)]
    halfway = dict(mp.label_sides("", at(808.0), safe))
    assert set(halfway) == {"right", "left"} and halfway["right"] == pytest.approx(0.5)
    assert sum(halfway.values()) == pytest.approx(1.0)
    crowded = mp.label_sides("", at(1000.0), core.Box(900.0, 190.0, 1100.0, 1540.0), covered)
    assert crowded == [("right", 1.0)]
