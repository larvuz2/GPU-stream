#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Carry gokayfem/glsl-studies into this folder as Shadertoy-style shaders that `shader_check` takes as they are.

Upstream's studies are WebGL2 fragment shaders with their own uniforms
(`uResolution`, `uTime`, `uOpen`, `uLightMode`, `uCamMode`, and per-study
controls such as `uView` or `uReference`) and a `main` that writes an `out
vec4`. Moody's agent writes one `mainImage(out vec4, in vec2)` against
Shadertoy's `iResolution` and `iTime`, with no `#version` and no uniforms of
its own. The adaptation is mechanical and leaves upstream's math alone:

1. The `#version` line and the `precision` statements go: the host's prelude
   declares them.
2. `uResolution` and `uTime` become `#define`s to `iResolution.xy` and
   `iTime`, so the code that reads them is unchanged.
3. Every other uniform becomes a constant at the top with the value an unset
   WebGL uniform has (zero, `false`), which upstream's contract renders a
   complete hero frame with. `uOpen`, `uLightMode`, and `uCamMode` are
   described there, so the agent changes the state, light, or framing by
   editing one number. A `sampler2D` uniform becomes a `#define` to
   `iChannel0`, which samples nothing here, as an unbound sampler does
   upstream.
4. The single `out vec4 NAME;` declaration goes, and `void main()` becomes
   `void mainImage(out vec4 NAME, in vec2 studyFragCoord)`: the body keeps
   writing `NAME` and reading `gl_FragCoord`, which the host's `main` passes on
   unchanged. Where a function other than `main` writes `NAME`, it stays a
   global `vec4`, `main` becomes `studyMain`, and a `mainImage` at the end
   calls it and returns `NAME`.
5. A top-level line holding several statements (`precision highp int; uniform
   float uTime;`) is read as one statement a line, and a top-level constant
   declaring several names (`const float PI = 3.14159, TAU = 6.28318;`) is
   written as one declaration a name: the skill's bundler reads the first name
   of a declaration only, and would inline its own `TAU` beside the study's.
6. A line longer than `LONG_LINE` characters (a table of constants) is broken
   after its commas, since the agent's file reader cuts a line at 2,000
   characters.
7. A header names the source, its commit, its license, and the adaptation.

Of the 653 studies the upstream README links, `EXCLUDED` lists those whose
credited look reference is a commercial product or a software tool's
feature, a named artist's work, or a photograph or image credited to a named
creator outside a scholarly publication, each with the reason; they are
never adapted. `--all` adapts every other study, to verify them all. The
folder keeps a selection of those, a few of each collection, chosen by
rendering every one: the folder's contents are the selection, so a plain run
re-adapts the studies already here, `--only` adds the upstream paths it
names, and deleting a study's file drops it. Each run rewrites `LICENSE`,
`THIRD_PARTY_NOTICES.md` (whole), and `CREDITS.md` (trimmed to the studies
kept, every record of theirs intact).

Run: python3 adapt.py UPSTREAM_CLONE [--out DIR] [--all | --only PATH ...]
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPOSITORY = "gokayfem/glsl-studies"
COPYRIGHT = "Copyright (c) 2026 Gökay Aydoğan"
LONG_LINE = 1000
WRAP_AT = 160

