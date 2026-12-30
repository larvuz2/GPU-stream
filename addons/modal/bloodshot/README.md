# Bloodshot films

Videos written in code and rendered to an mp4 with sound, on [Bloodshot](https://github.com/anomalyco/bloodshot)
(MIT, Copyright (c) 2026 Anomaly), a film studio written in Blood: kinetic type, explainers, charts, illustration, and
path-traced 3D. Moody's agent uses it where the person asks for Bloodshot by name. It is apart from the `blood` skill,
whose scenes are live web pages.

## Who owns what

| Part | Where | Owns |
|---|---|---|
| The film | `bloodshot/NAME/` in the project | `main.blood`, its helpers, `assets/`, and what was rendered, in `out/` |
| The command | `moody_bloodshot.py`, run by `moody-bloodshot` | Templates, the working tree, the verifier, renders |
| The templates and guide | `templates/`, `GUIDE.md` | What a film starts from, and how one is written |
| The installer | `install.sh`, `bloodshot.lock`, `cc.sh` | What the image holds (`sandbox.py`, `with_bloodshot`) |

## What the image holds

`/opt/bloodshot/engine` is upstream's commit as it is, with the Blood 0.0.23 compiler and packages its own
`scripts/install-toolchain.sh` downloads and checks (the `blood` on PATH stays 0.0.26), `moody-cc`, `moody-commit`,
and `moody-catalog`, upstream's catalog search built once. `/opt/bloodshot/native` holds wgpu-native and FFmpeg 8,
named by path to the compiler and to a film and nowhere else. Engine and libraries are read-only, 299 MB and 216 MB,
beside the distribution's packages.

The base image's packages are never upgraded: its Mesa driver is shared with the desktop, and `util-linux` cannot be
upgraded under fakeroot. The headers of Cairo, Fontconfig, HarfBuzz, and ICU would upgrade it or ICU through their
dependencies, so their `-dev` packages are downloaded alone, unpacked into `native/include`, and linked to the image's
own libraries. The `packages` step fails, naming the packages, if apt would change anything already installed, which
is what a new base image would show first.
`with_bloodshot` first gives `/etc` back to the session's user, as the base keeps it: files copied under it on the
Cut Room's image leave it root's, and the libraries' `ldconfig` trigger then fails under fakeroot. The step relies on
the Cut Room's clang packages having brought `libc6-dev` in, as on the image below it.

## Shutter samples and path tracer samples

`render` takes two kinds of samples, which are apart:

- `--samples N` (1 to 16, or `auto`) is **shutter** samples, the moments inside a frame that make motion blur. It does
  nothing about noise. `check` and `render` turn to `auto` by themselves where a film has too few.
- `--spp N` is **path tracer** samples per pixel of a 3D film (`BLOODSHOT_SPP`): more is less noise and more time.
  `look` takes it too. It does nothing in a 2D film, or for motion blur.

## The pins, and moving them

`bloodshot.lock` names the upstream commit, the wgpu-native release, and the FFmpeg build, each download with its
SHA-256. To move the engine, write the new commit there; upstream's installer brings the compiler that commit pins.
Check that `scripts/install-toolchain.sh` still pins what it downloads, that `src/package.blood` names no file under
`src/examples` or `src/cli` beyond what `prepare_tree` stands in for, and that the flags `moody_bloodshot.py` passes
still exist. Then build the image: its proof makes, checks, and draft-renders a film, and
`test_bloodshot.py` does the same wherever the engine is installed (`MOODY_BLOODSHOT_ENGINE`).

## Where it runs

The command reads `MOODY_BLOODSHOT_ENGINE`, `MOODY_BLOODSHOT_NATIVE`, `MOODY_BLOODSHOT_TEMPLATES`,
`MOODY_BLOODSHOT_CACHE`, and `MOODY_BLOODSHOT_CC`, so it runs from a checkout of upstream as well as from the image.
Upstream compiles only films inside its own checkout, so each user's cache holds a copy of the engine with one film
in it at a time, under a lock, with the compiler's cache beside it (mode 700, emptied past 3 GB). A film's binary is
kept until one of its files changes.

## Measured

On 4 CPU cores with no GPU, other work running:

| What | Time |
|---|---|
| First compile of a film, empty cache | 58 to 72 s, a 310 MB cache |
| Another film after it, and an edited one | 38 to 46 s, 8 s |
| Checking a film already compiled | 0.4 s |
| A 2.5 s 2D film at 1920x1080, 60 fps, 8 shutter samples; its draft | 80 s (estimated 72 s); 3 s |
| 45 frames of a path-traced cup, draft (960x540), `--spp 4` | 5 min (estimated 5 min) |

No warm compile cache is shipped: copied into place it took the first compile of the same film from 68 s to 31 s and
of another to 38 to 46 s, for 308 MB on every machine, once a session.

A render runs in one process: eight path-traced frames took 11.9 s in one and 11.3 s as two halves side by side,
since one already uses the cores.
