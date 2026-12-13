#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Gives the agent's workspace image the skills Moody takes from other
# repositories (moody/skills-upstream) and what their recipes call, and the
# kit of Moody's own walkable-worlds skill, one step per layer, each run once
# as the image is built (sandbox.py: `with_skills`, `with_skills_proven` for
# `render`, and `with_world_kit` for the last two):
#
#     install.sh packages
#     install.sh node DIR
#     install.sh files ROOT LOCK CHECKER
#     install.sh verify ROOT DIR
#     install.sh render ROOT CHROME
#     install.sh kit MARKDOWN EXTRACTOR KIT
#     install.sh walk KIT CHROME
#
# The workspace runs the Cut Room's image (the catalog's `workspace` entry), so
# these layers are that image's, and what they install is listed with the rest
# of it in /opt/cutroom/provenance.txt (`cutroom versions`). The skills'
# Python packages are the studio's (studio/python.in, its "deliverables"
# section), which every image carries and whose own check imports them. What
# each step puts where:
#
# - `packages`, through `selkies-privileged-files run` as every package layer
#   on the base image is: LibreOffice's Writer, Calc, and Impress without
#   their windows (`soffice`, which the docx, pptx, and xlsx skills render
#   with and xlsx's recalc.py computes formulas with; MPL-2.0); Carlito and
#   Caladea, the faces metric-compatible with Calibri and Cambria, so a deck's
#   or document's text fits in the render as it fits in Office (SIL OFL 1.1,
#   Apache-2.0); qpdf (Apache-2.0); Tesseract with its English model, which the
#   pdf skill's OCR runs (Apache-2.0); and ImageMagick, which its form recipe
#   crops a page with (`magick`, the ImageMagick License). Poppler's
#   programs (`pdftoppm`, `pdftotext`, `pdfimages`; GPL-2.0-or-later, run as
#   programs of their own) are named too, though the base image already
#   carries them for its print filters. FFmpeg is the base image's alone.
#   Pandoc is left out on purpose: it is about 190 MB for reading a .docx as
#   text, which `markitdown` and the agent's `library_read` do, and the
#   overlays say so.
# - `node`: the Node.js packages the recipes `require` as preinstalled,
#   exactly as DIR's package-lock.json pins them (`npm ci`, every tarball
#   checked against its integrity hash): pptxgenjs, docx, react, react-dom,
#   react-icons, sharp, pdf-lib, pnpm, which web-artifacts-builder's
#   scripts run, and three and esbuild, which the walkable-worlds kit's
#   build bundles a page with. npm runs the packages' install scripts, among
#   them esbuild's, which checks that the binary of its platform's package
#   (an optional dependency the lock pins) runs. DIR is on `NODE_PATH`, so a
#   script in a project's folder finds them by `require` with nothing
#   installed beside it, and `pnpm` is
#   linked into /usr/local/bin. The image tells pnpm that a package's skipped
#   install script is a warning, not a failure (`with_skills`): it still runs
#   none, and Parcel's and SWC's prebuilt binaries need none. Node.js itself is HyperFrames' pin, installed
#   by its own step (hyperframes/install.sh node). The lock overrides
#   pptxgenjs's image-size to the release that fixes its parsers' advisories:
#   pptxgenjs declares it and never loads it.
# - `files`: ROOT is what the image was given of moody/skills-upstream, the
#   skills of every source in one folder by name, LOCK its lock.json, and
#   CHECKER moody/control/upstream_skills.py. Every file is made the image's,
#   read-only, executable where the lock says upstream's is, and then
#   CHECKER's own check fails the build unless ROOT holds exactly the files
#   the lock records, byte for byte. A script that would write beside itself
#   cannot, so the overlays send every output to the project's folder, and a
#   skill that works in its own folder is copied into the project first.
# - `verify`: fails the build unless every program answers, LibreOffice
#   converts a document to PDF with ROOT's own wrapper (scripts/office/soffice.py),
#   pdftoppm draws that PDF, and Node finds every package of DIR by `require`
#   from outside it.
# - `render`, in a layer above the studio's Python, whose Playwright the
#   shader-video-editing skill's host drives a browser with: fails the build
#   unless that host, run as its overlay tells the agent to run it (a copy of
#   the skill's studio, CHROME the image's Chrome for Testing), draws every
#   frame of a clip through an operator that keeps a state buffer, so through
#   WebGL2 and its float render targets on the browser's software rasterizer.
#   Both pins are others' (studio/python.lock, HyperFrames' Chrome), and a
#   move of either that breaks the renderer stops here.
# - `kit`: MARKDOWN is moody/skills/walkable-worlds/references/kit.md, the one
#   source of the kit's ten files, and EXTRACTOR the world_kit.py beside this
#   script, which writes them into KIT by the rule the agent writes them by
#   hand (the control plane's tests read the kit through the same file). KIT
#   is made the image's and read-only; a world starts as a copy of it in the
#   project's folder (`cp -r --no-preserve=mode`), which is the session
#   user's to change.
# - `walk`, in a layer above `kit` and the studio's Python, whose Playwright
#   the kit's browser check drives: fails the build unless the commands the
#   skill's starter.md gives work as the session's user in a scratch project.
#   The kit is copied and the copy is writable, the route test passes, the
#   build writes the page from DIR's packages on `NODE_PATH` with nothing
#   installed, and check.py plays that page in CHROME, the image's Chrome for
#   Testing, under the artifact frame's policy and ends `check ok`.
set -eu

