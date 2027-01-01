<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Commercials

An ad: a product, a brand, or an event, at a length fixed to the second, for placements that are
named before anything is shot. A short ad is made on the road its look takes; a campaign with a
brand library is made the way a film is, by the `movie` skill. This file says how it opens and
where it differs.

## The opening card

What is advertised is read from their words: a product, a brand or a service, or an event. A
short ad (6 to 60 seconds) is made on the road its look takes, drawn in code, `cinematic`, or
an [animated short](animated-short.md); an ad that teaches one idea before it sells is a Parable ([parable.md](parable.md)). The
product's photo and logo, where they attach them, become its library entries. An ad of a minute
or less that tells a story is written to the beat map in the `storytelling` skill's
[packed stories](../../storytelling/references/packed-stories.md), at the length they asked, with
the product arriving as the turn by the halfway point.

Where a style is settled (the state's "Video style" line, a style they named, an ask whose road
is its look, material they brought, or "just make it"), there is no
picker: say in one line what
you are making and start, with the words shown. Otherwise the look is chosen on the film card and
nowhere else: one message with one line (a told story's brief card stands in for it), one picture
of their strongest moment in the style you recommend (`generate_image`, `resolution="1K"`), a
face for each lead, and the card with a `look_picker` on it (the `cards` skill has its fields).
No video is made before it is locked, and another pick redraws the picture and faces. It offers
art styles, hyper-realistic (`mf-hyperreal`) and 3D animated (`mf-3d`) first, then three to five
more, with lights and colors, that suit the product, with `"scene": "place"`. An ad drawn in code
offers drawn styles from `video_styles` on a `style_picker` instead. An ad with a story of its
own shows its brief first, on a card to read, in place of the line (the `cinematic` skill's
opening).Length, frame, platform, and audience are decided from the ask and said, never asked.

A campaign with a brand library, many placements, or the product rebuilt in its every view is
longer work, the `movie` skill's, and learns the rest in the order below.

## What to learn, in order

1. **What it is for**, read from their words.
2. **The thing itself**, on one card, in longer work; a short ad takes what they wrote and attached. For a product, as written here; for a brand or a service,
   leave the photo out; for an event, replace the photo with a field for its date and place.
   A photo they upload becomes the product's library entry, and its picture is the reference
   every shot follows.

   ```json
   {
     "title": "The product",
     "components": {"type": "stack", "children": [
       {"type": "field", "id": "name", "label": "What is it called?", "required": true},
       {"type": "field", "id": "promise", "label": "The one thing the ad should say", "lines": 2},
       {"type": "upload", "id": "photo", "label": "A photo of it", "accept": "image", "section": "Products"},
       {"type": "upload", "id": "logo", "label": "The logo", "accept": "image", "section": "Brand"},
       {"type": "pick", "id": "length", "label": "Length", "options": [
         {"value": 6, "label": "6 s"}, {"value": 15, "label": "15 s"}, {"value": 30, "label": "30 s"},
         {"value": 60, "label": "60 s"}], "value": 30},
       {"type": "field", "id": "website", "label": "Your website (optional)", "placeholder": "acme.com"},
       {"type": "text", "tone": "muted", "text": "Moody reads your logo, colors, and fonts from it."}]},
     "submit": "Start the ad",
     "waits": true
   }
   ```

   Each upload answers with the entry it made, `{"tag", "name", "kind"}`, or nothing where they
   skipped it. Give the entry its one-sentence description with `library_upsert`, and look at it
   yourself with `library_look` before you write a word about how the product looks.

   The website field and the line under it are there only where `brand_kit` is among your
   tools; leave both out otherwise, and leave both out where the turn's state already carries a
   brand kit, which the ad then uses without asking again. A `website` in the answer is read
   with `brand_kit` before the concepts, the kit is confirmed with the person on one card, and
   the ad is built with it: the `brand` skill has the card and how the colors, logos, and fonts
   go into the work. A logo they also uploaded is the one that counts.
3. **What it does for them.** Climb the `storytelling` skill's ladder yourself from the promise
   they wrote: what the product is, what that does for the viewer, why that matters to them.
   Say it back in one line ("The ad is about the parent who still has patience at 6 pm; the
   supplement is how") and go on. Ask only where the promise gives you nothing to climb from.
   The ad is told at that life, not at the product's features.
4. **Where it runs**, as one question: "Online, widescreen", "Social feeds, vertical", "Both: a
   widescreen ad and a vertical cutdown", "Television or cinema (tell me the spec)". Recommend
   both for anything that runs online. The placements set the aspect ratios, and cutdowns are
   planned now, not found later.
5. **The idea.** Pitch three concepts at once in the `storytelling` skill's concept form (a
   format viewers know and what they cannot predict in it, the question opened in the first two
   seconds, the retell line, what the sharer gets to say), each told at the top of the ladder,
   with the ad's structure for its length (the `movie` skill's story.md, "Commercial": the hook,
   the product as the turn, the proof, the brand and the call to action). Ask which to make.
   An idea or a script the person brought is theirs: make it as they have it, and offer the
   steps only as suggestions.
