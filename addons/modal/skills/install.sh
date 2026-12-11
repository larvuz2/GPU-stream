#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Gives the agent's workspace image the skills Moody takes from Anthropic's
# repository (moody/skills-upstream) and what their recipes call, one step per
# layer, each run once as the image is built (sandbox.py, `with_skills`):
#
#     install.sh packages
#     install.sh node DIR
#     install.sh files ROOT LOCK CHECKER
#     install.sh verify ROOT DIR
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
#   react-icons, sharp, pdf-lib, and pnpm, which web-artifacts-builder's
#   scripts run. DIR is on `NODE_PATH`, so a script in a project's folder
#   finds them by `require` with nothing installed beside it, and `pnpm` is
#   linked into /usr/local/bin. The image tells pnpm that a package's skipped
#   install script is a warning, not a failure (`with_skills`): it still runs
#   none, and Parcel's and SWC's prebuilt binaries need none. Node.js itself is HyperFrames' pin, installed
#   by its own step (hyperframes/install.sh node). The lock overrides
#   pptxgenjs's image-size to the release that fixes its parsers' advisories:
#   pptxgenjs declares it and never loads it.
# - `files`: ROOT is the copy of moody/skills-upstream/anthropic the image was
#   given, LOCK its lock.json, and CHECKER moody/control/upstream_skills.py.
#   Every file is made the image's, read-only, executable where the lock says
#   upstream's is, and then CHECKER's own check fails the build unless ROOT
#   holds exactly the files the lock records, byte for byte. A script that
#   would write beside itself cannot, so the overlays send every output to
#   the project's folder.
# - `verify`: fails the build unless every program answers, LibreOffice
#   converts a document to PDF with ROOT's own wrapper (scripts/office/soffice.py),
#   pdftoppm draws that PDF, and Node finds every package of DIR by `require`
#   from outside it.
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
    commit="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["commit"])' "${lock}")"
    record "skills from github.com/anthropics/skills at ${commit} (Apache-2.0), checked against lock.json (sha256 $(sha256sum "${lock}" | cut -d ' ' -f 1)), read-only in ${root}"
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
      for (const name of ["pptxgenjs", "docx", "react", "react-dom/server", "react-icons/fa", "sharp", "pdf-lib"]) require(name);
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
  *)
    sed -n '/^#     install.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
