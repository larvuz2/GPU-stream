# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The catalog: the recordings the image carries, whose they are, and the instruments made of them.

Data alone: `convert` reads it once, as the image is built, and what a score
needs of it is written beside the recordings, so a session never reads this
module. The files themselves, each with its SHA-256, are listed in
`instruments.lock`, whose `source` lines name the same keys as `SOURCES` with
the commit they are taken at.

**What may be here.** Only recordings whose license, read at its source, lets
anyone sell music made with them and pass the recordings on inside an image:
CC0, public domain, MIT, and CC BY with its credit. Left out for their terms:
Sonatina Symphonic Orchestra (Sampling Plus), FreePats' General MIDI bank and
steel guitar (GPL), and the Splendid Grand (a public domain claim with no
license beside it), which is also why the sound font's own pianos, made of
those recordings, are not converted; nor are its bowed and plucked string
sections, whose recordings its own list of sources does not name.

**No felt piano has been recorded and given away.** The one here is the Knight
upright's own recordings heard through what felt does to a hammer: the treble
is taken off, more the softer the note, the blow is rounded, and the keys and
pedal are heard moving (`Felt`). It is a treatment of a real upright, not a
recording of a piano with its felt down.

**Levels.** `dynamics` is how many decibels ten times less velocity takes off
a note: 40 is General MIDI's curve, and an instrument whose player has less
room between soft and loud has less.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Source:
    """One set of recordings: what it is called, who made it, and the terms it is given on."""

    title: str
    author: str
    license: str
    """The license's SPDX identifier."""
    page: str
    license_files: tuple[str, ...]
    """The files of the source kept beside the recordings: its license, and any notice that goes with it."""
    credit: str = ""
    """The words its author asks to be credited with, where the license requires or the author asks for them."""
    required: bool = False
    """Whether music made with it has to carry `credit`."""
    music: str = ""
    """What the author says of finished music, where that is more than the recordings' license gives."""


@dataclass(frozen=True)
class Felt:
    """What is done to an upright's notes as they are played to make them a felt piano's."""

    cut_low: float = 750.0
    """Where the treble starts to fall at the lowest key, in hertz."""
    cut_high: float = 3400.0
    """Where it does at the highest."""
    velocity_octaves: float = 1.3
    """How many octaves that corner moves up from the softest note to the loudest."""
    soften: float = 0.007
    """Seconds the blow takes to arrive."""


@dataclass(frozen=True)
class Instrument:
    """One instrument and which files of a source are its notes.

    `files` is matched against each path under the source: its group `note` is
    a note's name (`D#3`) or, with `first_key` set, a number counted in whole
    tones from that key, and its group `layer` is matched by one of `layers`,
    softest first.
    """

    about: str
    family: str
    source: str
    files: str
    low: int
    high: int
    layers: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    transpose: int = 12
    """Semitones from the note a file is named for to the one it sounds; the two Versilian libraries name them an octave low."""
    first_key: int | None = None
    held: bool = False
    """Whether a note lasts as long as it is held, from a loop, and does not die away by itself."""
    dynamics: float = 36.0
    release: float = 0.3
    """Seconds a note takes to stop once let go."""
    undamped: int = 128
    """The first key that rings on after it is let go, as a piano's top notes have no damper."""
    partial: float = 1.0
    """The lowest multiple of a note's pitch that is measured: a chime's strike is heard an octave under its second."""
    partials: int = 8
    """How many of those multiples are, from there up: one where the others are not in tune with it, as a bell's or a drum's are not."""
    seconds: float = 12.0
    """The most of a recording that is kept."""
    clean: bool = False
    """Whether the hiss under the recordings is lowered."""
    felt: Felt | None = None
    keys: dict[str, float] = field(default_factory=dict)
    """The key each `note` group sounds near where the files are not named for notes, found by measuring them."""