PROVENANCE="/opt/cutroom/provenance.txt"

record() {
  mkdir -p "$(dirname "${PROVENANCE}")"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

# npm, pnpm, and LibreOffice each make a configuration or cache directory in the home as they run, and a build
# step runs as root, so in the session user's home they would leave `.config` root's, where nothing of the
# session could then write (studio/install.sh `verify` fails the build on it). They run with a home of their own.
scratch_home() {
  SCRATCH_HOME="$(mktemp -d)"
  export HOME="${SCRATCH_HOME}" XDG_CONFIG_HOME="${SCRATCH_HOME}/.config" XDG_CACHE_HOME="${SCRATCH_HOME}/.cache"
}

case "${1-}" in
  packages)
    apt-get update
    apt-get install --no-install-recommends -y \
      libreoffice-writer-nogui libreoffice-calc-nogui libreoffice-impress-nogui \
      fonts-crosextra-carlito fonts-crosextra-caladea \
      poppler-utils qpdf tesseract-ocr tesseract-ocr-eng imagemagick
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  node)
    dir="$2"
    scratch_home
    cache="$(mktemp -d)"
    (cd "${dir}" && npm ci --omit=dev --no-audit --no-fund --cache "${cache}")
    rm -rf "${cache}" "${SCRATCH_HOME}"
    ln -sf "${dir}/node_modules/pnpm/bin/pnpm.mjs" /usr/local/bin/pnpm
    record "skills' npm packages: npm ci of package-lock.json (sha256 $(sha256sum "${dir}/package-lock.json" | cut -d ' ' -f 1)), in ${dir}/node_modules"
    ;;
  files)
    root="$2"
    lock="$3"
    checker="$4"
    chown -R 0:0 "${root}"
    find "${root}" -type d -exec chmod 0555 {} +
    find "${root}" -type f -exec chmod 0444 {} +
    python3 - "${root}" "${lock}" << 'PY'
import json
import os
import sys
from pathlib import Path

root, lock = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
for name, skill in lock["skills"].items():
    for path in skill["executable"]:
        os.chmod(root / name / path, 0o555)
PY
    python3 "${checker}" --check --vendored "${root}" --lock "${lock}"
    sources="$(python3 - "${lock}" << 'PY'
import json
import sys

for source in json.load(open(sys.argv[1]))["sources"].values():
    print(source["repository"].removeprefix("https://"), source["commit"], source["license"])
