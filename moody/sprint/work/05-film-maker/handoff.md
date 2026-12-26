<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V60 has none yet).
2. The next card in the Showrunner's queue: **V66**, the elevator, not started. Then V50, V34.

## Done

- **V25 to V30, V32, V33, V49, V55**: passed. V32's verdict has one note "not for this alone" (two scarves from 13.25
  to 13.5 s); left as it is, since its final mix is on the present picture.
- **V60** (shift 11): new. "The robot and the umbrella": V55's robot rolls along in the rain under a red umbrella,
  sees the bird soaked on a wire, runs its arm out like a telescope to hold the umbrella over it, gets wet, and gets a
  leaf for a hat. The leaf is afloat in the first frame. 19 s, `v60/umbrella.cpp` and `v60/make.py`, about 17 minutes
  to render at 1080x1920 on 4 cores. Draft sound, -14.0 LUFS, -1.6 dBTP. 11.8 MB, close to the 12 MB limit: a mix
  copies the picture.

## For the Sound designer (V60, times in seconds; `v60/make.py` has a draft)

Rain throughout, softer at 11 to 13; wheels in water until 2.7; sorry chirps 3.35; sneeze 4.66; umbrella-bird-umbrella
looks 5.45 to 8.15; arm ratchets out 8.75 to 9.5 and 9.8 to 10.65; bird shakes 11.1 to 11.65; glad tune from 12; bird
flies down 13.0 to 13.9; leaf leaves the puddle 14.18; flies up 14.2 to 15.1; hat lands 15.2; robot glad 15.55; bird
flies back 15.95 to 16.8; happy chirp 17.3; both settled 17.6 on.

## Weakest parts

- V60: at 4 to 5 s, close on the bird, a corner of the umbrella and of the robot's head is cut off at bottom left.
  The houses are still simple, if less boxy than V55's. In the last wide shot the robot is about a quarter of the
  width. "Moody draws films in code" is small (56 px). The arm's tubes read more as one pole than as a telescope.

## Checks

- V60: `look.py` flags nothing. One-a-second, hook, and safe-zone sheets looked at; frames stepped through at the
  bird's flight down, the leaf pickup, the hat, and the flight back (every third frame, not every one, at 180 px
  wide, of the picture without captions). ruff and codespell pass through `pre-commit` (run with `uvx`).
- The claim is the one V55 makes; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured). The arm running out and the
  bird's shake were seen in stills only.

## From other seats

- Sound designer: mix V60.
- Gatekeeper: judge V60.

## For Gus

Nothing.