@dataclass(frozen=True)
class Hit:
    """One sound of a kit: its files, softest first, and the General MIDI key that also plays it."""

    files: tuple[str, ...]
    key: int
    swell: bool = False
    """Whether the files are swells of different lengths, one chosen by the note's length and placed so its loudest moment is the note's end."""
    held: bool = False
    """Whether the note's length ends the sound, as it does a roll."""


@dataclass(frozen=True)
class Kit:
    """An instrument of unpitched sounds, each played by its name."""

    about: str
    family: str
    source: str
    hits: dict[str, Hit]
    aliases: tuple[str, ...] = ()
    dynamics: float = 36.0


SOURCES = {
    "vsco": Source(
        "VS Chamber Orchestra: Community Edition",
        "Versilian Studios (Sam Gossner); upright piano by Ivy Audio (Simon Dalzell)",
        "CC0-1.0",
        "https://github.com/sgossner/VSCO-2-CE",
        ("LICENSE", "Readme.txt"),
        "VSCO 2 Community Edition by Versilian Studios (Sam Gossner) and Ivy Audio (Simon Dalzell)",
    ),
    "vcsl": Source(
        "Versilian Community Sample Library",
        "Versilian Studios (Sam Gossner) and contributors",
        "CC0-1.0",
        "https://github.com/sgossner/VCSL",
        ("LICENSE",),
    ),
    "salamander": Source(
        "Salamander Grand Piano V3",
        "Alexander Holm",
        "CC-BY-3.0",
        "https://github.com/sfzinstruments/SalamanderGrandPiano",
        ("LICENSE",),
        "Salamander Grand Piano V3 by Alexander Holm, licensed under CC BY 3.0 "
        "(https://creativecommons.org/licenses/by/3.0/), trimmed and retuned",
        True,
    ),
    "rhodes3d": Source(
        "jRhodes3d",
        "Jeff Learman",
        "CC-BY-4.0",
        "https://github.com/sfzinstruments/jlearman.jRhodes3d",
        ("LICENSE",),
        music="for the recordings themselves; music made with them needs no credit",
    ),
    "cello": Source(
        "Karoryfer x bigcat cello",
        "Karoryfer Lecolds and bigcat instruments",
        "CC0-1.0",
        "https://github.com/sfzinstruments/karoryfer-bigcat.cello",
        ("LICENSE",),
    ),
    "nylon": Source(
        "Spanish classical guitar",
        "FreePats project",
        "CC0-1.0",
        "https://github.com/freepats/spanish-classical-guitar",
        ("LICENSE",),
    ),
    "eguitar": Source(
        "Electric Guitar FSBS (clean)",
        "FreePats project",
        "CC0-1.0",
        "https://github.com/freepats/electric-guitar-FSBS-clean",
        ("LICENSE.txt",),
    ),
    "growly": Source(
        "Growlybass",
        "Karoryfer Samples",
        "CC0-1.0",
        "https://github.com/sfzinstruments/karoryfer.growlybass",
        ("LICENSE",),
    ),
    "muld": Source(
        "MuldjordKit (FreePats version)",
        "Lars Muldjord, for DrumGizmo; assembled by the FreePats project",
        "CC-BY-4.0",
        "https://github.com/freepats/muldjordkit",
        ("LICENSE.txt", "README.txt"),
        "Drum samples provided by DrumGizmo.org (MuldjordKit by Lars Muldjord, licensed under CC BY 4.0, "
        "https://creativecommons.org/licenses/by/4.0/, trimmed)",
        True,
    ),
    "msbasic": Source(
        "MuseScore General (MS Basic)",
        "Frank Wen, Michael Cowgill, S. Christian Collins, Ethan Winer, and Michael Schorsch",
        "MIT",
        "https://github.com/musescore/MuseScore/tree/v4.4.4/share/sound",
        ("MS Basic_License.md",),
        "MuseScore General sound font: Copyright (c) 2000-2002, 2008 Frank Wen; 2014-17 Michael Cowgill; "
        "2018-19 S. Christian Collins; 2002 Ethan Winer; 2016 Michael Schorsch (MIT license)",
    ),
}

