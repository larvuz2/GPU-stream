# Who plays in which film, and the four makers' scores by numbers

So that nobody takes the same group twice running. Measured 26 December with `tools/scorecheck.py`, on the voice and the
music rebuilt apart. "Margin" is the voice over everything else, per spoken half second; `composer.md` asks for 6 dB.
Nobody has heard any of them.

| Film | Players | Margin: median, half seconds under 6 dB | What to fix |
| --- | --- | --- | --- |
| V68 | pizzicato, flute, bassoon, cello, strings, harp, horn, clarinet, guitar, bass, timpani | not measured | passed, closed |
| V83 | viola, piano, celesta, slow strings, harp | not measured | passed, closed |
| V75 | 16 players, a cartoon that follows every action; the sea was noise | 6 dB, 5 of 11 (0 to 5 dB over the invitation) | mixed again here: 13 dB, 0 of 11; recorded surf |
| V81 | felt piano, cello, vibraphone, recorded surf | 12 dB, 2 of 35 | played here; the draft was synthesized |
| V85 | slow strings, harp, clarinet, tremolo strings, timpani, pizzicato, celesta | 12 dB, 5 of 36, one at 0 dB (10.0 s) | holds; lift the duck at 10, 12, and 24.5 s if the picture is opened |
| V87 | pizzicato, bassoon, celesta, French horn | 13 dB, 3 of 47; the horn covers "then" at 11.0 s (-4 dB) | duck the horn there; the sound stops at 28.5 s and the film at 29, so let the last chord ring to the end |
| V88 | nylon guitar, cello, music box | **1 dB, 37 of 40**: the music is as loud as the voice | `film.py sound` peak-normalizes the band and takes only 0.34 of it; use `makeroom.room(bed, voice)` |

- V87 loses 4.5 LU on a phone speaker (bassoon and low pizzicato); the others lose about 2.
- Celesta is in V75, V85, V87, and V83, and pizzicato in four. **For the next films** take neither: kalimba, marimba, and
  shaker; accordion and upright bass; steel guitar and recorder; oboe and harp.
- Beds of mine that no film uses: V75 (two), V85, V87. Their groups are free again.

## Added in shift 20

Measured on the final or ready mixes, with the voice and the music apart.

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V82 | the maker's cartoon score, 18 players; rain and fire from noise | 8 dB, 11 of 30 before; 13 dB, 3 of 30 now | final |
| V85 | as above | 13 dB, 1 of 36 | final |
| V87 | as above | 15 dB, 1 of 47 (the horn at 11.0 s, 4 dB) | final; a phone speaker still loses 4.8 LU |
| V88 | as above | 3 dB, 31 of 34 before; 14 dB, 1 of 34 now | final |
| V20 | steel guitar, recorder, upright bass | 13 dB, 1 of 37 | ready, waits for the picture |
| V86 | marimba, kalimba, upright bass, recorded surf | 13 dB, 1 of 36 | ready, waits for the picture |
| V91 | harp, upright bass, the same four seconds under each picture | 13 dB, 0 of 25 | ready, waits for the picture |

Free for the next films: accordion, oboe, viola, vibraphone, felt piano, dulcimer, banjo.

## Added in shift 21

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V20 | steel guitar, recorder, upright bass | 13 dB, 1 of 37 | final |
| V86 | marimba, kalimba, upright bass, the soundfont's surf | 13 dB, 1 of 36 | final |
| V91 | harp, upright bass, the same figure under each picture | 13 dB, 0 of 30 | final |
| V92 | a few felt piano notes over the maker's chain, breeze, birds, and crickets | 16 dB, 1 of 32 | ready, waits for a new invitation |
| V95 | banjo, accordion, upright bass | 14 dB, 0 of 37 | ready, waits for the picture |
| V94 | the maker's: kalimba, marimba, upright bass, shaker | the maker's number: 7 dB or more | draft, not judged in its new form |
| V97 | the maker's: kalimba, marimba, shaker | the maker's numbers: 16 dB median, 10 least | waits for the picture; loses 4.8 LU on a phone speaker |