PY
    )"
    printf '%s\n' "${sources}" | while read -r repository commit license; do
      record "skills from ${repository} at ${commit} (${license}), checked against lock.json (sha256 $(sha256sum "${lock}" | cut -d ' ' -f 1)), read-only in ${root}"
    done
    ;;
  verify)
    root="$2"
    dir="$3"
    scratch_home
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/tmp/skills-verify"
    for program in soffice pdftoppm pdftotext pdfimages qpdf tesseract magick node npm pnpm; do
      command -v "${program}" > /dev/null || {
        echo "skills: ${program} is not on PATH" >&2
        exit 1
      }
    done
    work="$(mktemp -d)"
    mkdir -p /tmp/skills-verify
    chmod 0777 "${work}" /tmp/skills-verify
    printf 'Moody workspace\n' > "${work}/check.txt"
    (cd "${work}" && ${as_user} python3 "${root}/docx/scripts/office/soffice.py" --headless --convert-to pdf check.txt > /dev/null)
    (cd "${work}" && ${as_user} pdftoppm -png -r 20 check.pdf page)
    [ -s "${work}/page-1.png" ] || {
      echo "skills: LibreOffice and pdftoppm did not draw a page" >&2
      exit 1
    }
    (cd "${work}" && ${as_user} env NODE_PATH="${dir}/node_modules" node -e '
      for (const name of ["pptxgenjs", "docx", "react", "react-dom/server", "react-icons/fa", "sharp", "pdf-lib", "three", "esbuild"]) require(name);
    ')
    rm -rf "${work}" /tmp/skills-verify
    record "LibreOffice: $(soffice --version | head -n 1); $(qpdf --version | head -n 1); $(tesseract --version 2>&1 | head -n 1); $(magick -version | head -n 1); pdftoppm $(pdftoppm -v 2>&1 | head -n 1 | cut -d ' ' -f 3)"
    record "node $(node --version), pnpm $(pnpm --version)"
    rm -rf "${SCRATCH_HOME}"
    for made in .config .cache .npm .local; do
      if [ -e "/home/ubuntu/${made}" ] && [ "$(stat -c %u "/home/ubuntu/${made}")" != "1000" ]; then
        echo "skills: /home/ubuntu/${made} is not the session user's" >&2
        exit 1
      fi
    done
    ;;
  render)
    root="$2"
    chrome="$3"
    frames=6
    work="$(mktemp -d)"
    mkdir -p /tmp/skills-verify
    chmod 0777 "${work}" /tmp/skills-verify
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/tmp/skills-verify"
    (cd "${work}" && ${as_user} cp -r --no-preserve=mode "${root}/shader-video-editing/assets/studio" shader-studio)
    (cd "${work}" && ${as_user} ffmpeg -v error -f lavfi -i "testsrc2=size=256x144:rate=24" -frames:v "${frames}" -pix_fmt yuv420p clip.mp4)
    (cd "${work}/shader-studio" && ${as_user} env CHROME="${chrome}" python3 tools/render.py shaders/soap-bubble.glsl -i ../clip.mp4 -o ../edit.mp4)
    drawn="$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of default=noprint_wrappers=1:nokey=1 "${work}/edit.mp4")"
    [ "${drawn}" = "${frames}" ] || {
      echo "skills: shader-video-editing's renderer drew ${drawn:-no} frames of ${frames}" >&2
      exit 1
    }
    rm -rf "${work}" /tmp/skills-verify
    record "shader-video-editing: its renderer draws on playwright $(python3 -c 'from importlib.metadata import version; print(version("playwright"))') and $("${chrome}" --version)"
    ;;
  kit)
    markdown="$2"
    extractor="$3"
    kit="$4"
    python3 "${extractor}" "${markdown}" "${kit}"
    chown -R 0:0 "${kit}"
    find "${kit}" -type d -exec chmod 0555 {} +
    find "${kit}" -type f -exec chmod 0444 {} +
    record "walkable-worlds kit: $(find "${kit}" -type f | wc -l) files from kit.md (sha256 $(sha256sum "${markdown}" | cut -d ' ' -f 1)), read-only in ${kit}"
    ;;
  walk)
    kit="$2"
    chrome="$3"
    work="$(mktemp -d)"
    mkdir -p /tmp/skills-verify
    chmod 0777 "${work}" /tmp/skills-verify
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/tmp/skills-verify CHROME=${chrome}"
    fail() {
      echo "skills: the walkable-worlds kit $1" >&2
      exit 1
    }
    (cd "${work}" && ${as_user} sh -c "mkdir -p worlds && cp -r --no-preserve=mode '${kit}' worlds/proof") || fail "could not be copied into a project"
    (cd "${work}" && ${as_user} sh -c 'touch worlds/proof/plan.mjs && [ -w worlds/proof/plan.mjs ]') || fail "copy is not the session user's to change"
    (cd "${work}" && ${as_user} node worlds/proof/route.test.mjs) || fail "example fails its route test"
    (cd "${work}" && ${as_user} node worlds/proof/build.cjs) || fail "example does not build with the image's packages"
    (cd "${work}" && ${as_user} python3 worlds/proof/check.py worlds/proof/dist/index.html previews/proof) || fail "example fails its browser check in ${chrome}"
    rm -rf "${work}" /tmp/skills-verify
    record "walkable-worlds kit: its example builds on three $(node -p 'require(require("path").join(require.resolve("three"), "../../package.json")).version') and esbuild $(node -p 'require("esbuild").version') and passes its check on playwright $(python3 -c 'from importlib.metadata import version; print(version("playwright"))') and $("${chrome}" --version)"
    ;;
  *)
    sed -n '/^#     install.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