NOTE = r"(?P<note>[A-Ga-g][#b]?-?\d)"
_STRINGS = "Strings/"
_MALLETS = "Idiophones/Struck Idiophones/"

INSTRUMENTS = {
    "felt piano": Instrument(
        "an upright with felt over the strings: close, dark, and soft, its keys and pedal faintly heard",
        "piano",
        "vsco",
        r"Keys/Upright Piano/Player_dyn(?P<layer>\d)_rr1_(?P<note>\d+)\.wav",
        21,
        108,
        layers=("1", "2", "3"),
        aliases=("soft piano", "felted piano", "felt upright", "una corda"),
        first_key=21,
        dynamics=34,
        release=0.22,
        undamped=92,
        seconds=14,
        clean=True,
        felt=Felt(),
    ),
    "upright piano": Instrument(
        "a Knight upright in a room, as recorded: warm and a little woody",
        "piano",
        "vsco",
        r"Keys/Upright Piano/Player_dyn(?P<layer>\d)_rr1_(?P<note>\d+)\.wav",
        21,
        108,
        layers=("1", "2", "3"),
        aliases=("upright", "old piano", "honky-tonk piano"),
        first_key=21,
        dynamics=38,
        release=0.2,
        undamped=92,
        seconds=14,
        clean=True,
    ),
    "grand piano": Instrument(
        "a Yamaha C5 concert grand: wide, clear, and even, for anything from solo to full score",
        "piano",
        "salamander",
        r"Samples/" + NOTE + r"v(?P<layer>\d+)\.flac",
        21,
        108,
        layers=("3", "7", "11", "15"),
        aliases=("piano", "grand", "concert piano", "acoustic piano"),
        transpose=0,
        dynamics=40,
        release=0.2,
        undamped=90,
        seconds=14,
        clean=True,
    ),
    "electric piano": Instrument(
        "a 1977 Rhodes Mark I: bell-like when soft, a bark when hit",
        "piano",
        "rhodes3d",
        r"jRhodes3d-mono/A_\d+__" + NOTE + r"_(?P<layer>\d)\.flac",
        28,
        100,
        layers=("1", "2", "3", "4", "5"),
        aliases=("rhodes", "epiano", "e-piano", "tine piano"),
        transpose=0,
        dynamics=36,
        release=0.16,
        seconds=12,
    ),
    "violins": Instrument(
        "a violin section, bowed with vibrato",
        "strings",
        "vsco",
        _STRINGS + r"Violin Section/susVib/VlnEns_susVib_" + NOTE + r"_v(?P<layer>\d)\.wav",
        55,
        91,
        layers=("1", "2"),
        aliases=("violin section",),
        held=True,
        dynamics=30,
        release=0.4,
    ),
    "violas": Instrument(
        "a viola section, bowed with vibrato",
        "strings",
        "vsco",
        _STRINGS + r"Viola Section/susvib/ViolaEns_susvib_" + NOTE + r"_v(?P<layer>\d)_1\.wav",
        48,
        88,
        layers=("1", "2"),
        aliases=("viola", "viola section"),
        held=True,
        dynamics=30,
        release=0.4,
    ),
    "cellos": Instrument(
        "a cello section, bowed with vibrato",
        "strings",
        "vsco",
        _STRINGS + r"Cello Section/susvib/susvib_" + NOTE + r"_v(?P<layer>\d)_1\.wav",
        36,
        79,
        layers=("1", "3"),
        aliases=("cello section", "celli"),
        held=True,
        dynamics=30,
        release=0.4,
    ),
    "double bass": Instrument(
        "one double bass, bowed with vibrato",
        "strings",
        "vsco",
        _STRINGS + r"Solo Contrabass/SusVib/BKCtbss_SusVib_" + NOTE + r"_v(?P<layer>\d)_rr1\.wav",
        28,
        62,
        layers=("1", "3"),
        aliases=("contrabass", "basses", "double basses", "string bass"),
        held=True,
        dynamics=30,
        release=0.4,
    ),
    "solo violin": Instrument(
        "one violin, bowed with vibrato",
        "strings",
        "vsco",
        _STRINGS + r"Solo Violin/Arco Vib/LLVln_ArcoVib_" + NOTE + r"_(?P<layer>[pf])\.wav",
        55,
        100,
        layers=("p", "f"),
        aliases=("violin",),
        transpose=0,
        held=True,
        dynamics=32,
        release=0.3,
    ),
    "solo cello": Instrument(
        "one cello, bowed: plain and close, for a melody",
        "strings",
        "cello",
        r"Samples/sus/" + NOTE + r"_(?P<layer>p|mf|f)_d\.wav",
        36,
        84,
        layers=("p", "mf", "f"),
        aliases=("cello",),
        held=True,
        dynamics=32,
        release=0.3,
    ),
    "harp": Instrument(
        "a concert harp, left to ring",
        "plucked",
        "vcsl",
        r"Chordophones/Composite Chordophones/Concert Harp/KSHarp_" + NOTE + r"_(?P<layer>[mpf]+)\d\.wav",
        24,
        103,
        layers=("p|mp|mf", "f"),
        aliases=("concert harp",),
        transpose=0,
        dynamics=36,
        release=1.2,
        undamped=84,
        clean=True,
    ),
    "nylon guitar": Instrument(
        "a Spanish classical guitar, plucked",
        "plucked",
        "nylon",
        r"samples/" + NOTE + r"\.flac",
        31,
        86,
        aliases=("acoustic guitar", "classical guitar", "guitar", "spanish guitar"),
        transpose=0,
        release=0.2,
    ),
    "electric guitar": Instrument(
        "a clean electric guitar through an amplifier",
        "plucked",
        "eguitar",
        r"samples/bridge/" + NOTE + r"_s\d_(?P<layer>(?:soft_)?)01\.flac",
        36,
        87,
        layers=("soft_", ""),
        aliases=("clean guitar",),
        transpose=0,
        release=0.2,
    ),
    "acoustic bass": Instrument(
        "a double bass, plucked",
        "bass",
        "vsco",
        _STRINGS + r"Solo Contrabass/Pizz/BKCtbss_Pizz_" + NOTE + r"_v(?P<layer>\d)_rr1\.wav",
        28,
        62,
        layers=("1", "3"),
        aliases=("upright bass", "plucked bass", "double bass pizzicato"),
        release=0.25,
        clean=True,
    ),
    "electric bass": Instrument(
        "a jazz bass, picked straight into the desk",
        "bass",
        "growly",
        r"sustain/" + NOTE + r"_(?P<layer>pp|p|f|ff)_rr1\.wav",
        25,
        62,
        layers=("pp", "p", "f", "ff"),
        aliases=("bass guitar", "bass"),
        transpose=-12,
        release=0.12,
    ),
    "glockenspiel": Instrument(
        "a glockenspiel: small, bright bells",
        "bells",
        "vcsl",
        _MALLETS + r"Glockenspiel/glock_(?P<layer>\w+)_" + NOTE + r"_\d+\.wav",
        77,
        108,
        layers=("soft", "medium", "loud"),
        aliases=("glock", "bells"),
        release=1.5,
        clean=True,
    ),
    "vibraphone": Instrument(
        "a vibraphone with soft mallets, its motor off",
        "bells",
        "vcsl",
        _MALLETS + r"Vibraphone/Soft Mallets/Vibes_soft_" + NOTE + r"_v(?P<layer>\d)_rr\d_Main\.wav",
        52,
        90,
        layers=("1", "2"),
        aliases=("vibes",),
        release=0.5,
        clean=True,
    ),
    "bowed vibraphone": Instrument(
        "vibraphone bars drawn with a bow: a slow, glassy swell",
        "bells",
        "vcsl",
        _MALLETS + r"Vibraphone/Bowed/Vibes_bowed_" + NOTE + r"_rr1_Main\.wav",
        53,
        90,
        aliases=("bowed vibes",),
        release=1.2,
        seconds=16,
        clean=True,
    ),
    "marimba": Instrument(
        "a marimba: round, wooden, and short",
        "bells",
        "vcsl",
        _MALLETS + r"Marimba/Marimba_hit_Outrigger_" + NOTE + r"_(?P<layer>\w+)_01\.wav",
        38,
        98,
        layers=("soft", "med", "loud"),
        release=0.6,
        clean=True,
    ),
    "tubular bells": Instrument(
        "orchestral chimes, struck",
        "bells",
        "vcsl",
        _MALLETS + r"Tubular Bells 1/chimes_" + NOTE + r"_(?P<layer>pp?|f+)_rr\d\.wav",
        58,
        79,
        layers=("p+", "f+"),
        aliases=("chimes", "church bells"),
        release=1.5,
        partial=2.0,
        partials=1,
        clean=True,
    ),
    "flute": Instrument(
        "a flute with vibrato",
        "winds",
        "vsco",
        r"Woodwinds/Flute/susvib/LDFlute_susvib_" + NOTE + r"_v1_1\.wav",
        59,
        98,
        aliases=("solo flute",),
        held=True,
        dynamics=26,
        release=0.2,
    ),
    "oboe": Instrument(
        "an oboe with vibrato",
        "winds",
        "vsco",
        r"Woodwinds/Oboe/Vib/Oboe_Vib_" + NOTE + r"_v(?P<layer>\d)_Main\.wav",
        58,
        91,
        layers=("1", "3"),
        held=True,
        dynamics=26,
        release=0.2,
    ),
    "clarinet": Instrument(
        "a clarinet, no vibrato",
        "winds",
        "vsco",
        r"Woodwinds/Clarinet/susLong/DCClar_susLong_" + NOTE + r"_v(?P<layer>\d)_rr1_sum\.wav",
        50,
        92,
        layers=("1", "2", "3"),
        held=True,
        dynamics=30,
        release=0.2,
    ),
    "bassoon": Instrument(
        "a bassoon with vibrato",
        "winds",
        "vsco",
        r"Woodwinds/Bassoon/vib/PSBassoon_" + NOTE + r"_v(?P<layer>\d)_1\.wav",
        39,
        75,
        layers=("1", "2"),
        held=True,
        dynamics=26,
        release=0.2,
    ),
    "french horn": Instrument(
        "a French horn, held notes",
        "brass",
        "vsco",
        r"Brass/F Horn/sus/MOHorn_sus_" + NOTE + r"_v(?P<layer>[123])_1\.wav",
        32,
        79,
        layers=("1", "2", "3"),
        aliases=("horn", "french horns", "horns"),
        held=True,
        dynamics=30,
        release=0.25,
    ),
    "trumpet": Instrument(
        "a trumpet with vibrato",
        "brass",
        "vsco",
        r"Brass/Trumpet/susvib/Sum_SHTrumpet_susvib_" + NOTE + r"_v(?P<layer>\d)_rr1\.wav",
        52,
        86,
        layers=("1", "2"),
        held=True,
        dynamics=30,
        release=0.2,
    ),
    "trombone": Instrument(
        "a tenor trombone, held notes",
        "brass",
        "vsco",
        r"Brass/Tenor Trombone/sus/tenortbn_sus_" + NOTE + r"_v(?P<layer>\d)_1\.wav",
        33,
        67,
        layers=("1", "2", "3"),
        aliases=("tenor trombone", "trombones"),
        held=True,
        dynamics=30,
        release=0.25,
    ),
    "tuba": Instrument(
        "a tuba, held notes",
        "brass",
        "vsco",
        # The lowest recorded note is left out: its pitch wanders by half a semitone
        r"Brass/Tuba/sus/Tuba3_sus_(?!F0_)" + NOTE + r"_v(?P<layer>\d)_rr1_Mid\.wav",
        29,
        65,
        layers=("1", "2", "3"),
        held=True,
        dynamics=30,
        release=0.25,
    ),
    "timpani": Instrument(
        "five orchestral kettledrums, struck",
        "percussion",
        "vcsl",
        r"Membranophones/Struck Membranophones/Timpani 1/Hit/Timpani(?P<note>\d)_Hit_v(?P<layer>\d)_rr\d_Sum\.wav",
        38,
        58,
        layers=("2", "3", "4"),
        aliases=("timpani hit", "kettledrums"),
        transpose=0,
        release=1.5,
        partials=1,
        keys={"1": 41.49, "2": 46.82, "3": 49.51, "4": 52.47, "5": 54.62},
    ),
    "timpani roll": Instrument(
        "the same drums rolled for as long as the note lasts",
        "percussion",
        "vcsl",
        r"Membranophones/Struck Membranophones/Timpani 1/Roll/Timpani(?P<note>\d)_Roll_v(?P<layer>\d)_rr1_Sum\.wav",
        38,
        58,
        layers=("[23]", "[45]"),
        aliases=("timpani rolls",),
        transpose=0,
        held=True,
        release=0.8,
        seconds=14,
        partials=1,
        keys={"1": 42.41, "2": 47.46, "3": 49.32, "4": 52.58, "5": 54.98},
    ),
}

