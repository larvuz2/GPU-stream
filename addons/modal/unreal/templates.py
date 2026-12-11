# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The game templates a new Unreal project starts from: the registry, their assembly from Epic's, and the store built ahead.

**The registry.** `templates.json` beside this file is the one list of them,
which the machine's command (`selkies-modal-unreal-tool new`), the control
plane, and the studio all read: each has an `id` that never changes, a `name`
and a `line` in Moody's words, the engine template it comes from (`template`,
a folder of `/opt/unreal/Templates`), the variant of it (`variant`, by the
name the template's `Config/TemplateDefs.ini` gives it, or null), whether it
is the default, and the `words` that suggest it.

**Assembly** (`assemble`) does what the editor's New Project wizard does to
the files, without its window: the template's folder is copied without what
its `TemplateDefs.ini` ignores (`FoldersToIgnore`, `FilesToIgnore`), with the
template's name replaced by the project's in its config files and in their
names (`ReplacementsInFiles`, `FilenameReplacements`; a Blueprint template has
no source to rename), a `ProjectID` of its own, and the `.uproject` saved under
the project's name for this engine. Then each shared content pack it lists
(`SharedContentPacks`, at its first detail level), and those of the variant
chosen, is added the way the wizard's feature-pack step adds one: the files
its `FeaturePack/manifest.json` names under `AdditionalFiles` are copied into
`Content/<DestinationFilesFolder>/`, and a World Partition level's actors and
objects (`__ExternalActors__`, `__ExternalObjects__`) into
`Content/__ExternalActors__/<DestinationFilesFolder>/` and its sibling, which
is where Unreal looks for the actors of a level at
`/Game/<DestinationFilesFolder>/<Level>`. A variant's project opens and plays
on the variant's own level (the pack's top-level `.umap`), set as the
editor's startup map and the game's default map, since that level and its
game mode are what the person chose; the template's own level stays in the
project.

**The store** (`STORE`, built by `templates-store.sh`): each template
assembled once, opened once in the editor so that what it compiles (its
shaders, its textures, its meshes) is in the store's derived data cache, and
kept with that cache under a folder named for the engine it was built with
(`engine_key`: version and changelist), so a newer engine never reads another
engine's caches and falls back to assembling until the store is built for it.
A project is taken from the store by copying its folder (`from_store`), with
the store's project name replaced by the new one as assembly does; the cache
is read in place by the editor (`open.sh` adds the store's cache as a
read-only shared layer of its derived data cache).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = Path(os.environ.get("SELKIES_MODAL_UNREAL_TEMPLATES_REGISTRY", str(HERE / "templates.json")))
ENGINE = Path(os.environ.get("SELKIES_MODAL_UNREAL_ROOT", "/opt/unreal"))
# The store of pre-built templates, the root that holds one folder per engine (`engine_key`)
STORE = Path(os.environ.get("SELKIES_MODAL_UNREAL_TEMPLATE_STORE", "/opt/unreal-templates"))
# The name every project of the store is built under, replaced by the person's as it is copied
STORE_NAME = "MoodyTemplate"
# A project name Unreal's New Project wizard accepts: a letter first, then letters, digits, and underscores, 20 at most
PROJECT_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,19}")
# The files of a project whose text names the project, which the wizard rewrites (`ReplacementsInFiles`)
REPLACED_SUFFIXES = (".ini", ".cpp", ".h", ".cs")
# What Unreal's `.gitignore` for a project leaves out, and what Git LFS stores, as the Unreal skill writes them
GITIGNORE = "Binaries/\nDerivedDataCache/\nIntermediate/\nSaved/\n"
GITATTRIBUTES = "*.uasset filter=lfs diff=lfs merge=lfs -text\n*.umap filter=lfs diff=lfs merge=lfs -text\n"


class Refused(Exception):
    """A template or a project that cannot be made, with why in a plain sentence."""


@dataclass(frozen=True)
class Template:
    """One entry of the registry (`templates.json`)."""

    id: str
    name: str
    line: str
    template: str
    variant: str | None
    default: bool
    words: tuple[str, ...]


