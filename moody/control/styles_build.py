# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Build Moody's catalog of video styles from its sources, by hand: the page's data, the agent's data, and the media.

One catalog lists every video style Moody can make, each with an example
film: the 630 code films of cpp-3d-styles (MIT, Copyright (c) 2026 petergpt
and contributors), which the `code-film` skill makes, and Moody's own styles
(`MOODY_STYLES`), each tagged by hand and named for the skill that makes it.
Beside them are the art styles (`ART_STYLES`): how a video made by a video
model can look, whatever it shows, from hyper-realistic to knitted wool. Each
has two example clips, the look on a place and on a person, so a card shows
the one nearest what was asked for, and a look line that a prompt says.
Nothing here runs in the service; an operator runs it from the repository root
against a checkout of the upstream repository and its release's films:

    python3 moody/control/styles_build.py catalog --source <cpp-3d-styles checkout> [--media <out>]
    python3 moody/control/styles_build.py media --source <checkout> --films <folder of N.mp4> --out <out>
    python3 moody/control/styles_build.py samples --out <out>
    python3 moody/control/styles_build.py sheets --out <out> --to <folder>
    python3 moody/control/styles_build.py stage --source <checkout> --out <out> --staging <folder>

**The filter groups** are upstream's own, read the way its viewer reads them
(`viewer/matching.js`, `facet`): a style's visual style is its scene's `look`
and its subjects are its scene's `subjects` (`viewer/data/scenes.json`, every
one of them, as the viewer's counts take them), its mood is the recipe's
`recipe.mood`, its color the recipe's `visual.colour`, and Simple the recipe's
`simple`. Ids are lowercase slugs of upstream's labels, in American English
under the key `color`. Each group's count is how many shown styles carry the
value, so the page's counts are upstream's less the hidden styles.

**Hidden styles** (`HIDDEN`) are left out of everything this writes for the
page and the agent, each with the reason it is not ours to show: a real brand
or logo, a recognizable real person, a known character, or a living artist's
look by name. Brand and studio names are also taken out of the words a style
is found by (`BRAND_WORDS`), so the agent never offers a style by a name that
is not ours to use.

**The example libraries** (`LIBRARIES`) are the kinds of light and of camera
move the code films are filmed in, each as the recipe names it
(`recipe.light`, `recipe.camera`) with a line that says what it does and the
code films that show it best, chosen by eye. The page's catalog carries them,
so a card can put the kinds side by side without the recipes the agent reads.

**Outputs.** `catalog` writes the page's `moody/web/src/styles/catalog.json`
(what the grid and a style's detail view need, and nothing the agent alone
reads), its `NOTICE`, and the agent's `moody/control/video_styles.json` (the
same styles with the recipe fields `styles.py` answers with and the words they
are found by). `media` makes, from each film, a poster (`posters/<id>.webp`,
480 wide, a lit frame: the recipe's poster frame, or the next candidate whose
mean brightness clears `LIT`) and a clip (`clips/<id>.mp4`, `CLIP_ARGS`), and
a `manifest.json` with each file's bytes and sha256. `samples` copies 24
styles spread across every filter value into `moody/web/public/media/styles/`
so the page works before an upload. `sheets` draws contact sheets of every
poster for screening. `stage` lays out the bucket's staging folder (the media
of every shown style, `index.json` of every row, and the MIT notice) that
`styles.publish` reads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MOODY = HERE.parent
WEB_CATALOG = MOODY / "web" / "src" / "styles" / "catalog.json"
WEB_NOTICE = MOODY / "web" / "src" / "styles" / "NOTICE"
AGENT_CATALOG = HERE / "video_styles.json"
SAMPLES = MOODY / "web" / "public" / "media" / "styles"