# Section articulations, made one instrument of the whole range below
SECTIONS = {
    "violins tremolo": (r"Violin Section/Trem/VlnEns_Trem_", r"_v(?P<layer>\d)(?:_rr1)?\.wav", ("1", "2"), 55, 91),
    "violas tremolo": (r"Viola Section/trem/Violas_trem_", r"_v(?P<layer>\d)_rr1\.wav", ("1", "2"), 48, 88),
    "cellos tremolo": (r"Cello Section/trem/trem_", r"_v(?P<layer>\d)_1\.wav", ("1", "2"), 36, 79),
    "violins pizzicato": (r"Violin Section/Pizz/VlnEns_Pizz_", r"_v(?P<layer>\d)_rr1\.wav", ("1", "2"), 55, 88),
    "violas pizzicato": (r"Viola Section/pizz/ViolaEns_pizz_", r"_v(?P<layer>\d)_rr1\.wav", ("1", "2"), 48, 88),
    "cellos pizzicato": (r"Cello Section/pizzT/pizzT_", r"_v(?P<layer>\d)_RR1\.wav", ("1", "2"), 36, 79),
    "violins staccato": (r"Violin Section/Spic/VlnEns_Spic_", r"_v(?P<layer>\d)_rr1\.wav", ("1", "2"), 55, 88),
    "violas staccato": (r"Viola Section/spic/Violas_spic_", r"_v(?P<layer>\d)_rr1\.wav", ("1", "2"), 48, 88),
    "cellos staccato": (r"Cello Section/spic/spic_", r"_v(?P<layer>\d)_RR1\.wav", ("1", "2"), 36, 79),
}
_BOWED = {"tremolo": "bowed in a fast shiver", "pizzicato": "plucked", "staccato": "bowed short, off the string"}
INSTRUMENTS |= {
    name: Instrument(
        f"a {name.split()[0][:-1]} section, {_BOWED[name.split()[1]]}",
        "strings",
        "vsco",
        _STRINGS + before + NOTE + after,
        low,
        high,
        layers=layers,
        aliases=(name.replace("staccato", "spiccato"),) if "staccato" in name else (),
        held="tremolo" in name,
        dynamics=30,
        release=0.3,
    )
    for name, (before, after, layers, low, high) in SECTIONS.items()
}