def registry(path: Path = REGISTRY) -> list[Template]:
    """Every template of the registry, in its order.

    Raises:
        Refused: the file is missing or not a list of templates, or no template, or more than one, is the default.
    """
    try:
        entries = json.loads(path.read_text())
        found = [
            Template(
                id=entry["id"], name=entry["name"], line=entry["line"], template=entry["template"],
                variant=entry.get("variant"), default=bool(entry.get("default")), words=tuple(entry.get("words", ())),
            )
            for entry in entries
        ]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"The list of templates ({path}) could not be read: {error}") from None
    if sum(template.default for template in found) != 1:
        raise Refused(f"The list of templates ({path}) has to name exactly one default.")
    return found


def find(template_id: str, path: Path = REGISTRY) -> Template:
    """The registry's template of that id.

    Raises:
        Refused: no template has that id; the sentence names those that do.
    """
    templates = registry(path)
    for template in templates:
        if template.id == template_id:
            return template
    raise Refused(f"There is no template {template_id!r}; the templates are {', '.join(t.id for t in templates)}.")


def name_refusal(name: str) -> str | None:
    """Why `name` cannot be a new project's name, or None where it can.

    The name is the project's folder and its `.uproject`, so it is held to
    what the editor's wizard accepts, which also keeps it a single plain folder
    name: no separators, no dots, no spaces.
    """
    if PROJECT_NAME.fullmatch(name):
        return None
    if not name:
        return "A project needs a name."
    if len(name) > 20:
        return f"{name!r} is longer than the 20 characters Unreal allows a project's name."
    return f"{name!r} is not a project name Unreal accepts: a letter first, then only letters, digits, and underscores."


def engine_key(engine: Path = ENGINE) -> str:
    """The engine's version and changelist, such as `5.9.0-61469031`, which names its folder of the store.

    Raises:
        Refused: the engine has no readable `Build.version`, so it is not installed.
    """
    try:
        build = json.loads((engine / "Engine" / "Build" / "Build.version").read_text())
        return f"{build['MajorVersion']}.{build['MinorVersion']}.{build['PatchVersion']}-{build['Changelist']}"
    except (OSError, ValueError, KeyError) as error:
        raise Refused(f"The Unreal Editor is not installed in this machine ({error}).") from None


def engine_association(engine: Path = ENGINE) -> str:
    """What a `.uproject` saved by this engine names it: its major and minor version, such as `5.9`."""
    return ".".join(engine_key(engine).split(".")[:2])


def template_defs(text: str) -> dict:
    """What assembly reads of a `TemplateDefs.ini`: the folders and files it ignores, its packs, and its variants' packs.

    Returns `folders_to_ignore` and `files_to_ignore` (lists), `packs` (a list
    of (mount, detail level)), and `variants` (each variant's name to its list
    of packs).
    """
    found: dict = {"folders_to_ignore": [], "files_to_ignore": [], "packs": [], "variants": {}}
    for raw in text.splitlines():
        line = raw.strip().lstrip("﻿")
        key, _, value = line.partition("=")
        if key == "FoldersToIgnore":
            found["folders_to_ignore"].append(value.strip().strip('"'))
        elif key == "FilesToIgnore":
            found["files_to_ignore"].append(value.strip().strip('"'))
        elif key == "SharedContentPacks":
            found["packs"] += packs_of(value)
        elif key == "Variants":
            name = re.match(r'\(Name="([^"]+)"', value)
            # The variant's packs follow its localized texts, which may hold parentheses of their own
            listed = value.rfind("SharedContentPacks=")
            if name and listed >= 0:
                found["variants"].setdefault(name.group(1), packs_of(value[listed + len("SharedContentPacks="):]))
    return found


def packs_of(value: str) -> list[tuple[str, str]]:
    """The (mount, detail level) of each pack in one `SharedContentPacks` value, a pack or a list of them."""
    packs = []
    for group in re.finditer(r'\((?:[^()]|\([^()]*\))*?MountName="([^"]+)"(?:[^()]|\([^()]*\))*?\)', value):
        levels = re.search(r'DetailLevels=\(\s*"?([A-Za-z]+)', group.group(0))
        packs.append((group.group(1), levels.group(1) if levels else "Standard"))
    return packs


