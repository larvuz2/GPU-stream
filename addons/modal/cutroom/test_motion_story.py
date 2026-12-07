# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the story styles, Paper Theater and Shadow Play: the puppet rig, the settings, and the stage they share.

The rig's tests hold what a viewer would see go wrong: a foot that floats,
sinks, or slides while the body walks, a pose that jumps when an action
changes, a cast option that draws nothing or the same as another, a turn
that is not a mirror. The settings' tests hold that a setting is the same
every time it is built and covers every view the stage names. The demos
are checked as `check` checks a scene: nothing still for too long, every
caption in the safe area.

Everything draws with NumPy and OpenCV, and the captions with Pillow; a
machine without one skips these tests, saying which is missing. Settings
are built at a fifth of a vertical frame, which keeps them quick and
changes nothing these tests compare. The demos are laid out in the motion
fonts where they are installed (`MOTIONKIT_FONTS`), else the system's.
"""

from __future__ import annotations

import dataclasses
import math
import re

import pytest

np = pytest.importorskip("numpy", reason="the story styles draw with NumPy")
pytest.importorskip("cv2", reason="the story styles draw with OpenCV")
pytest.importorskip("PIL", reason="the story styles set their captions with Pillow")
ch = pytest.importorskip("motionkit.characters")
sn = pytest.importorskip("motionkit.scenery")
sc = pytest.importorskip("motionkit.stagecraft")
render = pytest.importorskip("motionkit.render")
spec = pytest.importorskip("motionkit.spec")
timing = pytest.importorskip("motionkit.timing")
theater = pytest.importorskip("motionkit.styles.theater")
shadow = pytest.importorskip("motionkit.styles.shadow")

SMALL = (216, 384)
"""A vertical frame a fifth of the real one."""
PX = 540.0
"""A person's height in pixels where a test poses a figure by itself."""
KINDS = [{"kind": "person", "age": age} for age in ch.AGES] + [{"kind": kind} for kind in ch.ANIMAL_KINDS]


def bottom(cuts: list) -> float:
    """The lowest point of a figure's cuts, in stage pixels (y grows downward)."""
    return max(float(c.points[:, 1].max()) for c in cuts)


def walker(cast: dict, gait: str = "walk", frames: int = 140) -> ch.Actor:
    """An actor that walks (or runs) from the left of a long stage toward the right for longer than `frames`."""
    fig = ch.figure("walker", cast)
    return ch.Actor(fig, 0.0, PX, "right", [{"frame": 0, "do": gait, "to": 80 * PX}], [], 0, frames)


def planted(act: ch.Actor, f: int) -> tuple[tuple, float]:
    """The contact (a heel, a toe, a paw) an actor rests on at frame `f`, and where it is on the stage."""
    fig = act.figure
    solved = fig.solve(act.pose(f))
    bone, xy = min(fig.contacts, key=lambda c: float(solved.point(*c)[1]))
    return (bone, xy), act.x(f) + act.facing(f) * act.px * float(solved.point(bone, xy)[0])


def story(style, elements: list[dict], cast: dict | None = None, size: tuple[int, int] = SMALL, text: str = "One two three four five six.",
          **kw) -> spec.Scene:
    """A scene of a story style over a made-up timing, raising on any problem unless `strict` is false; `world` and `camera` go in as given."""
    data = {"style": style.STYLE.name, "size": f"{size[0]}x{size[1]}", "cast": cast or theater.DEMO_CAST, "elements": elements}
    data.update({k: kw.pop(k) for k in ("world", "camera") if k in kw})
    return spec.Scene(data, timing.fake_timing(text), **kw)


def setting(at: object, name: str, until: object = "end", time: str = "day", transition: str = "cut", **more) -> dict:
    """A `scene` element named for its setting."""
    return {"id": f"s-{name}-{at}", "kind": "scene", "at": at, "until": until, "setting": name, "time": time, "transition": transition, **more}


# --- the rig ----------------------------------------------------------------