COMPOSITES = {
    "strings": (
        "the whole string orchestra under one hand: basses, cellos, violas, and violins, each in its own range",
        ("string ensemble", "string section", "string orchestra", "orchestral strings", "slow strings"),
        (("double bass", 28, 37), ("cellos", 38, 54), ("violas", 55, 63), ("violins", 64, 91)),
    ),
    "strings tremolo": (
        "the string orchestra bowed in a fast shiver, for tension",
        ("tremolo strings",),
        (("cellos tremolo", 36, 54), ("violas tremolo", 55, 63), ("violins tremolo", 64, 91)),
    ),
    "strings pizzicato": (
        "the string orchestra plucked",
        ("pizzicato strings", "pizzicato", "pizz strings"),
        (("cellos pizzicato", 36, 54), ("violas pizzicato", 55, 63), ("violins pizzicato", 64, 88)),
    ),
    "strings staccato": (
        "the string orchestra bowed short, for a pulse",
        ("staccato strings", "strings spiccato", "spiccato strings", "short strings"),
        (("cellos staccato", 36, 54), ("violas staccato", 55, 63), ("violins staccato", 64, 88)),
    ),
}
"""Instruments that are others, each over a part of the range: name, about, aliases, and (instrument, low, high)."""


def _drum(folder: str, name: str, *takes: int) -> tuple[str, ...]:
    """The paths of a drum's takes in the MuldjordKit, softest first."""
    return tuple(f"samples/{folder}/{take}-{name}.flac" for take in takes)