# Studies left out, by upstream path, with the reason from upstream's credit.md
EXCLUDED = {
    # A software product's feature as the look reference
    "sculpt/animated/01_terrace.glsl": "look reference: Houdini HeightField Terrace (SideFX), a software product's feature",
    "sculpt/animated/02_polish.glsl": "look reference: ZBrush hPolish and Flatten (Maxon), a software product's feature",
    "sculpt/animated/11_claystrips.glsl": "look reference: ZBrush Clay Buildup (Maxon), a software product's feature",
    "sculpt/animated/14_trimfacet.glsl": "look reference: ZBrush Trim Dynamic (Maxon), a software product's feature",
    "sculpt/animated/15_fracture.glsl": "look reference: Houdini Voronoi Fracture (SideFX), a software product's feature",
    "sculpt/animated/16_damgroove.glsl": "look reference: ZBrush Dam Standard (Maxon), a software product's feature",
    "sculpt/animated/24_outline_stamp.glsl": "look reference: Autodesk Fusion emboss operation, a software product's feature",
    "sculpt/animated/28_scallop_gouge.glsl": "look reference: Autodesk Fusion, a software product's feature",
    # A named artist's work as the look or technique reference
    "materials/animated/01_feather.glsl": "look reference: Yuri Artiukh's Cocoon and Feather (codevember 2026), a named artist's work",
    "materials/animated/02_brocade.glsl": "fibre layer: technique and look reference Yuri Artiukh's Cocoon, a named artist's work",
    "sculpt/animated/10_weave.glsl": "fibre layer: technique and look reference Yuri Artiukh's Cocoon, a named artist's work",
    "sculpt/animated/20_wrinkle.glsl": "fibre layer: technique and look reference Yuri Artiukh's Cocoon, a named artist's work",
    "print/lib/03_translucent_watermark.glsl": "motif from a catalogued drawing (Cooper Hewitt) and Sarah Purnell's watermark imaging",
    "print/lib/08_watercolor_backrun_bloom.glsl": "comparison with Winslow Homer's watercolor (The Met), a named artist's work",
    "print/lib/11_combed_marbling_bands.glsl": "reference: Laura Berretti's catalogue of her hand-decorated papers, a named artist's work",
    "textiles/lib/01_stockinette_knit_loops.glsl": "reference: a publisher's diagram (courtesy of Leisure Arts)",
    "textiles/lib/04_bobbin_lace_junctions.glsl": "reference: Gertrude Whiting's lace sampler (The Met), a named artist's work",
    # A designed or branded product, or photographs of one, as the visual reference
    "construction/lib/05_exposed_plywood_plies.glsl": "reference: Artek bent-plywood armchair and photographs by John Bullar",
    "minerals/lib/13_bismuth_hopper_crystal.glsl": "reference: a maker's product (Luciteria bismuth in Lucite cubes) and its video",
    "optics/lib/05_frosted_transmissive_diffuser.glsl": "reference: auction photographs of a Thorlabs diffuser kit",
    "optics/lib/11_overlapping_blades_of_a_variable_iris.glsl": "reference: a manufacturer's product photograph (Thorlabs shutter)",
    # A photograph or image credited to a named creator as the look reference
    **{f"terrain/lib/{name}.glsl": "photographic reference: a Wikimedia Commons photograph credited to a named creator" for name in (
        "21_chalk_coombes", "22_prairie_potholes", "23_redwood_ravine", "24_tepui_cloud_forest", "25_lateritic_savanna",
        "26_autumn_drumlins", "27_birch_peat_upland", "28_corniced_ridge", "29_spruce_ice_lake", "30_pressure_ice")},
    "ice/lib/04_needle_ice_lifting_soil.glsl": "reference: HopsonRoad's field photograph (Wikimedia Commons)",
    "ice/lib/06_pancake_ice_with_raised_rims.glsl": "reference: Mario Hoppmann's photograph (EGU Imaggeo)",
    "ice/lib/08_penitente_spikes.glsl": "reference: Babak Tafreshi's photograph (ESO)",
    "wear/lib/13_lichen_growth.glsl": "reference: Melissa Hutchison's field photographs",
    "liquids/lib/05_pinned_drop_slipping_down_a_surface.glsl": "reference: Adrian Daerr's drop and leaf photographs",
    "plants/lib/09_packed_pomegranate_arils.glsl": "reference: UPOV cross-section photographs",
    "animal/lib/03_gecko_toe_pad_lamellae.glsl": "reference: Mark Moffett's photograph of a gecko foot",
    "animal/lib/05_radial_limpet_shell_ribs.glsl": "reference: Keith Hiscock's specimen photograph (MarLIN)",
    "animal/lib/06_chambered_nautilus_spiral.glsl": "reference: a Wikimedia Commons cutaway photograph (Chris 73)",
    "animal/lib/08_sea_urchin_spine_sockets.glsl": "reference: a Wikimedia Commons photograph by Segura Torres and Vieto Bonilla",
    "animal/lib/12_snake_scales.glsl": "reference: Ashwin Baindur's photograph (Wikimedia Commons)",
    "animal/lib/13_fish_scales.glsl": "reference: Ian Shaw's photograph (Australian Museum)",
    "minerals/lib/01_agate_slice_with_bands_growing_inward_from_a_cavity.glsl": "reference: Chip Clark's specimen photograph (Smithsonian)",
    "minerals/lib/02_quartz_points_lining_a_geode.glsl": "reference: Stuart Humphreys's specimen image (Australian Museum)",
    "minerals/lib/05_porous_travertine.glsl": "reference: specimen imaging by Sarah Beggs and Lindsay Percival (Oxford)",
    "minerals/lib/09_crossed_metal_bands_in_an_etched_meteorite.glsl": "reference: Denis Finnin's image (American Museum of Natural History)",
    "minerals/lib/10_branching_manganese_stains.glsl": "reference: Roger Griffith's photograph (Wikimedia Commons)",
    "minerals/lib/12_quartz_cluster.glsl": "reference: James Di Loreto's photograph (Smithsonian)",
    "locomotion/lib/11_a_heron_taking_one_step.glsl": "references: Wikimedia Commons and named photographers' heron photographs",
    "coupled/lib/08_a_flytrap_sensing_a_visitor.glsl": "reference: a Wikimedia Commons photograph",
}

