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
