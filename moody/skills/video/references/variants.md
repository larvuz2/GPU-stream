<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shared-body ad variants

Use this workflow when several cuts test their openings while sharing the offer, presenter,
and ending. For three 15-second vertical ads, cut three independent three-second openings and
one twelve-second body. Agree on what each opening tests, such as which problem it names or
which action appears first. Keep the audience, offer, CTA, and body fixed across the set.

Where the body tells a story, plan it and its openings to the beat map in the `storytelling`
skill's [packed stories](../../storytelling/references/packed-stories.md): each opening is its own
first 2 seconds, with its own question, and every one is answered by the same body.

## Reuse the references

1. Resolve the product URL, the project library, and the confirmed brand kit. Use the
   [brand skill](../../brand/SKILL.md) for an available kit and
   [commercials](commercials.md) for claims, product accuracy, and approvals. Inspect and import
   the real product photo, logo, and existing footage using their library tags. Use the person's
   approved claims and record their exact text and approval source. A product page or brief can
   supply context. Confirm any price, date, qualification, or performance claim before using it.
2. Reuse one versioned product record keyed to its source. Bind the same approved presenter
   reference and voice across the set, with their versions and the files or provider identifiers
   each depends on. Confirm use of a real person's likeness or voice before generating.
3. Put the offer, captions, and CTA into the edit as exact text. Place logos as supplied files.
   Set one handoff with matching framing, light, product state, voice level, and music. Finish
   the whole body including its mix and graphics once. Reuse it if the project already has it.
4. Make each missing opening as an independent shot in the approved style. Use the
   [generation reference](../../studio/references/generation.md) to pick the mode. Use a
   supplied frame for a locked composition, separate reference images for look and identity
   when the model can take them, and a closing-frame mode when the model supports a specific
   visual handoff. Check the live model's inputs and minimum duration. Trim any extra handles
   in the edit. Give each hook its own stable `save_to` tag. On interruption, keep completed
   results and rejoin outstanding work with the same inputs and tag before submitting a new take.

## Assemble the cuts

Export each edited take with the same square-pixel size, constant frame rate, and color
settings. Use MOV, MP4, or Matroska with one picture track. For delivery with sound, give each
take one mixed audio track whose start aligns with its picture. Include a silent track for a
silent opening on a body with sound. Where the person asked for no sound at all, set
`"audio": false` in the manifest's `format` or pass `--no-audio` to `check` and `build`.
Picture-only delivery also accepts sources with no audio. Place the files in the project and
create a `variants.json` in a run folder, for example `ads/spring-demo/variants.json`. Asset
paths and `RUN` are relative to the project root.

```json
{
  "schema_version": 1,
  "campaign": "spring-demo",
  "format": {"width": 1080, "height": 1920, "fps": 24},
  "product": {"id": "bottle", "version": "1", "source": "https://example.com/bottle", "assets": ["packshot"]},
  "presenter": {"id": "host", "version": "2", "source": "Approved presenter reference", "assets": ["portrait"]},
  "voice": {"id": "narrator", "version": "1", "source": "Approved voice take", "assets": ["vo"]},
  "claims": [
    {"id": "size", "version": "1", "text": "Holds 500 mL", "source": "Approved product brief"}
  ],
  "assets": {
    "packshot": {"path": "library/products/bottle.png", "version": "1", "tag": "@bottle"},
    "portrait": {"path": "library/people/host.png", "version": "2", "tag": "@host"},
    "vo": {"path": "library/audio/vo.wav", "version": "1", "tag": "@narrator"},
    "offer": {"path": "ads/spring-demo/body.mp4", "version": "1"},
    "demo": {"path": "ads/spring-demo/demo.mp4", "version": "1"},
    "problem": {"path": "ads/spring-demo/problem.mp4", "version": "1"},
    "question": {"path": "ads/spring-demo/question.mp4", "version": "1"}
  },
  "body": {"asset": "offer", "start_frame": 0, "frames": 288},
  "hooks": [
    {"id": "demo", "label": "Open on the action", "asset": "demo", "frames": 72},
    {"id": "problem", "label": "Name the problem", "asset": "problem", "frames": 72},
    {"id": "question", "label": "Open with a question", "asset": "question", "frames": 72}
  ]
}
```

Each `start_frame` is zero-based and defaults to zero. A record's `assets` can be empty
when its reference is a provider ID recorded in `source`. If the brief has no voice, record
that in the voice entry's `source` with an empty `assets` list. Keep the asset version and tag
with the exact imported file you used. An empty `claims` array means the ad carries no
approved claims. The assembler reads the supplied edited pixels and sound. The manifest
preserves the source records for reuse and review.

```text
cutroom variants check ads/spring-demo
cutroom variants build ads/spring-demo
cutroom variants build ads/spring-demo --only problem
```

`check` reads the source geometry, timing, audio, and reference paths without building. Each
`build` writes `RUN/out/<hook-id>.mp4` and `RUN/out/<hook-id>.json`, its export receipt, and
reports the selected cuts in manifest order with their running times and export SHA-256s.
Each receipt preserves the campaign, hook ID, label, references, approved claims, and asset
versions used for that build. The report marks reused pieces and exports. A completed piece
or export can be reused on retry. The builder verifies each new export carries the same encoded
body-picture packets and checks the final duration and audio format. For an export with sound,
the body mix is reused before the shared PCM is encoded with the opening into one AAC track.
Repeated builds reuse pieces with the same audio setting. The receipt records that setting.

For a note on one opening, keep its ID. Replace or recut that opening and update its asset
version and exact frame range. Use `--only` for the affected IDs. A shorter opening moves its
body boundary earlier and shortens that export. Keep the original opening frame count when
the placement still requires the original duration. When the shared body changes, build
without `--only` to refresh every export. Record each revision by export SHA-256.

Use `cutroom inspect` with the expected delivery properties and save the evidence beside the
cut. Review frames across the splice for face and product consistency, caption timing and
safe areas, and picture continuity. Use the transcript and audio findings to check timing,
levels, and gaps. Show playable cuts so the person can judge by ear how the voice, effects, and
music carry across the splice. Add placement rules with `cutroom check` when they are available.

```text
cutroom inspect ads/spring-demo/out/problem.mp4 --size 1080x1920 --fps 24 --duration 15 --audio required --out ads/spring-demo/out/problem.inspect.json
```

Use `--audio absent` in the inspection only where the person asked for no sound at all.

Keep and show the finished cuts with their IDs and labels, and tag them separately in the
project library. Keep a copy of the receipt with each approved or deployed revision for
comparison after later builds.

## Measure deployed variants

Read the [ads skill](../../ads/SKILL.md) before changing any campaign or placement. Join an
authorized deployment's platform ad or creative ID and placement to the receipt's `campaign`,
`id`, `sha256`, and `label`. Use the connected account's read-only reporting tools where
available. Capture audience, delivery dates, currency, spend, impressions, early retention,
clicks, and the agreed conversion outcome and attribution window. Compare a randomized split
when available, or match audience, placement, and delivery windows. Report retention and
conversion as separate measures with their denominators. Keep creative review scores with the
review and use measured results to judge campaign performance.