# A uniform declaration, one or more names: `uniform highp int uReference, uDebug; // note`
UNIFORM = re.compile(r"^\s*uniform\s+(?:(?:highp|mediump|lowp)\s+)?(\w+)\s+([\w\s,\[\]]+?)\s*;\s*(//.*)?$")
# The one fragment output, declared alone on its line
OUTPUT = re.compile(r"^\s*(?:layout\s*\([^)]*\)\s*)?out\s+(?:(?:highp|mediump|lowp)\s+)?vec4\s+(\w+)\s*;\s*(//.*)?$")
MAIN = re.compile(r"^(\s*)void\s+main\s*\(\s*(?:void)?\s*\)")
DROPPED = re.compile(r"^\s*(?:#\s*version\b|precision\s+\w+\s+\w+\s*;)")
ZERO = {"float": "0.0", "int": "0", "uint": "0u", "bool": "false"}
# What the three shared controls mean, as upstream's AGENTS.md states the contract
SHARED = {
    "uOpen": "0.0 or 1.0: the study's alternate state or cutaway, where it has one",
    "uLightMode": "0 hero light, 1 neutral grayscale, 2 grazing, 3 backlit",
    "uCamMode": "0 hero framing, 1 macro close-up (about 2.5x)",
}


def zero(kind: str) -> str:
    """The value an unset uniform of a GLSL type has, as a constant expression."""
    if kind in ZERO:
        return ZERO[kind]
    if re.fullmatch(r"[iu]?vec[234]|mat[234](?:x[234])?", kind):
        return f"{kind}(0)" if kind.startswith(("ivec", "uvec")) else f"{kind}(0.0)"
    if kind == "bvec2" or kind == "bvec3" or kind == "bvec4":
        return f"{kind}(false)"
    raise ValueError(f"no zero for uniform type {kind}")


def control(kind: str, declarator: str, note: str | None) -> str:
    """One uniform, `name` or `name[N]`, as the constant line that stands in for it."""
    found = re.fullmatch(r"(\w+)\s*(?:\[\s*(\d+)\s*\])?", declarator.strip())
    if not found:
        raise ValueError(f"cannot read uniform declarator {declarator!r}")
    name, size = found[1], found[2]
    if kind.startswith("sampler"):
        return f"#define {name} iChannel0 // upstream {kind}: samples nothing here"
    said = SHARED.get(name) or (note.lstrip("/ ").strip() if note else "upstream control; 0 is its default")
    if size:
        values = ", ".join([zero(kind)] * int(size))
        return f"const {kind} {name}[{size}] = {kind}[{size}]({values}); // {said}"
    return f"const {kind} {name} = {zero(kind)}; // {said}"


def wrapped(line: str) -> list[str]:
    """A line of data over `LONG_LINE` characters broken after its commas, or the line itself."""
    if len(line) <= LONG_LINE or "//" in line or line.lstrip().startswith("#"):
        return [line]
    indent = re.match(r"\s*", line)[0] + "    "
    pieces, current = [], ""
    for part in re.split(r"(?<=,)", line):
        if current and len(current) + len(part) > WRAP_AT:
            pieces.append(current.rstrip())
            current = indent + part.lstrip()
        else:
            current += part
    pieces.append(current.rstrip())
    return pieces


