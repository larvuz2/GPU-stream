<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The sound libraries

Over 4,000 sounds, all free and open, on the workspace by command and in SoundCraft as plug-ins with a window. Each was
played once and measured, so you can search by how it sounds without hearing it:

```text
workspace(command="moody-sound instruments dark slow pad --count 6", description="Searching the sounds")
workspace(command="moody-sound libraries obxf", description="What one library is for")
workspace(command="moody-sound play \"Distant\" \"D3,A3,F4 8s mp\" --automate \"A Filter 1 Cutoff=0:300 6:4000\" --out pad.wav", description="A pad that opens over six seconds")
```

A finished hit, riser, drone, or logo sound, landed on its second, is `moody-sound cinema` ([sounds.md](sounds.md)); this page is
for an instrument you play yourself, and for effects. Fewer words where nothing answers. The line that comes back says how fast it starts, where its center is, and how much sub it
has: for a sound that leads, a center above 250 hertz survives a phone.

## Which one

Start at the top, and go on only for the reason in the second column.

| Library | Choose it for | Like | Start from |
|---|---|---|---|
| `moody`, 18 film instruments | a trailer, a title, dread, size, stillness: the first choice under a picture | Spitfire Albion, Heavyocity Damage | [below](#moodys-own) |
| `surge`, Surge XT, 3,500 patches | anything synthetic: pads, drones, risers, basses, sequences | Serum, Omnisphere, Pigments | pads `Aero`, `Distant`; drones `Andromeda`, `Above`; risers `Riser`, `FM Riser`; basses `Deep End`, `Growl`; `Musical Pulses` |
| `recorded`, 46 instruments | a violin that must be a violin; a single line or a layer | BBC Symphony Orchestra, EastWest | `cellos`, `concert grand`; a whole piece is `cutroom score` |
| `freepats`, 18 | small, near, odd colors | Una Corda, LABS | `hang`, `singing glass`, `old piano`, `church organ` |
| `obxf`, OB-Xf, 620 patches | warm analog brass and wide chords, the early eighties | OB-Xa V, OB-E | `instruments brass --library obxf` |
| `dexed`, Dexed | glass, bells, electric piano, hard digital bass | DX7 V, FM8 | `instruments bells --library dexed` |
| `cardinal`, a modular rack | a sound that grows by itself: chance, feedback, chaos | VCV Rack Pro, Softube Modular | `chance bells`, `five tides`, `Etherpad`; on the workspace alone |
| `stretch`, PaulStretch | a bed, a drone, or a frozen moment made of the scene's own sound | iZotope Iris | `moody-sound stretch` |
| `grain`, a granulator, and Granade | a sound that falls apart, gathers, or glitters | Portal, Granulator | `moody-sound grain` |
| `dragonfly`, four reverbs | the space of anything; a hall of 4 to 8 s is the cinema's | VintageVerb, Pro-R | `plugin "Dragonfly Hall Reverb"` |
| `tape`, CHOW Tape | weight on a mix, or memory and ruin | Softube Tape, RC-20 | `plugin CHOWTapeModel` |
| `lsp`, the mixing desk | loudness, equalizers, gates, compressors | Pro-L, Pro-Q, Ozone | `plugin "Limiter Stereo"` |
| `surge-effects` | movement on a sound: a frequency shifter for dread, an ensemble for width | Soundtoys 5 | `plugin "Surge XT Effects" --params` |
| `sfizz`, the SFZ player | an instrument you write over any recordings | Kontakt, Decent Sampler | `instruments --pattern` |
| `shortcircuit`, Shortcircuit XT | the person building an instrument by hand, in SoundCraft only | Kontakt, Falcon | its window |

## Moody's own

They are made to be layered, low under wide under bright, and each is opened by one controller, `cc1`, from 0 to 127.

| For | Take |
|---|---|
| a floor | `sub drone`, `low strings` |
| a bed | `frozen strings`, `frozen choir`, `frozen piano`, `strings swell` |
| unease | `tension tremolo`, `bowed metal`, `prepared piano` |
| a hit | `big drum ensemble`, `metal impacts`, `brass stabs` |
| a rise into a cut | `gong swells`, `low brass rise`, `reversed piano` |
| light, memory | `glass chimes`, `wine glasses` |
| a door, a lock, a winch, a tomb | `mechanisms`: a key for each recording, from ratchet clicks (C2) to sliding stone (B2) and a groan (D3) |

## What of a sound moves a picture, and the other way

Give the picture and the parameter the same numbers, and they read as one thing.

| Turn | With |
|---|---|
| `cc1` of Moody's own | a shot's brightness, a zoom, nearness |
| `A Filter 1 Cutoff` of Surge XT (200 to 6000) | brightness, focus, nearness |
| `M1` to `M8` of a Surge patch | whatever `plugin NAME --params M` says they are in that patch |
| `Filter Cutoff`, `Unison Detune` of OB-Xf | light; instability |
| `density`, `spray`, `spread` of `grain` | how many particles, how far apart, how wide |
| `Late Level`, `Decay` of the hall | distance, and the size of the place: a cut from a hall to a room is heard as the cut |
| `Wow Depth`, `Loss` of the tape | film damage, blur |
| `--times` of `stretch` | how slow the shot runs |

What comes out moves a picture in its turn. A pad gives `level` and `bright` and no hits; drums, metal, bells, and a hang
give clean hits with tails.

## Effects and the finish

```text
moody-sound plugin "Dragonfly Hall Reverb" boom.wav far.wav --set "Late Level=45" "Decay=6" --tail 6
moody-sound plugin CHOWTapeModel bit.wav worn.wav --set "Tape Drive=0.6" "Wow Depth=0.3"
moody-sound stretch bit.wav bed.wav --times 8 --window 0.5
moody-sound grain bit.wav cloud.wav --grain 80ms --density 40 --spray 0.2 --scatter 5 --spread 0.8 --seed 3
moody-sound plugin "Limiter Stereo" mix.wav master.wav --set "Threshold=-4 dB" "Output gain=-2 dB" "Oversampling=True Peak/24 bit"
```

`plugin NAME --params WORD` lists a plug-in's knobs by name, with their range. `Limiter Stereo` is for
loudness and glue: a hard hit went up to 2.7 dB past its ceiling here, so a mix of hits ends with FFmpeg's `alimiter`
([sounds.md](sounds.md#a-hit-of-your-own-in-five-layers)), and `cutroom listen` measures the peak of either.

## In SoundCraft

The same plug-ins but Cardinal stand in the engine for a person to turn; of a Cardinal sound, import the file. `play ... --soundcraft parts/pad.jsonl`, written inside the
project's folder, leaves the requests that make the track there, and the sound as a track preset (`parts/pad.track.json`)
that they load. An effect does the same with `plugin EFFECT in.wav out.wav --set ... --soundcraft fx.track.json`: load that
first and on a track of its own, since it replaces the track's other inserts, sends, and levels. The `soundcraft` skill has
the rest.

## Who has to be named

The music is the person's: nothing to pay, and nothing to say, for every library here, with two exceptions among the
recorded instruments. A published piece with `concert grand` names the Salamander Grand Piano (CC BY 3.0), and one with
the MuldjordKit drums names those (CC BY 4.0). `play` prints the line to show and keeps it in `credits.md` beside the sound,
where `cutroom score` reads it; `stretch`, `grain`, and `plugin` pass it on. The programs are under GPL, LGPL, AGPL, BSD, and MIT, which concern who
passes on the program and not what is made with it. A sound you stretch, cut, or play through these keeps its own terms.
`moody-sound libraries NAME` prints each license, and where the program's source is.
