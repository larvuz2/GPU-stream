# A first visit after pull request #155

#155 was merged at 08:18 UTC on 26 December, before this check, so this is `main` (42d2f06) and the live site, not a
decision still open. Demo studio from `main`, live pages signed out, 1366x768 and 390x664 (phone emulation).

**In the first minute**

- **Home page (live):** nothing about the free video or Blender. The line under the box is the old one, and further
  down it says free credits make pictures and "Engines and video come with a plan" (bug 13).
- **A new, empty project (demo):** three ready starts above the kinds: a Blender script (takes a file), a low-poly car,
  and a game to play now. At both sizes they are in view and clear. No film start here; a film maker picks "Video".
- **Film, car, game (demo):** each sends at once and answers "This is the demo, so nothing is generated here". The
  Blender script start waits with the file and its sentence in the box until Send (`shots/14-start-with-file.jpg`).
- **When free work stops (demo, `no-plan` and `broke`):** one card says why, shows what was made, offers the plans and
  "Download everything". This is much better than a refusal in the chat.

**Is anything promised that the next step refuses?** Not seen. Two things could make it so, neither visible from here:

1. `/ai-video-generator/`, `/pricing/`, and others now promise one free video. The pull request says none opens until
   its database step (`moody/supabase/migrations`) has run. **Check that before sending people to those pages.**
2. The same for Blender without a machine, which needs rebuilt machine images, by the same description.

**Does it bring back one of bugs 1 to 12?** No. None of them was fixed on `main`, and 2 and 3 were seen again today (7
and 8 by code: their files did not change). Bug 1 is smaller now: a free account can make one short film. #155 does make some texts on the
Product engineer's branch untrue (their `ready.md`, "If #155 is merged").

**What demo mode cannot show:** any generated picture, video, Blender file, or game; the free video; real waits and
costs; the locked models of a free account; a real sign-up. A test account is still the only way to see them.