@pytest.mark.parametrize("cast", KINDS, ids=lambda c: c.get("age", c["kind"]))
def test_every_figure_stands_and_walks_with_its_feet_on_the_ground_line(cast):
    fig = ch.figure("x", cast)
    ground = 1000.0
    standing = fig.cuts(fig.pose("stand", 0.0, 0.0, {}), 0.0, ground, PX)
    assert abs(bottom(standing) - ground) < 0.02 * PX, "standing, the soles rest on the line"
    for phase in np.linspace(0.0, 1.0, 13):
        cuts = fig.cuts(fig.pose("walk", 0.0, float(phase), {}), 0.0, ground, PX)
        assert abs(bottom(cuts) - ground) < 0.03 * PX, f"walking at phase {phase:.2f}, a foot rests on the line"


@pytest.mark.parametrize(("cast", "gait"), [({"kind": "person"}, "walk"), ({"kind": "person", "age": "child"}, "walk"), ({"kind": "person"}, "run"),
                                           ({"kind": "dog"}, "walk"), ({"kind": "cat"}, "walk"), ({"kind": "fox"}, "walk"),
                                           ({"kind": "horse"}, "walk")],
                         ids=lambda v: v if isinstance(v, str) else v.get("age", v["kind"]))
def test_a_planted_foot_stays_where_it_stepped_while_the_body_walks_on(cast, gait):
    act = walker(cast, gait, 200)
    first, last = 30, 190
    contact, x = planted(act, first)
    drift = 0.0
    feet = set()
    for f in range(first + 1, last):
        now, nx = planted(act, f)
        if now == contact:
            drift = max(drift, abs(nx - x))
        else:
            feet.add(now[0])
            contact, x = now, nx
    assert act.x(last - 1) - act.x(first) > 2 * act.figure.stride(gait) * PX, "the body travels a few strides"
    assert len(feet) >= 2, "the feet take turns"
    assert drift < 0.02 * PX, "what rests on the ground does not slide while the body moves over it"


@pytest.mark.parametrize("kind", ["dog", "cat", "fox", "horse"])
def test_a_four_legged_walk_moves_its_legs_a_little_each_frame_without_skipping_part_of_a_step(kind):
    act = walker({"kind": kind}, "walk", 220)
    legs = [joint + "_" + side for joint in ("hip", "knee", "ankle", "sh", "el", "wr") for side in "nf"]
    poses = [act.pose(f) for f in range(30, 200)]
    steps = [max(abs(b[k] - a[k]) for k in legs) for a, b in zip(poses, poses[1:])]
    assert max(steps) < 4 * float(np.median(steps)), "no frame jumps over a part of the step a swinging paw would scrape through"


def test_a_pose_eases_into_each_new_action_instead_of_jumping():
    fig = ch.figure("x", {"kind": "person"})
    starts = (20, 50, 80, 120, 150)
    actions = [{"frame": 0, "do": "stand"}] + [{"frame": f, "do": do} for f, do in zip(starts, ("wave", "point", "sit", "kneel", "stand"))]
    actions += [{"frame": 65, "expression": "surprised"}, {"frame": 135, "expression": "sad"}]
    act = ch.Actor(fig, 0.0, PX, "right", actions, [], 0, 200)

    def change(a: int, b: int) -> float:
        pa, pb = act.pose(a), act.pose(b)
        return max(abs(pa[k] - pb[k]) for k in ch.POSE_KEYS if k != "lift")

    for f in (*starts, 65, 135):
        whole = change(f - 1, f + act.SLOW + 1)
        assert whole > 8.0, f"the action at {f} changes the pose"
        assert change(f - 1, f) < 0.25 * whole, f"the action at {f} begins gently instead of jumping"
        assert all(change(g - 1, g) < 0.5 * whole for g in range(f, f + act.SLOW + 1)), "and eases on without a jump"


def test_a_figure_turned_left_is_the_mirror_of_it_turned_right():
    for cast in (theater.DEMO_CAST["sailor"], {"kind": "fox"}, {"kind": "bird"}):
        fig = ch.figure("x", cast)
        pose = fig.pose("point", 4.0, 0.0, {"aim": 15})
        right = fig.cuts(pose, 0.0, 0.0, PX, 1.0)
        left = fig.cuts(pose, 0.0, 0.0, PX, -1.0)
        assert len(right) == len(left)
        for r, lf in zip(right, left):
            assert np.allclose(r.points[:, 0], -lf.points[:, 0], atol=1e-3) and np.allclose(r.points[:, 1], lf.points[:, 1], atol=1e-3)


