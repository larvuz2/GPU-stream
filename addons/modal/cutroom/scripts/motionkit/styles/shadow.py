# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shadow Play ("shadow"): the Paper Theater's stage lit from behind, every figure and setting a silhouette against a glowing sky.

The settings, the cast, and the kinds are the theater's (`theater`): the
same rig, the same procedural settings, the same places and camera. Here
the backdrop is a sky that glows by mood (dawn, day, dusk, night) with its
sun or moon, and every layer is a flat silhouette whose tone fades toward
the horizon's haze with distance, so depth reads without any detail.
Actors and props are one solid shape each, with a line of light along the
edge that faces the sun or moon, and an optional soft halo (`glow`); lit
windows and lamps glow in the light's color. A `light` element moves the
mood on a cue: the sky, the tones, and the rims blend to another time of
day and back. Captions are IM Fell English in pale type with a dark halo,
quiet over the sky.
"""

from __future__ import annotations

from .. import core
from .. import scenery as sn
from .. import stagecraft as sc
from ..core import Palette, Style
from . import theater as th

LOOK = "shadow"
INK = sn.MOODS["night"].ink
PALETTE = Palette({
    "paper": sn.MOODS["night"].sky[1][1],
    "ink": INK,
    "accent": sn.MOODS["dusk"].light,
    "sheet": core.mix(sc.ROLES["cream"], sc.ROLES["white"], 0.4),
    "on-sheet": sc.ROLES["charcoal"],
    "glow": sn.MOODS["dusk"].rim,
    **sc.ROLES,
})
"""Night blue as the field, silhouette ink, the warm light of dusk as the accent, and the theater's paper roles for the cast's colors (which only show in the cast's outlines)."""


def demo() -> tuple[dict, dict]:
    """The Shadow Play demo with made-up timing: the theater's story under a dusk that falls to night."""
    return th.demo_scene(LOOK)


STYLE = Style(
    name="shadow",
    title="Shadow Play",
    summary="Silhouettes against a glowing sky: any story's settings and characters as shadow puppets, with moods that change on cues.",
    palette=PALETTE,
    kinds={"actor": th.actor, "prop": th.prop, "caption": th.caption, "weather": th.weather, "scene": th.scene, "light": th.light},
    build_world=th.world_builder(LOOK, INK, core.mix(INK, (40, 44, 70), 0.5), (34, 32, 48)),
    demo=demo,
    props=th.props_for(LOOK),
    grain={"amount": 0.03, "specks": 40, "dark": True, "seed": 23},
    twos=True,
    boil=(0.6, 0.2),
    fonts={"title": "serif", "label": "serif", "note": "serif-italic", "body": "serif"},
    skeleton=th.skeleton,
    overlay=th.overlay,
    problems=th.story_problems,
)
