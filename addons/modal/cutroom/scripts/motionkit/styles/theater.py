# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Paper Theater ("theater"): any story told with jointed paper puppets on a stage of layered cut paper.

A scene of this style is a toy theater. Its settings (city, village,
forest, mountains, sea, desert, field, castle, room, space, snow, at dawn,
day, dusk, or night) are drawn by `scenery` as layers of cut paper that
slide past one another with parallax when the camera trucks; its cast (the
scene's `cast`) are puppets of `characters`, jointed with split pins, who
walk, run, point, wave, sit, kneel, jump, fall, and talk on cues; captions
are storybook lines in IM Fell English on torn paper strips; a change of
setting turns the page, draws the curtain, or fades. Shadow Play
(`shadow`) is this same stage lit from behind, so the machinery here serves
both styles and every draw function asks the world for its look.

**The stage.** `Stage` fixes the geometry from the frame alone: an adult is
`px` pixels tall (28% of a vertical frame, half a horizontal one), the
feet stand on the ground line `ground`, and the stage is three frames
wide, so the camera can truck to `far-left` and `far-right` and an actor
can enter from `offstage-left`. The named places (`center`, `left`,
`right`, `near-left`, `near-right`, `far-left`, `far-right`,
`offstage-left`, `offstage-right`) stand on the ground line; a camera
view on a named place frames the figures standing there, tilting toward
their middle as it zooms in, and never pulls out past the frame (zoom 1),
where the paper layers would end.

**The world and the timeline.** `StageWorld` is the scene's world. The
`scene` elements are the settings in order of their cues; the world draws
the backdrop of the one most recently begun (`Timeline.current`) under
every element, the first from frame 0 whatever its cue, so the stage is
never bare. A scene without a `scene` element plays in the `world`
field's opening setting. Setting and time words are read once into the
generator's own names, so the sky, the puppets, and the props agree. A backdrop
(`scenery.Backdrop`, several cut-paper plates) is built the first time it
is seen and the last three are kept, 50 to 90 MB each. When the camera
holds still the composed backdrop is kept and copied, so a held shot costs
one copy; a moving camera places every plate. Light changes (`light`, in
Shadow Play) blend two moods of one setting over their `dur`.

**Puppets and props.** An actor's whole track is simulated once
(`characters.Actor`), so any frame stands alone. Puppets move on twos: a
puppet is painted once per motion frame at a zoom rounded to steps of 8%
and laid scaled from there, so the second frame of each pair and a slow
zoom reuse the painting; a puppet takes its zoom step from its own motion
frame, so a push-in repaints each on its own frame. Every other puppet takes its pairs a frame
later, so a stage of several puppets spreads their paintings over both
frames of a pair. A painting is keyed by the pose, not the frame, and
breathing moves in small steps (`characters`), so a puppet standing
still is painted again only when a breath crosses a step. A puppet keeps
only its last two paintings, on the world rather than in the frame
cache, which they would fill with paintings never seen again, and they
are dropped a few frames after it was last drawn. A cast member's
figure, and the gait measured from it, is made once however many actor
elements play it. A prop does not move, so it is painted once
per time of day, at the closest the camera comes to it, and shrunk where
the camera is farther; a prop's `dx` and `dy` are in heights of a person, so it keeps
its place on the stage at every zoom. At night the paper of puppets and props darkens toward the
night blue, as the backdrop does, but less: they stand in the stage's lamps.

**What sits above everything.** The style's overlay draws, after every
element, the front layer of scenery (the grass and fences between the
audience and the stage), then the change of setting: the old page of a
`page` change folding over (its paper back shaded at the crease and its
shadow on the new page), the old page of a `fade` dissolving, and the
curtains of a `curtain` change (closing before the cue, opening after it).
The old page is the last frame before the change, made once
(`old_page`), so the outgoing setting keeps the light that was on it and
a dissolve costs one blend a frame. A caption sits at the top of the
safe area, above the stage, where the front layer never reaches, or on
its bottom, over the actors' legs.
"""

from __future__ import annotations

import math
import re
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Callable, Sequence

import cv2
import numpy as np

from .. import characters as ch
from .. import core
from .. import scenery as sn
from .. import stagecraft as sc
from ..core import Palette, Style, View
from ..elements import Ctx, Element, SoundEvent, kind
from ..spec import where
from ..timing import fake_timing

LOOK = "paper"
TRANSITIONS = {"page": 26, "curtain": 44, "fade": 20, "cut": 0}
"""The ways one setting gives way to the next, and the frames each takes by default."""
ZOOM_STEP = 1.08
"""Puppets and props are painted at zooms rounded to steps of this factor and laid scaled from there."""
BACKDROPS_KEPT = 3
PAINTINGS_KEPT = 2
"""The last paintings of each puppet kept: the two frames of a pair on twos share one."""
PAINTED_WITHIN = 4
"""Frames after which a puppet not painted again has left the frame or the stage, and its paintings are dropped."""
FRONT_FADE = 0.08
"""How far under the share of its height its pieces need in the frame to read ([`scenery.Plate`]'s `reads`) the front layer has faded away."""


PALETTE = Palette({
    "paper": sc.ROLES["cream"],
    "ink": sc.ROLES["charcoal"],
    "accent": sc.ROLES["terracotta"],
    "sheet": core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.55),
    "on-sheet": sc.ROLES["charcoal"],
    **sc.ROLES,
})
"""The paper of the theater: sky, deep blue, leaf, moss, ochre, terracotta, rose, cream, charcoal, and white, with umber and stone mixed from them."""


# ------------------------------------------------------------------ the stage


@dataclass(frozen=True)
class Stage:
    """The stage a frame size gets: the frame, an adult's height `px`, the ground line, and the stage's width, all in pixels."""

    w: int
    h: int
    px: float
    ground: float
    width: float

    @property
    def center(self) -> float:
        """The middle of the stage, where the camera starts."""
        return self.width / 2

    def places(self) -> dict[str, tuple[float, float]]:
        """The named places, each a point on the ground line."""
        c, w, g = self.center, self.w, self.ground
        off = 0.5 * w + 0.3 * self.px
        return {
            "center": (c, g), "left": (c - 0.24 * w, g), "right": (c + 0.24 * w, g),
            "near-left": (c - 0.12 * w, g), "near-right": (c + 0.12 * w, g),
            "far-left": (c - 0.9 * w, g), "far-right": (c + 0.9 * w, g),
            "offstage-left": (c - off, g), "offstage-right": (c + off, g),
        }


def stage_of(size: Sequence[int]) -> Stage:
    """The stage for a frame size: a person 28% of a vertical frame tall (half of a horizontal one), the ground line low in the frame."""
    w, h = int(size[0]), int(size[1])
    vertical = h > w
    return Stage(w, h, float(round(h * (0.28 if vertical else 0.5))), float(round(h * (0.78 if vertical else 0.86))), 3.0 * w)


# ------------------------------------------------------------------ settings and light over time


@dataclass
class Setting:
    """One setting on the timeline: its element (none for the opening), what and when, its seed, how it arrives, and the frame it begins.

    `setting` and `time` are the generator's own names ([`scenery.canonical`]),
    so the puppets' light and the sky agree whatever word the scene used.
    """

    el: Element | None
    setting: str
    time: str
    seed: int
    transition: str
    dur: int
    start: int = 0

    def key(self, time: str | None = None) -> tuple[str, str, int]:
        """The backdrop it needs, at its own time or another, as the generator names them."""
        return (*sn.canonical(self.setting, time or self.time), self.seed)


@dataclass
class Light:
    """A change of mood (Shadow Play): from its frame to its `until`, blended in and out over `dur` frames."""

    el: Element
    mood: str
    dur: int


def setting_of(el: Element, start: int) -> Setting:
    """A `scene` element read as a setting on the timeline, beginning at `start`."""
    transition = str(el.get("transition", "page"))
    if transition not in TRANSITIONS:
        transition = "page"
    dur = int(el.get("dur", TRANSITIONS[transition]))
    setting, time = sn.canonical(str(el.get("setting", "field")), str(el.get("time", el.get("mood", "day"))))
    return Setting(el, setting, time, int(el.get("seed", 1)), transition, max(0, dur), start)


class Timeline:
    """Every setting and light of a scene in cue order, and which is on at a frame.

    A setting lasts until the next one begins, whatever its `until`, and
    the first is on from the first frame, whatever its cue: the stage is
    never left without one.
    """

    def __init__(self, scene: Any):
        self.scene = scene
        scenes = sorted((el for el in scene.elements if el.kind == "scene"), key=lambda el: (el.at, el.index))
        self.settings = [setting_of(el, el.at if i else 0) for i, el in enumerate(scenes)]
        self.lights = sorted((Light(el, sn.canonical("field", str(el.get("mood", el.get("time", "night"))))[1], int(el.get("dur", 36)))
                              for el in scene.elements if el.kind == "light"), key=lambda li: li.el.at)

    def current(self, f: int) -> int | None:
        """The index of the setting on at frame `f`, the latest begun; none when the scene has no `scene` element."""
        found = None
        for i, s in enumerate(self.settings):
            if s.start <= f:
                found = i
        return found

    def before(self, i: int) -> Setting | None:
        """The setting a setting replaces."""
        return self.settings[i - 1] if i > 0 else None

    def moods(self, f: float, setting: Setting) -> list[tuple[str, float]]:
        """The times of day lighting a setting at frame `f`, each with its weight.

        Each light that begins in the setting blends toward its mood over
        its `dur`, and back to the setting's own time from its `until`. A
        blend starts from the light as it stood when the blend began, so a
        light cut short by its `until` fades out from the weight it reached
        rather than jumping. A light from before the setting began does not
        carry into it: a new setting starts in its own time.
        """
        events: list[tuple[int, str, int]] = []
        for li in self.lights:
            if li.el.at < setting.start:
                continue
            events.append((li.el.at, li.mood, li.dur))
            if li.el.until < self.scene.frames:
                events.append((li.el.until, setting.time, li.dur))
        events.sort()
        weights = {setting.time: 1.0}
        for j, (at, mood, dur) in enumerate(events):
            if at > f:
                break
            upto = min(f, events[j + 1][0]) if j + 1 < len(events) else f
            k = core.smoothstep(core.clamp01((upto - at) / dur)) if dur > 0 else 1.0
            weights = {m: w * (1.0 - k) for m, w in weights.items()}
            weights[mood] = weights.get(mood, 0.0) + k
        return [(m, w) for m, w in weights.items() if w > 1e-4]


def dominant(moods: Sequence[tuple[str, float]]) -> str:
    """The time of day weighing most."""
    return max(moods, key=lambda m: m[1])[0]


# ------------------------------------------------------------------ the world


class StageWorld(core.World):
    """The world of a story scene: the stage's places and views, its backdrops, its timeline, and its actors.

    `look` is `"paper"` or `"shadow"`. The world keeps what costs to make
    (backdrops, the simulated actors, the timeline) for as long as the
    scene renders; see the module docblock for what each costs.
    """

    def __init__(self, stage: Stage, look: str, data: dict, background: core.Color, sheet: core.Color, verso: core.Color):
        world = data.get("world") if isinstance(data.get("world"), dict) else {}
        places = {**stage.places(), **{str(k): tuple(v) for k, v in (world.get("places") or {}).items()}}
        views = {
            "wide": {"at": "center", "zoom": 1.0}, "close": {"at": "center", "zoom": 1.5},
            "close-left": {"at": "left", "zoom": 1.6}, "close-right": {"at": "right", "zoom": 1.6},
            "far-left": {"at": "far-left", "zoom": 1.0}, "far-right": {"at": "far-right", "zoom": 1.0},
            **(world.get("views") or {}),
        }
        super().__init__(int(stage.width), stage.h, frame=(stage.w, stage.h), background=background, views=views, places=places)
        self.stage = stage
        self.look = look
        self.sheet = sheet
        self.verso = verso
        self.opening = Setting(None, *sn.canonical(str(world.get("setting", "field")), str(world.get("time", world.get("mood", "day")))),
                               int(world.get("seed", 1)), "cut", 0)
        self._backdrops: OrderedDict[tuple, sn.Backdrop] = OrderedDict()
        self._timeline: Timeline | None = None
        self.blind: int | None = None
        self._figures: dict[str, ch.Figure] = {}
        self._actors: dict[str, ch.Actor] = {}
        self._paintings: dict[str, tuple[int, OrderedDict[Any, Any]]] = {}
        self._ranks: dict[str, int] | None = None
        self._closest: dict[str, float] = {}
        self._held_key: Any = None
        self._held: np.ndarray | None = None
        self._last_key: Any = None
        self._scratch: np.ndarray | None = None
        self.page: tuple[Any, np.ndarray] | None = None

    # ---- places and views

    def to_world(self, place: Any) -> tuple[float, float]:
        """A place as stage pixels: `[x, y]`, a named place, or a named place shifted by heights of a person (`"far-right+0.5"`)."""
        if isinstance(place, str) and place not in self.places:
            m = re.fullmatch(r"([a-z-]*[a-z])([+-]\d*\.?\d+)", place.strip())
            if m and m.group(1) in self.places:
                x, y = self.places[m.group(1)]
                return x + float(m.group(2)) * self.stage.px, y
        return super().to_world(place)

    def home(self) -> View:
        """The middle of the stage at zoom 1."""
        return View(self.stage.center, self.stage.h / 2, 1.0)

    def frame_y(self, zoom: float) -> float:
        """Where a view on a named place centers vertically: the frame's middle at zoom 1, the figures' middle from zoom 2."""
        s = core.clamp01(zoom - 1.0)
        return core.lerp(self.stage.h / 2, self.stage.ground - 0.55 * self.stage.px, s)

    def view(self, spec: Any) -> View:
        """A view as the base world reads it, except that a named place on the ground line frames its figures and no view pulls out past zoom 1.

        A place of the `world`'s own off the ground line (a window, a
        balcony) is centered as given.
        """
        if isinstance(spec, dict) and "at" in spec and "box" not in spec:
            zoom = max(1.0, float(spec.get("zoom", 1.0)))
            x, y = self.to_world(spec["at"])
            if isinstance(spec["at"], str) and y == self.stage.ground:
                y = self.frame_y(zoom)
            return View(x, y, zoom)
        v = super().view(spec)
        return View(v.cx, v.cy, max(1.0, v.zoom))

    # ---- what the world keeps

    def timeline(self, scene: Any) -> Timeline:
        """The scene's settings and lights, read once."""
        if self._timeline is None or self._timeline.scene is not scene:
            self._timeline = Timeline(scene)
        return self._timeline

    def setting_at(self, scene: Any, f: int) -> Setting:
        """The setting on at frame `f`: the current `scene` element's, else the opening one."""
        tl = self.timeline(scene)
        i = tl.current(f)
        return tl.settings[i] if i is not None else self.opening

    def scenery(self, key: tuple[str, str, int]) -> sn.Scenery:
        """A setting at a time of day built for this stage, its sun or moon kept out of the captions' band and from behind its tall pieces in every shot."""
        st = self.stage
        return sn.build(key[0], key[1], key[2], st.w, st.h, st.ground, st.px, st.width, clear=caption_band((st.w, st.h)),
                        shots=tuple((zoom, self.frame_y(zoom)) for zoom in SHOT_ZOOMS))

    def light_right(self, setting: Setting, moods: Sequence[tuple[str, float]]) -> bool | None:
        """Whether the sun or moon of the dominant mood's sky stands right of the frame's middle in a setting, where shadow play's rims face; nothing for paper."""
        if self.look == "paper":
            return None
        sky = self.backdrop(setting.key(dominant(moods))).scenery
        return sn.sky_body(sky, self.look)[1] >= sky.w / 2

    def backdrop(self, key: tuple[str, str, int]) -> sn.Backdrop:
        """A setting's backdrop at a time of day, built the first time and kept among the last few."""
        if key in self._backdrops:
            self._backdrops.move_to_end(key)
            return self._backdrops[key]
        bd = sn.Backdrop(self.scenery(key), self.look)
        self._backdrops[key] = bd
        while len(self._backdrops) > BACKDROPS_KEPT:
            self._backdrops.popitem(last=False)
        return bd

    def actor(self, scene: Any, el: Element) -> ch.Actor:
        """An actor element's whole track, simulated once.

        Raises `KeyError` when its `who` is not in the cast or a place it
        names is unknown.
        """
        if el.id not in self._actors:
            cast = scene.data.get("cast") or {}
            who = str(el.get("who", ""))
            if who not in cast:
                known = ", ".join(sorted(cast)) or "none"
                raise KeyError(f'the cast has no "{who}" (it has {known}); add it to the scene\'s "cast"')
            if who not in self._figures:
                self._figures[who] = ch.figure(who, cast[who])
            self._actors[el.id] = make_actor(scene, el, self.stage, self._figures[who])
        return self._actors[el.id]

    def motion_frame(self, scene: Any, el: Element, f: int) -> int:
        """The frame an actor is posed from at frame `f`: on twos, every other actor a frame later.

        Staggering the pairs spreads the puppets' paintings over both
        frames of a pair, so a stage of three puppets paints one or two a
        frame rather than three on one and none on the next.
        """
        if self._ranks is None:
            actors = [e for e in scene.elements if e.kind == "actor"]
            self._ranks = {e.id: i % 2 for i, e in enumerate(actors)}
        late = self._ranks.get(el.id, 0)
        return max(el.at, f - ((f + late) % 2))

    def painting(self, owner: str, f: int, key: Any, make: Callable[[], Any]) -> Any:
        """A puppet's painting under `key` at frame `f`, made the first time and kept among its owner's last few.

        Most paintings serve a pair of frames on twos, so the frame cache's
        budget would fill with paintings never seen again; an owner's own
        short list keeps memory flat however long the scene. An owner not
        painted within [`PAINTED_WITHIN`] frames of `f` has left the stage
        or the frame, and its list goes with it.
        """
        for gone in [o for o, (used, _) in self._paintings.items() if abs(used - f) > PAINTED_WITHIN]:
            del self._paintings[gone]
        kept = self._paintings.get(owner, (f, OrderedDict()))[1]
        self._paintings[owner] = (f, kept)
        if key in kept:
            kept.move_to_end(key)
            return kept[key]
        value = make()
        kept[key] = value
        while len(kept) > PAINTINGS_KEPT:
            kept.popitem(last=False)
        return value

    def closest(self, scene: Any, el: Element) -> float:
        """The zoom step of the closest the camera comes while an element is on: a prop is painted once, at that size.

        A prop does not move, so one painting serves the whole scene,
        shrunk where the camera is farther; painting it at every zoom step
        of a push-in would cost a frame each.
        """
        if el.id not in self._closest:
            last = min(el.until, scene.frames - 1)
            self._closest[el.id] = zoom_step(max(scene.camera.at(f).zoom for f in range(el.at, max(el.at, last) + 1)))
        return self._closest[el.id]

    def scratch(self, shape: tuple[int, ...]) -> np.ndarray:
        """A frame-sized buffer to draw a second picture into."""
        if self._scratch is None or self._scratch.shape != shape:
            self._scratch = np.empty(shape, np.float32)
        return self._scratch

    # ---- drawing

    def paint_back(self, canvas: np.ndarray, view: View, ft: int, setting: Setting, moods: Sequence[tuple[str, float]]) -> None:
        """Draw a setting's backdrop behind the actors, blending its moods; a held camera copies the last picture."""
        parts = [(self.backdrop(setting.key(m)), w) for m, w in moods if w > 0.001]
        bob = any(p.bob[0] for bd, _ in parts for p in bd.plates)
        key = (tuple((setting.key(m), round(w, 3)) for m, w in moods), round(view.cx, 2), round(view.cy, 2), round(view.zoom, 5), ft if bob else 0)
        if key == self._held_key and self._held is not None and self._held.shape == canvas.shape:
            np.copyto(canvas, self._held)
            return
        parts[0][0].draw(canvas, view, ft)
        total = parts[0][1]
        for bd, w in parts[1:]:
            other = self.scratch(canvas.shape)
            bd.draw(other, view, ft)
            total += w
            canvas += (other - canvas) * (w / total)
        if key == self._last_key:
            if self._held is None or self._held.shape != canvas.shape:
                self._held = np.empty_like(canvas)
            np.copyto(self._held, canvas)
            self._held_key = key
        self._last_key = key

    def paint_front(self, canvas: np.ndarray, view: View, ft: int, setting: Setting, moods: Sequence[tuple[str, float]]) -> None:
        """Draw a setting's front layer, the one before the actors.

        The layer stands at the bottom of the frame and slides down out of it
        as the camera pushes in. Once less of its pieces' height is left in
        the frame than they need to read (the plate's `reads`: a fence's
        upper third, most of a rock) it fades, and it is gone
        [`FRONT_FADE`] lower: a sliver of picket tips or the crown of a
        rock along the frame's edge reads as nothing the audience can name.
        The band is narrow so the fade happens while the camera moves, not
        in a shot where it rests.
        """
        first = True
        for m, w in moods:
            if w <= 0.001:
                continue
            bd = self.backdrop(setting.key(m))
            for plate in bd.plates:
                if plate.depth <= 1.0:
                    continue
                ox, oy, zk = bd.place(plate.depth, view)
                x, y = ox + plate.x * zk, oy + plate.y * zk
                top, bottom = y + plate.rows[0] * zk, y + plate.rows[1] * zk
                showing = (canvas.shape[0] - top) / max(1.0, bottom - top)
                seen = core.clamp01((showing - plate.reads + FRONT_FADE) / FRONT_FADE)
                if seen <= 0.001:
                    continue
                if abs(zk - 1.0) < 1e-4:
                    x, y = round(x), round(y)
                sn.blit(canvas, plate.rgba, x, y, zk, plate.solid, opacity=seen * (1.0 if first else w))
            first = False

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """Draw the setting on at frame `f` under its light: the backdrop every element stands in front of.

        The world learns the scene's timeline from the first element or
        overlay that draws, which comes after this; until then it fills
        the canvas with the field and notes the frame in `blind`, and the
        overlay draws that one frame again over its backdrop.
        """
        tl = self._timeline
        if tl is None:
            canvas[:] = self.background
            self.blind = f
            return
        setting = self.setting_at(tl.scene, f)
        self.paint_back(canvas, view, core.on_twos(f), setting, tl.moods(f, setting))


def stage_world(ctx: Ctx) -> StageWorld:
    """The frame's world as a stage; a story kind draws on nothing else."""
    world = ctx.world
    if not isinstance(world, StageWorld):
        raise TypeError("the story kinds draw only on the theater or shadow stage")
    return world


def world_builder(look: str, background: core.Color, sheet: core.Color, verso: core.Color) -> Callable[[dict, tuple[int, int]], StageWorld]:
    """A `build_world` for a look: its field color, its blank first page, and the color of a page's back."""

    def build_world(scene: dict, size: tuple[int, int]) -> StageWorld:
        """The stage for the frame, with the `world` field's opening setting (`setting`, `time`, `seed`), extra `places` and `views`."""
        return StageWorld(stage_of(size), look, scene, background, sheet, verso)

    return build_world


# ------------------------------------------------------------------ painting in either look


def zoom_step(zoom: float) -> float:
    """A zoom rounded to the steps puppets and props are painted at."""
    return ZOOM_STEP ** round(math.log(max(zoom, 0.05)) / math.log(ZOOM_STEP))


def paper_light(s: float) -> sc.PaperLight:
    """The paper lighting for a piece drawn at `s` times the frame's own puppet size."""
    return sc.PaperLight(cast=(7 * s, 11 * s, 7 * s, 0.30), step=(max(1, round(2 * s)), max(1, round(3 * s)), 2.2 * s, 0.26),
                         bevel=0.16, pin=3.6 * s, fiber=2.2 * s)


def stage_colors(base: Callable[[str], Sequence[float]], time: str) -> Callable[[str], tuple]:
    """Paper colors on the stage at a time of day: darkened toward the night blue less than the backdrop, lamps and windows lit."""
    dark = sn.PAPER_TIMES[time].dark
    lit = sn.paper_colors(time, "front")

    def color(material: str) -> tuple:
        """A material's paper under the stage lamps."""
        if material in sn.LIT:
            return lit(material)
        return core.mix(base(material), sn.NIGHT_BLUE, dark * 0.45)

    return color


def role_color(material: str) -> tuple:
    """A material as its paper role; anything else charcoal."""
    return sc.ROLES.get(material, sc.ROLES["charcoal"])


def _wmix(values: Sequence[tuple[Sequence[float], float]]) -> tuple[float, float, float]:
    """The weighted mean of colors."""
    total = sum(w for _, w in values) or 1.0
    return tuple(sum(float(v[i]) * w for v, w in values) / total for i in range(3))  # type: ignore[return-value]


def lighting(moods: Sequence[tuple[str, float]], right: bool | None = None) -> tuple[tuple, tuple, float, dict]:
    """The shadow look's lighting for moods: the silhouettes' tone, the rim's color, the rim's angle, and the lit materials.

    The rim faces the side of the frame the sun or moon is on: `right`, as
    the setting's sky placed it ([`StageWorld.light_right`]), or the side
    of the dominant mood's own hour where there is no sky (a prop drawn
    alone).
    """
    tone = _wmix([(sn.MOODS[m].ink, w) for m, w in moods])
    rim = _wmix([(sn.MOODS[m].rim, w) for m, w in moods])
    main = dominant(moods)
    if right is None:
        right = sn.MOODS[main].body[1] >= 0.5
    return tone, rim, 40.0 if right else 140.0, sn.shadow_lit(main, "ground")


def paint_cuts(cuts: list[sc.Cut], look: str, colors: Callable[[str], Sequence[float]], moods: Sequence[tuple[str, float]], s: float,
               glow: bool = False, right: bool | None = None) -> tuple[np.ndarray, tuple[float, float]] | None:
    """Paint cuts laid out around the origin in a look; the picture and the anchor (fractions of it) where the origin lies.

    `right` is the side the shadow look's rims face ([`lighting`]).
    """
    if look == "paper":
        time = dominant(moods)
        piece = sc.paint_paper(cuts, stage_colors(colors, time), paper_light(s))
    else:
        tone, rim, angle, lit = lighting(moods, right)
        piece = sc.paint_silhouette(cuts, tone, lit=lit, rim=(rim, angle, max(1.2, 2.4 * s)), glow=(rim, 7 * s, 0.35) if glow else None)
    if piece is None:
        return None
    h, w = piece.rgba.shape[:2]
    return piece.rgba, (-piece.x / max(1, w), -piece.y / max(1, h))


def mood_key(moods: Sequence[tuple[str, float]]) -> tuple:
    """Moods as a cache key, the blend rounded to sixteenths."""
    return tuple((m, round(w * 16)) for m, w in moods)


# ------------------------------------------------------------------ actors


def make_actor(scene: Any, el: Element, stage: Stage, fig: ch.Figure) -> ch.Actor:
    """An actor element as a simulated `characters.Actor` of a cast member's figure: its place, facing, and actions on frames."""
    x = scene.place(el.get("place", "center"))[0]
    actions = []
    for i, a in enumerate(el.get("actions") or []):
        if not isinstance(a, dict):
            continue
        d: dict[str, Any] = {"frame": scene.cue(a.get("at", "start"), f"actions[{i}].at")}
        if a.get("do") is not None:
            d["do"] = str(a["do"])
        if a.get("to") is not None:
            d["to"] = scene.place(a["to"])[0]
        for k in ("seat", "aim", "expression", "face"):
            if k in a:
                d[k] = a[k]
        actions.append(d)
    words = [(scene.word_frame(i), scene.word_frame(i, "end")) for i in range(len(scene.timing.words))]
    px = stage.px * max(SMALLEST, float(el.get("scale", 1.0)))
    return ch.Actor(fig, x, px, str(el.get("face", "right")), actions, words, el.at, el.until + el.leave_frames + 2)


SMALLEST = 0.05
"""The smallest `scale` an actor is drawn at; `check` refuses one at 0 or below."""


def _actor_or_none(scene: Any, el: Element) -> ch.Actor | None:
    """An actor element's track, or none where its cast member or a place it names is unknown (which `check` reports)."""
    try:
        return scene.world.actor(scene, el)
    except (KeyError, ValueError, TypeError):
        return None


def _actor_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """The frames an actor moves in: every action but standing still, the blend into a pose, and each change of face."""
    act = _actor_or_none(scene, el)
    if act is None:
        return []
    spans = []
    for seg in act.segments[1:]:
        end = seg.until if seg.until is not None else el.until
        if seg.do in ("walk", "run", "talk", "jump", "fall", "wave"):
            spans.append((seg.start, end))
        else:
            spans.append((seg.start, seg.start + act.SLOW))
    spans += [(f, f + 8) for f, _ in act.expressions[1:]]
    return spans


def _actor_events(el: Element, scene: Any) -> list[SoundEvent]:
    """A jump's whoosh and a fall's slap."""
    act = _actor_or_none(scene, el)
    if act is None:
        return []
    out = []
    for seg in act.segments:
        if seg.do == "jump":
            out.append(SoundEvent("whoosh", seg.start + 5, 0, 0.5))
        elif seg.do == "fall":
            out.append(SoundEvent("slap", seg.start + 12, 0, 0.8))
    return out


@kind(arrive="none", sound=None, fixed=False, required=("who",), busy=_actor_busy, events=_actor_events)
def actor(ctx: Ctx, el: Element) -> None:
    """A member of the cast on the stage: a jointed paper puppet in the theater, a silhouette in shadow play.

    Fields: `who` (a name in the scene's `cast`); `place` (where it first
    stands: `center`, `left`, `right`, `near-left`, `near-right`, `far-left`,
    `far-right`, `offstage-left`, `offstage-right`, or `[x, y]`; `center`);
    `face` (`right` or `left`; `right`); `scale` (above 0, 1.0; children
    and animals are already smaller); `glow` (shadow play: a soft halo of
    the light behind, false); `actions`, in any order, each on its own
    `at` cue (actions on the cue of a `walk` or `run` with `to`, or of a
    `jump`, wait for it to end):
    `{"at": CUE, "do": ACTION}` with ACTION one of `stand`, `walk`, `run`,
    `point`, `wave`, `sit`, `jump`, `fall`, `kneel`, `talk`; `walk`, `run`,
    and `jump` take `"to": PLACE` (it turns, goes there, and stands);
    `point` takes `"aim"` (degrees up, 0); `sit` takes `"seat": false` to
    sit on the ground rather than on a seat; `{"at": CUE, "expression":
    E}` with E one of `neutral`, `happy`, `sad`, `angry`, `surprised`,
    `scared`; `{"at": CUE, "face": "left"}` turns it. `talk` moves the
    mouth on the voice's words until the next action. Blends between
    actions are smooth; puppets move on twos.
    Example: `{"id": "m", "kind": "actor", "who": "mara", "at": "start", "until": "end", "place": "offstage-left", "actions": [{"at": {"word": "girl"}, "do": "walk", "to": "left"}, {"at": {"word": "hello"}, "do": "wave"}, {"at": {"word": "hello"}, "expression": "happy"}]}`
    """
    world = stage_world(ctx)
    act = world.actor(ctx.scene, el)
    f = world.motion_frame(ctx.scene, el, ctx.f)
    setting = world.setting_at(ctx.scene, ctx.f)
    moods = world.timeline(ctx.scene).moods(ctx.f, setting)
    # The zoom of the puppet's own motion frame, so a push-in repaints each puppet on its own frame of a pair.
    zb = zoom_step(ctx.scene.camera.at(f).zoom)
    s_in, o_in, dx_in, dy_in = ctx.arrival(el)
    s_out, o_out, dy_out = ctx.leaving(el)
    opacity = o_in * o_out * float(el.get("opacity", 1.0))
    if opacity <= 0 or s_in * s_out <= 0:
        return
    sx, sy = ctx.to_screen((act.x(f), world.stage.ground))
    sx += float(el.get("dx", 0)) + dx_in
    sy += float(el.get("dy", 0)) + dy_in + dy_out
    if sx < -act.px * ctx.zoom * 1.5 or sx > ctx.W + act.px * ctx.zoom * 1.5:
        return
    look = world.look

    pose = act.pose(f)
    facing = act.facing(f)
    right = world.light_right(setting, moods)

    def make() -> tuple[np.ndarray, tuple[float, float]] | None:
        cuts = act.figure.cuts(pose, 0.0, 0.0, act.px * zb, facing)
        return paint_cuts(cuts, look, act.figure.color, moods, act.px * zb / 540.0, bool(el.get("glow", False)), right)

    key = (tuple(sorted(pose.items())), facing, zb, (mood_key(moods), right) if look != "paper" else dominant(moods))
    painted = world.painting(el.id, ctx.f, key, make)
    if painted is None:
        return
    rgba, anchor = painted
    box = core.composite(ctx.canvas, rgba, sx, sy, scale=ctx.zoom / zb * s_in * s_out, opacity=opacity, anchor=anchor)
    ctx.mark(el, box, False)


# ------------------------------------------------------------------ props


def prop_piece(name: str, look: str, seed: int, px: float, *, color: str | None = None, flip: bool = False,
               moods: Sequence[tuple[str, float]] = (("day", 1.0),), glow: bool = False, right: bool | None = None) -> tuple[np.ndarray, tuple[float, float]] | None:
    """A built-in prop painted standing on the origin, `px` the pixels of a person's height, its rims facing `right` ([`lighting`])."""
    if name not in sn.PROPS:
        raise KeyError(f"no prop {name!r}; the props are {', '.join(sorted(sn.PROPS))}")
    cuts = sn.prop_cuts(name, seed, 0.0, 0.0, px, 1.0, flip, 0.0, color)
    return paint_cuts(cuts, look, role_color, moods, px / 540.0, glow, right)


def picture_prop(path: Any, look: str, height: float, moods: Sequence[tuple[str, float]], seed: int,
                 right: bool | None = None) -> tuple[np.ndarray, tuple[float, float]] | None:
    """A picture made a prop standing on the origin, `height` pixels tall: paper keeps its colors, shadow play its outline, its rims facing `right`."""
    from .. import pictures

    if look == "paper":
        return pictures.picture_piece(path, "paper", int(round(height))), (0.5, 0.97)
    rgba = pictures.cut(path)
    cuts = sn.picture_cuts(rgba, 0.0, 0.0, height, "ink")
    return paint_cuts(cuts, look, role_color, moods, height / 540.0, right=right)


@kind(arrive="pop", sound="pop", fixed=False, layer=-1)
def prop(ctx: Ctx, el: Element) -> None:
    """A prop standing on the stage, behind the actors unless its `layer` is above 0: paper in the theater, a silhouette in shadow play.

    Fields: `prop` (a built-in name: tree, bush, house, tower, castle, boat,
    cart, car, lamp, table, chair, bench, bed, door, window, chest, crown,
    sword, key, letter, book, phone, bag, cup, candle, fire, rock, flower,
    sign, fence, well, tent, ladder, flag, bridge, windmill, lighthouse,
    cloud, and the trees pine, palm, poplar, bare-tree, cactus) or `file`
    (a picture beside the scene, its own colors kept on paper; its outline
    in shadow play) with `height` (in heights of a person, 1.0); `place`
    (a named place or `[x, y]`; `center`); `scale` (1.0); `flip` (false);
    `color` (a paper color for its main paper: one of the cast's colors);
    `seed` (a variation); `glow` (shadow play, false); `dx` and `dy` to
    move it from its place in heights of a person, `dy` up (a letter on a
    table). Small things (a key, a letter, a crown) are drawn larger than
    life so they read.
    Example: `{"id": "home", "kind": "prop", "prop": "house", "at": "start", "until": "end", "place": "far-right", "color": "ochre"}`
    """
    world = stage_world(ctx)
    setting = world.setting_at(ctx.scene, ctx.f)
    moods = world.timeline(ctx.scene).moods(ctx.f, setting)
    zb = world.closest(ctx.scene, el)
    look = world.look
    px = world.stage.px * zb
    name = el.get("prop")
    right = world.light_right(setting, moods)
    mk = (mood_key(moods), right) if look != "paper" else dominant(moods)

    def make() -> tuple[np.ndarray, tuple[float, float]] | None:
        if name:
            return prop_piece(str(name), look, int(el.get("seed", el.seed % 997)), px, color=el.get("color"), flip=bool(el.get("flip", False)),
                              moods=moods, glow=bool(el.get("glow", False)), right=right)
        if el.get("file"):
            return picture_prop(ctx.scene.path(el.get("file")), look, px * float(el.get("height", 1.0)), moods, el.seed, right)
        return None

    painted = ctx.piece(("prop", el.id, zb, mk), make)
    if painted is None:
        return
    rgba, anchor = painted
    wx, wy = ctx.place(el.get("place", "center"))
    unit = world.stage.px
    x, y = ctx.to_screen((wx + float(el.get("dx", 0)) * unit, wy - float(el.get("dy", 0)) * unit))
    tf = ctx.transform(el, x, y, scale=1.0 / zb)
    box = core.composite(ctx.canvas, rgba, tf.x, tf.y, angle=tf.angle, scale=tf.scale, opacity=tf.opacity, anchor=anchor)
    ctx.mark(el, box, False)


def props_for(look: str) -> dict[str, Callable[..., np.ndarray]]:
    """The built-in props as the shared `piece` and `mover` kinds take them: a person's height of 540 px, by day."""

    def maker(name: str) -> Callable[..., np.ndarray]:
        def make(palette: Palette, seed: int, el: dict) -> np.ndarray:
            """The prop painted at a person's height of 540 px, at the element's `time` (or `mood`)."""
            mood = sn.canonical("field", str(el.get("time", el.get("mood", "dusk" if look != "paper" else "day"))))[1]
            painted = prop_piece(name, look, int(seed) % 997, 540.0, color=el.get("color"), flip=bool(el.get("flip", False)), moods=((mood, 1.0),))
            return painted[0] if painted is not None else np.zeros((1, 1, 4), np.uint8)

        make.__doc__ = f"The {name} prop."
        return make

    return {name: maker(name) for name in sn.PROPS}


# ------------------------------------------------------------------ captions


CAPTION_DEPTH = 3.6
"""How many of its largest type size a caption's block of lines is fitted into."""
CAPTION_PAD = 0.42
"""The paper above and below a caption's lines, in its type size."""
CAPTION_GAP = 0.012
"""The gap between a caption and the edge of the safe area it sits against, in frame heights."""
CAPTION_EDGE = 1.6
"""What can show around a caption's padded lines, in its largest type size: the strip of color under the paper, the torn edges, the shadow, and the tilt (the most measured on long captions in both looks)."""


def _caption_big(size: Sequence[int]) -> int:
    """A caption's largest type size on a frame, px."""
    w, h = int(size[0]), int(size[1])
    return int(round(0.06 * w if h > w else 0.034 * w))


def _caption_widest(size: Sequence[int]) -> float:
    """The widest a caption is allowed to be on a frame, px."""
    w, h = int(size[0]), int(size[1])
    return (core.safe_box((w, h)).w - 8) if h > w else 0.72 * w


SHOT_ZOOMS = (1.0, 1.3, 1.6)
"""The zooms the sky keeps its sun or moon clear at ([`scenery.sky_body`]): the wide shot to the closest named view, `close-left` and `close-right`."""


def caption_band(size: Sequence[int]) -> tuple[float, float, float, float]:
    """The box of the frame a top caption of the default size can cover, `(x0, y0, x1, y1)`.

    As wide as the widest caption and as deep as the tallest block of lines
    a caption is fitted into, with its padding and what shows around it
    ([`CAPTION_EDGE`]). The sky keeps its sun or moon out of it, so no
    caption the story writes lands on one; a caption given a larger `size`
    or moved with `dy` may still reach past it.
    """
    w, h = int(size[0]), int(size[1])
    top = core.safe_box((w, h)).y0
    widest = _caption_widest((w, h))
    deepest = CAPTION_GAP * h + _caption_big((w, h)) * (CAPTION_DEPTH + 2 * CAPTION_PAD + CAPTION_EDGE)
    return ((w - widest) / 2, top, (w + widest) / 2, top + deepest)


def caption_piece(text: str, look: str, size: Sequence[int], seed: int, largest: int | None = None, italic: bool = False) -> np.ndarray:
    """A storybook caption: IM Fell on a torn paper strip over a strip of color (the theater), or glowing type (shadow play)."""
    w, h = int(size[0]), int(size[1])
    vertical = h > w
    safe = core.safe_box((w, h))
    role = "serif-italic" if italic else "serif"
    big = largest or _caption_big((w, h))
    max_w = (safe.w - 2.2 * big - 90) if vertical else min(0.6 * w, 1150)
    limit = _caption_widest((w, h))
    piece = np.zeros((1, 1, 4), np.uint8)
    for _ in range(5):
        piece = _caption_once(text, role, look, max_w, big, seed)
        if piece.shape[1] <= limit:
            break
        max_w *= limit / piece.shape[1] * 0.97
    return piece


def _caption_once(text: str, role: str, look: str, max_w: float, big: int, seed: int) -> np.ndarray:
    """A caption with its text wrapped to `max_w` at up to `big` px."""
    fsize, lines = core.fit_text(text, role, max_w, big * CAPTION_DEPTH, largest=big, smallest=max(16, big // 2), leading=1.12)
    if look == "paper":
        type_ = core.text_piece(lines, role, fsize, sc.ROLES["charcoal"], align="center", leading=1.12)
        th, tw = type_.shape[:2]
        padx, pady = int(fsize * 0.9), int(fsize * CAPTION_PAD)
        sw, sh = tw + 2 * padx, th + 2 * pady
        rng = core.rng("caption", seed)
        strip = _strip(0, 0, sw, sh, seed, rng)
        tint = ("rose", "sky", "ochre", "leaf")[seed % 4]
        back = sc.turned(_strip(10, 9, sw - 4, sh, seed + 1, rng), -1.4 + 0.8 * float(rng.uniform(-1, 1)), sw / 2, sh / 2)
        cuts = [sc.Cut(back, tint, "torn", True), sc.Cut(strip, "strip", "torn", True)]
        paper = {"strip": core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.55)}
        piece = sc.paint_paper(cuts, lambda m: paper.get(m, sc.ROLES.get(m, sc.ROLES["cream"])), paper_light(max(0.7, fsize / 60)))
        if piece is None:
            return type_
        return core.over(piece.rgba, type_, int(round(-piece.x + padx)), int(round(-piece.y + pady)))
    type_ = core.text_piece(lines, role, fsize, core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.5), align="center", leading=1.12)
    m = int(fsize * 0.5)
    padded = core.pad(type_, m)
    a = padded[..., 3]
    halo = cv2.GaussianBlur(cv2.dilate(a, np.ones((5, 5), np.uint8), iterations=max(1, fsize // 18)), (0, 0), fsize * 0.22)
    under = core.rgba(np.clip(halo.astype(np.float32) * 0.72, 0, 255).astype(np.uint8), (8, 8, 18))
    return core.over(under, padded)


def _strip(x: float, y: float, w: float, h: float, seed: int, rng: np.random.Generator) -> np.ndarray:
    """A paper strip with straight long sides and torn ends, as a polygon."""
    n = max(4, int(h / 10))
    right = [(x + w + float(rng.uniform(-6, 6)), y + h * i / n) for i in range(n + 1)]
    left = [(x + float(rng.uniform(-6, 6)), y + h * (n - i) / n) for i in range(n + 1)]
    return np.array([(x, y), *right[:1], *right, (x + w, y + h), (x, y + h), *left], np.float32)


def _caption_y(ctx: Ctx, el: Element, ph: float) -> float:
    """Where a caption's middle sits: under the top of the safe area, or above its bottom, wherever the camera is."""
    gap = CAPTION_GAP * ctx.H
    if str(el.get("position", "top")) == "bottom":
        return ctx.safe.y1 - gap - ph / 2
    return ctx.safe.y0 + gap + ph / 2


@kind(arrive="pop", sound="slide", fixed=True, text=True, required=("text",), layer=6)
def caption(ctx: Ctx, el: Element) -> None:
    """A storybook caption across the top of the frame: IM Fell English on a torn paper strip (the theater) or glowing over the sky (shadow play).

    Fields: `text`; `position` (`top` or `bottom`; `top`, which the stage
    keeps clear: `bottom` sits on the bottom of the safe area, over the
    actors' legs, so keep it for a moment no one stands in the middle);
    `italic` (false); `size` (the largest type, px; fitted to the frame);
    `dx`, `dy`. Keep it to a sentence or two: it sits over the sky while
    the puppets act below.
    Example: `{"id": "c1", "kind": "caption", "at": "start", "until": {"word": "every"}, "text": "Once upon a time, by the sea, there lived a girl named Mara."}`
    """
    world = stage_world(ctx)
    piece = ctx.piece(("caption", el.id, ctx.W, ctx.H, world.look),
                      lambda: caption_piece(str(el["text"]), world.look, ctx.size, el.seed, el.get("size"), bool(el.get("italic", False))))
    tilt = 0.0 if world.look != "paper" else 0.9 * core.signed("tilt", el.id)
    x = ctx.W / 2 + float(el.get("dx", 0))
    y = _caption_y(ctx, el, piece.shape[0]) + float(el.get("dy", 0))
    ctx.put(el, piece, x, y, angle=tilt)


# ------------------------------------------------------------------ weather


@kind(arrive="fade", sound=None, fixed=True, layer=3)
def weather(ctx: Ctx, el: Element) -> None:
    """Weather over the stage: paper bits in the theater, silhouettes and glints in shadow play, fading in over half a second.

    Fields: `type` (`rain`, `snow`, `leaves`, `stars`, `fireflies`; `snow`);
    `density` (1.0); `leave` `fade` to let it ease off.
    Example: `{"id": "w", "kind": "weather", "type": "snow", "at": {"word": "winter"}, "until": "end"}`
    """
    world = stage_world(ctx)
    what = str(el.get("type", el.get("weather", "snow")))
    setting = world.setting_at(ctx.scene, ctx.f)
    mood = dominant(world.timeline(ctx.scene).moods(ctx.f, setting))
    st = world.stage

    def make() -> sn.Weather:
        colors = stage_colors(role_color, mood) if world.look == "paper" else None
        return sn.Weather(what, ctx.W, ctx.H, el.seed, world.look, st.px, float(el.get("density", 1.0)), mood, colors)

    w = ctx.piece(("weather", el.id, mood, ctx.W, ctx.H), make)
    fade_in = core.clamp01((ctx.f - el.at + 1) / 15.0)
    _, out, _ = ctx.leaving(el)
    w.draw(ctx.canvas, ctx.ft, fade_in * out * float(el.get("opacity", 1.0)))


# ------------------------------------------------------------------ scenes and light


def _setting_for(el: Element, scene: Any) -> Setting:
    """A `scene` element's setting on the scene's timeline, which knows the frame it begins."""
    return next(s for s in scene.world.timeline(scene).settings if s.el is el)


def _scene_events(el: Element, scene: Any) -> list[SoundEvent]:
    """A page turn slides; a curtain whooshes closed and open."""
    s = _setting_for(el, scene)
    if s.transition == "page":
        return [SoundEvent("slide", s.start, s.dur, 0.8)]
    if s.transition == "curtain":
        return [SoundEvent("whoosh", max(0, s.start - s.dur // 2), 0, 0.7), SoundEvent("whoosh", s.start + 2, 0, 0.6)]
    return []


def _scene_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """A setting moves while it arrives."""
    s = _setting_for(el, scene)
    before = s.dur // 2 if s.transition == "curtain" else 0
    return [(max(0, s.start - before), s.start + max(2, s.dur))]


@kind(arrive="none", sound=None, fixed=False, layer=-100, events=_scene_events, busy=_scene_busy)
def scene(ctx: Ctx, el: Element) -> None:
    """A setting for the story from its cue on: the backdrop every actor and prop stands in front of.

    Fields: `setting` (`city`, `village`, `forest`, `mountains`, `sea`,
    `desert`, `field`, `castle`, `room`, `space`, `snow`; also `coast`,
    `harbor`, `beach`, `countryside`, `meadow`, `farm`, `town`, `woods`,
    `interior`, `house`, `palace`, `winter`); `time` (`dawn`, `day`,
    `dusk`, `night`; also `morning`, `noon`, `evening`, `sunrise`,
    `sunset`, `midnight`; `day`); `seed` (another arrangement
    of the same setting, 1); `transition` (how it replaces the one before:
    `page` turns the page, `curtain` closes and opens the curtains around
    its cue, `fade` dissolves from the last picture of the one before, or
    `cut`; `page`); `dur` (frames the change takes). The first setting is
    on from the first frame, arriving from a blank page; each lasts until
    the next begins, whatever its `until`.
    Example: `{"id": "s2", "kind": "scene", "at": {"word": "evening"}, "until": "end", "setting": "sea", "time": "dusk", "transition": "page"}`
    """
    stage_world(ctx).timeline(ctx.scene)


def _light_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """A light moves while it blends in and out."""
    dur = int(el.get("dur", 36))
    spans = [(el.at, el.at + dur)]
    if el.until < scene.frames:
        spans.append((el.until, el.until + dur))
    return spans


@kind(arrive="none", sound=None, fixed=False, layer=-99, busy=_light_busy)
def light(ctx: Ctx, el: Element) -> None:
    """A change of mood: the sky, its glow, and every silhouette's tone and rim blend to another time of day, and back at `until`.

    Fields: `mood` (`dawn`, `day`, `dusk`, `night`; `night`); `dur`
    (frames the blend takes, 36). It changes the setting on at the time;
    a new `scene` starts in its own mood. Use `"until": "end"` to keep it.
    Example: `{"id": "nightfall", "kind": "light", "at": {"word": "dark"}, "until": "end", "mood": "night", "dur": 45}`
    """
    stage_world(ctx)


# ------------------------------------------------------------------ the overlay: front layer, turning page, curtains


def overlay(ctx: Ctx, canvas: np.ndarray, f: int) -> None:
    """Draw what stands before the stage: the front layer of scenery, then a change of setting (a turning page, a dissolve, or curtains).

    On a frame the world drew before it knew the scene's timeline
    ([`StageWorld.draw`]), the backdrop and every element are drawn again
    first, as they would have been.
    """
    world = stage_world(ctx)
    tl = world.timeline(ctx.scene)
    i = tl.current(f)
    cur = tl.settings[i] if i is not None else world.opening
    moods = tl.moods(f, cur)
    if world.blind == f:
        world.blind = None
        world.paint_back(canvas, ctx.view, ctx.ft, cur, moods)
        again = Ctx(ctx.scene, canvas, f, ctx.view, ctx.cache)
        for el in ctx.scene.elements:
            if el.visible(f):
                el.draw(again, el)
    world.paint_front(canvas, ctx.view, ctx.ft, cur, moods)
    age = f - cur.start
    if i is not None and age < cur.dur:
        if cur.transition == "page":
            turn_page(ctx, world, canvas, tl.before(i), cur.start, (core.on_twos(age) + 2) / cur.dur)
        elif cur.transition == "fade":
            old = old_page(ctx, world, tl.before(i), cur.start)
            canvas += (old - canvas) * (1.0 - core.smoothstep((age + 1) / cur.dur))
    for j, s in enumerate(tl.settings):
        if s.transition != "curtain" or s.dur <= 0:
            continue
        half = s.dur / 2
        if s.start - half <= f < s.start:
            if j > 0:
                draw_curtains(ctx, world, canvas, core.smoothstep((f - (s.start - half) + 1) / max(1, half - 2)))
        elif s.start <= f < s.start + half + 2:
            draw_curtains(ctx, world, canvas, 1.0 - core.smoothstep(max(0, f - s.start - 2) / max(1, half)))


def old_page(ctx: Ctx, world: StageWorld, prev: Setting | None, at: int) -> np.ndarray:
    """The picture a change of setting at frame `at` leaves, kept once made: a blank page before the first setting.

    It is the last frame before the change: the setting under the light
    that was on it, with its actors, props, and front layer. A page turns
    it over; a dissolve fades it out over the new setting.
    """
    key = (at, None if prev is None else prev.start)
    if world.page is not None and world.page[0] == key:
        return world.page[1]
    img = np.empty((ctx.H, ctx.W, 3), np.float32)
    if prev is None:
        img[:] = world.sheet
    else:
        f0 = max(0, at - 1)
        view = ctx.scene.camera.at(f0)
        moods = world.timeline(ctx.scene).moods(f0, prev)
        world.paint_back(img, view, core.on_twos(f0), prev, moods)
        then = Ctx(ctx.scene, img, f0, view, ctx.cache)
        for el in ctx.scene.elements:
            if el.kind in ("actor", "prop") and el.visible(f0):
                el.draw(then, el)
        world.paint_front(img, view, core.on_twos(f0), prev, moods)
    world.page = (key, img)
    return img


def turn_page(ctx: Ctx, world: StageWorld, canvas: np.ndarray, prev: Setting | None, at: int, p: float) -> None:
    """Fold the old page over from the right edge, `p` of the way: its paper back shaded at the crease, its shadow on the new page.

    Only the columns between the old page's edge and the end of the fold's
    shadow are computed; left of them the old page lies flat (copied), and
    right of them the new page is untouched.
    """
    H, W = canvas.shape[:2]
    p = core.clamp01(p)
    if p >= 1:
        return
    k = core.smoothstep(p)
    old = old_page(ctx, world, prev, at)
    lead = 0.22 * W * math.sin(math.pi * k)
    xf0 = core.lerp(W * 1.0 + 0.02 * W, -0.04 * W, k)
    ys = np.arange(H, dtype=np.float32)
    fold = (xf0 - lead * (ys / H) ** 1.5)[:, None]
    # The rim fades to nothing 0.08 W inside the old page's edge, the shadow 0.25 W past the fold.
    c0 = int(min(W, max(0.0, math.floor(2.0 * float(fold.min()) - W - 0.08 * W))))
    c1 = int(min(W, max(0.0, math.ceil(float(fold.max()) + 0.25 * W))))
    canvas[:, :c0] = old[:, :c0]
    if c1 <= c0:
        return
    verso = np.array(world.verso, np.float32)
    dark = 0.42 * math.sin(math.pi * min(1.0, k * 1.2))
    # A band of rows at a time, so each pass stays in cache; within a band, the old page's rim, the flap between the
    # page's edge and the crease, and the shadow past the crease each get only the columns they cover.
    for r0 in range(0, H, 64):
        r1 = min(H, r0 + 64)
        crease = fold[r0:r1]
        outer = 2.0 * crease - W
        a = int(min(c1, max(c0, math.floor(float(outer.min()) - 0.08 * W))))
        b = int(min(c1, max(a, math.floor(float(outer.min())) - 1)))
        e = int(min(c1, max(b, math.ceil(float(crease.max())) + 1)))
        canvas[r0:r1, c0:a] = old[r0:r1, c0:a]
        if b > a:
            cols = np.arange(a, b, dtype=np.float32)[None, :]
            rim = np.exp((cols - outer) / (0.012 * W)) * 0.3
            canvas[r0:r1, a:b] = old[r0:r1, a:b] * (1.0 - rim)[..., None]
        if e > b:
            cols = np.arange(b, e, dtype=np.float32)[None, :]
            band, flat = canvas[r0:r1, b:e], old[r0:r1, b:e]
            old_w = np.clip(outer - cols + 0.5, 0, 1)
            flap_w = np.clip(crease - cols + 0.5, 0, 1) - old_w
            d = np.clip(crease - cols, 0, None)
            reach = np.maximum(1.0, crease - outer)
            shade = 0.74 + 0.26 * np.clip(d / (0.06 * W), 0, 1) - 0.08 * np.clip(d / reach, 0, 1)
            under = np.exp(-np.clip(cols - crease, 0, None) / (0.035 * W)) * (cols >= crease) * dark
            rim = np.exp(-np.clip(outer - cols, 0, None) / (0.012 * W)) * (cols < outer) * 0.3
            band *= (1.0 - under)[..., None]
            band += (flat - band) * old_w[..., None]
            band *= (1.0 - rim * old_w)[..., None]
            band += (verso * shade[..., None] - band) * flap_w[..., None]
        if c1 > e:
            cols = np.arange(e, c1, dtype=np.float32)[None, :]
            canvas[r0:r1, e:c1] *= (1.0 - np.exp((crease - cols) / (0.035 * W)) * dark)[..., None]


def curtain_piece(look: str, w: int, h: int, side: int) -> np.ndarray:
    """One drape of the stage curtain, a half frame wide and a little more, gathered in pleats with a fringed hem."""
    dw = int(w * 0.56)
    rng = core.rng("curtain", side)
    cuts = []
    n = 7
    for i in range(n):
        x0 = dw * i / n - 6
        x1 = dw * (i + 1) / n + 6
        hem = h + 30 + float(rng.uniform(-10, 10))
        pts = np.array([(x0, -10), (x1, -10), (x1 + 4, hem - 30), ((x0 + x1) / 2, hem), (x0 - 4, hem - 30)], np.float32)
        cuts.append(sc.Cut(pts, "drape" if i % 2 else "pleat", "cut", True))
    cuts.append(sc.Cut(sc.rough(sc.rect(-10, h - 0.05 * h, dw + 10, h + 60), 2.5, side, 18), "fringe", "torn", True))
    val = [(-10.0, -10.0), (dw + 10.0, -10.0)]
    for i in range(9, -1, -1):
        x = dw * i / 9
        val.append((x, 0.07 * h + (0.025 * h if i % 2 else 0)))
    cuts.append(sc.Cut(sc.smooth_poly(val, 4), "valance", "cut", True))
    if look == "paper":
        colors = {"drape": sc.ROLES["terracotta"], "pleat": core.mix(sc.ROLES["terracotta"], sc.ROLES["charcoal"], 0.2),
                  "fringe": sc.ROLES["ochre"], "valance": sc.ROLES["deep-blue"]}
        piece = sc.paint_paper(cuts, lambda m: colors.get(m, sc.ROLES["charcoal"]), paper_light(w / 1080), clip=(-20, -20, dw + 40, h + 20))
    else:
        piece = sc.paint_silhouette(cuts, (10, 8, 14), clip=(-20, -20, dw + 40, h + 20))
    assert piece is not None
    out = np.zeros((h, dw + 30, 4), np.uint8)
    return core.over(out, piece.rgba, int(piece.x), int(piece.y)) if side > 0 else np.ascontiguousarray(core.over(out, piece.rgba, int(piece.x), int(piece.y))[:, ::-1])


def draw_curtains(ctx: Ctx, world: StageWorld, canvas: np.ndarray, closed: float) -> None:
    """Draw both drapes, `closed` from 0 (open, out of the frame) to 1 (meeting in the middle)."""
    if closed <= 0.001:
        return
    W, H = ctx.W, ctx.H
    left = ctx.piece(("curtain", world.look, W, H, 1), lambda: curtain_piece(world.look, W, H, 1))
    right = ctx.piece(("curtain", world.look, W, H, -1), lambda: curtain_piece(world.look, W, H, -1))
    lw = left.shape[1]
    travel = lw + 10
    core.composite(canvas, left, W / 2 + 0.03 * W - travel * (1 - closed), 0, anchor=(1.0, 0.0))
    core.composite(canvas, right, W / 2 - 0.03 * W + travel * (1 - closed), 0, anchor=(0.0, 0.0))


# ------------------------------------------------------------------ the check


def _one_of(what: str, value: Any, choices: Sequence[str], also: Sequence[str] = ()) -> list[str]:
    """A sentence naming the choices when `value` is none of them (nor one of the other words in `also`)."""
    if value in choices or value in also:
        return []
    return [f"{what} {value!r} is not one of {', '.join(choices)}"]


def _place_problems(scene: Any, what: str, place: Any) -> list[str]:
    """A sentence when a place is not one the stage knows."""
    try:
        scene.place(place)
    except (KeyError, ValueError, TypeError) as e:
        return [f"{what}: {e.args[0]}"]
    return []


def _cast_problems(cast: Any) -> list[str]:
    """Every value in the cast a puppet would draw as something else: an unknown kind, age, build, hair, top, extra, skin, or color."""
    if not isinstance(cast, dict):
        return [] if cast is None else ["cast: not an object of names and characters"]
    colors = sorted(sc.ROLES)
    out: list[str] = []
    for name, entry in cast.items():
        here = f'cast "{name}"'
        if not isinstance(entry, dict):
            out.append(f"{here}: not an object")
            continue
        figure = entry.get("kind", "person")
        out += _one_of(f"{here}: the kind", figure, ch.KINDS)
        paints = [entry.get("color")]
        if figure in ch.PERSON_KINDS:
            for field, choices in (("age", ch.AGES), ("build", ch.BUILDS)):
                if field in entry:
                    out += _one_of(f"{here}: the {field}", entry[field], choices)
            hair = entry.get("hair") or {}
            hair = {"style": hair} if isinstance(hair, str) else hair if isinstance(hair, dict) else {}
            if "style" in hair:
                out += _one_of(f"{here}: the hair", hair["style"], ch.HAIR)
            outfit = entry.get("outfit") if isinstance(entry.get("outfit"), dict) else {}
            if "top" in outfit:
                out += _one_of(f"{here}: the top", outfit["top"], ch.TOPS)
            paints += [hair.get("color"), *(outfit.get("colors") or [])]
            for extra in entry.get("extras") or []:
                out += _one_of(f"{here}: the extra", extra.get("name") if isinstance(extra, dict) else extra, ch.EXTRAS)
                paints.append(extra.get("color") if isinstance(extra, dict) else None)
            skin = entry.get("skin", 0)
            if not isinstance(skin, int) or not 0 <= skin <= 5:
                out.append(f"{here}: the skin {skin!r} is not a whole number from 0 (lightest) to 5 (deepest)")
        out += [p for c in paints if c is not None for p in _one_of(f"{here}: the color", c, colors)]
    return out


def _actor_problems(el: Element, scene: Any) -> list[str]:
    """An actor's cast member, places, scale, and actions; and two gestures on one cue, of which only the last would play."""
    cast = scene.data.get("cast") if isinstance(scene.data.get("cast"), dict) else {}
    out = [] if el.get("who") in cast else [f"who {el.get('who')!r} is not in the cast ({', '.join(sorted(cast)) or 'which is empty'})"]
    out += _place_problems(scene, "place", el.get("place", "center"))
    out += _one_of("face", el.get("face", "right"), ("right", "left"))
    scale = el.get("scale", 1.0)
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or scale <= 0:
        out.append(f"scale {scale!r} is not a number above 0")
    gestures: dict[int, list[str]] = {}
    for i, a in enumerate(el.get("actions") or []):
        if not isinstance(a, dict):
            continue
        here = f"actions[{i}]"
        for field, choices in (("do", ch.ACTIONS), ("expression", ch.EXPRESSIONS), ("face", ("right", "left"))):
            if field in a:
                out += _one_of(f"{here}: {field}", a[field], choices)
        if a.get("to") is not None:
            out += _place_problems(scene, f"{here}.to", a["to"])
        if a.get("do") in ch.ACTIONS and not ch.moves(a):
            try:
                gestures.setdefault(scene.cue(a.get("at", "start")), []).append(str(a["do"]))
            except (KeyError, ValueError, TypeError):
                pass
    for f, dos in gestures.items():
        if len(dos) > 1:
            out.append(f"actions: {' and '.join(dos)} share one cue (frame {f}), so only {dos[-1]} plays; "
                       "give each its own cue (a gesture on the cue of a walk, run, or jump to a place follows it on arrival)")
    return out


def _prop_problems(el: Element, scene: Any) -> list[str]:
    """A prop's name or picture, and its color."""
    out: list[str] = []
    if el.get("prop") is not None:
        out += _one_of("prop", el.get("prop"), sorted(sn.PROPS))
    elif el.get("file"):
        try:
            path = scene.path(el.get("file"))
        except Exception:
            path = None
        if path is not None and not path.exists():
            out.append(f"file {el.get('file')!r} is not in the scene's folder")
    else:
        out.append(f"a prop needs `prop` (one of {', '.join(sorted(sn.PROPS))}) or `file`, a picture in the scene's folder")
    if el.get("color") is not None:
        out += _one_of("color", el.get("color"), sorted(sc.ROLES))
    return out


def _setting_problems(el: Element, scene: Any) -> list[str]:
    """A setting's place, time, and change."""
    out: list[str] = []
    if "setting" in el:
        out += _one_of("setting", el["setting"], sn.SETTINGS, sn.ALIASES)
    for field in ("time", "mood"):
        if field in el:
            out += _one_of(field, el[field], sn.TIMES, sn.ALIASES)
    if "transition" in el:
        out += _one_of("transition", el["transition"], tuple(TRANSITIONS))
    return out


CHECKS: dict[str, Callable[[Element, Any], list[str]]] = {
    "actor": _actor_problems,
    "prop": _prop_problems,
    "scene": _setting_problems,
    "light": lambda el, scene: _one_of("mood", el.get("mood", "night"), sn.TIMES, sn.ALIASES),
    "weather": lambda el, scene: _one_of("type", el.get("type", el.get("weather", "snow")), sn.WEATHER),
    "caption": lambda el, scene: _one_of("position", el.get("position", "top"), ("top", "bottom")),
}
"""What the check asks of each story kind."""


def story_problems(scene: Any) -> list[str]:
    """The story styles' own check of a loaded scene: every word it gives is one the stage knows.

    The cast, the actions, the settings, and the props are drawn from fixed
    vocabularies; a word outside one would be drawn as something else (a
    person for an unknown animal, a field for an unknown setting, a
    neutral face for an unknown expression) or not at all, so each is
    reported at its field with the choices it could be.
    """
    out = _cast_problems(scene.data.get("cast"))
    for el in scene.elements:
        check = CHECKS.get(el.kind)
        if check is not None:
            out += [f"{where(f'elements[{el.index}]', el.data)}: {p}" for p in check(el, scene)]
    return out


# ------------------------------------------------------------------ the demo and a new scene


DEMO_TEXT = (
    "Once upon a time, in a village by the sea, there lived a girl named Mara. "
    "Every day, she waited for her father's boat. "
    "One evening, an old sailor came walking up the hill. "
    "He pointed to the harbor, and Mara ran. "
    "There, under the stars, her father was home."
)

DEMO_CAST = {
    "mara": {"kind": "person", "age": "child", "skin": 2, "hair": {"style": "ponytail", "color": "terracotta"},
             "outfit": {"top": "dress", "colors": ["leaf", "cream"]}},
    "sailor": {"kind": "person", "age": "elder", "build": "broad", "skin": 4, "hair": {"style": "short", "color": "white"},
               "outfit": {"top": "coat", "colors": ["deep-blue", "ochre"]}, "extras": ["hat", "beard", "cane"]},
    "father": {"kind": "person", "age": "adult", "build": "broad", "skin": 2, "hair": {"style": "curly", "color": "umber"},
               "outfit": {"top": "shirt", "colors": ["sky", "umber"]}, "extras": ["beard", "bag"]},
    "pip": {"kind": "dog", "color": "ochre"},
}


def demo_scene(look: str) -> tuple[dict, dict]:
    """The demo for a look: a village by day, the harbor at dusk, then night; three people, a dog, two settings, captions, and a camera truck."""
    shadow = look != "paper"
    timing = fake_timing(DEMO_TEXT)
    w = {"word": "evening"}
    night = {"word": "there", "nth": 1}
    elements: list[dict] = [
        {"id": "village", "kind": "scene", "at": "start", "until": w, "setting": "village", "time": "dusk" if shadow else "day",
         "transition": "curtain" if shadow else "page"},
        {"id": "harbor", "kind": "scene", "at": w, "until": "end", "setting": "sea", "time": "dusk", "transition": "fade" if shadow else "page"},
        {"id": "c1", "kind": "caption", "at": {"word": "once", "off": 8}, "until": {"word": "every", "off": -4},
         "text": "Once upon a time, in a village by the sea, there lived a girl named Mara."},
        {"id": "c2", "kind": "caption", "at": {"word": "every"}, "until": w, "text": "Every day, she waited for her father's boat."},
        {"id": "c3", "kind": "caption", "at": {"word": "evening", "off": 10}, "until": {"word": "pointed", "off": -4},
         "text": "One evening, an old sailor came walking up the hill."},
        {"id": "c4", "kind": "caption", "at": {"word": "pointed"}, "until": night, "text": "He pointed to the harbor, and Mara ran."},
        {"id": "c5", "kind": "caption", "at": night, "until": "end", "text": "There, under the stars, her father was home.", "italic": True},
        {"id": "well", "kind": "prop", "prop": "well", "at": "start", "until": w, "place": "near-right", "arrive": "none"},
        {"id": "mara1", "kind": "actor", "who": "mara", "at": "start", "until": w, "place": "offstage-left",
         "actions": [{"at": {"word": "village"}, "do": "walk", "to": "left"},
                     {"at": {"word": "mara"}, "do": "wave"}, {"at": {"word": "mara"}, "expression": "happy"},
                     {"at": {"word": "waited"}, "do": "sit", "seat": False}, {"at": {"word": "waited"}, "expression": "sad"}]},
        {"id": "pip1", "kind": "actor", "who": "pip", "at": "start", "until": w, "place": "offstage-left", "face": "right",
         "actions": [{"at": {"word": "sea"}, "do": "walk", "to": "near-left"}, {"at": {"word": "father's"}, "do": "sit"}]},
        {"id": "mara2", "kind": "actor", "who": "mara", "at": w, "until": "end", "place": "left", "face": "right",
         "actions": [{"at": "start", "expression": "sad"}, {"at": {"word": "sailor"}, "expression": "surprised"},
                     {"at": {"word": "ran"}, "do": "run", "to": "far-right-0.45"}, {"at": {"word": "ran"}, "expression": "happy"},
                     {"at": {"word": "home"}, "do": "jump"}]},
        {"id": "sailor", "kind": "actor", "who": "sailor", "at": w, "until": "end", "place": "offstage-right", "face": "left",
         "actions": [{"at": {"word": "walking", "off": -6}, "do": "walk", "to": "right"},
                     {"at": {"word": "pointed"}, "do": "point", "aim": 12}, {"at": {"word": "pointed"}, "face": "right"},
                     {"at": {"word": "harbor", "off": 4}, "expression": "happy"}, {"at": {"word": "ran", "off": 8}, "do": "talk"}]},
        {"id": "boat", "kind": "prop", "prop": "boat", "at": w, "until": "end", "place": "far-right+0.85", "scale": 0.62, "arrive": "none"},
        {"id": "father", "kind": "actor", "who": "father", "at": {"word": "father", "off": -4}, "until": "end",
         "place": "far-right+0.2", "face": "left", "arrive": "pop",
         "actions": [{"at": {"word": "was"}, "do": "wave"}, {"at": {"word": "was"}, "expression": "happy"}]},
        {"id": "stars", "kind": "weather", "type": "fireflies" if shadow else "stars", "at": night, "until": "end"},
    ]
    if shadow:
        elements.append({"id": "nightfall", "kind": "light", "at": {"word": "ran", "off": 10}, "until": "end", "mood": "night", "dur": 40})
    else:
        elements.insert(2, {"id": "harbor-night", "kind": "scene", "at": night, "until": "end", "setting": "sea", "time": "night",
                            "transition": "fade", "dur": 24})
        elements[1]["until"] = night
    camera = [
        {"at": "start", "view": "wide"},
        {"at": {"word": "mara", "off": -6}, "view": {"at": "left", "zoom": 1.35}, "dur": 26},
        {"at": {"word": "every", "off": 4}, "view": "wide", "dur": 30},
        {"at": {"word": "pointed"}, "view": {"at": "near-right", "zoom": 1.15}, "dur": 26},
        {"at": {"word": "ran", "off": 6}, "view": "far-right", "dur": 60},
        {"at": {"word": "home", "off": -8}, "view": {"at": "far-right", "zoom": 1.3}, "dur": 30},
    ]
    beats = [{"at": "start", "title": "Setting"}, {"at": {"word": "every"}, "title": "The want"},
             {"at": w, "title": "The turn"}, {"at": night, "title": "Resolution"}]
    return {"cast": DEMO_CAST, "camera": camera, "beats": beats, "elements": elements}, timing


def demo() -> tuple[dict, dict]:
    """The Paper Theater demo with made-up timing."""
    return demo_scene(LOOK)


def skeleton(size: tuple[int, int]) -> dict:
    """What a new story scene starts with: a two-person cast and an opening setting."""
    return {
        "cast": {
            "hero": {"kind": "person", "age": "adult", "skin": 2, "hair": {"style": "short", "color": "charcoal"},
                     "outfit": {"top": "shirt", "colors": ["terracotta", "deep-blue"]}},
            "friend": {"kind": "person", "age": "adult", "skin": 4, "hair": {"style": "long", "color": "umber"},
                       "outfit": {"top": "dress", "colors": ["leaf", "cream"]}},
        },
        "world": {"setting": "village", "time": "day"},
    }


STYLE = Style(
    name="theater",
    title="Paper Theater",
    summary="A toy theater of layered cut paper: jointed paper puppets act any story on parallax settings, with storybook captions and page turns.",
    palette=PALETTE,
    kinds={"actor": actor, "prop": prop, "caption": caption, "weather": weather, "scene": scene},
    build_world=world_builder(LOOK, sc.ROLES["cream"], core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.45), core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.3)),
    demo=demo,
    props=props_for(LOOK),
    grain={"amount": 0.022, "specks": 90, "seed": 21},
    twos=True,
    boil=(1.0, 0.3),
    fonts={"title": "serif", "label": "serif", "note": "serif-italic", "body": "serif"},
    skeleton=skeleton,
    overlay=overlay,
    problems=story_problems,
)