def split_top(text: str, separator: str) -> list[str]:
    """`text` split at each `separator` outside parentheses and brackets."""
    parts, depth, current = [], 0, ""
    for character in text:
        if character in "([":
            depth += 1
        elif character in ")]":
            depth -= 1
        if character == separator and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += character
    parts.append(current)
    return parts


def statements(line: str) -> list[str]:
    """A top-level declaration line as one statement a line, a multi-name constant as one constant a name."""
    if line[:1].isspace() or "{" in line or not re.match(r"(?:precision|uniform|const)\b", line):
        return [line]
    code, _, note = line.partition("//")
    pieces = [piece.strip() for piece in split_top(code, ";") if piece.strip()]
    if len(pieces) == 1 and not code.lstrip().startswith("const"):
        return [line]
    lines = []
    for piece in pieces:
        constant = re.fullmatch(r"const\s+((?:(?:highp|mediump|lowp)\s+)?\w+)\s+(.+)", piece, re.S)
        names = split_top(constant[2], ",") if constant else [piece]
        if constant and len(names) > 1 and all("=" in name for name in names):
            lines.extend(f"const {constant[1]} {name.strip()};" for name in names)
        else:
            lines.append(piece + ";")
    if len(lines) == 1:
        return [line]
    if note:
        lines[-1] += " //" + note
    return lines


def main_span(body: list[str], start: int) -> tuple[int, int]:
    """The lines from `main`'s signature to its closing brace."""
    depth, opened = 0, False
    for index in range(start, len(body)):
        code = body[index].split("//")[0]
        depth += code.count("{") - code.count("}")
        opened = opened or "{" in code
        if opened and depth <= 0:
            return start, index
    raise ValueError("main has no closing brace")


def adapt(text: str, upstream: str, title: str, commit: str) -> str:
    """One upstream study as a Shadertoy-style `mainImage` shader, with its header.

    Raises:
        ValueError: The study does not have the shape the adaptation reads: one
            `out vec4`, one `main`, and uniforms it can stand in for.
    """
    controls: list[str] = []
    body: list[str] = []
    output = None
    for line in (single for whole in text.split("\n") for single in statements(whole)):
        if DROPPED.match(line):
            continue
        uniform = UNIFORM.match(line)
        if uniform:
            kind, names, note = uniform[1], uniform[2], uniform[3]
            for name in names.split(","):
                if name.strip() in ("uResolution", "uTime"):
                    continue
                controls.append(control(kind, name, note))
            continue
        declared = OUTPUT.match(line)
        if declared:
            if output is not None:
                raise ValueError("more than one out vec4")
            output = declared[1]
            continue
        body.extend(wrapped(line))
    if output is None:
        raise ValueError("no out vec4 declaration")
    mains = [index for index, line in enumerate(body) if MAIN.match(line)]
    if len(mains) != 1:
        raise ValueError(f"{len(mains)} main functions")
    first, last = main_span(body, mains[0])
    outside = "\n".join(body[:first] + body[last + 1:])
    if re.search(rf"\b{output}\b", re.sub(r"//.*", "", outside)):
        body[mains[0]] = MAIN.sub(r"\1void studyMain()", body[mains[0]])
        body.insert(0, f"vec4 {output};")
        body += ["", f"void mainImage(out vec4 studyColor, in vec2 studyFragCoord) {{ studyMain(); studyColor = {output}; }}"]
        entry = "main is studyMain, which mainImage calls. The math is upstream's. The hero frame is at iTime = 1.2."
    else:
        body[mains[0]] = MAIN.sub(rf"\1void mainImage(out vec4 {output}, in vec2 studyFragCoord)", body[mains[0]])
        entry = "main is mainImage. The math is upstream's. The hero frame is at iTime = 1.2."
    while body and not body[0].strip():
        body.pop(0)
    header = [
        f"// {title}",
        f"// From {REPOSITORY} at commit {commit}, {upstream}",
        f"// MIT License, {COPYRIGHT}: studies/LICENSE, studies/THIRD_PARTY_NOTICES.md, studies/CREDITS.md.",
        "// Adapted to Shadertoy's mainImage by studies/adapt.py: uniforms are the constants below, and",
        f"// {entry}",
        "#define uResolution iResolution.xy",
        "#define uTime iTime",
        *[line for line in controls if line.startswith("#define")],
        "",
        "// Study controls: upstream's uniforms, at the value each has when it is not set",
        *[line for line in controls if not line.startswith("#define")],
        "",
    ]
    return "\n".join(header + body).rstrip() + "\n"


