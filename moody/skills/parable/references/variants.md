<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Versions, cutdowns, and where it runs

How a second and a third Parable are made to test against the first, how a 60-second Parable is
cut to 25, and what each platform asks of an ad made with AI pictures and a synthetic voice.

## What the source tested

The advertiser this format was studied from held its scripts fixed and changed the packaging
around them, one thing or a few at a time:

- **The same story with a new hook**: the paradox moved to the first sentence, the setup after
  it, which moved the name ten seconds later.
- **The same words in a new look**: a crimson storybook remade as pop psychedelic, a tarot deck
  as a crimson storybook, the same script under new pictures.
- **The same words in another voice**: a British narrator for an American one.
- **The first line and the end card**: the line on screen changed, an end card added.
- **A new idea is a new ad**, and the product half is reused in every one of them, in words and
  in pictures: three of its ads ended on the same sequence of product pictures.

## Making a version here

Make the first Parable whole, then each version by changing one thing, so its numbers can be
read against the first. Keep each as an edit of its own (the `cutroom` skill's editing.md: copy
the edit's folder, then change the copy, whose rendered pieces come along).

| The version | What changes | How |
|---|---|---|
| A new hook | The first one or two lines and their pictures | A new voice part for the hook, laid again with the other parts as they were; the word times read again; the first clips replaced and the rest moved by the difference |
| A new look | Every picture; the voice and its timing stay | A new style line, the stills made again from the same table, each clip replaced in its place (`replace` keeps the place and the length) |
| Another voice | The narration, and with it every length | The parts made again in the chosen voice, laid, timed, and the clips re-timed to the new word times |
| A new first line | The line at the top | The vertical cutter run again with another `--hook`: the cheapest version to make |
| A new idea | The lesson half | A new Parable from stage 2, with the same product half, voice, music, and closing pictures |

A version changes one of these; two at once tell nothing. Name what it tests in its library entry,
as the `video` skill's Social Media reference records a post ("What each post teaches"):
`metadata.test` is the one change, and the numbers the person brings back go on the same entry.
A verdict waits for the platform's own reporting over a few days, never a first hour.

## The 25-second cut

Made from the 60, as its own short script on the clock in script.md: the hook that is already
the example, the name, the rule, one everyday case, a pivot of one sentence, the short product
half, and the close. It is spoken again as a whole, not cut out of the long voice track, since a
sentence cut short in the middle sounds cut; its pictures are the long version's, fewer of
them. Show it as a script table first, like the long one.

## Where it runs

Vertical 9:16, sound on, in a paid feed: Facebook and Instagram, where the studied ads were
found in Meta's ad library, and the same shape on TikTok and YouTube Shorts. The ad runs under
the brand's own account and the platform's "Sponsored" label; no tool of yours places it.

## What the platforms require

As read on 2026-12-11. These rules move: before delivery, hand `research` the platforms the
person will run on and ask for the current rule on AI-generated content in ads, deceptive
interface elements, and claims, with the page and its date. Tell the person what to switch on;
do not rely on this table alone.

| Where | The rule, as of 2026-12-11 | What it means for a Parable |
|---|---|---|
| TikTok | Ads whose images, video, or audio are fully AI-generated, a synthetic voice included, need TikTok's AI-generated content label or the advertiser's own clear disclaimer, caption, or sticker; undisclosed AI content is rejected or restricted. No fake buttons or interface elements, no deceptive language to lure clicks, no promised or exaggerated results, no public figure's likeness or voice without permission ([policy](https://ads.tiktok.com/help/article/tiktok-ads-policy-misleading-and-false-content)) | Every Parable needs the label switched on when the ad is set up, or a line of disclosure in the post. No post-style header, no promise the product cannot keep |
| Meta | Meta labels AI-made ads itself ("AI info", inside "About this ad" since June 2026), and reads industry signals such as C2PA from other tools; a duty for the advertiser to disclose was found only for social-issue, electoral, and political ads ([Meta](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/)) | No disclosure duty for an ordinary product ad, unless the lesson strays into politics or a social issue, which history and "how people are manipulated" can |
| X (if a post is shown) | A post shown in an ad must be real and unmodified, and its author's explicit permission is needed to use it to promote a product ([display requirements](https://docs.x.com/developer-terms/display-requirements)) | Only the person's own post, or one whose author agreed in writing |
| United States, FTC | An ad must be recognizable as an ad; a format that makes it look like independent content can be deceptive ([enforcement policy statement](https://www.ftc.gov/system/files/documents/public_statements/896923/151222deceptiveenforcement.pdf), 2015) | The brand speaks as itself: no invented fan, no reposted-by-a-stranger frame |
| European Union, AI Act Article 50 | From 2 August 2026, content that resembles real people, places, or events and would falsely seem authentic (a deep fake) must be disclosed ([Article 50](https://artificialintelligenceact.eu/transparency-rules-article-50/)) | Illustrated storybook pictures and an invented narrator are not deep fakes; a photorealistic historical scene or a real person's likeness or voice would be |

The words of the post end with the idea's source ([ideas.md](ideas.md)), and, where the person
does not switch on a platform's label, with a plain line such as "Pictures and voice made with
AI."