def test_an_actor_turns_through_an_edge_to_face_where_it_walks():
    fig = ch.figure("x", {"kind": "person"})
    act = ch.Actor(fig, 0.0, PX, "right", [{"frame": 10, "do": "walk", "to": -3 * PX}], [], 0, 120)
    assert act.facing(0) == 1.0
    turning = [act.facing(f) for f in range(10, 10 + act.TURN + 1)]
    assert min(abs(v) for v in turning) < 0.5, "it narrows to an edge on the way round"
    assert act.facing(40) == -1.0 and act.x(40) < act.x(10), "and walks off to the left facing left"


def test_every_cast_option_draws_and_changes_the_puppet():
    base = {"kind": "person", "age": "adult", "hair": {"style": "short"}, "outfit": {"top": "shirt"}}

    def shape(cast: dict) -> np.ndarray:
        fig = ch.figure("x", cast)
        cuts = fig.cuts(fig.pose("stand", 0.0, 0.0, {}), 200.0, 600.0, 400.0)
        assert sc.paint_silhouette(cuts, (0, 0, 0)) is not None, f"{cast} casts a shadow"
        piece = sc.paint_paper(cuts, fig.color, clip=(0, 0, 400, 620))
        assert piece is not None and piece.rgba[..., 3].max() == 255, f"{cast} draws"
        out = np.zeros((620, 400, 4), np.uint8)
        h, w = piece.rgba.shape[:2]
        out[piece.y : piece.y + h, piece.x : piece.x + w] = piece.rgba
        return out

    plain = shape(base)
    options = [{"age": a} for a in ch.AGES if a != "adult"] + [{"build": b} for b in ch.BUILDS if b != "average"]
    options += [{"hair": {"style": s}} for s in ch.HAIR if s != "short"] + [{"outfit": {"top": t}} for t in ch.TOPS if t != "shirt"]
    options += [{"extras": [e]} for e in ch.EXTRAS]
    for option in options:
        other = shape({**base, **option})
        assert (np.abs(other.astype(int) - plain).max(axis=2) > 40).sum() > 40, f"{option} changes the puppet"
    for kind in ch.ANIMAL_KINDS:
        shape({"kind": kind})
    fig = ch.figure("x", base)
    pose = fig.pose("stand", 0.0, 0.0, {})
    colors = {c.material for c in fig.cuts(pose, 0, 0, PX)}
    dressed = ch.figure("x", {**base, "outfit": {"top": "shirt", "colors": ["rose", "leaf"]}})
    assert any(fig.color(m) != dressed.color(m) for m in colors), "outfit colors reach the paper"


def test_a_lit_lamp_and_fire_glow_in_the_shadow_look_where_no_card_stands_behind_them():
    lit_moods = [m for m, md in sn.MOODS.items() if md.lit]
    dark_moods = [m for m, md in sn.MOODS.items() if not md.lit]
    assert lit_moods and dark_moods, "some moods light lamps and some do not"
    for name, material in (("lamp", "lamp"), ("fire", "flame")):
        cuts = sn.prop_cuts(name, 3, 200.0, 400.0, PX)
        cx, cy = next(c for c in cuts if c.material == material).points.mean(axis=0)
        for mood in lit_moods + dark_moods:
            tone = sn.shadow_tone(mood, "ground")
            piece = sc.paint_silhouette(cuts, tone, lit=sn.shadow_lit(mood, "ground"))
            assert piece is not None
            px = piece.rgba[int(cy) - piece.y, int(cx) - piece.x]
            assert px[3] > 200, f"the {name}'s {material} is part of the shape at {mood}"
            shines = np.abs(px[:3].astype(int) - np.array(tone)).max() > 60
            assert shines == (mood in lit_moods), f"the {name}'s {material} {'shines' if mood in lit_moods else 'is dark'} at {mood}"