Kalimba and marimba are now in V86, V94, and V97: **for the next films** take neither. Free: oboe, viola, vibraphone,
dulcimer, flute, clarinet.

## Added in shift 22

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V92 | a few felt piano notes over the maker's chain, breeze, birds, and crickets | 16 dB, 0 of 33 | final |
| V95 | banjo, accordion, upright bass | 14 dB, 0 of 36 | final |
| V94 | the maker's: kalimba, marimba, upright bass, shaker | not measured apart | final, the maker's score |
| V99 | none: recorded brushes and drums | 18 dB, 0 of 30 | final |
| V93 | vibraphone and viola: the star trembles, the planet holds | 15 dB, 1 of 42 (5 dB at 29.0 s) | ready, waits for the picture |

| V108 | a bed before the picture: oboe, nylon guitar, dulcimer | no voice yet | offered to the maker |

Free for the next films: flute, clarinet, viola, harp.

## Added in shift 23

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V93 | vibraphone and viola | 15 dB, 1 of 41 (5 dB at 29.0 s) | final |
| V98 | the maker's: accordion, upright bass, felt piano, vibraphone | 16 dB, 0 of 41 | final, the maker's score |
| V102 | the maker's: bassoon, pizzicato, clarinet, celesta | 12 dB, 2 of 34 before; 14 dB, 0 of 34 now | final |
| V96 | none: recorded drums for thunder, a bell, the soundfont's shore; rain from noise | 13 dB, 0 of 35 | ready, waits for the picture |

Vibraphone is now in V93 and V98: **for the next films** do not take it. Free: flute, oboe, viola, harp, dulcimer, banjo.

## Added in shift 24

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V108 | oboe, nylon guitar, dulcimer | 1 dB, 19 of 28 in the draft; 13 dB, 0 of 45 now | final |
| V97 | the maker's kalimba, marimba, shaker; a held cello and viola under the quiet | 16 dB, 0 of 39 | final; a phone speaker loses 2.6 LU, was 4.8 |
| V79 | the maker's score | 15 dB, 0 of 47 | final; a phone speaker loses 2.6 LU, was 4.7 |
| V105 | the maker's: accordion, upright bass, pizzicato, clarinet, strings, celesta, marimba | 11 dB, 4 of 37, each where a snap meets a word | final |
| V96 | none: recorded drums for thunder, a bell, the soundfont's shore; rain from noise | 13 dB, 0 of 35 | final |
| V100 | felt piano, pizzicato, vibraphone, harp, celesta, cello | 12 dB, 0 of 36 | final |
| V103 | none: the sung take | not measured apart | final, the maker's sound |
| V107 | the maker's: felt piano, upright bass, nylon guitar | not measured apart | final, the maker's score |

Felt piano and vibraphone are in V100 and V98: **for the next films** take neither. Free: flute, oboe, viola, banjo, clarinet.

## Added in shift 25

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V90 | the maker's: pizzicato, tremolo strings, clarinet, xylophone, celesta, timpani, slow strings, nylon guitar, upright bass, music box; a cello added under the four holds | 9 dB, 2 of 22 before (2 dB at 21.5 s); 13 dB, 0 of 22 now | final |
| V89 | the maker's: harp, oboe, pizzicato, cello, low conga, tambourine | 15 dB, 1 of 54 before (-2 dB at 27.0 s); 15 dB, 0 of 54 now | final |

Pizzicato is in V90 and V89 both: **for the next films** do not take it. Free: flute, viola, banjo.