UPSTREAM = {
    "name": "cpp-3d-styles",
    "author": "petergpt and contributors",
    "license": "MIT",
    "url": "https://github.com/petergpt/cpp-3d-styles",
    "commit": "839fc738a85513fc7bd14fb36076029e3d6ac89f",
}
CREDIT = "Code-film styles from cpp-3d-styles by petergpt and contributors, MIT License"
LICENSE_TEXT = """MIT License

Copyright (c) 2026 petergpt and contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
NOTICE_TEXT = (
    "The code-film styles of this catalog (ids cf-<number>): their names, descriptions, recipes, and the\n"
    "posters and clips made from their films, are taken from cpp-3d-styles\n"
    f"({UPSTREAM['url']}, commit {UPSTREAM['commit']}),\n"
    "under the MIT License below. Moody's own styles (mo-, mf-, as-) are Moody's.\n\n" + LICENSE_TEXT
)

# The page's groups, upstream's facets by our key, with the label the page shows
GROUPS = {"visual": "Visual style", "subject": "Subject", "mood": "Mood", "color": "Color"}
# The code films' skill, and what a person reads a style was made with
CODE_FILM = "code-film"
CODE_FILM_MADE = "3D drawn in code"
# Every code film's clip as served (`CLIP_ARGS`) and its poster's width
CLIP_SIZE = (640, 360)
CLIP_SECONDS = 6
POSTER_WIDTH = 480
# The frame rate of upstream's films, by which a recipe's poster frame is a time
FILM_RATE = 24
# The mean brightness (0 to 255) a poster's frame must reach to count as lit
LIT = 40.0
# The frames tried after the recipe's own, in this order, when it is too dark
POSTER_FRAMES = (72, 48, 96, 120, 24, 138, 8)
CLIP_ARGS = [
    "-vf", f"scale={CLIP_SIZE[0]}:{CLIP_SIZE[1]}:flags=lanczos",
    "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-maxrate", "640k", "-bufsize", "1280k",
    "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
]
SAMPLE_COUNT = 24

# Moody's own styles, one per example film, tagged by hand into upstream's groups by what the film shows
MOODY_STYLES: list[dict[str, Any]] = [
    {"id": "mo-map", "name": "Map story", "skill": "motion", "style": "map", "film": "/media/motion/map-around-the-world",
     "made_with": "Motion graphics drawn in code", "seconds": 17,
     "line": "An engraved paper map follows the first voyage around the world as its route draws itself.",
     "visual": ["drawing-print"], "subject": ["transport", "land-sky"], "mood": ["awe"], "color": ["gold"], "simple": False},
    {"id": "mo-words", "name": "Bold words", "skill": "motion", "style": "words", "film": "/media/motion/words-half-of-you",
     "made_with": "Motion graphics drawn in code", "seconds": 15,
     "line": "Big type lands word by word on a dark field, the key words larger and in pink.",
     "visual": ["graphic-design"], "subject": ["people"], "mood": ["kinetic"], "color": ["pink"], "simple": True},
    {"id": "mo-board", "name": "Evidence board", "skill": "motion", "style": "board", "film": "/media/motion/board-mary-celeste",
     "made_with": "Motion graphics drawn in code", "seconds": 17,
     "line": "Clippings, notes, and red string on a corkboard lay out the mystery of a ship found empty.",
     "visual": ["graphic-design"], "subject": ["objects", "transport"], "mood": ["tense"], "color": ["orange"], "simple": False},
    {"id": "mo-sketch", "name": "Whiteboard sketch", "skill": "motion", "style": "sketch", "film": "/media/motion/sketch-blue-sky",
     "made_with": "Motion graphics drawn in code", "seconds": 17,
     "line": "A hand draws icons, arrows, and words on a whiteboard to explain why the sky is blue.",
     "visual": ["drawing-print"], "subject": ["science-space"], "mood": ["playful"], "color": ["neutral"], "simple": True},
    {"id": "mo-chart", "name": "Chart story", "skill": "motion", "style": "chart", "film": "/media/motion/chart-deadliest-animal",
     "made_with": "Motion graphics drawn in code", "seconds": 15,
     "line": "Bars and counting numbers build on the narrator's words to show which animal is the deadliest.",
     "visual": ["graphic-design"], "subject": ["animals", "science-space"], "mood": ["kinetic"], "color": ["neutral"], "simple": True},
    {"id": "mo-theater", "name": "Paper theater", "skill": "motion", "style": "theater", "film": "/media/motion/theater-cat-mayor",
     "made_with": "Motion graphics drawn in code", "seconds": 16,
     "line": "Jointed paper puppets on a layered cut-paper stage tell the story of a cat who was mayor.",
     "visual": ["puppets-models", "handcrafted"], "subject": ["animals", "people"], "mood": ["playful"], "color": ["green"],
     "simple": False},
    {"id": "mo-shadow", "name": "Shadow play", "skill": "motion", "style": "shadow", "film": "/media/motion/shadow-hachiko",
     "made_with": "Motion graphics drawn in code", "seconds": 18,
     "line": "Silhouette puppets against a glowing evening sky tell of a dog who waited every day for his owner.",
     "visual": ["puppets-models"], "subject": ["animals"], "mood": ["tender"], "color": ["blue"], "simple": False},
    {"id": "mf-photoreal", "name": "Photoreal mini film", "skill": "cinematic", "style": "", "film": "/media/minifilm/the-brass-token",
     "made_with": "Generated photoreal film", "seconds": 42,
     "line": "A photoreal vertical short in one place, where a brass token turns the story in its last line.",
     "visual": ["cinematic"], "subject": ["people", "objects"], "mood": ["quiet"], "color": ["gold"], "simple": False},
    {"id": "as-xray", "name": "3D x-ray cutaway", "skill": "animated-short", "style": "cutaway", "film": "/media/animated-short/xray-shark",
     "made_with": "Generated animation", "seconds": 6,
     "line": "A shark swims through dark water as its skeleton, gills, and liver show through, each one labeled.",
     "visual": ["scientific-imaging"], "subject": ["water-sea-life", "animals"], "mood": ["awe"], "color": ["teal"], "simple": False},
]
MOODY_FILM_SIZE = (720, 1280)

# How a generated video can look, whatever it shows: the art styles, by the group whose tab holds them, in the page's order
ART_GROUPS = {"realistic": "Realistic", "animated": "Animated", "painted": "Painted", "handmade": "Handmade"}
# Where the art styles' examples are served, two a style: the look on a place (16:9) and on a person (9:16)
ART_FILMS = "/media/art"
ART_SCENES: dict[str, tuple[int, int]] = {"place": (848, 480), "person": (480, 848)}
ART_SECONDS = 5
ART_SKILL, ART_MADE = "video", "Generated video"
# Each art style: its id's stem, its group, its name, what it looks like in a few words, the look line a prompt says word
# for word, and its tags by hand; the first is hyper-realistic and the first animated one is 3D, which every open look offers
ART_STYLES: list[dict[str, Any]] = [
    {"stem": "hyperreal", "group": "realistic", "name": "Hyper-realistic", "line": "Looks like real life, filmed on a real camera",
     "look": "Hyper-realistic live action: natural light, true skin and material texture, real lens depth, no stylization",
     "visual": ["cinematic", "naturalistic"], "subject": ["land-sky", "people"], "mood": ["awe"], "color": ["gold"],
     "words": ["photoreal", "photorealistic", "realistic", "real life", "live action"]},
    {"stem": "cinematic", "group": "realistic", "name": "Cinematic", "line": "Movie lighting, rich color, and shallow focus",
     "look": "Cinematic live action: anamorphic lens, shallow focus, motivated light, deep contrast, graded color, fine film grain",
     "visual": ["cinematic"], "subject": ["architecture", "people"], "mood": ["tense"], "color": ["teal"],
     "words": ["movie", "film still", "blockbuster", "trailer", "anamorphic"]},
    {"stem": "documentary", "group": "realistic", "name": "Documentary", "line": "Handheld, honest, in the light that was there",
     "look": "Observational documentary: handheld camera, available light, muted natural color, unposed moments",
     "visual": ["naturalistic"], "subject": ["people", "objects"], "mood": ["quiet"], "color": ["neutral"],
     "words": ["handheld", "natural", "reportage", "behind the scenes"]},
    {"stem": "vintage", "group": "realistic", "name": "Vintage film", "line": "Faded color and grain, like an old home movie",
     "look": "Vintage 16 mm home movie: faded warm color, heavy grain, soft focus, light leaks, gate weave",
     "visual": ["cinematic"], "subject": ["transport", "people"], "mood": ["tender"], "color": ["orange"],
     "words": ["retro", "old film", "super 8", "seventies", "nostalgic"]},
    {"stem": "noir", "group": "realistic", "name": "Black and white", "line": "Hard shadows and silver light, no color",
     "look": "Black-and-white film: hard single-source light, long shadows, silver highlights, deep blacks, no color at all",
     "visual": ["cinematic"], "subject": ["architecture", "people"], "mood": ["tense"], "color": ["neutral"],
     "words": ["noir", "monochrome", "black and white", "shadows"]},
    {"stem": "3d", "group": "animated", "name": "3D animated", "line": "Rounded characters and warm light, like a family film",
     "look": "3D animated family film: rounded stylized shapes, soft global light, rich clean color",
     "visual": ["surreal"], "subject": ["architecture", "people"], "mood": ["playful"], "color": ["orange"],
     "words": ["animated", "animation", "3d cartoon", "cgi", "family film"]},
    {"stem": "anime", "group": "animated", "name": "Anime", "line": "Clean ink lines, painted skies, and big feeling",
     "look": "Hand-drawn anime: clean ink lines, flat cel shading, painted backgrounds, luminous light, clear saturated color",
     "visual": ["drawing-print"], "subject": ["land-sky", "people"], "mood": ["dreamlike"], "color": ["blue"],
     "words": ["manga", "cel shaded", "japanese animation"]},
    {"stem": "cartoon", "group": "animated", "name": "2D cartoon", "line": "Bold outlines, flat color, bouncy movement",
     "look": "2D cartoon: bold even outlines, flat bright color, simple rounded shapes, squash-and-stretch movement",
     "visual": ["drawing-print"], "subject": ["architecture", "people"], "mood": ["mischievous"], "color": ["red"],
     "words": ["cartoon", "flat", "hand drawn", "kids"]},
    {"stem": "pixel", "group": "animated", "name": "Pixel art", "line": "Tiny square dots, like a classic video game",
     "look": "Pixel art: a coarse visible pixel grid, a small limited palette, dithered shading, stepped animation",
     "visual": ["graphic-design"], "subject": ["architecture", "people"], "mood": ["playful"], "color": ["violet"],
     "words": ["8-bit", "16-bit", "retro game", "arcade"]},
    {"stem": "watercolor", "group": "painted", "name": "Watercolor", "line": "Soft washes of paint on textured paper",
     "look": "Watercolor painting in motion: translucent washes, soft bleeding edges, white paper grain showing through",
     "visual": ["painterly"], "subject": ["water-sea-life", "people"], "mood": ["quiet"], "color": ["blue"],
     "words": ["painting", "storybook", "illustration", "aquarelle"]},
    {"stem": "oil", "group": "painted", "name": "Oil painting", "line": "Thick brushstrokes that move with the light",
     "look": "Oil painting in motion: thick visible brushstrokes, layered impasto, warm glazed light, canvas weave",
     "visual": ["painterly"], "subject": ["land-sky", "people"], "mood": ["elegant"], "color": ["gold"],
     "words": ["painting", "painterly", "canvas", "brushstrokes", "classical"]},
    {"stem": "comic", "group": "painted", "name": "Comic book", "line": "Heavy ink, halftone dots, and strong color",
     "look": "Comic book art in motion: heavy black ink, halftone dots, flat saturated color, dramatic angles, no lettering",
     "visual": ["drawing-print"], "subject": ["architecture", "people"], "mood": ["kinetic"], "color": ["red"],
     "words": ["graphic novel", "ink", "halftone", "superhero"]},
    {"stem": "clay", "group": "handmade", "name": "Clay", "line": "Modeled by hand, moved a frame at a time",
     "look": "Clay stop-motion: hand-modeled shapes with fingerprints in the clay, a small built set, soft lamps, stepped movement",
     "visual": ["puppets-models", "handcrafted"], "subject": ["architecture", "people"], "mood": ["playful"], "color": ["orange"],
     "words": ["claymation", "stop motion", "plasticine", "handmade"]},
    {"stem": "paper", "group": "handmade", "name": "Cut paper", "line": "Layers of colored paper with real shadows",
     "look": "Cut-paper animation: layered colored card, crisp cut edges, real shadows between layers, visible paper fiber",
     "visual": ["handcrafted"], "subject": ["land-sky", "people"], "mood": ["dreamlike"], "color": ["teal"],
     "words": ["papercraft", "origami", "collage", "diorama"]},
    {"stem": "wool", "group": "handmade", "name": "Knitted wool", "line": "A soft world of yarn, felt, and stitches",
     "look": "Needle-felt and knitted stop-motion: everything made of yarn and felt, visible stitches, fuzzy edges, soft light",
     "visual": ["handcrafted", "puppets-models"], "subject": ["land-sky", "people"], "mood": ["tender"], "color": ["green"],
     "words": ["yarn", "felt", "knit", "crochet", "cozy"]},
]

# Code films left out of the page and the agent, by upstream number, each with why (screened on every poster and name)
HIDDEN: dict[int, str] = {
    264: "its name is a trademark (Technicolor), a real brand in the title",
    363: "its name is a trademark (Play-Doh), a real brand in the title",
    531: "a princess in a purple dress among floating lanterns that reads as a known studio's film character, "
    "found upstream by that studio's name",
}

# Brand, studio, and product names taken out of the words a style is found by, compared lowercase
BRAND_WORDS = ("pixar", "disney", "play-doh", "playstation", "matrix", "technicolor", "frutiger", "ps1", "lego")

# The kinds of each example library, in the page's order: the recipe's own value, what it does in a few words, and the
# code films that show it, the clearest first, which stands for the kind (chosen by eye from the stills and the samples)
LIBRARIES: dict[str, list[tuple[str, str, tuple[int, ...]]]] = {
    "light": [
        ("Studio", "Even, controlled light on a clean set", (611, 613, 618, 506, 590, 622, 580)),
        ("Daylight", "Open sun with crisp shadows", (589, 588, 365, 575, 597, 482, 519)),
        ("Sunset", "Low, warm sun and long shadows", (34, 324, 444, 386, 408, 552, 230)),
        ("Backlit", "Light from behind that rims the edges", (614, 12, 128, 317, 585, 570, 383)),
        ("Firelight", "The warm flicker of a flame", (78, 56, 15, 29, 532, 479, 227)),
        ("Chiaroscuro", "One hard light, the rest in shadow", (278, 568, 250, 340, 424, 60, 571)),
        ("Night", "Lamps, neon, or the moon in the dark", (503, 73, 566, 569, 275, 582, 573)),
        ("Overcast", "Soft, flat light with no hard shadows", (504, 185, 172, 574, 54, 81, 473)),
        ("Underwater", "Blue light rippling down through water", (62, 299, 13, 114, 79, 303, 268)),
        ("Transmitted", "Light that shines through the subject", (46, 380, 121, 107, 596, 404, 310)),
        ("Reflected", "Light seen in glass, metal, or water", (253, 117, 581, 254, 351, 1, 505)),
        ("Emissive", "The subject itself glows", (48, 7, 599, 513, 484, 564, 548)),
        ("False colour", "Colors that stand for heat or depth", (40, 25, 147, 562, 512, 526, 182)),
    ],
    "camera": [
        ("Locked", "The camera holds still", (299, 503, 589, 502, 587, 591, 540)),
        ("Push in", "It moves closer to the subject", (567, 165, 77, 250, 317, 254, 380)),
        ("Pull back", "It backs away and shows more", (257, 155, 467, 411, 622, 406, 261)),
        ("Pan", "It turns sideways on the spot", (348, 570, 58, 80, 5, 143, 488)),
        ("Tilt", "It turns up or down on the spot", (362, 70, 36, 421, 440, 401, 27)),
        ("Track", "It glides alongside the subject", (365, 13, 34, 584, 117, 585, 444)),
        ("Follow", "It stays with a subject on the move", (72, 482, 62, 128, 519, 271, 48)),
        ("Orbit", "It circles the subject", (611, 613, 189, 588, 618, 507, 609)),
        ("Overhead", "It looks straight down", (31, 22, 541, 556, 428, 247, 545)),
        ("Fly through", "It travels through the scene", (107, 12, 55, 337, 335, 239, 225)),
        ("Handheld", "It sways as a person carrying it would", (292, 575, 571, 432, 430)),
        ("Change focus", "Sharpness moves from one thing to another", (582, 73, 437, 241, 441, 446)),
    ],
}


# British spellings of upstream's names and lines, and the American English the page shows instead
AMERICAN = {
    "analogue": "analog", "armour": "armor", "armoured": "armored", "centre": "center", "centring": "centering",
    "chequerboard": "checkerboard", "colour": "color", "coloured": "colored", "colours": "colors", "colourway": "colorway",
    "draught": "draft", "favourite": "favorite", "grey": "gray", "harbour": "harbor", "kerb": "curb", "metre": "meter",
    "metres": "meters", "mould": "mold", "neighbour": "neighbor", "neighbours": "neighbors", "neighbouring": "neighboring",
    "ploughs": "plows", "snowplough": "snowplow", "polariser": "polarizer", "polarisers": "polarizers",
    "solarised": "solarized", "spectre": "specter", "storey": "story", "storeys": "stories", "theatre": "theater",
    "theatres": "theaters", "travelling": "traveling", "tyre": "tire", "tyres": "tires", "watercolour": "watercolor",
    "watercolours": "watercolors",
}


def american(text: str) -> str:
    """Upstream's text with its British spellings (`AMERICAN`) in American English, keeping each word's capital."""

    def swap(match: re.Match[str]) -> str:
        word = match.group(0)
        changed = AMERICAN.get(word.lower())
        if changed is None:
            return word
        return changed[0].upper() + changed[1:] if word[0].isupper() else changed

    return re.sub(r"[A-Za-z]+", swap, text)


def slug(label: str) -> str:
    """A filter value's id: its label in lowercase words joined by hyphens (`Puppets & models` is `puppets-models`)."""
    return "-".join(re.findall(r"[a-z0-9]+", label.lower()))