def pack_files(engine: Path, mount: str, level: str) -> list[tuple[Path, Path]]:
    """The (source folder, folder under the project's `Content`) pairs a shared content pack adds.

    Raises:
        Refused: the pack, or its manifest, is not in the engine.
    """
    pack = engine / "Templates" / "TemplateResources" / level / mount
    try:
        manifest = json.loads((pack / "FeaturePack" / "manifest.json").read_text(encoding="utf-8-sig"))
        additional = manifest["AdditionalFiles"]
        destination = additional["DestinationFilesFolder"]
        listed = additional["AdditionalFilesList"]
    except (OSError, ValueError, KeyError) as error:
        raise Refused(f"The engine's content pack {level}/{mount} could not be read ({error}).") from None
    pairs = []
    for entry in listed:
        source = engine / entry.rsplit("/", 1)[0]
        if not source.is_dir():
            continue
        top = source.name
        target = Path(top) / destination if top in ("__ExternalActors__", "__ExternalObjects__") else Path(destination)
        pairs.append((source, target))
    return pairs


def replace_names(text: str, old: str, new: str) -> str:
    """`text` with a project's name replaced as the wizard does it: upper case, lower case, then any case."""
    text = text.replace(old.upper(), new.upper()).replace(old.lower(), new.lower())
    return re.sub(re.escape(old), new.replace("\\", "\\\\"), text, flags=re.IGNORECASE)