def linked(text: str, upstream_url: str, local: dict[str, str]) -> str:
    """Markdown with upstream's relative links pointed at the studies kept here, or else at upstream at its commit.

    `local` maps an upstream path (`<collection>/lib/<file>`) to the path of
    its adapted study in this folder. Links to a heading (`#...`), to the
    notices beside this file, and to the web are left as they are.
    """
    def target(found: re.Match[str]) -> str:
        path, anchor = found[2], found[3] or ""
        if path in ("THIRD_PARTY_NOTICES.md", "LICENSE"):
            return found[0]
        if path in local and not anchor:
            return f"{found[1]}({local[path]})"
        return f"{found[1]}({upstream_url}/{path}{anchor})"

    return re.sub(r"(\]\s?)\((?!https?://|#|mailto:)([^)#\s]+)(#[^)\s]*)?\)", target, text)


def blocks(text: str) -> list[str]:
    """credit.md cut where a heading or a top-level linked list item starts: each study's record is one block."""
    cut: list[list[str]] = [[]]
    for line in text.split("\n"):
        if line.startswith("#") or line.startswith("- ["):
            cut.append([])
        cut[-1].append(line)
    return ["\n".join(lines) for lines in cut if lines]


def recorded(block: str) -> tuple[str, str] | None:
    """What a credit.md block records: ("study", upstream lib path) or ("source", supporting file), else nothing."""
    study = re.search(r"^- \*\*Study\*\* \[[^\]]*\]\(([^)]+\.glsl)\)", block, re.M) or re.match(r"- \[[^\]]*\]\(([^)]+/lib/[^)]+\.glsl)\)", block)
    if study:
        return "study", study[1]
    source = re.search(r"^- \*\*GLSL source\*\* \[[^\]]*\]\(([^)]+\.glsl)\)", block, re.M)
    return ("source", source[1]) if source else None


def credits(upstream: Path, commit: str, kept: dict[str, str], every: set[str]) -> str:
    """Upstream's credit.md trimmed to the studies kept here, every attribution of those kept whole.

    `kept` maps each kept study's upstream path to its title, and `every`
    holds every upstream study's title in lower case. A study's own
    record is kept when the study is; the shared sections (adapted code,
    methods, notices) are kept whole; a supporting file's record is kept when
    it is a common layer (`lib/00_*.glsl`) of a collection with a study kept,
    or the wind model some studies inline. A heading left with nothing under
    it goes, and so does a further-reading row about a study not kept.
    """
    local = {lib_path(path): destination(path) for path in kept}
    texts = [(upstream / path).read_text() for path in kept]
    url = f"https://github.com/{REPOSITORY}/blob/{commit}"
    titles = {title.lower() for title in kept.values()}
    out: list[str] = []
    for block in blocks((upstream / "credit.md").read_text()):
        what = recorded(block)
        if what and what[0] == "study" and what[1] not in local:
            continue
        if what and what[0] == "source" and not (what[1] == "common/wind.glsl" or included(upstream / what[1], texts)):
            continue
        out.append("\n".join(row for row in block.split("\n") if not names_other_study(row, titles, every)))
    note = (f"<!-- Trimmed from {url}/credit.md to the studies kept in this folder by adapt.py. Links to a study kept here\n"
            "     point at its adapted file; other relative links point at upstream at that commit. -->\n\n")
    return note + linked("\n".join(without_empty_headings(out)).rstrip() + "\n", url, local)


def included(layer: Path, texts: list[str]) -> bool:
    """Whether a shared layer (`lib/00_*.glsl`) is part of a kept study: its first function's first line is in one."""
    if not re.fullmatch(r"00_\w+\.glsl", layer.name) or not layer.is_file():
        return False
    first = re.search(r"^\w+\s+\w+\s*\([^)]*\)\s*\{?.*$", layer.read_text(), re.M)
    return bool(first) and any(first[0] in text for text in texts)