## Added in shift 26

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V101 | the maker's marimba, nylon guitar, and cello | 13 dB, 0 of 40 | final |
| V104 | the maker's pizzicato, cello, and clarinet; woodblocks, conga, celesta | 13 dB, 0 of 37 | final |
| V109 | felt piano, upright bass, harp, vibraphone, pizzicato | 16 dB, 1 of 42 (the last chord, 5 dB) | final |
| V111 | the maker's pizzicato and clarinet; cabasa, claves, woodblocks, celesta | 13 dB, 1 of 33 (a footfall at 7.5 s) | final |
| V114 | the maker's score of nine players; a recorded crow | 14 dB, 0 of 22 | final |

Free for the next films: accordion, oboe, viola, dulcimer, banjo.

## Added in shift 27

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V121 | the maker's score; a tom as the belt, a vibraphone chime | 14 dB, 1 of 21 (6 dB at 7.0 s) | final |
| V116 | the maker's marimba, nylon guitar, cello, and vibraphone | 14 dB, 0 of 20 | final |
| V120 | the maker's vibraphone, nylon guitar, marimba, and cello | 14 dB, 1 of 33 (5 dB at 15.0 s) | final |
| V112 | banjo, upright bass, dulcimer, oboe, viola, clarinet (the duck) | 13 dB, 0 of 38 | final |
| V113 | harp, viola, cello, flute, timpani | 13 dB, 0 of 36 | final |
| V115 | the maker's banjo, tuba, clarinet, and cello; woodblock, triangle | 13 dB, 0 of 36 | final |

Free for the next films: accordion, english horn, recorder, koto.

## Added in shift 29

Drafts are listed by their makers' credits and scripts; none of them was measured apart.

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V117 | clarinet, jazz guitar, upright bass; drum kit strikes | no half second of voice under 6 dB | final |
| V127 | the maker's pizzicato, clarinet, cello, music box, nylon guitar | 1 of 24 just under 6 dB (24.5 s) | final |
| V129 | the maker's accordion, bassoon, cello, clarinet, muted trumpet, pizzicato, strings, upright bass, vibraphone; a bongo | no half second under 9 dB | final |
| V119 | the maker's pizzicato, clarinet, strings; recorded swooshes, woodblock, triangle | 13 dB, 1 of 36 (6 dB at 14.5 s) | final |
| V123 | the maker's nylon guitar, clarinet, pizzicato, cello, music box | 13 dB, 1 of 36 (the soft end of "fingertips" at 9.0 s, 5 dB) | final |
| V126 | the maker's harp, music box, strings, pizzicato, celesta, clarinet; recorded steps, door, and switch (`tools/v126.py`) | 13 dB, 0 of 9 | final, on `7e8ae751` |
| V128 | the maker's eleven players, the soundfont's shore, a bell and a bongo | 15 dB, 0 of 15 | final |
| V130 | the maker's bassoon, pizzicato, strings, celesta; recorded effects | 14 dB, 0 of 37 | final |

Pizzicato and clarinet are in nearly all of these: **for the next films** take neither. Free: english horn, recorder,
koto, oboe, viola, flute.
| V132 | the maker's pizzicato, clarinet, cello, horn, strings, harp, nylon guitar, accordion, music box; recorded drums | 13 dB, 0 of 8 | final |
| V125 | the maker's harp, celesta, pizzicato, marimba; no effects | 14 dB, 1 of 32 (6 dB at 14.0 s) | final |

## Added in shift 31

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V118 | the maker's: accordion, clarinet, pizzicato, bassoon, slow strings, upright bass, harp | 14 dB, 0 of 21 | final, the maker's score, the left hand softer |
| V134 | the maker's: 12 players of a cartoon that follows the pushes; woodblock on the knocks | 13 dB, 0 of 10 | final, the maker's score |
| V110 | the maker's: harp, clarinet, slow strings, pizzicato, bassoon, upright bass, celesta; the soundfont's shore | 13 dB, 0 of 29 | final |
| V131 | the maker's: celesta, pizzicato, clarinet, strings | 14 dB, 1 of 37 (6 dB, rounded down, at 4.0 s) | final |
| V133 | the maker's: pizzicato, celesta, harp, clarinet, music box, slow strings; the soundfont's shore | 13 dB, 0 of 9 | final |
| V106 | the maker's: pizzicato, clarinet, celesta, bassoon, harp, French horn, tremolo strings, xylophone | 13 dB, 1 of 41 (6 dB, rounded down, at 13.0 s) | final |

