# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Each library: what it is, when to choose it, what its license asks, and how it meets a picture.

`LIBRARIES` is the text `moody-sound libraries` prints, for an agent that has
to choose. `PLUGINS` are the plug-ins that are offered by name, listed here
and not asked of the files, since a file that is asked starts every plug-in it
holds. `FREEPATS` says of each FreePats instrument what its own file does not.
"""

from __future__ import annotations

from dataclasses import dataclass

WORKSPACE, SOUNDCRAFT = "workspace", "SoundCraft"


@dataclass(frozen=True)
class Library:
    """One sound library, in the words an agent chooses by."""

    name: str
    title: str
    what: str
    when: str
    """When to take it, and when another is the better choice."""
    like: str
    """What a studio would buy in its place."""
    license: str
    """The program's or the recordings' license, and what it asks of finished music."""
    picture: str
    """Which of its parameters are good for a picture to drive, and what of its sound drives a picture well."""
    command: str
    where: tuple[str, ...] = (WORKSPACE, SOUNDCRAFT)


NOTHING = "Music made with it is yours: nothing to pay, say, or credit."

LIBRARIES = (
    Library(
        "surge", "Surge XT 1.4.2",
        "A hybrid synthesizer (wavetable, FM, string, and classic oscillators, two scenes, 2 filters, 12 LFOs, effects built in) with over 3,500 patches by 50 authors.",
        "The first choice for any synthetic sound: pads, basses, leads, evolving beds, risers, sequences. Search its patches before making one. OB-Xf is warmer and simpler, Dexed is glassier, and a real instrument is in `recorded`.",
        "Serum, Omnisphere, Pigments",
        f"Program GPL-3. {NOTHING} Its patches say no terms of their own, or CC0.",
        "Drive the macros, 0 to 1 and named for what they do in that patch (`M1` to `M8`; `plugin PATCH --params M` shows the names), or `A Filter 1 Cutoff` (200 to 6000 Hz by brightness or nearness), `A Width`, `A LFO 1 Rate` (by how fast a shot moves), `A Osc 1 Unison Detune`. Its slow pads move a picture by `level` and `bright`, not by hits.",
        'moody-sound play "Distant" "D3,A3,F4 8 mp" --automate "A Filter 1 Cutoff=0:300 6:4000" --out pad.wav',
    ),
    Library(
        "cardinal", "Cardinal 26.02",
        "A whole modular rack (the free VCV Rack as one plug-in) with over 1,300 modules, patches of ours, and some it comes with. It is played here by its patches, without a window.",
        "When the sound has to grow by itself: generative sequences, feedback, chaos, drones nobody could write. Not for a plain pad or bass, where Surge XT is quicker. A patch of your own is a `.vcv` file, which is JSON.",
        "VCV Rack Pro, Softube Modular, a wall of Eurorack",
        f"Program GPL-3 or later. {NOTHING} Most of its panels' pictures may not be used for money or changed, so they are not here, and no window shows it.",
        "`Parameter 1` to `Parameter 24` (0 to 10) reach a patch through its Host Parameters module, so one patch can take many lanes of a picture at once. Its random gates are good hits for a cut: write them down with `moody-sound map`.",
        'moody-sound play "chance bells" "C3 20" --out rack.wav',
        (WORKSPACE,),
    ),
    Library(
        "sfizz", "sfizz 2.0.0-rc1",
        "The sampler that plays SFZ: text files that say which recording sounds on which key, and how.",
        "For every recorded instrument here, and for one you write yourself over any recordings: an SFZ file is a page of text (`moody-sound instruments --pattern` prints one to start from). `play` uses it by itself for a `.sfz`.",
        "Kontakt, Decent Sampler",
        f"Program BSD-2. {NOTHING} What the recordings ask is said under `moody`, `recorded`, and `freepats`.",
        "An SFZ of ours opens with cc1: automate `cc1` from 0 to 127 by brightness, nearness, or tension. One of your own takes any controller the same way (`cutoff_cc74=4000`).",
        'moody-sound play ./mine.sfz "C4 1; 2 E4 1" --automate "cc1=0:0 4:127" --out mine.wav',
    ),
    Library(
        "moody", "Moody's own instruments",
        "Eighteen cinematic instruments written as SFZ over CC0 recordings: slow and swelling strings, tremolo tension, brass stabs and rises, big drums, metal impacts, gong swells, bowed metal, prepared and reversed piano, wine glasses, glass chimes, doors and mechanisms, a sub drone, and strings, choir, and piano frozen by PaulStretch.",
        "The first choice for a trailer, a title, or a scene that needs dread, size, or stillness. They are made to be layered: `sub-drone` under `frozen strings` under `tension tremolo`.",
        "Spitfire Albion, Heavyocity Damage, 8Dio, Soundiron",
        f"Recordings CC0, and the choir MIT. {NOTHING}",
        "cc1 opens each of them: give it a shot's brightness, a zoom, or a distance. Each key of `gong swells` and `reversed piano` says when its peak comes, so a note is placed that long before the cut. `big drum ensemble` and `metal impacts` are one clean hit each, which a flash, a shake, or a cut follows exactly.",
        'moody-sound play "gong swells" "F2 8 f; 8s D2 4" --out rise.wav',
    ),
    Library(
        "recorded", "VSCO 2 Community Edition, VCSL, and the score player's other recordings",
        "An orchestra, pianos, basses, guitars, and drum kits that were recorded: 46 instruments in several strengths, the same that `cutroom score` plays.",
        "When an instrument must sound like itself. Write a whole piece with `cutroom score`, which mixes too; take one of them here for a single line, a layer, or a part in SoundCraft.",
        "Spitfire BBC Symphony Orchestra, EastWest Hollywood",
        "Mostly CC0 (VSCO 2, VCSL). Salamander's piano (`concert grand`) is CC BY 3.0 and the MuldjordKit drums CC BY 4.0: a published piece with either credits them.",
        "Play strength is the lane: louder is another recording, not only more level. Their `level` and `onset` drive a picture well, a timpani or a pizzicato best.",
        'moody-sound play cellos "D2 4 p; 5 A2 4 f" --out cello.wav',
    ),
    Library(
        "freepats", "FreePats",
        "Eighteen instruments the recorded ones lack: a hang, singing glass, tubular bells, an emulated church organ, an ocarina, an honest upright and an old piano, hand percussion from around the world, an analog drum synthesizer's kit, and eight synthesizer pads.",
        "For small, near, and odd colors: `hang` and `singing glass` for wonder, `old piano` for memory, `church organ` for awe, `synthesizer percussion` for an 80s pulse. For a grand piano take `concert grand`, and for an orchestra `recorded`.",
        "Native Instruments Una Corda, Spitfire LABS, a drum machine pack",
        f"All eighteen CC0 by their own readme files. {NOTHING}",
        "The bells, the hang, and the percussion are hits with long tails: a ring or a ripple started on `onset` and faded with `level` fits them.",
        'moody-sound play hang "D4 1; 2 A4 1; 3 C5 2" --out hang.wav',
    ),
    Library(
        "stretch", "PaulStretch, and PaulXStretch 1.6.0",
        "Extreme slowing without echo or stutter: a second of anything becomes a minute of bed. `moody-sound stretch` is the algorithm itself; PaulXStretch is the same as a plug-in in SoundCraft, silent until a person gives it a sound in its window.",
        "For beds, drones, and frozen moments out of the scene's own sound, which then belongs to the scene. Over 4 times longer. To slow a voice or a beat a little and keep it crisp, this is the wrong tool.",
        "iZotope Iris, Zynaptiq, Soundtoys",
        f"PaulXStretch is GPL-3, and its algorithm is public domain. {NOTHING} The sound that is stretched keeps its own terms.",
        "Drive `times` by how slow a shot runs, so that a ramp to slow motion slows the sound with it, or `freeze` on a still. The result has no hits, so let `level` and `bright` move fog, blur, and light.",
        "moody-sound stretch door.wav bed.wav --times 20 --window 0.5",
    ),
    Library(
        "grain", "A granulator, and Granade 0.2.0",
        "A sound cut into thousands of grains and strewn again: clouds, shimmer, glitch, a voice that dissolves. `moody-sound grain` is ours; Granade is the plug-in in SoundCraft.",
        "When a sound should fall apart, gather, or turn into texture with its color kept. For stillness take `stretch`.",
        "Output Portal, Granulator, Omnisphere's granular mode",
        f"Granade's source is MIT, and the built plug-in AGPL-3 for the framework in it. {NOTHING}",
        "The most direct of them all: `density` by the number of particles, `spray` by how far they have spread, `pitch` by height, `spread` by width, `level` by light. A particle system and a cloud given the same lane read as one thing.",
        'moody-sound grain voice.wav dust.wav --grain 80ms --density 40 --automate "density=0:60 6:4"',
    ),
    Library(
        "obxf", "OB-Xf 1.1.2",
        "An analog polysynth in the manner of the Oberheim OB-X, with its own factory patches.",
        "For warm brass, big detuned chords, and everything that should feel like 1982. Each render differs a little, as its voices drift. For more than that one color take Surge XT.",
        "Arturia OB-Xa V, GForce OB-E",
        f"Program GPL-3. {NOTHING}",
        "`Filter Cutoff` by brightness, `Unison Detune` by instability, `Filter Resonance` by tension.",
        'moody-sound instruments brass --library obxf',
    ),
    Library(
        "dexed", "Dexed 1.1.1",
        "Six-operator FM, the Yamaha DX7 exactly, and it opens that synthesizer's own patch banks (`.syx`).",
        "For glass, bells, electric pianos, and hard digital basses. What is soft or analog belongs to OB-Xf or Surge XT.",
        "Arturia DX7 V, FM8",
        f"Program GPL-3. {NOTHING}",
        "`Cutoff`, and each operator's output level, which is its brightness: a glint of light can raise one.",
        'moody-sound plugin Dexed --params cutoff',
    ),
    Library(
        "shortcircuit", "Shortcircuit XT, built from a pinned commit",
        "A person's sampler: drag recordings onto its keys, stack, loop, and modulate them, in SoundCraft.",
        "When the person wants to build an instrument by hand and see it. An agent writes an SFZ file and takes sfizz, since this one's programs are only made in its window.",
        "Kontakt, Falcon",
        f"Source MIT, the built plug-in AGPL-3 for the libraries in it. {NOTHING}",
        "`P1 Macro 1` to `P16 Macro 16`, 0 to 1, go wherever its person points them.",
        "in SoundCraft: add an instrument track and choose Shortcircuit XT",
        (SOUNDCRAFT,),
    ),
    Library(
        "dragonfly", "Dragonfly Reverb 3.2.10",
        "Four reverbs: Hall (big and lush), Room, Plate (dense, for voices and drums), and Early Reflections (a place without a tail).",
        "For the space of anything. Hall with a decay of 4 to 8 s is the cinematic one. For a space that was measured, a person loads its impulse response into LSP's `Impulse Reverb Stereo` in SoundCraft.",
        "Valhalla VintageVerb, Lexicon PCM, FabFilter Pro-R",
        f"Program GPL-3. {NOTHING}",
        "`Late Level` and `Decay` by distance and by the size of the place, `Predelay` by how near the walls are, `High Cut` by air and fog. A cut from a hall to a room is heard as the cut.",
        'moody-sound plugin "Dragonfly Hall Reverb" dry.wav wet.wav --set "Late Level=45" "Decay=6" --tail 6',
    ),
    Library(
        "tape", "CHOW Tape Model 2.11.4",
        "A reel-to-reel tape machine, modeled from the physics of the tape: saturation, wow, flutter, and wear.",
        "For glue and weight on a mix (`Tape Drive` 0.4 to 0.6), or for memory, ruin, and dread with wow and flutter up. For clean loudness take LSP's limiter.",
        "UAD Studer A800, Softube Tape, RC-20",
        f"Program GPL-3. {NOTHING}",
        "`Wow Depth` and `Flutter Depth` by camera shake or film damage, `Loss` by blur, `Tape Drive` by heat.",
        'moody-sound plugin CHOWTapeModel mix.wav worn.wav --set "Tape Drive=0.6" "Wow Depth=0.3"',
    ),
    Library(
        "lsp", "LSP Plugins 1.2.27",
        "The mixing and mastering desk: limiter with true-peak oversampling, multiband compressor, parametric and graphic equalizers, clipper, autogain, gate, delay, and impulse reverb.",
        "For the last steps of a mix, and for surgery. SoundCraft lists all 194 of its variants, and here the stereo ones are offered.",
        "FabFilter Pro-L, Pro-MB, and Pro-Q, iZotope Ozone",
        f"Program LGPL-3 or later. {NOTHING}",
        "An equalizer's or a filter's frequency by nearness: a door that closes, a head under water. A limiter's work is steady and is best left alone: it makes up what it takes, so the peaks end at `Output gain`, or up to 1 dB over it on a hard hit after quiet. Bring a mix under full scale before it.",
        'moody-sound plugin "Limiter Stereo" mix.wav master.wav --set "Threshold=-4 dB" "Output gain=-2 dB" "Oversampling=True Peak/24 bit"',
    ),
    Library(
        "surge-effects", "Surge XT Effects 1.4.2",
        "Surge XT's own effects as one plug-in: delay, reverbs, ensemble, rotary speaker, frequency shifter, Airwindows, and more; `FX Type` chooses.",
        "For movement and color once the space and the level are right: a frequency shifter for dread, an ensemble for width.",
        "Soundtoys 5",
        f"Program GPL-3. {NOTHING}",
        "`Output Mix` and the rate or depth of whichever effect it is set to.",
        'moody-sound plugin "Surge XT Effects" --params',
    ),
)  # fmt: skip


@dataclass(frozen=True)
class Plugin:
    """A plug-in that is offered by name."""

    name: str
    library: str
    file: str
    shell: str = ""
    """Its name in the file, where that holds several."""
    instrument: bool = False


LSP = (
    "Limiter", "Multiband Limiter", "Clipper", "Multiband Clipper", "Compressor", "Multiband Compressor Stereo x8", "Dynamics Processor", "Expander", "Gate",
    "Autogain", "Parametric Equalizer x8", "Parametric Equalizer x16", "Parametric Equalizer x32", "Graphic Equalizer x16", "Graphic Equalizer x32",
    "Loudness Compensator", "Filter", "Surge Filter", "Impulse Reverb", "Artistic Delay", "Slapback Delay", "Chorus", "Flanger", "Phaser", "Beat Breather",
)  # fmt: skip

PLUGINS = (
    Plugin("Surge XT", "surge", "Surge XT.vst3", instrument=True),
    Plugin("Surge XT Effects", "surge-effects", "Surge XT Effects.vst3"),
    Plugin("Cardinal Synth", "cardinal", "CardinalSynth.vst3", instrument=True),
    Plugin("OB-Xf", "obxf", "OB-Xf.vst3", instrument=True),
    Plugin("Dexed", "dexed", "Dexed.vst3", instrument=True),
    Plugin("Shortcircuit XT", "shortcircuit", "Shortcircuit XT.vst3", instrument=True),
    Plugin("PaulXStretch", "stretch", "PaulXStretch.vst3"),
    Plugin("Granade", "grain", "Granade.vst3"),
    Plugin("CHOW Tape Model", "tape", "CHOWTapeModel.vst3"),
    *(Plugin(f"Dragonfly {kind}", "dragonfly", f"Dragonfly{kind.replace(' ', '')}.vst3") for kind in ("Hall Reverb", "Room Reverb", "Plate Reverb", "Early Reflections")),
    *(Plugin(name if "Stereo" in name else f"{name} Stereo", "lsp", "lsp-plugins.vst3", name if "Stereo" in name else f"{name} Stereo") for name in LSP),
)

ALIASES = {
    "chowtapemodel": "CHOW Tape Model", "tape": "CHOW Tape Model", "chow tape": "CHOW Tape Model", "hall": "Dragonfly Hall Reverb", "room": "Dragonfly Room Reverb",
    "plate": "Dragonfly Plate Reverb", "limiter": "Limiter Stereo", "compressor": "Compressor Stereo", "surge": "Surge XT", "obxf": "OB-Xf", "cardinal": "Cardinal Synth",
    "multiband compressor": "Multiband Compressor Stereo x8", "equalizer": "Parametric Equalizer x16 Stereo", "eq": "Parametric Equalizer x16 Stereo", "shortcircuit": "Shortcircuit XT",
}  # fmt: skip
"""Short names for a plug-in."""


def _freepats(name: str, category: str, keys: str, key: int, about: str) -> dict[str, str]:
    return {"name": name, "category": category, "range": keys, "key": str(key), "about": about}


FREEPATS = {
    "upright-piano-kw": _freepats("upright piano", "keys", "21-108", 60, "a Kawai upright in a living room, close and honest"),
    "old-piano": _freepats("old piano", "keys", "19-108", 60, "an old piano, worn and a little out of tune: memory, a childhood home"),
    "church-organ": _freepats("church organ", "organ", "33-100", 60, "a pipe organ, emulated, with the church around it"),
    "tubular-bells": _freepats("tubular bells", "bells", "57-85", 69, "orchestral chimes: a tower, a verdict, midnight"),
    "glass": _freepats("singing glass", "bells", "69-93", 81, "a glass's rim, high and pure"),
    "hang": _freepats("hang", "bells", "57-74", 62, "a hang in D minor; it has nine notes, A3 D4 E4 F4 G4 A4 Bb4 C5 D5, and no others sound"),
    "ocarina": _freepats("ocarina", "winds", "60-92", 72, "a clay flute, plain and round"),
    "synthesizer-percussion": _freepats("synthesizer percussion", "drums", "48-66", 48, "analog drum synthesis: C3 C#3 kicks, D3 D#3 snares, E3 to F#3 hats, G3 G#3 cymbals, A3 to B3 toms, C4 clap, C#4 D4 shakers, later claves"),
    "world-percussion": _freepats("world percussion", "drums", "48-71", 48, "C3 to D3 cajon, D#3 to F3 bongos, F#3 to G#3 egg shaker, A3 tambourine, B3 clap, C4 claves, C#4 castanets, D4 to F#4 congas, G4 maracas, A4 to B4 darbuka"),
    "synth-pad-choir": _freepats("synth choir pad", "pad", "33-108", 60, "synthesized voices held"),
    "synth-pad-bowed": _freepats("synth bowed pad", "pad", "31-96", 60, "a bowed synthesizer pad, wide"),
    "sweep-pad": _freepats("sweep pad", "pad", "33-96", 60, "a pad whose filter sweeps by itself"),
    "new-age": _freepats("new age", "pad", "34-98", 60, "a plucked bell over a pad"),
    "synth-strings": _freepats("synth strings", "strings", "24-100", 60, "string machine strings, slow"),
    "synth-soundtrack": _freepats("soundtrack", "pad", "33-96", 60, "a wide pad in a fifth"),
    "synth-goblins": _freepats("goblins", "atmosphere", "34-106", 48, "an uneasy pad that arrives late and wavers"),
    "synth-sci-fi": _freepats("sci-fi", "atmosphere", "31-101", 60, "a glinting pad with an echo in it"),
    "synth-crystal": _freepats("crystal", "bells", "32-103", 72, "a struck crystal that holds"),
}  # fmt: skip
"""Each FreePats instrument by its folder."""


def library(name: str) -> Library | None:
    """A library by its name or a part of its title."""
    wanted = name.lower().strip()
    return next((made for made in LIBRARIES if made.name == wanted), None) or next((made for made in LIBRARIES if wanted in made.title.lower() or wanted in made.name), None)