6. **The look**, on the ad's card, unless the opening settled it; the ad on one card, as the
   `cinematic` skill's [opening](../../cinematic/references/development.md) has it: its script in
   numbered lines, one key picture with the product in it, made from the product's own photo, and a
   face for each person in it.

## Where it differs from a film

| | A film | A commercial |
|---|---|---|
| First in the library | The characters | The product and the brand: sections Products and Brand lead the list. A real product is never redesigned: its uploaded photo is the reference, and `production-design` builds its views from it |
| Length | About right | Exact. The script is written against a clock (second by second: picture, sound, words on screen), the finished voice then moves those seconds, and the shot list's cut lengths add up to the length |
| The first seconds | A scene can build | The hook is in the first 3 seconds and opens a question; the product is never the hook and has appeared, as the turn, by the halfway point ([first-seconds.md](first-seconds.md)) |
| Words on screen | Titles in the edit | Every claim, price, and date is the person's, typed by them and read back letter by letter before the final export. Say only what the brand can stand behind |
| Labels and logos | Generated as concepts | Never generated into a shot. The real logo's own file is the end card, a clip of the cut; a real label or logo over a shot is laid in FilmCraft, so plan pack shots with room for them |
| The product's own screen | Rarely in it | Part of the story where the product is software: a press on it changes the film on that frame, beside or over the picture, never a slide between two shots. The real one, readable on a phone (the `studio` skill's `references/one-piece.md`, which also has how the words of the voice time the whole ad) |
| Voice and music | The shots' own sound and lines, and one score over the cut | A voice-over and a music bed made with `generate_audio`; the `sound` subagent makes versions to compare |
| Versions | One | One per placement and per length: generate the hero shots in each aspect ratio, and reframe the rest in the edit |

## The default pipeline

| Stage | Who | First engine |
|---|---|---|
| Concept and script to the second | You; `research` for the market, the competitors, and each placement's current specification | None |
| The product's views from the uploaded photo, the places, the people's sheets | You, in one message; `production-design` and `character-design` for more than about six entries at once | None |
| Voice-over and music, as versions to compare | `sound` | None |
| Tests: the product in motion, in the light of the ad | `animation` | None |
| Shot list, then shots | You, `review` before the lock, then `animation` | None |
| The edit: the cut at exact length, the end card, voice and music, each cutdown | You with the `cutroom` skill, or the Cut Room agent | The Cut Room, when the takes are selected |
| The real label or logo over a shot, where the ad has one | You with the `filmcraft` skill, or the FilmCraft agent | FilmCraft, on the approved cut |

## The person's decisions

The concept, the script with the exact wording of every spoken line and every word on screen,
whether the generated product matches the real one, the voice, the music, the end card, the cut
at its exact length, and each cutdown.

## Retakes

An ad is few seconds, so its time goes into retakes: a product has to match, and a take that
gets it wrong is made again. Settle the product as stills first, test it in motion at the lowest
resolution, and keep the highest resolution for the shots that show it close. A 30-second ad is
about 40 generated seconds with handles.

## What is not possible yet

- **A label, a logo, or a price is not generated correctly.** Image and video models draw
  letters unreliably. The real logo goes in as its own file, on the end card; over a shot, the
  real ones are laid in FilmCraft.
- **A take is whole seconds, four at least.** The exact length is made in the edit, not by the
  generation.
- **Broadcast delivery has not been verified.** The Cut Room renders an H.264 MP4 at -14 LUFS,
  a level for the web. A master for television or cinema is FilmCraft's export, verified no
  further than the presets the `filmcraft` skill lists: ask for the station's or the
  distributor's specification and check the export against it with the person.
- **A real person's likeness or voice, and another brand's marks, need permission.** Ask whose
  they are and whether the person may use them before you generate with them.