## Added in shift 32

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V122 | the maker's: a soundfont wood block copied in SoundCraft, choir, pizzicato | not measured apart | final, the knocks 8 dB up between the lines |
| V124 | the maker's: upright bass, pizzicato, clarinet, harp, slow strings, bassoon, celesta; cabasa pages | 12 dB, 1 of 33 (3 dB at 21.5 s, the half second the voice starts in) | final |
| V135 | the maker's: clarinet, pizzicato, tuba, celesta, harp, music box, slow strings; sung vowels | 13 dB, 2 of 26 (2 dB at 21.5 s, the third tuba note; 5 dB or so at 23.5 s, the plucks) | final |
| V141 | the maker's: upright bass, pizzicato, clarinet, bassoon, celesta, harp, slow strings; recorded drums, shore, muted trumpet | 13 dB, 0 of 8 | final |

## Added in shift 33

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V140 | the maker's: trumpet, pizzicato, accordion, celesta, bassoon, trombone, marimba, harp, slow strings, clarinet; flute, tuba, and drum strikes added | 10 dB, 2 of 36 (the door at 3.0 s, 5 dB; the second trumpet blast at 22.0 s, 2 dB) | final |
| V142 | the maker's: muted trumpet, celesta, harp, pan flute, pizzicato, bassoon, drum kit; woodblock and claves added | 12 dB, 0 of 28 | final |

## Added in shift 34

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V138 | slow strings, harp, clarinet, music box, tuba; recorded surf, toms, woodblock, clap | 13 dB, 1 of 17 (25.0 s, 6 dB) | final |
| V148 | the maker's: strings, horn, timpani, bassoon, pizzicato, harp, clarinet, bass, flute, trombone, violin, tremolo strings, brass, celesta, cello; hand claps and cabasa added | 14 dB, 0 of 8 | final |

## Added in shifts 35 and 36

Players are the maker's, read from their scripts and credits, with what was added here.

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V149 | the maker's: flute, clarinet, bassoon, celesta, harp, pizzicato, cello, upright bass, strings, slow strings; recorded pages and a book | not noted | final |
| V137 | the maker's: clarinet, pizzicato, celesta, harp, music box; recorded water, china, pot, coin | not noted | final |
| V143 | celesta and harp; recorded shutter and crickets | not noted | final |
| V152 | the maker's: clarinet, pizzicato, tuba, strings; a bassoon and cello hum, recorded wood, paper, cloth | not noted | final |
| V150 | the maker's: accordion, bassoon, clarinet, celesta, harp, pizzicato, slow strings, timpani; recorded creaks, wind, rain | not noted | final |
| V151 | the maker's: accordion, bassoon, clarinet, celesta, harp, marimba, pizzicato, slow strings, trombone; recorded cup and cloth | not noted | final |
| V147 | the maker's: flute, clarinet, bassoon, cello, harp, pizzicato, upright bass, strings, slow strings, xylophone, timpani, tubular bells; recorded grass, stone, cloth, grain | 14 dB, 0 of 7 | final |
| V154 | the maker's: clarinet, pizzicato, celesta, harp, music box, silent from the tear to the new sea; recorded tear, sea, wood | 14 dB, 0 of 31 (bed lowered at 16 and 27 s) | final |
| V153 | SoundCraft's bounces of a soundfont choir, bare, with their own overtones; a celesta under the invitation | 0 of 21; no bounce shares a half second with a line | final |
| V136 | the maker's: accordion, pizzicato, celesta, clarinet, bassoon, harp, marimba, slow strings; recorded tear, stones, cloth, goat, clock, steps | 13 dB, 0 of 37 | final |
| V144 | the maker's: french horn, bassoon, clarinet, trumpet, pizzicato, flute, celesta, xylophone, music box, harp, strings, upright bass, timpani, tubular bells; recorded wind, chisel, stone, thread, wing | 14 dB, 0 of 8 | final |