def test_a_color_given_to_an_extra_reaches_its_paper_and_one_without_keeps_its_own():
    for extra in ch.EXTRAS:
        plain = ch.figure("x", {"kind": "person", "extras": [extra]})
        tinted = ch.figure("x", {"kind": "person", "extras": [{"name": extra, "color": "rose"}]})
        bare = ch.figure("x", {"kind": "person", "extras": [{"name": extra}]})
        materials = {c.material for c in tinted.cuts(tinted.pose("stand", 0.0, 0.0, {}), 0.0, 0.0, PX)}
        assert any(plain.color(m) != tinted.color(m) for m in materials), f"a rose {extra} is rose paper"
        assert all(plain.color(m) == bare.color(m) for m in materials), f"a {extra} named without a color keeps its own"


@pytest.mark.parametrize("age", ch.AGES)
def test_a_person_at_rest_breathes_through_a_few_poses_rather_than_a_new_one_every_drawing(age):
    act = ch.Actor(ch.figure("x", {"kind": "person", "age": age}), 0.0, PX, "right", [], [], 0, 400)
    drawn = range(200, 284, 2)
    poses = {tuple(sorted(act.pose(f).items())) for f in drawn}
    assert len(poses) <= len(drawn) // 4, f"standing, its painting is kept over several drawings ({len(poses)} poses in {len(drawn)})"


def test_a_gesture_on_the_cue_of_a_walk_follows_it_on_arrival_at_the_walks_own_pace():
    fig = ch.figure("x", {"kind": "person"})
    act = ch.Actor(fig, 0.0, PX, "right", [{"frame": 10, "do": "walk", "to": 2 * PX}, {"frame": 10, "do": "wave"},
                                           {"frame": 400, "do": "point"}], [], 0, 500)
    assert [seg.do for seg in act.segments] == ["stand", "walk", "wave", "point"]
    walk, wave = act.segments[1], act.segments[2]
    assert act.x(wave.start) == pytest.approx(2 * PX, abs=1.0), "it waves where it arrives"
    assert wave.start - walk.start == pytest.approx(2 / fig.speed("walk"), rel=0.05), "at its natural pace"


# --- the settings -----------------------------------------------------------


def built(setting: str, time: str, seed: int, look: str) -> list:
    """A setting rendered in a look on the small frame's stage."""
    st = theater.stage_of(SMALL)
    return sn.Backdrop(sn.build(setting, time, seed, st.w, st.h, st.ground, st.px, st.width), look).plates


@pytest.mark.parametrize("look", ["paper", "shadow"])
def test_every_setting_is_the_same_each_time_it_is_built_and_another_seed_is_another_place(look):
    for i, setting in enumerate(sn.SETTINGS):
        time = sn.TIMES[i % len(sn.TIMES)]
        once, again = built(setting, time, 3, look), built(setting, time, 3, look)
        assert len(once) == len(again) >= 3, f"{setting} has a sky and layers"
        for a, b in zip(once, again):
            assert (a.x, a.y) == (b.x, b.y) and np.array_equal(a.rgba, b.rgba), f"{setting} at {time} is built the same"
    for setting in ("village", "city", "forest"):
        a, b = built(setting, "day", 3, look), built(setting, "day", 4, look)
        assert any(p.rgba.shape != q.rgba.shape or not np.array_equal(p.rgba, q.rgba) for p, q in zip(a[1:], b[1:])), setting


@pytest.mark.parametrize("look", ["paper", "shadow"])
def test_every_named_view_of_the_stage_is_covered_by_the_setting(look):
    world = theater.StageWorld(theater.stage_of(SMALL), look, {}, (0, 0, 0), (0, 0, 0), (0, 0, 0))
    st = world.stage
    views = [world.view(name) for name in world.views]
    views += [world.view({"at": place, "zoom": z}) for place in st.places() for z in (1.0, 1.6, 2.4)]
    for setting in ("sea", "room", "mountains"):
        bd = sn.Backdrop(sn.build(setting, "dusk", 2, st.w, st.h, st.ground, st.px, st.width), look)
        for view in views:
            if not 0 <= view.cx <= st.width:
                continue
            canvas = np.full((st.h, st.w, 3), np.nan, np.float32)
            bd.draw(canvas, (view.cx, view.cy, view.zoom), 0)
            assert not np.isnan(canvas).any(), f"{setting} leaves a hole at {view}"


