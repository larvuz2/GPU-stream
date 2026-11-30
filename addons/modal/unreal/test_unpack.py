# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`unpack.sh` over stand-ins for Epic's Linux download: the editor lands at one path whatever the archive wraps it in."""

from __future__ import annotations

import stat
import subprocess
import zipfile
from pathlib import Path


UNPACK = Path(__file__).with_name("unpack.sh")


def archive(path: Path, files: dict[str, bytes]) -> Path:
    """A zip of `files` by their names, each executable, as Epic's Linux download keeps its binaries."""
    with zipfile.ZipFile(path, "w") as made:
        for name, data in files.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = (stat.S_IFREG | 0o755) << 16
            made.writestr(info, data)
    return path


def unpack(zip_path: Path, target: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["sh", str(UNPACK), str(zip_path), str(target)], capture_output=True, text=True, check=False)


def test_the_editor_lands_under_the_target_without_its_wrapping_folder_or_debug_symbols(tmp_path: Path) -> None:
    download = archive(tmp_path / "Linux_Unreal_Engine_5.9.0-preview-2.zip", {
        "Linux_Unreal_Engine_5.9.0/Engine/Binaries/Linux/UnrealEditor": b"editor",
        "Linux_Unreal_Engine_5.9.0/Engine/Binaries/Linux/UnrealEditor.debug": b"symbols",
        "Linux_Unreal_Engine_5.9.0/Engine/Binaries/Linux/libUnrealEditor-Core.so": b"library",
        "Linux_Unreal_Engine_5.9.0/Engine/Binaries/Linux/libUnrealEditor-Core.sym": b"symbols",
        "Linux_Unreal_Engine_5.9.0/Templates/TP_Blank/TP_Blank.uproject": b"{}",
    })
    target = tmp_path / "opt" / "unreal"
    target.mkdir(parents=True)
    (target / "old-editor").write_text("an older install")

    done = unpack(download, target)

    assert done.returncode == 0, done.stderr
    editor = target / "Engine/Binaries/Linux/UnrealEditor"
    assert editor.read_bytes() == b"editor" and editor.stat().st_mode & stat.S_IXUSR
    assert (target / "Templates/TP_Blank/TP_Blank.uproject").exists(), "the templates a new game starts from come along"
    assert not list(target.rglob("*.debug")) and not list(target.rglob("*.sym")), "debug symbols are left out"
    assert not (target / "old-editor").exists(), "an earlier install is replaced, not mixed in"
    assert (target / ".moody-editor").read_text().strip() == download.name
    assert not (tmp_path / "opt" / "unreal.unpacking").exists()


def test_an_archive_with_the_editor_at_its_top_unpacks_the_same(tmp_path: Path) -> None:
    target = tmp_path / "unreal"
    download = archive(tmp_path / "Linux_Unreal_Engine_5.9.0.zip", {"Engine/Binaries/Linux/UnrealEditor": b"editor"})
    assert unpack(download, target).returncode == 0
    assert (target / "Engine/Binaries/Linux/UnrealEditor").exists()


def test_an_archive_without_the_editor_fails_the_build_and_leaves_no_install(tmp_path: Path) -> None:
    target = tmp_path / "unreal"
    done = unpack(archive(tmp_path / "Linux_Unreal_Engine_5.9.0.zip", {"README.txt": b"not an engine"}), target)
    assert done.returncode != 0 and "has no Engine/Binaries/Linux/UnrealEditor" in done.stderr
    assert not target.exists()