def sentence(text: str) -> str:
    """The first sentence of a recipe's action, as one plain sentence ending in a period."""
    text = " ".join(str(text).split())
    first = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text, maxsplit=1)[0]
    return first if first.endswith((".", "!", "?")) else first + "."


def unbranded(words: list[str]) -> list[str]:
    """Words a style is found by, without those that name a brand, a studio, or a product (`BRAND_WORDS`)."""
    return [word for word in words if not any(brand in word.lower() for brand in BRAND_WORDS)]


def read_upstream(source: Path) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Upstream's recipes in library order, its scenes (look and subjects per style), and its viewer metadata (terms, language)."""
    library = source / "skills" / "code-to-video-cpp" / "library"
    recipes = sorted((json.loads(path.read_text()) for path in (library / "recipes").glob("*.json")), key=lambda r: r["number"])
    scenes = json.loads((source / "viewer" / "data" / "scenes.json").read_text())
    metadata = json.loads((source / "viewer" / "data" / "metadata.json").read_text())
    return recipes, scenes, metadata


def facets(recipe: dict[str, Any], scenes: dict[str, Any]) -> dict[str, list[str]]:
    """A code film's upstream facet labels by our group key, as upstream's viewer reads them (`facet`, `facetValues`)."""
    scene = scenes[recipe["id"]]
    return {
        "visual": [scene["look"]],
        "subject": list(scene["subjects"]),
        "mood": [recipe["recipe"]["mood"]],
        "color": [recipe["visual"]["colour"]],
    }