CAPTIONS = ("Once upon a time, in a village by the sea, there lived a girl named Mara and her dog.",
            "Once upon a time, in a village at the end of a long road by the sea, there lived a girl who waited "
            "every evening on the harbor wall for her father's boat to come home.")
"""A caption set at its largest over three lines, and one so long it is set smaller to fit."""


def covers(backdrop, disk: tuple[float, float, float], view) -> float:
    """The most of any pixel of a disk `(x, y, r)` on the frame that a backdrop's layers behind the actors cover in a view, 0 to 1."""
    x, y, r = disk
    ys, xs = np.mgrid[math.floor(y - r) : math.ceil(y + r) + 1, math.floor(x - r) : math.ceil(x + r) + 1]
    inside = (xs - x) ** 2 + (ys - y) ** 2 <= r * r
    xs, ys = xs[inside], ys[inside]
    most = 0
    for plate in backdrop.plates[1:]:
        if plate.depth > 1.0:
            continue
        ox, oy, zk = backdrop.place(plate.depth, view)
        col = np.round((xs - ox) / zk - plate.x).astype(int)
        row = np.round((ys - oy) / zk - plate.y).astype(int)
        on = (row >= 0) & (row < plate.rgba.shape[0]) & (col >= 0) & (col < plate.rgba.shape[1])
        if on.any():
            most = max(most, int(plate.rgba[row[on], col[on], 3].max()))
    return most / 255


def test_the_sun_and_moon_stay_out_of_the_captions_band_and_from_behind_a_tall_piece_in_both_looks_and_shapes():
    """A sun or moon clears the captions, and no piece taller than a person stands before it in any shot, at any time of day.

    The sea's one such piece is its lighthouse (the far layer without the
    water and the island), standing where it does at every time of day; the
    camera may frame the stage anywhere across it, from the wide shot to the
    closest named view, as the sky stays put.
    """
    for size in ((1080, 1920), (1920, 1080)):
        x0, y0, x1, y1 = theater.caption_band(size)
        for look in ("paper", "shadow"):
            for text in CAPTIONS:
                piece = theater.caption_piece(text, look, size, 1, None, True)
                rows = np.flatnonzero(piece[..., 3].max(axis=1) > 8)
                cols = np.flatnonzero(piece[..., 3].max(axis=0) > 8)
                assert y0 + theater.CAPTION_GAP * size[1] + rows[-1] <= y1, f"what shows of a caption fits the band ({look}, {size})"
                assert x0 <= (size[0] - piece.shape[1]) / 2 + cols[0], f"and is no wider ({look}, {size})"
            world = theater.StageWorld(theater.stage_of(size), look, {}, (0, 0, 0), (0, 0, 0), (0, 0, 0))
            st = world.stage
            views = [world.view(name) for name in world.views] + [
                (cx, world.frame_y(zoom), zoom) for zoom in (1.0, 1.3, 1.6) for cx in np.linspace(st.w / (2 * zoom), st.width - st.w / (2 * zoom), 25)]
            sea = world.scenery(("sea", "day", 1))
            tower = sn.Backdrop(dataclasses.replace(sea, layers={"far": [c for c in sea.layers["far"] if c.material not in ("deep-blue", "moss")]}), look)
            for time in sn.TIMES:
                _, x, y, r, reach = sn.sky_body(world.scenery(("sea", time, 1)), look)
                gap = math.hypot(x - min(max(x, x0), x1), y - min(max(y, y0), y1))
                assert gap >= reach - 0.5, f"the {time} sun or moon and its halo clear the captions ({look}, {size})"
                hidden = [view for view in views if covers(tower, (x, y, r), view) > 0.25]
                assert not hidden, f"the lighthouse stands before the {time} {'moon' if time == 'night' else 'sun'} ({look}, {size}) in views {hidden[:3]}"