_METAL = "Idiophones/Struck Idiophones/"
_SKIN = "Membranophones/Struck Membranophones/"

KITS = {
    "drum kit": Kit(
        "an acoustic drum kit",
        "drums",
        "muld",
        {
            "kick": Hit(_drum("KdrumR", "KdrumR", 2, 6, 10, 14, 18, 22, 26), 36),
            "snare": Hit(_drum("Snare1", "Snare", 2, 8, 14, 20, 26, 32, 38, 44, 50, 56), 38),
            "hat": Hit(_drum("HihatClosed", "HihatClosed", 2, 6, 10, 14, 18, 22, 26, 29), 42),
            "hat-open": Hit(_drum("HihatOpen", "HihatOpen", 2, 8, 14, 20, 26, 30), 46),
            "tom-high": Hit(_drum("Tom1", "Tom1", 2, 5, 8, 11), 50),
            "tom-mid": Hit(_drum("Tom2", "Tom2", 2, 5, 8, 11), 47),
            "tom-low": Hit(_drum("Tom4", "Tom4", 2, 5, 8, 11, 15, 19), 43),
            "crash": Hit(_drum("CrashR", "CrashR", 2, 5, 8, 11), 49),
            "crash-2": Hit(_drum("CrashL", "CrashL", 2, 5, 8), 57),
            "ride": Hit(_drum("RideR", "RideR", 2, 4, 6, 8, 10), 51),
            "ride-bell": Hit(_drum("RideRBell", "RideRBell", 2, 5, 8), 53),
        },
        aliases=("drums", "drumkit", "acoustic drums", "drum set"),
    ),
    "percussion": Kit(
        "orchestral percussion, each sound by its name",
        "percussion",
        "vcsl",
        {
            "bass-drum": Hit(tuple(f"{_SKIN}Bass Drum 2/bassdrum_hit_{v}.wav" for v in ("pp1", "mp1", "mf1", "f", "ff")), 36),
            "bass-drum-roll": Hit(tuple(f"{_SKIN}Bass Drum 2/bassdrum_roll_{v}.wav" for v in ("mp", "mf")), 35, held=True),
            "bass-drum-swell": Hit((f"{_SKIN}Bass Drum 2/bassdrum_cresc_med.wav",), 34, swell=True),
            "snare": Hit(tuple(f"{_SKIN}Snare Drum, Modern 1/Snare2_HitSN_v{v}_rr1_Mid.wav" for v in (3, 5, 6, 7, 9)), 38),
            "snare-roll": Hit(
                tuple(f"{_SKIN}Snare Drum, Modern 1/Snare2_rollSN_{v}_Mid.wav" for v in ("v2_rr1", "v4_rr1", "v5_rr2")),
                40,
                held=True,
            ),
            "cymbal": Hit(tuple(f"{_METAL}Suspended Cymbal 1/susCymb1_hit_{v}.wav" for v in ("pp1", "mp1", "f1", "fff1")), 49),
            "cymbal-swell": Hit(
                tuple(f"{_METAL}Suspended Cymbal 1/susCymb1_cresc_{v}.wav" for v in ("1.5s", "2s", "4s", "7.5s")), 55, swell=True
            ),
            "gong": Hit(tuple(f"{_METAL}Gong 1/gong_{v}.wav" for v in ("p", "mf", "f", "fff")), 52),
            "triangle": Hit(tuple(f"{_METAL}Triangles/Triangle1_Hit_v{v}_rr1_Mid.wav" for v in (1, 2)), 81),
            "triangle-roll": Hit((f"{_METAL}Triangles/Triangle1_Roll_rr1_Mid.wav",), 80, held=True),
            "mark-tree-up": Hit((f"{_METAL}Mark Trees/Legacy/windchimes_asc1.wav",), 83),
            "mark-tree-down": Hit((f"{_METAL}Mark Trees/Legacy/windchimes_desc1.wav",), 84),
            "tambourine": Hit(tuple(f"{_METAL}Tambourine 1/Tamb1_Hit_v{v}_rr1_Mid.wav" for v in (1, 2)), 54),
            "tambourine-roll": Hit((f"{_METAL}Tambourine 1/Tamb1_Roll_v2_rr1_Mid.wav",), 58, held=True),
            "shaker": Hit((f"{_METAL}Shaker, Small/Mid_ShakerDouble_Down_rr1.wav",), 70),
            "shaker-up": Hit((f"{_METAL}Shaker, Small/Mid_ShakerDouble_Up_rr1.wav",), 82),
            "woodblock": Hit(tuple(f"{_METAL}Woodblock/wood_click_{v}.wav" for v in ("pp_rr1", "mp", "f_rr1", "ff")), 76),
        },
        aliases=("orchestral percussion",),
    ),
    "big drums": Kit(
        "a very large hand drum, struck with a mallet or with sticks: deep hits for a trailer",
        "percussion",
        "vsco",
        {
            "mallet": Hit(
                tuple(
                    f"VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_{v}_1.wav"
                    for v in ("pp", "mf", "f", "ff")
                ),
                36,
            ),
            "sticks": Hit(
                tuple(
                    f"VSCO 1 Percussion/drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_{v}_1.wav"
                    for v in ("pp", "mp", "mf", "f", "fff")
                ),
                38,
            ),
        },
        aliases=("taiko", "epic drums", "trailer drums"),
    ),
}