def code_film(recipe: dict[str, Any], scenes: dict[str, Any], metadata: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """One code film as the page lists it and as the agent reads it."""
    number = recipe["number"]
    named = f"cf-{number}"
    labels = facets(recipe, scenes)
    shown = {
        "id": named,
        "name": american(recipe["style"].strip()),
        "line": american(sentence(recipe["action"])),
        "skill": CODE_FILM,
        "made_with": CODE_FILM_MADE,
        **{group: [slug(label) for label in values] for group, values in labels.items()},
        "simple": bool(recipe.get("simple")),
        "poster": f"posters/{named}.webp",
        "clip": f"clips/{named}.mp4",
        "width": CLIP_SIZE[0],
        "height": CLIP_SIZE[1],
        "seconds": CLIP_SECONDS,
    }
    r = recipe["recipe"]
    extra = metadata.get(recipe["id"], {})
    classic = recipe.get("classic") or {}
    words = unbranded([
        *([recipe["style"].strip()] if american(recipe["style"]) != recipe["style"] else []),
        *(recipe.get("styleAliases") or []), *(classic.get("aliases") or []), *([classic["tradition"]] if classic.get("tradition") else []),
        *(extra.get("terms") or []), *(extra.get("language") or []), *r.get("tags", []),
    ])
    entry = recipe.get("entry") or {}
    agent = {
        **shown,
        "labels": labels,
        "words": list(dict.fromkeys(words)),
        "recipe": {
            "number": number,
            "upstream_id": recipe["id"],
            "action": recipe["action"],
            "mechanism": recipe.get("mechanism", ""),
            "signature": r.get("signature", ""),
            "form": r.get("form", ""),
            "surface": r.get("surface", ""),
            "optics": r.get("optics", ""),
            "timing": r.get("timing", ""),
            "check": r.get("check", ""),
            "avoid": r.get("bypass", ""),
            "entry": {"keep": entry.get("keep", ""), "change": entry.get("change", ""), "start": entry.get("start", "")},
            "source": r.get("source", ""),
            "family": r.get("family", ""),
            "camera": r.get("camera", ""),
            "movement": r.get("movement", ""),
            "light": r.get("light", ""),
            "scale": r.get("scale", ""),
        },
    }
    return shown, agent


def moody_style(style: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """One of Moody's own styles as the page lists it and as the agent reads it."""
    shown = {
        "id": style["id"],
        "name": style["name"],
        "line": style["line"],
        "skill": style["skill"],
        "made_with": style["made_with"],
        **{group: list(style[group]) for group in GROUPS},
        "simple": style["simple"],
        "poster": f"{style['film']}-poster.webp",
        "clip": f"{style['film']}.mp4",
        "width": MOODY_FILM_SIZE[0],
        "height": MOODY_FILM_SIZE[1],
        "seconds": style["seconds"],
    }
    agent = {**shown, "words": [style["name"], style["style"]] if style["style"] else [style["name"]], "style": style["style"]}
    return shown, agent


def art_style(style: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """An art style as the page lists it and as the agent reads it.

    It is an entry like any other, its poster and clip the look on a place,
    and it carries its group (`art`) and its second example, the look on a
    person (`person`). The agent's copy adds the look line a prompt says.
    """
    examples = {
        scene: {
            "poster": f"{ART_FILMS}/{style['stem']}-{scene}.webp", "clip": f"{ART_FILMS}/{style['stem']}-{scene}.mp4",
            "width": width, "height": height, "seconds": ART_SECONDS,
        }
        for scene, (width, height) in ART_SCENES.items()
    }
    shown = {
        "id": f"mf-{style['stem']}",
        "name": style["name"],
        "line": style["line"],
        "skill": ART_SKILL,
        "made_with": ART_MADE,
        **{group: list(style[group]) for group in GROUPS},
        "simple": False,
        **examples["place"],
        "art": style["group"],
        "person": examples["person"],
    }
    return shown, {**shown, "words": [style["name"], *style["words"]], "look": style["look"]}


def filters(styles: list[dict[str, Any]], order: dict[str, list[str]]) -> dict[str, list[dict[str, Any]]]:
    """Each group's values with the count of shown styles carrying them, most first, ties in upstream's label order."""
    made: dict[str, list[dict[str, Any]]] = {}
    for group in GROUPS:
        labels = {slug(label): label for label in order[group]}
        counts = {key: sum(1 for style in styles if key in style[group]) for key in labels}
        made[group] = [
            {"id": key, "label": labels[key], "count": counts[key]}
            for key in sorted(labels, key=lambda key: (-counts[key], labels[key]))
            if counts[key]
        ]
    return made


def libraries(recipes: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """The page's example libraries (`LIBRARIES`), each kind with its id, label, line, and its examples' style ids.

    Raises `ValueError` where a library leaves out a value the recipes use, or an example is hidden or is not of its kind.
    """
    shown = {recipe["number"]: recipe["recipe"] for recipe in recipes if recipe["number"] not in HIDDEN}
    made: dict[str, list[dict[str, Any]]] = {}
    for library, kinds in LIBRARIES.items():
        absent = {recipe[library] for recipe in shown.values()} - {kind for kind, _, _ in kinds}
        if absent:
            raise ValueError(f"the {library} library leaves out {sorted(absent)}")
        for kind, _, numbers in kinds:
            wrong = [number for number in numbers if number not in shown or shown[number][library] != kind]
            if wrong:
                raise ValueError(f"the {library} library shows {kind} with {wrong}, which are not it")
        made[library] = [
            {"id": slug(american(kind)), "label": american(kind), "line": line, "styles": [f"cf-{number}" for number in numbers]}
            for kind, line, numbers in kinds
        ]
    return made


def build(source: Path, media: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    """The page's catalog and the agent's, from upstream's checkout and, where given, the media folder's manifest."""
    recipes, scenes, metadata = read_upstream(source)
    pairs = [art_style(style) for style in ART_STYLES] + [moody_style(style) for style in MOODY_STYLES]
    pairs += [code_film(recipe, scenes, metadata) for recipe in recipes if recipe["number"] not in HIDDEN]
    order = {group: [] for group in GROUPS}
    for recipe in recipes:
        for group, values in facets(recipe, scenes).items():
            order[group] += [value for value in values if value not in order[group]]
    for style in [*MOODY_STYLES, *ART_STYLES]:
        for group in GROUPS:
            missing = [key for key in style[group] if key not in {slug(label) for label in order[group]}]
            if missing:
                raise ValueError(f"{style['name']} names {group} {missing}, not one of upstream's")
    sampled = {path.stem for path in (SAMPLES / "posters").glob("*.webp")} if (SAMPLES / "posters").is_dir() else set()
    shown = [{**page, "sample": page["id"] in sampled} for page, _ in pairs]
    if media is not None and (media / "manifest.json").is_file():
        made = json.loads((media / "manifest.json").read_text())["files"]
        absent = [style["id"] for style in shown if not style["poster"].startswith("/") and style["poster"] not in made]
        if absent:
            raise ValueError(f"the media folder lacks {len(absent)} styles' posters, such as {absent[:5]}")
    page = {
        "version": 1,
        "credit": CREDIT,
        "source": UPSTREAM,
        "media_base": "/media/styles",
        "bucket": "styles",
        "filters": filters(shown, order),
        "simple": {"label": "Simple", "count": sum(1 for style in shown if style["simple"])},
        "libraries": libraries(recipes),
        "art": [{"id": group, "label": label} for group, label in ART_GROUPS.items()],
        "styles": shown,
    }
    agent = {"version": 1, "credit": CREDIT, "source": UPSTREAM, "styles": [agent for _, agent in pairs]}
    return page, agent


def write_json(path: Path, data: Any) -> int:
    """Write compact JSON (one style per line, so a diff reads) and return its bytes."""
    if isinstance(data, dict) and isinstance(data.get("styles"), list):
        head = {key: value for key, value in data.items() if key != "styles"}
        lines = ",\n".join(json.dumps(style, ensure_ascii=False, separators=(",", ":")) for style in data["styles"])
        text = json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1] + ',"styles":[\n' + lines + "\n]}\n"
    else:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return len(text.encode())


def catalog(source: Path, media: Path | None) -> None:
    """Write the page's catalog, its NOTICE, and the agent's catalog, and say their sizes and counts."""
    page, agent = build(source, media)
    page_bytes = write_json(WEB_CATALOG, page)
    WEB_NOTICE.write_text(NOTICE_TEXT)
    agent_bytes = write_json(AGENT_CATALOG, agent)
    print(f"{WEB_CATALOG}: {len(page['styles'])} styles, {page_bytes} bytes")
    print(f"{AGENT_CATALOG}: {agent_bytes} bytes")
    for group, values in page["filters"].items():
        print(f"{GROUPS[group]}: " + ", ".join(f"{value['label']} {value['count']}" for value in values))
    print(f"Simple: {page['simple']['count']}; hidden: {len(HIDDEN)}")


# Media


def gray_mean(film: Path, second: float) -> float:
    """The mean brightness, 0 to 255, of a film's frame at a time, read small."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{second:.3f}", "-i", str(film), "-frames:v", "1", "-vf", "scale=96:54",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    ).stdout
    return sum(raw) / max(1, len(raw))


def poster_time(film: Path, frame: int) -> tuple[float, float]:
    """The time of a film's first lit candidate frame (the recipe's, then `POSTER_FRAMES`) and its brightness; the brightest if none is lit."""
    tried = []
    for candidate in (frame, *POSTER_FRAMES):
        second = min(candidate, CLIP_SECONDS * FILM_RATE - 2) / FILM_RATE
        bright = gray_mean(film, second)
        if bright >= LIT:
            return second, bright
        tried.append((bright, second))
    bright, second = max(tried)
    return second, bright


def sha256(path: Path) -> str:
    """A file's sha256, in hex."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_media(source: Path, films: Path, out: Path, jobs: int) -> None:
    """Make every code film's poster and clip under `out` and write `manifest.json`; a file already made is kept."""
    recipes, _, _ = read_upstream(source)
    (out / "posters").mkdir(parents=True, exist_ok=True)
    (out / "clips").mkdir(parents=True, exist_ok=True)

    def one(recipe: dict[str, Any]) -> dict[str, Any]:
        named = f"cf-{recipe['number']}"
        film = films / f"{recipe['number']}.mp4"
        poster, clip = out / "posters" / f"{named}.webp", out / "clips" / f"{named}.mp4"
        second, bright = poster_time(film, int(recipe.get("poster") or 72))
        if not poster.is_file():
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(film), "-frames:v", "1",
                 "-vf", f"scale={POSTER_WIDTH}:-2:flags=lanczos", "-c:v", "libwebp", "-quality", "80", str(poster)],
                check=True,
            )
        if not clip.is_file():
            partial = clip.with_suffix(".part.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), *CLIP_ARGS, str(partial)], check=True)
            partial.rename(clip)
        return {"id": named, "poster_second": round(second, 3), "poster_brightness": round(bright, 1)}

    with ThreadPoolExecutor(jobs) as pool:
        made = list(pool.map(one, recipes))
    files = {}
    for path in sorted([*(out / "posters").glob("*.webp"), *(out / "clips").glob("*.mp4")]):
        relative = path.relative_to(out).as_posix()
        if ".part." not in relative:
            files[relative] = {"bytes": path.stat().st_size, "sha256": sha256(path)}
    manifest = {
        "source": UPSTREAM,
        "clip": {"width": CLIP_SIZE[0], "height": CLIP_SIZE[1], "seconds": CLIP_SECONDS, "ffmpeg": CLIP_ARGS},
        "poster": {"width": POSTER_WIDTH, "lit": LIT},
        "posters": made,
        "files": files,
        "bytes": {
            "posters": sum(f["bytes"] for name, f in files.items() if name.startswith("posters/")),
            "clips": sum(f["bytes"] for name, f in files.items() if name.startswith("clips/")),
        },
    }
    write_json(out / "manifest.json", manifest)
    (out / "LICENSE").write_text(NOTICE_TEXT)
    print(f"{len(made)} styles; {manifest['bytes']}; darkest poster {min(made, key=lambda m: m['poster_brightness'])}")


def pick_samples(styles: list[dict[str, Any]], sizes: dict[str, int], count: int) -> list[dict[str, Any]]:
    """Code films that together carry every filter value, files nearest the median size first, then the least shown visual styles to fill `count`."""
    middle = sorted(sizes.values())[len(sizes) // 2]
    # Files nearest the median size: the smallest are mostly plain white or black frames, which show the page little
    sizes = {named: abs(size - middle) for named, size in sizes.items()}
    films = sorted((style for style in styles if style["skill"] == CODE_FILM), key=lambda style: sizes[style["id"]])
    wanted = {(group, value) for style in films for group in GROUPS for value in style[group]}
    chosen: list[dict[str, Any]] = []
    while wanted and len(chosen) < count:
        best = max(films, key=lambda style: (sum((g, v) in wanted for g in GROUPS for v in style[g]), -sizes[style["id"]]))
        gained = {(g, v) for g in GROUPS for v in best[g]} & wanted
        if not gained:
            break
        chosen.append(best)
        films.remove(best)
        wanted -= gained
    if not any(style["simple"] for style in chosen):
        simple = next(style for style in films if style["simple"])
        chosen.append(simple)
        films.remove(simple)
    while len(chosen) < count and films:
        shown = {value: sum(value in style["visual"] for style in chosen) for style in films for value in style["visual"]}
        best = min(films, key=lambda style: (min(shown[value] for value in style["visual"]), sizes[style["id"]]))
        chosen.append(best)
        films.remove(best)
    return chosen


def samples(out: Path) -> None:
    """Copy a spread of `SAMPLE_COUNT` styles' posters and clips into the page's public folder, replacing what was there."""
    page = json.loads(WEB_CATALOG.read_text())
    files = json.loads((out / "manifest.json").read_text())["files"]
    sizes = {style["id"]: files[style["clip"]]["bytes"] + files[style["poster"]]["bytes"] for style in page["styles"] if style["clip"] in files}
    chosen = pick_samples([style for style in page["styles"] if style["id"] in sizes], sizes, SAMPLE_COUNT)
    if SAMPLES.exists():
        shutil.rmtree(SAMPLES)
    for style in chosen:
        for field in ("poster", "clip"):
            target = SAMPLES / style[field]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out / style[field], target)
    (SAMPLES / "NOTICE").write_text(NOTICE_TEXT)
    total = sum(sizes[style["id"]] for style in chosen)
    print(f"{len(chosen)} samples, {total} bytes: {', '.join(style['id'] for style in chosen)}")


def sheets(out: Path, to: Path, per_sheet: int = 100) -> None:
    """Draw every poster, labeled with its id, onto contact sheets of `per_sheet` (10 across) for screening by eye."""
    from PIL import Image, ImageDraw

    posters = sorted((out / "posters").glob("*.webp"), key=lambda path: int(path.stem.split("-")[1]))
    to.mkdir(parents=True, exist_ok=True)
    width, height, across = 240, 135, 10
    for start in range(0, len(posters), per_sheet):
        chunk = posters[start : start + per_sheet]
        rows = (len(chunk) + across - 1) // across
        sheet = Image.new("RGB", (width * across, (height + 16) * rows), "white")
        draw = ImageDraw.Draw(sheet)
        for place, path in enumerate(chunk):
            x, y = (place % across) * width, (place // across) * (height + 16)
            sheet.paste(Image.open(path).convert("RGB").resize((width, height)), (x, y + 16))
            draw.text((x + 4, y + 2), path.stem, fill="black")
        target = to / f"posters-{start // per_sheet + 1:02d}.jpg"
        sheet.save(target, quality=82)
        print(target)


def stage(source: Path, out: Path, staging: Path) -> None:
    """Lay out the bucket's staging folder: every shown code film's poster and clip, `index.json` of every row, and the notice.

    The index has a row per style, Moody's own included, and the hidden code
    films with `hidden` set, whose files are not staged, so a publish marks
    them hidden rather than leaving an older row shown. Moody's own styles
    keep their site paths: their films ship with the page.
    """
    page, agent = build(source, out)
    del page
    recipes, scenes, metadata = read_upstream(source)
    rows = []
    for style in agent["styles"]:
        rows.append(row(style, hidden=False))
    for recipe in recipes:
        if recipe["number"] in HIDDEN:
            _, hidden = code_film(recipe, scenes, metadata)
            rows.append(row(hidden, hidden=True))
    staging.mkdir(parents=True, exist_ok=True)
    for one in rows:
        if one["hidden"] or one["poster"].startswith("/"):
            continue
        for field in ("poster", "clip"):
            target = staging / one[field]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out / one[field], target)
    (staging / "LICENSE").write_text(NOTICE_TEXT)
    write_json(staging / "index.json", {"version": 1, "credit": CREDIT, "source": UPSTREAM, "styles": rows})
    print(f"{staging}: {len(rows)} rows, {sum(1 for one in rows if one['hidden'])} hidden")


def row(style: dict[str, Any], hidden: bool) -> dict[str, Any]:
    """A style as the table `video_styles` holds it (`styles.publish`)."""
    return {
        "id": style["id"], "name": style["name"], "line": style["line"], "skill": style["skill"], "made_with": style["made_with"],
        **{group: style[group] for group in GROUPS}, "simple": style["simple"], "poster": style["poster"], "clip": style["clip"],
        "width": style["width"], "height": style["height"], "seconds": style["seconds"], "words": style.get("words", []),
        "recipe": style.get("recipe"), "style": style.get("style", ""), "hidden": hidden,
    }


def main() -> None:
    """Run one step, as the module's docblock lists them."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["catalog", "media", "samples", "sheets", "stage"])
    parser.add_argument("--source", type=Path, default=Path("/dev/shm/styles-study/repo"), help="A checkout of cpp-3d-styles at UPSTREAM's commit.")
    parser.add_argument("--films", type=Path, help="A folder of upstream's films as <number>.mp4, from its release.")
    parser.add_argument("--out", type=Path, default=Path("/dev/shm/styles-media/out"), help="The media folder.")
    parser.add_argument("--media", type=Path, help="The media folder whose manifest the catalog is checked against.")
    parser.add_argument("--to", type=Path, help="Where contact sheets go.")
    parser.add_argument("--staging", type=Path, help="The bucket's staging folder.")
    parser.add_argument("--jobs", type=int, default=4)
    given = parser.parse_args()
    if given.step == "catalog":
        catalog(given.source, given.media)
    elif given.step == "media":
        make_media(given.source, given.films, given.out, given.jobs)
    elif given.step == "samples":
        samples(given.out)
    elif given.step == "sheets":
        sheets(given.out, given.to)
    else:
        stage(given.source, given.out, given.staging)


if __name__ == "__main__":
    main()