def renamed(folder: Path, old: str, new: str) -> None:
    """Replace one project name by another in the config and source files of `folder`, and in their names."""
    for path in sorted(folder.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        if path.is_file() and path.suffix.lower() in REPLACED_SUFFIXES:
            text = path.read_text(encoding="utf-8-sig", errors="surrogateescape")
            changed = replace_names(text, old, new)
            if changed != text:
                path.write_text(changed, encoding="utf-8", errors="surrogateescape")
        if old.lower() in path.name.lower() and path.suffix.lower() in REPLACED_SUFFIXES:
            path.rename(path.with_name(replace_names(path.name, old, new)))


def writable(folder: Path) -> None:
    """Make a copied project the session user's to change: the engine's templates and the image's store are read only."""
    folder.chmod(0o755)
    for path in folder.rglob("*"):
        if not path.is_symlink():
            path.chmod(0o755 if path.is_dir() else 0o644)


def new_project_id(folder: Path) -> None:
    """Give the project a `ProjectID` of its own in `Config/DefaultGame.ini`, as the wizard does."""
    game = folder / "Config" / "DefaultGame.ini"
    if not game.exists():
        return
    parts = ",".join(f"{letter}={int.from_bytes(secrets.token_bytes(4), 'little', signed=True)}" for letter in "ABCD")
    text = game.read_text(encoding="utf-8-sig")
    text, count = re.subn(r"(?m)^ProjectID=\(.*\)$", f"ProjectID=({parts})", text)
    if not count:
        text = text.rstrip("\n") + f"\n\n[/Script/EngineSettings.GeneralProjectSettings]\nProjectID=({parts})\n"
    game.write_text(text, encoding="utf-8")


def set_maps(folder: Path, level: str) -> None:
    """Make `level` (a package such as `/Game/Variant_Platforming/Lvl_Platforming`) the editor's startup map and the game's default map."""
    engine_ini = folder / "Config" / "DefaultEngine.ini"
    text = engine_ini.read_text(encoding="utf-8-sig") if engine_ini.exists() else ""
    reference = f"{level}.{level.rsplit('/', 1)[-1]}"
    for key in ("EditorStartupMap", "GameDefaultMap"):
        text, count = re.subn(rf"(?m)^{key}=.*$", f"{key}={reference}", text)
        if not count:
            section = "[/Script/EngineSettings.GameMapsSettings]"
            text = text.replace(section, f"{section}\n{key}={reference}", 1) if section in text else f"{text}\n{section}\n{key}={reference}\n"
    engine_ini.write_text(text, encoding="utf-8")


def write_uproject(source: Path, target: Path, engine: Path) -> None:
    """Write the template's `.uproject` as the project's, naming this engine."""
    descriptor = json.loads(source.read_text(encoding="utf-8-sig"))
    descriptor["EngineAssociation"] = engine_association(engine)
    target.write_text(json.dumps(descriptor, indent="\t") + "\n", encoding="utf-8")


def assemble(template: Template, folder: Path, engine: Path = ENGINE) -> Path:
    """Make a new project at `folder` from Epic's template and its variant, as the New Project wizard does; returns its `.uproject`.

    `folder`'s name is the project's name; it must not exist yet.

    Raises:
        Refused: the engine has no such template or variant, or a pack it names.
    """
    name = folder.name
    source = engine / "Templates" / template.template
    defs_file = source / "Config" / "TemplateDefs.ini"
    if not defs_file.is_file():
        raise Refused(f"The engine has no template {template.template}; is the Unreal Editor installed in this machine?")
    defs = template_defs(defs_file.read_text(encoding="utf-8-sig"))
    packs = list(defs["packs"])
    if template.variant is not None:
        if template.variant not in defs["variants"]:
            raise Refused(f"{template.template} has no variant {template.variant}; it has {', '.join(defs['variants']) or 'none'}.")
        packs += [pack for pack in defs["variants"][template.variant] if pack not in packs]
    ignored_folders = set(defs["folders_to_ignore"])
    ignored_files = {entry.replace("%TEMPLATENAME%", template.template) for entry in defs["files_to_ignore"]}

    def ignore(directory: str, names: list[str]) -> set[str]:
        relative = Path(directory).relative_to(source)
        skipped = set()
        for entry in names:
            path = (relative / entry).as_posix()
            if (relative == Path(".") and entry in ignored_folders) or path in ignored_files:
                skipped.add(entry)
        return skipped

    shutil.copytree(source, folder, ignore=ignore)
    level = None
    for mount, detail in packs:
        for pack_source, target in pack_files(engine, mount, detail):
            shutil.copytree(pack_source, folder / "Content" / target, dirs_exist_ok=True)
    if template.variant is not None:
        mount, detail = next(pack for pack in defs["variants"][template.variant] if pack[0].startswith("Variant_"))
        maps = sorted((engine / "Templates" / "TemplateResources" / detail / mount / "Content").glob("*.umap"))
        if maps:
            level = f"/Game/{pack_files(engine, mount, detail)[0][1].as_posix()}/{maps[0].stem}"
    writable(folder)
    renamed(folder, template.template, name)
    new_project_id(folder)
    if level is not None:
        set_maps(folder, level)
    project = folder / f"{name}.uproject"
    write_uproject(source / f"{template.template}.uproject", project, engine)
    return project


def stored(template: Template, store: Path = STORE, engine: Path = ENGINE) -> Path | None:
    """The store's built project of `template` for this engine, its folder, or None where the store has none.

    A project counts as built once its folder holds `built.json`, which the
    store's build writes last, so a build that stopped halfway is not taken.
    """
    try:
        folder = store / engine_key(engine) / template.id / STORE_NAME
    except Refused:
        return None
    return folder if (folder / "built.json").is_file() and (folder / f"{STORE_NAME}.uproject").is_file() else None


def store_cache(store: Path = STORE, engine: Path = ENGINE) -> Path | None:
    """The store's derived data cache for this engine, which the editor reads as a shared layer, or None."""
    try:
        cache = store / engine_key(engine) / "DerivedDataCache"
    except Refused:
        return None
    return cache if cache.is_dir() else None


def from_store(built: Path, folder: Path) -> Path:
    """Copy a built project of the store to `folder`, named for its folder; returns its `.uproject`.

    The editor's own folders of the built project come along (`Intermediate`
    and its cached asset registry, `Saved`'s config, but not its logs), and its
    name is replaced as assembly does, with a `ProjectID` of its own.
    """
    name = folder.name

    def ignore(directory: str, names: list[str]) -> set[str]:
        relative = Path(directory).relative_to(built)
        skipped = {"built.json"} if relative == Path(".") else set()
        if relative == Path("Saved"):
            skipped |= {entry for entry in names if entry in ("Logs", "Crashes", "Autosaves")}
        return skipped & set(names)

    shutil.copytree(built, folder, ignore=ignore, symlinks=True)
    writable(folder)
    renamed(folder, STORE_NAME, name)
    new_project_id(folder)
    project = folder / f"{name}.uproject"
    (folder / f"{STORE_NAME}.uproject").rename(project)
    return project


def write_git_files(folder: Path) -> None:
    """Write Unreal's `.gitignore` and the `.gitattributes` that stores levels and assets with Git LFS."""
    (folder / ".gitignore").write_text(GITIGNORE)
    (folder / ".gitattributes").write_text(GITATTRIBUTES)
