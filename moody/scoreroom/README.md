# The Score Room's program

The music program the Score Room frames: a pinned revision of the open-source project
[Ambient Town](https://github.com/kieranklaassen/ambient-town) (MIT), built as Moody's own. The
page around it is `moody/web/engines/scoreroom/index.html`; what the two say to each other is
`moody/web/src/engines/scoreroom/contract.ts`.

## Rebuild

Node 22 or later, git, and npm:

```bash
cd moody/scoreroom
node --experimental-strip-types build.ts [checkout] --pin
```

`checkout` is an optional clone of the project that has the pinned commit; without it the script
clones. The script writes `moody/web/engines/archives/scoreroom-web-<version>.zip` and, with
`--pin`, its SHA-256 into `moody/catalog.json`. The same source gives the same bytes, so without
`--pin` it says whether the build matches the catalog. `npm run engines` (in `moody/web`) then
unpacks the archive into `public/engines/scoreroom/app/`.

## Move the pin

Change `commit` in `upstream.json` and the version in the catalog, then rebuild. The build stops
where a patch no longer applies, a sentence in `overlay/said.ts` is no longer said, the overlay no
longer type-checks against the program, or a bundled package ships no license. Then open it under
the headers of `netlify.toml` and look: new features of the program that need an account, a server,
or the desktop app have to be taken off (`overlay/words.ts`, `overlay/moody.css`), and a new kind
of preference has to be listed in `overlay/isolate.ts` to outlast an opening.

Then write the lists that come from the program again, and measure what is made with it:

```bash
node --experimental-strip-types library.ts <checkout>
node --experimental-strip-types measure.ts <checkout> [file or id …] [--write] [--quick]
```

`checkout` is the program with its packages installed. `library.ts` writes what the program has of
its own, by purpose, and the devices the film sounds and chains use; `measure.ts` renders every film
sound with each of its settings at both ends, and every effect chain, and fails on silence,
clipping, clicks, a hit with no front, a riser that does not brighten, and two sounds that are
nearly the same. With `--write` the numbers go into the entries.

The sounds, chains, moods, and stage templates themselves are the page's, in
`moody/web/src/engines/scoreroom` (`sounds/`, `chains.json`, `moods.json`, `moods-film.json`,
`stages/`). The agent's guide to them is the `scoreroom` skill, whose tests hold every command and
mood it names to these files.

## The bank

What the program's own instruments cannot stand for, real brass, strings, choirs, pianos, metal, and
stone, comes as recordings: sounds of `moody-sound cinema` (`addons/modal/sound`), rendered once.
`bank/bank.toml` names them, and one command makes them where the sound libraries are installed
(`addons/modal/sound/install.sh`, whose archives `sound.lock` pins):

```bash
python3 moody/scoreroom/bank/build.py --pin
```

It writes `moody/web/engines/archives/scoreroom-bank-<version>.zip` (an MP3 for each sound, and
`NOTICES.txt`), its SHA-256 into `moody/catalog.json`, and what the page knows of them into
`moody/web/src/engines/scoreroom/sounds/bank.json`. `npm run engines` unpacks the archive into
`public/engines/scoreroom-bank/`, and the page loads a file when `sound.add` asks for its sound
(`bank.ts`). Raise `version` in `bank.toml` with every change, and remove the archive before it.

Every source is CC0, MIT, CC BY, or made here, so a finished piece with a bank sound may be given to
anybody and sold. `sound.list`, `sound.get`, and `sound.add` say where a piece has to show a credit.

## What is changed

`overlay/` is the program's page: its own entry, the module that publishes `window.scoreRoomApp`,
the isolation of each opening, files handed to the page instead of dialogs and downloads (an
export's with how the piece lies in it), Moody's colors, the name, and stand-ins for the MP3 writer
(left out, since its encoder is LGPL) and for the lists of commands. The patches are what an alias cannot reach:

| Patch | What it does |
| --- | --- |
| `export-formats.patch` | WAV is the only export format. |
| `export-note-of-failures.patch` | The note under a closed export panel speaks of failures alone. |
| `export-without-publish.patch` | The export panel has no Publish page. |
| `find-without-ask.patch` | Find offers no row that asks an agent. |
| `settings-credits.patch` | Settings, General links the credits. |
| `settings-without-agent.patch` | Settings has no Agent section. |

The credits (`app/LICENSES.html`) are collected by `notices.ts` from the packages that were bundled.

## Known limits

- A sound added from a file travels in the saved piece only once it is painted.
- The saved piece keeps the program's own file format (`.ambient`).
- Recording needs the frame around the program to allow the microphone.