@pytest.mark.parametrize("look", ["paper", "shadow"])
def test_rocks_and_fences_before_the_stage_stand_inside_the_wide_shot(look):
    for size in ((1080, 1920), (1920, 1080)):
        st = theater.stage_of(size)
        for setting in ("sea", "village"):
            front = sn.Backdrop(sn.build(setting, "day", 1, st.w, st.h, st.ground, st.px, st.width), look).plates[-1]
            assert front.depth > 1.0
            assert front.y + front.rows[1] < st.h, f"the {setting}'s front pieces show their foot, not a hump cut by the frame ({size})"


def test_a_frame_of_the_stage_is_the_same_whatever_was_drawn_before_it():
    scene = render.demo_scene(theater.STYLE)
    scene = spec.Scene({**scene.data, "size": f"{SMALL[0]}x{SMALL[1]}"}, scene.timing)
    turning = next(el for el in scene.elements if el.id == "harbor").at + 9
    for f in (scene.frames // 3, turning):
        alone = render.Renderer(scene).frame(f)
        after = render.Renderer(scene)
        for g in (scene.frames - 1, 0, f + 1, f - 1):
            after.frame(g)
        assert np.array_equal(alone, after.frame(f)), f"frame {f} depends on the frames drawn before it"


# --- the stage --------------------------------------------------------------


def test_a_light_blends_the_mood_over_its_duration_and_holds_it():
    elements = [
        {"id": "s", "kind": "scene", "at": "start", "until": "end", "setting": "field", "time": "day", "transition": "cut"},
        {"id": "l", "kind": "light", "at": {"frame": 20}, "until": "end", "mood": "night", "dur": 30},
    ]
    scene = story(shadow, elements)
    tl = scene.world.timeline(scene)
    setting = tl.settings[0]
    assert tl.moods(10, setting) == [("day", 1.0)]
    halfway = dict(tl.moods(35, setting))
    assert 0.2 < halfway.get("night", 0.0) < 0.8 and math.isclose(sum(halfway.values()), 1.0)
    assert dict(tl.moods(60, setting)).get("night", 0.0) == pytest.approx(1.0)


def test_an_actor_naming_someone_outside_the_cast_says_who_the_cast_has():
    with pytest.raises(Exception, match="mara"):
        scene = story(theater, [{"id": "a", "kind": "actor", "who": "nobody", "at": "start", "until": "end"}])
        render.Renderer(scene).frame(1)


def test_the_stage_shows_the_first_setting_from_the_first_frame_and_the_latest_begun_through_a_gap():
    scene = story(theater, [setting({"word": "two"}, "forest", until={"word": "three"}), setting({"word": "five"}, "sea")],
                  world={"setting": "city"})
    world, f2, f3, f5 = scene.world, scene.cue({"word": "two"}), scene.cue({"word": "three"}), scene.cue({"word": "five"})
    assert world.setting_at(scene, 0).setting == "forest", "a story opens on its first setting, whatever its cue"
    assert world.setting_at(scene, (f3 + f5) // 2).setting == "forest", "a gap shows the setting last begun, not the opening one"
    assert world.setting_at(scene, f5).setting == "sea" and f2 > 0


def test_a_time_of_day_by_another_name_lights_the_stage_as_its_own_word_does():
    scene = story(shadow, [setting("start", "coast", time="sunset"),
                           {"id": "l", "kind": "light", "at": {"word": "two"}, "until": "end", "mood": "midnight", "dur": 4}],
                  world={"setting": "woods", "time": "evening"})
    tl = scene.world.timeline(scene)
    assert (tl.settings[0].setting, tl.settings[0].time) == ("sea", "dusk")
    assert (scene.world.opening.setting, scene.world.opening.time) == ("forest", "dusk")
    assert dict(tl.moods(scene.end, tl.settings[0])) == {"night": pytest.approx(1.0)}
    render.Renderer(scene).frame(scene.end)


def test_a_light_from_an_earlier_setting_does_not_carry_into_the_next():
    scene = story(shadow, [setting("start", "field"), setting({"word": "four"}, "village"),
                           {"id": "l", "kind": "light", "at": {"word": "two"}, "until": "end", "mood": "night", "dur": 4}])
    tl = scene.world.timeline(scene)
    assert dict(tl.moods(scene.cue({"word": "three"}), tl.settings[0])).get("night") == pytest.approx(1.0)
    assert tl.moods(scene.end, tl.settings[1]) == [("day", 1.0)]


def test_a_light_cut_short_by_its_until_fades_out_from_the_weight_it_reached():
    scene = story(shadow, [setting("start", "field"),
                           {"id": "l", "kind": "light", "at": {"frame": 20}, "until": {"frame": 30}, "mood": "night", "dur": 40}])
    tl = scene.world.timeline(scene)
    night = [dict(tl.moods(f, tl.settings[0])).get("night", 0.0) for f in range(15, 90)]
    assert max(night) < 0.5, "it was cut short before it reached the night"
    assert max(abs(b - a) for a, b in zip(night, night[1:])) < 0.08, "and it never jumps"
    assert night[-1] < 1e-3, "and it is gone once it has blended back"


@pytest.mark.parametrize("transition", ["fade", "page"])
def test_a_change_of_setting_starts_from_the_last_picture_under_its_light(transition):
    cut = 40
    elements = [setting("start", "field"), setting({"frame": cut}, "village", transition=transition),
                {"id": "l", "kind": "light", "at": "start", "until": "end", "mood": "night", "dur": 90}]
    scene = story(shadow, elements)
    assert 0.25 < dict(scene.world.timeline(scene).moods(cut - 1, scene.world.setting_at(scene, 0))).get("night", 0) < 0.5
    r = render.Renderer(scene)
    before, after = r.frame(cut - 1).astype(np.int16), r.frame(cut).astype(np.int16)
    assert np.median(np.abs(after - before)) <= 2, "the old setting goes on in the light it had"


def test_a_bottom_caption_sits_on_the_bottom_of_the_safe_area():
    for size in ((1080, 1920), (1920, 1080)):
        caption = {"id": "c", "kind": "caption", "at": "start", "until": "end", "text": "Every day, she waited.", "position": "bottom"}
        scene = story(theater, [setting("start", "field"), caption], size=size)
        assert render.text_problems(scene) == [], size
        marks: list = []
        render.Renderer(scene).frame(scene.end, marks)
        box = next(box for name, box, _ in marks if name == "c")
        safe = render.core.safe_box(size)
        assert safe.y1 - 0.1 * size[1] < box.y1 <= safe.y1 + 1, f"it rests on the bottom of the safe area ({size})"


def test_a_props_dy_raises_it_by_heights_of_a_person():
    def top(dy: float) -> float:
        prop = {"id": "p", "kind": "prop", "prop": "well", "at": "start", "until": "end", "place": "center", "dy": dy, "arrive": "none"}
        scene = story(theater, [setting("start", "field"), prop])
        marks: list = []
        render.Renderer(scene).frame(scene.end, marks)
        return next(box for name, box, _ in marks if name == "p").y0

    px = theater.stage_of(SMALL).px
    assert top(0.0) - top(0.5) == pytest.approx(0.5 * px, abs=2.0)


def test_a_view_on_a_place_of_the_worlds_own_off_the_ground_is_centered_where_it_is():
    world = theater.StageWorld(theater.stage_of(SMALL), "paper", {"world": {"places": {"balcony": [300, 40]}}}, (0, 0, 0), (0, 0, 0), (0, 0, 0))
    assert world.view({"at": "balcony", "zoom": 1.6})[:2] == (300, 40)


def test_one_cast_member_on_several_actor_elements_is_one_figure():
    scene = story(theater, [setting("start", "field"),
                            {"id": "a", "kind": "actor", "who": "mara", "at": "start", "until": {"word": "three"}},
                            {"id": "b", "kind": "actor", "who": "mara", "at": {"word": "three"}, "until": "end"}])
    first, second = (scene.world.actor(scene, el) for el in scene.elements if el.kind == "actor")
    assert first.figure is second.figure


def test_a_puppet_that_has_left_the_stage_lets_go_of_its_paintings():
    scene = story(theater, [setting("start", "field"),
                            {"id": "a", "kind": "actor", "who": "mara", "at": "start", "until": {"word": "two"}},
                            {"id": "b", "kind": "actor", "who": "pip", "at": {"word": "four"}, "until": "end"}])
    r = render.Renderer(scene)
    r.frame(scene.cue({"word": "one"}) + 2)
    r.frame(scene.end)
    assert set(scene.world._paintings) == {"b"}


def test_an_actor_at_scale_zero_is_refused_by_the_check_and_still_draws():
    scene = story(theater, [setting("start", "field"), {"id": "a", "kind": "actor", "who": "mara", "at": "start", "until": "end", "scale": 0}],
                  strict=False)
    render.Renderer(scene).frame(scene.end)
    assert any("scale" in p for p in theater.story_problems(scene))


def test_the_check_names_every_word_the_stage_does_not_know_with_the_words_it_could_be(tmp_path, monkeypatch):
    monkeypatch.setenv("CUTROOM_HOME", str(tmp_path))
    cast = {
        "a": {"kind": "person", "age": "teen", "hair": {"style": "mohawk", "color": "gold"}, "outfit": {"top": "cape", "colors": ["mauve"]},
              "extras": ["wings", {"name": "bag", "color": "accent"}]},
        "b": {"kind": "dragon"},
    }
    elements = [
        setting("start", "moon", time="teatime", transition="wipe"),
        {"id": "x", "kind": "actor", "who": "nobody", "at": "start", "until": "end"},
        {"id": "y", "kind": "actor", "who": "a", "at": "start", "until": "end",
         "actions": [{"at": "start", "do": "dance"}, {"at": "start", "do": "walk", "to": "nowhere"}, {"at": "start", "expression": "smug"},
                     {"at": {"word": "two"}, "do": "wave"}, {"at": {"word": "two"}, "do": "point"}]},
        {"id": "w", "kind": "weather", "type": "hail", "at": "start", "until": "end"},
        {"id": "p1", "kind": "prop", "prop": "spaceship", "at": "start", "until": "end"},
        {"id": "p2", "kind": "prop", "file": "missing.png", "at": "start", "until": "end"},
        {"id": "p3", "kind": "prop", "at": "start", "until": "end"},
        {"id": "p4", "kind": "prop", "prop": "boat", "color": "accent", "at": "start", "until": "end"},
    ]
    scene = story(theater, elements, cast, strict=False, folder=tmp_path)
    assert render.still_stretches(scene) is not None, "an actor the stage cannot make does not stop the rest of the check"
    found = theater.STYLE.problems(scene)
    said = "\n".join(found)
    for word, choice in (("teen", "elder"), ("mohawk", "ponytail"), ("gold", "ochre"), ("cape", "robe"), ("mauve", "terracotta"),
                         ("wings", "staff"), ("accent", "umber"), ("dragon", "horse"), ("moon", "village"), ("teatime", "dusk"),
                         ("wipe", "curtain"), ("nobody", "a, b"), ("dance", "kneel"), ("nowhere", "far-left"), ("smug", "scared"),
                         ("hail", "fireflies"), ("spaceship", "lighthouse"), ("wave and point", "share one cue")):
        assert any(word in p and choice in p for p in found), f"{word!r} is named with {choice!r}:\n{said}"
    assert re.search(r"missing\.png.* not in", said) and re.search(r"elements\[6\].*needs `prop`", said), said


def test_the_scene_kind_offers_every_other_name_for_a_place_or_time_and_no_word_it_does_not_know():
    doc = theater.scene.__doc__.split("Example:")[0]
    offered = set(re.findall(r"`([a-z]+)`", doc))
    known = {*sn.SETTINGS, *sn.TIMES, *sn.ALIASES, *theater.TRANSITIONS, "setting", "time", "seed", "transition", "dur", "until"}
    assert offered <= known, offered - known
    assert set(sn.ALIASES) <= offered, set(sn.ALIASES) - offered


@pytest.mark.parametrize("style", [theater, shadow], ids=["theater", "shadow"])
def test_the_demo_moves_often_enough_and_keeps_its_captions_safe_in_both_orientations(style):
    for horizontal in (False, True):
        scene = render.demo_scene(style.STYLE, horizontal)
        assert scene.problems == []
        assert render.still_stretches(scene) == []
        assert render.text_problems(scene) == []