def names_other_study(row: str, kept: set[str], every: set[str]) -> bool:
    """Whether a table row is about one study, by its title in the first cell, that is not kept here."""
    if not row.startswith("| "):
        return False
    first = row.split("|")[1].strip().lower()
    return first in every and first not in kept


def without_empty_headings(parts: list[str]) -> list[str]:
    """The blocks less each heading with no text under it before the next heading of its level or higher."""
    def level(part: str) -> int:
        found = re.match(r"(#+) ", part)
        return len(found[1]) if found else 0

    def has_text(part: str) -> bool:
        return bool(part.split("\n", 1)[1].strip()) if level(part) and "\n" in part else (not level(part) and bool(part.strip()))

    kept: list[str] = []
    for index, part in enumerate(parts):
        mine = level(part)
        if mine and not has_text(part):
            under = []
            for other in parts[index + 1:]:
                if level(other) and level(other) <= mine:
                    break
                under.append(other)
            if not any(has_text(other) for other in under):
                continue
        kept.append(part)
    return kept


def notices(upstream: Path, commit: str) -> str:
    """Upstream's THIRD_PARTY_NOTICES.md whole, its relative links pointed at upstream at the commit."""
    url = f"https://github.com/{REPOSITORY}/blob/{commit}"
    text = (upstream / "THIRD_PARTY_NOTICES.md").read_text()
    note = (f"<!-- {url}/THIRD_PARTY_NOTICES.md, complete; relative links point at upstream at that commit, and a line\n"
            "     over 2,000 characters is broken at its separators, which the agent's file reader would cut. -->\n\n")
    lines = [line.replace(" · ", " ·\n") if len(line) > 2000 else line for line in linked(text, url, {}).split("\n")]
    return note + "\n".join(lines)


def lib_path(path: str) -> str:
    """The `lib/` path upstream's credits name a study by: an `animated/` edition shares its `lib/` record."""
    collection, _, name = path.split("/")
    return f"{collection}/lib/{name}"


def studies(upstream: Path) -> list[tuple[str, str]]:
    """Every study the upstream README links, as (title, path), in its order."""
    readme = (upstream / "README.md").read_text()
    return re.findall(r"\[!\[([^\]]*)\]\([^)]*\)\]\(([^)]+\.glsl)\)", readme)


def destination(path: str) -> str:
    """Where a study is kept here: `<collection>/<file>`, its `lib/` or `animated/` folder dropped."""
    collection, _, name = path.split("/")
    return f"{collection}/{name}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("upstream", type=Path, help="a clone of gokayfem/glsl-studies")
    parser.add_argument("--out", type=Path, default=HERE, help="the folder the studies are kept in (this one)")
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--all", action="store_true", help="adapt every study not excluded, as for a first verification")
    chosen.add_argument("--only", nargs="+", default=None, metavar="PATH", help="upstream paths to adapt and keep")
    arguments = parser.parse_args()
    upstream, out = arguments.upstream, arguments.out
    commit = subprocess.run(["git", "-C", str(upstream), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    listed = studies(upstream)
    if arguments.all:
        wanted = {path for _, path in listed if path not in EXCLUDED}
    else:
        wanted = {path for _, path in listed if (out / destination(path)).is_file()} | set(arguments.only or ())
    refused = sorted(wanted & set(EXCLUDED))
    if refused:
        print(f"excluded, not adapted: {', '.join(refused)}", file=sys.stderr)
    failed = 0
    kept: dict[str, str] = {}
    for title, path in listed:
        if path not in wanted or path in EXCLUDED:
            continue
        try:
            adapted = adapt((upstream / path).read_text(), path, title, commit)
        except ValueError as reason:
            print(f"{path}: {reason}", file=sys.stderr)
            failed += 1
            continue
        target = out / destination(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(adapted)
        kept[path] = title
    (out / "LICENSE").write_text((upstream / "LICENSE").read_text())
    (out / "THIRD_PARTY_NOTICES.md").write_text(notices(upstream, commit))
    (out / "CREDITS.md").write_text(credits(upstream, commit, kept, {title.lower() for title, _ in listed}))
    print(f"{len(kept)} studies kept at {commit}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