FELT_NOISES = {
    "key": r"Chordophones/Zithers/Upright Piano, Knight/Releases/Player_rel_rr1_(?P<note>[A-G]#?-?\d)\.wav",
    "pedal down": r"Chordophones/Zithers/Upright Piano, Knight/Pedal/On/.*\.wav",
    "pedal up": r"Chordophones/Zithers/Upright Piano, Knight/Pedal/Off/.*\.wav",
}
"""The same piano's keys and pedal moving, from the other Versilian library, which the felt piano lets be heard."""

SOUND_FONT = "msbasic", "MS Basic.sf3"
SOUND_FONT_LEFT_OUT = (0, 1, 3, 44, 45, 48, 49)
"""The programs not converted, whose recordings' own terms the font does not state (see above)."""
SOUND_FONT_KITS = {0: "standard kit", 25: "808 kit", 24: "electronic kit", 40: "brush kit", 48: "orchestra kit"}
"""The drum sets taken from the font, by program."""
SOUND_FONT_ALIASES = {
    "choir aahs": ("choir", "aahs", "choir ahs"),
    "voice oohs": ("oohs", "voice pad", "choir oohs", "voices"),
    "steel string guitar": ("steel guitar", "folk guitar"),
    "church organ": ("pipe organ", "organ"),
}
"""Other names some of the font's own go by."""
