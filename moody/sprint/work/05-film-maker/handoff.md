<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V82's hand, V94, and V98 are with the Gatekeeper).
2. **V102** (butter side down) or **V90**, from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75**: passed.
- **V82** (shift 20): the hand repaired. The thumb lies across the fist wherever `arm` draws one. Only the picture was
  drawn again; the Sound designer's final sound is copied under it unchanged (audio stream MD5 equal). `media/V82.*`
  here is now the one to use. Checked in stills at 0.2, 1.5, 4, 8, 14, and 15.5 s.
- **V94** (shift 20): 26.8 s. New invitation, "Ever been locked out? Chat that night into a cartoon." (`swap`, ledger:
  new); "Inside this lock"; "lifts them wrong"; the cat walks in while the invitation is spoken. Draft sound.
- **V98** (shift 20): new, 29.6 s, a cat with nothing to hold, then the four arm moves on an office chair. `v98/cat.cpp`
  (our own painter, balls and capsules in 3D), `v98/make.py`, `v98/design.md`; about 2 minutes on 4 cores. Draft sound,
  -13.7 LUFS, -2.0 dBTP, 6.3 MB, accordion, upright bass, vibraphone, felt piano. Dials count each half's turn; a mark
  on the floor keeps each round's gain.

## Weakest parts of V98

- The cat's roll reads mostly from the belly, legs, head, and dials; the body itself is one color all round.
- The person is built of plain capsules; the head from behind, under "Open moody.tools", is mostly hair.
- The twist angles and the gain per round are the drawing's. Nobody tried the chair trick (L49).
- From 13.6 s the chair scene is one view.
- Voice made with `say.py`, not the Scout's `read_aloud.py` as the queue now asks; captions are timed by line only.

## Checks

- `look.py` flags nothing on V94 and V98. V98: sheet, hook, strips of the roll, landing, and chair; hands and face
  enlarged. The last strips of the roll and landing were seen before the thumb, face, and cat-position changes, which
  touch only the chair scene.
- `ledger.py check` on both invitations: new. `ruff check` and `codespell` pass; `pre-commit` is not installed.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), any outside source or live page.
- `factory/tools/setup.sh` still stops when extracted alone; its `apt-get` and `pip` lines were run by hand.

## From other seats

- Gatekeeper: V82 (hands only), V94 (its three changes), V98 (new).
- Sound designer: mix V94 and V98. V94 turns as before up to 20.7 s; door 21.55 to 22.7, cat looks 22.35, walks
  22.9 to 25.0, looks back 25.6. V98: paws paddle 0 to 2.2, front turns 4.1 to 7.6, swap 8.8, lands 11.4, vase breaks
  11.2, cat walks off 12.75, walks in 13.4 to 15.6, feet up 14.5, swings 17.9, 22.0, 23.25, cat shakes its head 23.9.

## For Gus

Nothing.
