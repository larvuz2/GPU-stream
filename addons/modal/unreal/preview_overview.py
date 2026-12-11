# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A top-down map of an Unreal level, drawn with Pillow from what `headless_inspect_scene` answers.

A machine without a GPU has no editor picture, so the person sees the level as
a plan instead: Unreal's top view, X to the right and Y down (Unreal is
left-handed with Z up, so looking down from above puts Y below X, as the
editor's Top viewport shows it), a scale bar in meters, and every actor that is
something in the level drawn by its class:

- meshes, and anything else with a size, as their footprint, gray, lighter the
  higher their top, so a wall reads above the floor it stands on, and drawn low
  to high for the same reason;
- `PlayerStart` green, with an arrow the way the player faces;
- point, spot, and rect lights yellow, filled with their own color;
- pawns and characters blue;
- volumes as dashed outlines, which neither hide what is in them nor count
  toward the map's extent, since a post process volume may cover the world;
- a directional light as the sun's arrow beside the compass, since where it
  stands says nothing.
- actors with no size known that stand at one spot (within a few pixels) as
  one dot, labeled with the first name and how many more, so a pile of them
  at the origin reads as a pile rather than as one.

The level's machinery (`MACHINERY`: world settings, the builder brush, the
navigation data) is not drawn, and its environment (`ENVIRONMENT`: sky, fog,
sky light, clouds) is named under the map rather than drawn at the origin.

A footprint is the actor's world bounds (`bounds: {origin, extent}`, half
sizes in centimeters) where the plugin gives them. An older plugin gives
none: an actor showing one of the engine's basic shapes (`BASIC_SHAPES`) is
then drawn from the shape's known size under its scale and rotation, and any
other is a dot at its location, labeled, so a map is drawn either way.

Up to `LABELS_MOST` actors are labeled, the player start, pawns, and lights
first, then the largest footprints: a glyph's or dot's label to its right,
else its left, below, or above, a footprint's on it, skipping a label that
would leave the map or cover one already placed. The map is drawn at twice its size and halved, which is
Pillow's only antialiasing for polygons and lines.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# What a level holds to work, not anything in it: never drawn or counted
MACHINERY = {
    "WorldSettings", "DefaultPhysicsVolume", "GameplayDebuggerPlayerManager", "AbstractNavData", "RecastNavMesh",
    "NavigationData", "LevelBounds", "WorldDataLayers", "WorldPartitionMiniMap", "LevelScriptActor", "GameModeBase",
    "GameStateBase", "PlayerController", "PlayerState", "HUD", "GameSession", "GameNetworkManager", "ParticleEventManager",
    "NavigationSystemModuleConfig", "Info",
}
# What lights or colors the whole level rather than standing somewhere in it, by the word the map names it with
ENVIRONMENT = {
    "DirectionalLight": "sun", "SkyAtmosphere": "sky", "BP_Sky_Sphere_C": "sky", "SkyLight": "sky light",
    "ExponentialHeightFog": "fog", "VolumetricCloud": "clouds",
}
# A mesh that is the sky itself, kilometers across around the level, which a template places as a plain mesh actor
SKY_DOME = re.compile(r"sky[ _-]?(sphere|dome)", re.IGNORECASE)
# The engine's basic shapes at scale 1, centered on their pivot: which outline, and its size in centimeters
BASIC_SHAPES = {
    "/Engine/BasicShapes/Cube.Cube": ("box", (100.0, 100.0, 100.0)),
    "/Engine/BasicShapes/Plane.Plane": ("box", (100.0, 100.0, 0.0)),
    "/Engine/BasicShapes/Cylinder.Cylinder": ("round", (100.0, 100.0, 100.0)),
    "/Engine/BasicShapes/Sphere.Sphere": ("round", (100.0, 100.0, 100.0)),
    "/Engine/BasicShapes/Cone.Cone": ("round", (100.0, 100.0, 100.0)),
}
LIGHTS = {"PointLight", "SpotLight", "RectLight"}
LABELS_MOST = 40
# Twice the size, then halved: Pillow draws polygons and lines without antialiasing
SUPERSAMPLE = 2
# The smallest stretch of the world a map shows, in centimeters, so a level of one dot still has a scale
LEAST_SPAN_CM = 1000.0
BACKGROUND = (20, 23, 28)
GRID = (34, 38, 46)
INK = (226, 230, 236)
FAINT = (150, 158, 170)
COLORS = {
    "player": (88, 214, 120),
    "light": (250, 214, 72),
    "pawn": (86, 156, 250),
    "volume": (150, 128, 220),
    "other": (232, 150, 92),
    "sun": (255, 196, 64),
}
LEGEND = {"mesh": "Mesh", "other": "Blueprint or other", "player": "Player start", "pawn": "Pawn or character", "light": "Lamp", "volume": "Volume"}