Pizzicato, clarinet, celesta, and harp are in nearly all of these: **for the next films** take none of them. Free:
english horn, recorder, koto, oboe, viola, kalimba.

## Added in shift 38

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V157 | the maker's: slow strings, strings, pizzicato, clarinet, flute, music box, harp, bassoon, timpani, upright bass, trumpet, french horn; a string sigh added at each gift; recorded wind, cloth, wings, china | 14 dB, 0 of 7 | final |
| V139 | the maker's: accordion, slow strings, bassoon, vibraphone, pizzicato, harp, french horn, tuba; recorded sea, wind, canvas, rope, splash, cork pop | 13 dB, 0 of 20 | final |
| V145 | the maker's: pizzicato, accordion, clarinet, celesta, harp, bassoon; china for the spinning shells | 15 dB, 0 of 34 | final |
| V155 | the maker's FluidR3: pizzicato, clarinet, celesta, woodblock; recorded pencil, cloth, door, latch | 13 dB, 0 of 25 (loses 3.9 LU on a phone speaker) | final |
| V158 | the maker's FluidR3: pizzicato, marimba, celesta, woodblock; recorded zipper, breath, crickets, creak | 15 dB, 0 of 33 | final |

## Added in shift 39

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V156 | clarinet, bassoon, strings, harp, pizzicato, accordion; recorded steps, cloth, saw | 15 dB, 0 of 40 | final |
| V160 | slow strings, harp, clarinet, tuba, music box; recorded paper, sea, clock, breaths | 14 dB, 0 of 24 | final |
| V159 | bassoon, clarinet, marimba, pizzicato, celesta, harp; recorded steps, cloth, click | 15 dB, 0 of 32 | final |
| V161 | contrabass, cello, clarinet, flute, music box, French horn, harp, strings, timpani, pizzicato; recorded wind, snow, drips | 14 dB, 0 of 8 | final |
| V163 | slow strings, harp, clarinet, music box; a xylophone and trumpet call; recorded breaths, cloth, thud | 12 dB, 0 of 33 | final |

## Added in shift 40

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V164 | accordion, celesta, clarinet, strings, pizzicato, harp (the maker's group) | 15 dB, 0 of 39; the seven step notes leave the voice about 5 dB | final |
| V165 | bassoon, pizzicato, celesta, strings, harp, marimba (FluidR3) | 14 dB, 0 of 32 | final |
| V167 | bassoon (cold), clarinet (warm), pizzicato, celesta, strings, harp, accordion, piccolo, tremolo strings | 14 dB, 0 of 39 | final |

## Added in shift 41

| Film | Players | Margin: median, half seconds under 6 dB | State |
| --- | --- | --- | --- |
| V146 | the maker's: tuba, pizzicato, clarinet, bassoon, slow strings, music box, harp | 13 dB, 0 of 40 | final |
| V162 | the maker's: strings, pizzicato, bassoon, harp, music box, clarinet, flute, timpani | 14 dB, 0 of 7 | final |
| V166 | none: rain and paper | 19 dB, 0 of 29 | final |
| V168 | the maker's, with a trumpet for the flute and an orchestra's snare | 14 dB, 0 of 6 | final |
| V170 | accordion, pizzicato, celesta, strings, clarinet, harp | 12 dB, 0 of 34 | final |

For the next films, free: oboe, viola, vibraphone, dulcimer, marimba, kalimba, banjo, recorder.