@dataclass
class Thing:
    """One actor as the map draws it: its kind, outline (world XY in centimeters, empty for a dot), and where it is."""

    label: str
    kind: str
    at: tuple[float, float]
    top: float
    outline: list[tuple[float, float]] = field(default_factory=list)
    yaw: float = 0.0
    color: tuple[int, int, int] | None = None

    def area(self) -> float:
        """The outline's area in square centimeters, zero for a dot."""
        points = self.outline
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))) / 2 if len(points) > 2 else 0.0


@dataclass
class Plan:
    """A level read for drawing: what is drawn, the sun's yaw where it has one, the environment by name, its title."""

    level: str
    things: list[Thing]
    sun_yaw: float | None
    environment: list[str]
    with_bounds: bool


def triple(value: object, default: float = 0.0) -> tuple[float, float, float]:
    """Three numbers from a JSON list, `default` for each missing or not a number."""
    items = list(value) if isinstance(value, (list, tuple)) else []
    numbers = [float(item) if isinstance(item, (int, float)) and math.isfinite(item) else default for item in items[:3]]
    return tuple(numbers + [default] * (3 - len(numbers)))  # type: ignore[return-value]


def rotated(point: tuple[float, float, float], rotation: tuple[float, float, float]) -> tuple[float, float, float]:
    """A local point turned by an Unreal rotator, `[pitch, yaw, roll]` in degrees, as `FRotationMatrix` turns it."""
    pitch, yaw, roll = (math.radians(angle) for angle in rotation)
    sp, cp, sy, cy, sr, cr = math.sin(pitch), math.cos(pitch), math.sin(yaw), math.cos(yaw), math.sin(roll), math.cos(roll)
    axis_x = (cp * cy, cp * sy, sp)
    axis_y = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    axis_z = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    x, y, z = point
    return tuple(x * axis_x[i] + y * axis_y[i] + z * axis_z[i] for i in range(3))  # type: ignore[return-value]


def hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The convex hull of points, counterclockwise (Andrew's monotone chain)."""
    ordered = sorted(set(points))
    if len(ordered) < 3:
        return ordered

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    upper: list[tuple[float, float]] = []
    for point in ordered:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(ordered):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def shape_outline(mesh: str, location: tuple[float, float, float], rotation: tuple[float, float, float],
                  scale: tuple[float, float, float]) -> tuple[list[tuple[float, float]], float] | None:
    """A basic shape's footprint and the height of its top, from its known size, or `None` for any other mesh."""
    known = BASIC_SHAPES.get(mesh)
    if known is None:
        return None
    outline, (width, depth, height) = known
    half = (width * scale[0] / 2, depth * scale[1] / 2, height * scale[2] / 2)
    if outline == "box":
        corners = [(sx * half[0], sy * half[1], sz * half[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    else:
        corners = [
            (half[0] * math.cos(step * math.pi / 12), half[1] * math.sin(step * math.pi / 12), sz * half[2])
            for step in range(24) for sz in (-1, 1)
        ]
    placed = [rotated(corner, rotation) for corner in corners]
    footprint = hull([(location[0] + x, location[1] + y) for x, y, _ in placed])
    return footprint, location[2] + max(z for _, _, z in placed)


def kind_of(actor: dict) -> str:
    """Which way the map draws an actor's class."""
    kind = str(actor.get("class") or "")
    if kind == "PlayerStart" or kind.endswith("PlayerStart"):
        return "player"
    if kind in LIGHTS:
        return "light"
    if "Pawn" in kind or "Character" in kind:
        return "pawn"
    if kind.endswith("Volume"):
        return "volume"
    if actor.get("mesh") or kind.endswith("MeshActor") or kind == "Brush" or kind.startswith("Landscape"):
        return "mesh"
    return "other"


def planned(scene: dict) -> Plan:
    """What of a scene the map draws, read from `headless_inspect_scene`'s answer."""
    actors = [actor for actor in scene.get("actors") or [] if isinstance(actor, dict)]
    things: list[Thing] = []
    environment: list[str] = []
    sun_yaw = None
    with_bounds = False
    for actor in actors:
        kind_name = str(actor.get("class") or "")
        label = str(actor.get("label") or actor.get("name") or kind_name)
        if kind_name in MACHINERY or (kind_name == "Brush" and actor.get("name") in ("Brush_0", "Brush0", None)):
            continue
        location, rotation = triple(actor.get("location")), triple(actor.get("rotation"))
        if kind_name in ENVIRONMENT or SKY_DOME.search(" ".join((label, str(actor.get("mesh") or "")))):
            if kind_name == "DirectionalLight" and sun_yaw is None:
                sun_yaw = rotation[1]
            if ENVIRONMENT.get(kind_name, "sky") not in environment:
                environment.append(ENVIRONMENT.get(kind_name, "sky"))
            continue
        kind = kind_of(actor)
        bounds = actor.get("bounds") if isinstance(actor.get("bounds"), dict) else None
        color = None
        if kind == "light" and isinstance(actor.get("color"), list):
            color = tuple(max(0, min(255, round(channel * 255))) for channel in triple(actor["color"], 1.0))
        thing = Thing(label, kind, (location[0], location[1]), location[2], yaw=rotation[1], color=color)  # type: ignore[arg-type]
        if bounds is not None:
            origin, extent = triple(bounds.get("origin")), triple(bounds.get("extent"))
            if any(extent):
                with_bounds = True
                thing.outline = [
                    (origin[0] - extent[0], origin[1] - extent[1]), (origin[0] + extent[0], origin[1] - extent[1]),
                    (origin[0] + extent[0], origin[1] + extent[1]), (origin[0] - extent[0], origin[1] + extent[1]),
                ]
                thing.at, thing.top = (origin[0], origin[1]), origin[2] + extent[2]
        elif kind in ("mesh", "other", "pawn") and actor.get("mesh"):
            shape = shape_outline(str(actor["mesh"]), location, rotation, triple(actor.get("scale"), 1.0))
            if shape is not None:
                thing.outline, thing.top = shape
        if kind == "volume" and not thing.outline:
            continue
        things.append(thing)
    level = str(scene.get("level") or scene.get("world") or "Untitled")
    return Plan(level.rsplit("/", 1)[-1].split(".")[0] or level, things, sun_yaw, environment, with_bounds)


def extent_of(things: list[Thing]) -> tuple[float, float, float, float]:
    """The world rectangle the map shows, `(left, top, right, bottom)` in centimeters, at least `LEAST_SPAN_CM` across."""
    points = [point for thing in things if thing.kind != "volume" for point in (thing.outline or [thing.at])]
    if not points:
        points = [(0.0, 0.0)]
    left, right = min(x for x, _ in points), max(x for x, _ in points)
    top, bottom = min(y for _, y in points), max(y for _, y in points)
    for low, high, index in ((left, right, 0), (top, bottom, 1)):
        if high - low < LEAST_SPAN_CM:
            middle = (low + high) / 2
            if index == 0:
                left, right = middle - LEAST_SPAN_CM / 2, middle + LEAST_SPAN_CM / 2
            else:
                top, bottom = middle - LEAST_SPAN_CM / 2, middle + LEAST_SPAN_CM / 2
    return left, top, right, bottom


def nice_step(span_m: float, parts: float) -> float:
    """A round length in meters (1, 2, or 5 times a power of ten) near `span_m / parts`."""
    rough = max(span_m / parts, 1e-3)
    power = 10 ** math.floor(math.log10(rough))
    return next(step * power for step in (1, 2, 5, 10) if step * power >= rough)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """DejaVu Sans where the machine has it, else Pillow's own at that size."""
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT, size)
    except OSError:
        try:
            return ImageFont.load_default(size=size)
        except TypeError:  # Pillow before 10.1 has one size of its own font
            return ImageFont.load_default()


def shade(top: float, low: float, high: float) -> tuple[int, int, int]:
    """A mesh's gray: darker for a low top, lighter for a high one, so heights read from above."""
    share = 0.5 if high - low < 1 else (top - low) / (high - low)
    level = round(78 + 104 * share)
    return (level, level + 3, level + 8)


def dashed(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], color: tuple[int, int, int], width: int, dash: float) -> None:
    """A closed outline drawn in dashes `dash` pixels long."""
    for start, end in zip(points, points[1:] + points[:1]):
        length = math.dist(start, end)
        steps = max(1, int(length // dash))
        for index in range(0, steps, 2):
            a, b = index / steps, min(1.0, (index + 1) / steps)
            draw.line([(start[0] + (end[0] - start[0]) * a, start[1] + (end[1] - start[1]) * a),
                       (start[0] + (end[0] - start[0]) * b, start[1] + (end[1] - start[1]) * b)], fill=color, width=width)


def arrow(draw: ImageDraw.ImageDraw, at: tuple[float, float], yaw: float, length: float, color: tuple[int, int, int], width: int) -> None:
    """An arrow from `at` the way a yaw in degrees points on the map (X right, Y down)."""
    angle = math.radians(yaw)
    tip = (at[0] + math.cos(angle) * length, at[1] + math.sin(angle) * length)
    draw.line([at, tip], fill=color, width=width)
    for side in (2.6, -2.6):
        draw.line([tip, (tip[0] + math.cos(angle + side) * length * 0.4, tip[1] + math.sin(angle + side) * length * 0.4)], fill=color, width=width)


def overlaps(box: tuple[float, float, float, float], others: list[tuple[float, float, float, float]]) -> bool:
    """Whether a label's box covers any already placed."""
    return any(box[0] < other[2] and other[0] < box[2] and box[1] < other[3] and other[1] < box[3] for other in others)


def draw(scene: dict, size: int = 1024) -> tuple[Image.Image, dict]:
    """The map of a scene, its long side `size` pixels, and what it shows.

    Returns:
        The picture, and `{level, actors, extent_m, bounds}`: the level's name, how many actors are drawn, the
        world it covers in meters (X, Y), and whether the plugin gave bounds or footprints were worked out.
    """
    plan = planned(scene)
    left, top, right, bottom = extent_of(plan.things)
    span_x, span_y = right - left, bottom - top
    aspect = min(1.8, max(0.6, span_x / span_y))
    width, height = (size, round(size / aspect)) if aspect >= 1 else (round(size * aspect), size)
    strip = max(44, size // 14)
    sample = SUPERSAMPLE
    W, H, S = width * sample, (height + strip) * sample, strip * sample
    margin = max(24, size // 22) * sample
    scale = min((W - 2 * margin) / span_x, (H - S - 2 * margin) / span_y)
    middle_x, middle_y = (left + right) / 2, (top + bottom) / 2

    def px(point: tuple[float, float]) -> tuple[float, float]:
        return (W / 2 + (point[0] - middle_x) * scale, (H - S) / 2 + (point[1] - middle_y) * scale)

    image = Image.new("RGB", (W, H), BACKGROUND)
    canvas = ImageDraw.Draw(image)
    step_m = nice_step(max(span_x, span_y) / 100, 8)
    step = step_m * 100 * scale
    if step >= 12 * sample:
        origin_x, origin_y = px((0.0, 0.0))
        line = origin_x - math.ceil(origin_x / step) * step
        while line < W:
            canvas.line([(line, 0), (line, H - S)], fill=GRID, width=sample)
            line += step
        line = origin_y - math.ceil(origin_y / step) * step
        while line < H - S:
            canvas.line([(0, line), (W, line)], fill=GRID, width=sample)
            line += step

    meshes = sorted((thing for thing in plan.things if thing.kind in ("mesh", "other") and thing.outline), key=lambda thing: thing.top)
    tops = [thing.top for thing in meshes]
    low, high = (min(tops), max(tops)) if tops else (0.0, 0.0)
    for thing in meshes:
        fill = shade(thing.top, low, high)
        if thing.kind == "other":
            fill = tuple(round(channel * 0.55 + base * 0.45) for channel, base in zip(COLORS["other"], fill))
        outline = tuple(min(255, channel + 36) for channel in fill)
        canvas.polygon([px(point) for point in thing.outline], fill=fill, outline=outline, width=sample)  # type: ignore[arg-type]
    for thing in plan.things:
        if thing.kind in ("mesh", "other") and not thing.outline:
            x, y = px(thing.at)
            radius = 5 * sample
            canvas.ellipse([x - radius, y - radius, x + radius, y + radius], fill=(120, 126, 136), outline=(200, 205, 214), width=2 * sample)
    for thing in plan.things:
        if thing.kind == "volume":
            dashed(canvas, [px(point) for point in thing.outline], COLORS["volume"], 2 * sample, 9 * sample)
    glyph = max(7, size // 90) * sample
    for thing in plan.things:
        x, y = px(thing.at)
        if thing.kind == "pawn":
            if thing.outline:
                canvas.polygon([px(point) for point in thing.outline], fill=COLORS["pawn"], outline=INK, width=sample)
            else:
                canvas.ellipse([x - glyph, y - glyph, x + glyph, y + glyph], fill=COLORS["pawn"], outline=INK, width=sample)
            arrow(canvas, (x, y), thing.yaw, glyph * 1.8, INK, sample)
        elif thing.kind == "light":
            for ray in range(8):
                angle = ray * math.pi / 4
                canvas.line([(x + math.cos(angle) * glyph * 1.1, y + math.sin(angle) * glyph * 1.1),
                             (x + math.cos(angle) * glyph * 1.7, y + math.sin(angle) * glyph * 1.7)], fill=COLORS["light"], width=sample)
            canvas.ellipse([x - glyph * 0.8, y - glyph * 0.8, x + glyph * 0.8, y + glyph * 0.8], fill=thing.color or COLORS["light"],
                           outline=COLORS["light"], width=2 * sample)
        elif thing.kind == "player":
            canvas.ellipse([x - glyph * 1.3, y - glyph * 1.3, x + glyph * 1.3, y + glyph * 1.3], fill=COLORS["player"], outline=INK, width=sample)
            arrow(canvas, (x, y), thing.yaw, glyph * 2.6, INK, 2 * sample)

    lettering = font(max(11, size // 75) * sample)
    priority = {"player": 0, "pawn": 1, "light": 2, "other": 3, "mesh": 4, "volume": 5}
    ranked = sorted(plan.things, key=lambda thing: (priority[thing.kind], -thing.area()))
    spots: dict[tuple[int, int], list[Thing]] = {}
    for thing in ranked:
        if thing.kind in ("mesh", "other") and not thing.outline:
            x, y = px(thing.at)
            spots.setdefault((round(x / (6 * sample)), round(y / (6 * sample))), []).append(thing)
    piles = {id(together[0]) for together in spots.values() if len(together) > 1}
    ranked.sort(key=lambda thing: 1 if id(thing) in piles else (0 if thing.kind == "player" else 2))
    compass = (W - margin - 18 * sample, margin + 18 * sample)
    placed: list[tuple[float, float, float, float]] = [(compass[0] - 80 * sample, compass[1] - 30 * sample, W, compass[1] + 45 * sample)]
    labeled = 0
    for thing in ranked:
        if labeled >= LABELS_MOST:
            break
        x, y = px(thing.at)
        text = thing.label if len(thing.label) <= 28 else thing.label[:27] + "…"
        if thing.kind in ("mesh", "other") and not thing.outline:
            together = spots[(round(x / (6 * sample)), round(y / (6 * sample)))]
            if together[0] is not thing:
                continue
            if len(together) > 1:
                text += f" +{len(together) - 1}"
        box = canvas.textbbox((0, 0), text, font=lettering)
        text_w, text_h = box[2] - box[0], box[3] - box[1]
        gap = glyph * 1.9
        if thing.kind in ("player", "pawn", "light") or not thing.outline:
            choices = [(x + gap, y - text_h / 2), (x - gap - text_w, y - text_h / 2), (x - text_w / 2, y + gap), (x - text_w / 2, y - gap - text_h)]
        else:
            choices = [(x - text_w / 2, y - text_h / 2)]
        for left_edge, top_edge in choices:
            area = (left_edge - 3 * sample, top_edge - 2 * sample, left_edge + text_w + 3 * sample, top_edge + text_h + 2 * sample)
            if area[0] >= 0 and area[2] <= W and area[1] >= 0 and area[3] <= H - S and not overlaps(area, placed):
                placed.append(area)
                canvas.text((left_edge - box[0], top_edge - box[1]), text, font=lettering, fill=INK, stroke_width=2 * sample, stroke_fill=BACKGROUND)
                labeled += 1
                break

    arrow(canvas, compass, 0.0, 22 * sample, INK, sample)
    arrow(canvas, compass, 90.0, 22 * sample, INK, sample)
    small = font(max(10, size // 90) * sample)
    canvas.text((compass[0] + 25 * sample, compass[1]), "X", font=small, fill=INK, anchor="lm")
    canvas.text((compass[0], compass[1] + 26 * sample), "Y", font=small, fill=INK, anchor="mt")
    if plan.sun_yaw is not None:
        sun = (compass[0] - 58 * sample, compass[1])
        canvas.ellipse([sun[0] - 6 * sample, sun[1] - 6 * sample, sun[0] + 6 * sample, sun[1] + 6 * sample], fill=COLORS["sun"])
        arrow(canvas, sun, plan.sun_yaw, 20 * sample, COLORS["sun"], 2 * sample)
        canvas.text((sun[0], sun[1] + 24 * sample), "Sun", font=small, fill=COLORS["sun"], anchor="mt")

    canvas.rectangle([0, H - S, W, H], fill=(14, 16, 20))
    title = font(max(13, size // 55) * sample, bold=True)
    first_row, second_row = H - S + S * 0.34, H - S + S * 0.74
    canvas.text((margin, first_row), plan.level, font=title, fill=INK, anchor="lm")
    span_m = (round(span_x / 100, 1), round(span_y / 100, 1))
    actors = len(plan.things)
    summary = f"{actors} actor{'s' if actors != 1 else ''} · {span_m[0]:g} × {span_m[1]:g} m"
    if plan.environment:
        summary += " · " + ", ".join(plan.environment)
    canvas.text((margin, second_row), summary, font=small, fill=FAINT, anchor="lm")

    bar_m = nice_step(span_x / 100, 5)
    bar = bar_m * 100 * scale
    bar_right = W - margin
    canvas.rectangle([bar_right - bar, second_row - 3 * sample, bar_right, second_row + 3 * sample], fill=INK)
    canvas.rectangle([bar_right - bar / 2, second_row - 3 * sample, bar_right, second_row + 3 * sample], fill=FAINT)
    canvas.text((bar_right - bar - 8 * sample, second_row), f"{bar_m:g} m", font=small, fill=INK, anchor="rm")

    kinds = [kind for kind in LEGEND if any(thing.kind == kind for thing in plan.things)]
    key_x = W - margin
    for kind in reversed(kinds):
        words = LEGEND[kind]
        key_x -= canvas.textlength(words, font=small) + 17 * sample
        if key_x < margin + canvas.textlength(plan.level, font=title) + 20 * sample:
            break
        swatch = [key_x, first_row - 6 * sample, key_x + 12 * sample, first_row + 6 * sample]
        if kind == "volume":
            dashed(canvas, [(swatch[0], swatch[1]), (swatch[2], swatch[1]), (swatch[2], swatch[3]), (swatch[0], swatch[3])],
                   COLORS["volume"], sample, 3 * sample)
        else:
            canvas.rectangle(swatch, fill=COLORS.get(kind, shade(1, 0, 2)))
        canvas.text((key_x + 17 * sample, first_row), words, font=small, fill=FAINT, anchor="lm")
        key_x -= 16 * sample

    picture = image.resize((W // sample, H // sample), Image.LANCZOS)
    return picture, {"level": plan.level, "actors": actors, "extent_m": list(span_m), "bounds": plan.with_bounds}


def level_slug(level: str) -> str:
    """A level's name as a file name: lowercase letters and digits joined by hyphens, at most 40 characters."""
    return re.sub(r"[^a-z0-9]+", "-", level.lower()).strip("-")[:40].strip("-") or "level"
