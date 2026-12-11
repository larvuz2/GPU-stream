<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The idea

How the idea of a Parable is found so that the product is its natural answer, and how it is
checked before a script is written on it. The check is the one step a Parable may never skip:
in the ads this format comes from, a check of 16 ideas found a term in the best-ranked ad that
no source in its field uses, a saying given to a physicist with no record of his saying it, and
stories told as history that no record supports. A viewer who looks one of those up stops
trusting the ad and the brand with it.

## What fits

An idea fits when the pivot can be written honestly in this form:

```text
You have felt <the effect>. Nobody showed you <why, or the counter-move>.
<The product> is where <the counter-move> happens.
```

- **The counter-move is what the product does.** After the illusion of explanatory depth, a
  study app that makes you explain fits; a flashcard app that only shows answers does not, since
  recognizing is the very trap the lesson names.
- **The lesson holds without the product.** Its honest conclusion does not argue against buying
  the product, and the product is not claimed to cure the effect unless the person has evidence
  it does.
- **The effect is one the viewer has felt.** A finding about lab rats or bond markets needs a
  bridge into a day they know before it can turn; one with no such bridge is a curiosity, not a
  Parable.
- **An idea product is the easiest fit**, and any product fits whose use is the counter-move to
  a known effect: a class you are afraid to join (the spotlight effect), a kit you build (the IKEA
  effect), a wait before you buy (mimetic desire), a weekend with less (Seneca's eighteenth
  letter), a measure that is not a target (Goodhart's law).

## Finding three

1. **Climb the product's ladder** (the `storytelling` skill) to the value line, and name the
   moment in the viewer's day the product changes: the night before an exam, the doorway of a
   first class, the cart before checkout.
2. **Ask what explains that moment**, in each field: a bias or an effect (psychology,
   behavioral economics), an incentive (economics), a practice (the Stoics and other
   philosophers), an episode where it happened at scale (history).
3. **Hand `research` the hunt**, with the moment, the product's counter-move, and this
   brief, so its report comes back in the check's shape:

   ```text
   Find five named ideas from psychology, philosophy, economics, or history that explain why
   people <the moment>, where <the counter-move> is the remedy. For each: the term exactly as
   its field uses it, or none if the field has none; who named or described it, in what work,
   and when; a link to the primary source (the paper, the book's text) and to one reliable
   secondary source; whether the term is technical or a popular coinage; any story usually told
   about it and whether a record supports it; any quotation usually attached to it and whether
   the person is on record saying it.
   ```

4. **Keep the three that fit best and differ in field**, run the check below on each, and show
   the three with their rows. Ask with `ask_user`, the three names as options and "Three more"
   last, the best fit as `recommended`.

The starter list below is a place to begin when the product's moment matches one; research
still confirms the row before the script is written.

## The check

Every name, attribution, quotation, number, and story the script will say gets a row, shown to
the person in the reply before they choose the idea, and again under the script:

| What is said | As said in the script | Source | Status |
|---|---|---|---|
| The term | "illusion of explanatory depth", psychology | Rozenblit and Keil, *Cognitive Science* 26(5), 2002 (link) | Holds |
| A story | The cake-mix egg | Told about Ernest Dichter; historians call his role unclear (link) | Told as a story |
| A quotation | "If you can't explain it simply ..." | No record of Feynman or Einstein saying it (link) | Do not use |

The statuses, and what each lets the script say:

- **Holds.** The term is the field's own, the attribution is on record, and the facts match
  the source. Say it plainly.
- **Paraphrase.** The words are a fair modern rendering, not the person's own. Say it as a
  paraphrase ("Seneca's advice, in short: ..."), or quote a named translation word for word.
- **Told as a story.** The story is old and widely told but no record backs it. Tell it as a
  story ("The story goes that ..."), and keep the lesson's weight on what is on record.
- **Popular term.** The name exists but was coined outside the field (by a journalist, a
  novelist, a popularizer). Say who coined it, or use the field's term instead.
- **Do not use.** An invented label, a quotation nobody is on record saying, a study that cannot
  be found, a number with no source. It does not go into the script in any form.

Rules the check enforces:

- **A term is the field's word, or no term at all.** Where the field has none, attribute the
  idea to who described it ("Stendhal wrote about it in 1822") rather than naming it yourself.
- **A quotation is words the person is on record writing or saying**, in a translation you can
  name; anything else is a paraphrase and is said as one.
- **A number in the lesson is the source's number**, with its unit and its population ("students
  in one study", not "people").
- **A real living person, or anyone whose face is known from photographs, is never pictured.**
  A historical figure from before photography is drawn as a figure of the period, never as a
  portrait claimed to be them.
- **Each source goes with the post.** The words of the post end with the idea's source in a
  line ("The idea: Rozenblit and Keil, 2002"), so a viewer who checks finds it.

## A starter list

Ideas the study checked against their sources. Each row's status is as of 2026-12-11; have
`research` confirm it before the script.

| Idea, as its field names it | Who and where | Status, and what to watch | Fits a product that ... |
|---|---|---|---|
| Mimetic desire | René Girard, *Deceit, Desire and the Novel* (1961) | Holds; the child who wants the toy another child picked up is Girard's own kind of example | makes people notice whose want they are acting on: a wish list with a wait, a budget, a slower kind of shopping |
| Illusion of explanatory depth | Leonid Rozenblit and Frank Keil, Yale, *Cognitive Science* 26(5), 2002 | Holds; people rated their understanding of devices such as zippers, explained them, and rated lower ([summary](https://en.wikipedia.org/wiki/Illusion_of_explanatory_depth), [paper's discussion](https://pmc.ncbi.nlm.nih.gov/articles/PMC3062901)) | makes people explain, teach, or write it out: study, training, documentation, tutoring |
| The IKEA effect | Michael Norton, Daniel Mochon, and Dan Ariely (2012) | The term holds; the cake-mix egg story usually told beside it is disputed ([Snopes](https://www.snopes.com/business/genius/cakemix.asp)): told as a story or left out | has people make part of it themselves: a kit, a meal box, a course with a project |
| The spotlight effect | Thomas Gilovich, Victoria Medvec, and Kenneth Savitsky (2000) | Holds; students in an embarrassing T-shirt guessed about half the room noticed, and roughly a quarter or fewer did ([abstract](https://pubmed.ncbi.nlm.nih.gov/10707330/)) | asks people to show up despite feeling watched: a class, a gym, a stage, a first post |
| Hedonic adaptation, and reference dependence | Philip Brickman and Donald Campbell (1971); Daniel Kahneman and Amos Tversky, prospect theory (1979) | Holds under these names ([summary](https://en.wikipedia.org/wiki/Hedonic_treadmill)); "the baseline trap", the name one ad gave it, is not a term anyone uses | brings variety, novelty, or a reset: travel, experiences, rotating subscriptions, saving instead of upgrading |
| Crystallization | Stendhal, *De l'amour* (*On Love*, 1822) | Holds; the word is Stendhal's, so say it | is about love, gifts, or seeing someone as they are: dating, anniversaries, letters |
| Rehearsing hardship | Seneca, *Moral Letters to Lucilius*, Letter 18 | Holds as Seneca's advice: a few days of the cheapest food and rough clothes, asking "Is this the condition that I feared?" ([text](https://standardebooks.org/ebooks/seneca/moral-letters-to-lucilius/richard-m-gummere/text/letter-18)). "Practicing poverty" is a modern label, and the rice and beans are a modern popularizer's, not Seneca's | strips life down on purpose: camping, a fast, a spending freeze, a digital detox |
| The state of nature | Thomas Hobbes, *Leviathan* (1651), chapter 13 | Holds; quote "solitary, poor, nasty, brutish, and short" whole, not trimmed | keeps order among people: community rules, moderation, contracts, security |
| The soul dyed by its thoughts | Marcus Aurelius, *Meditations* 5.16 | Holds as a paraphrase; quote a named translation word for word, or say it is a paraphrase ([text](https://lexundria.com/m_aur_med/5.16/lg)) | changes what people take in every day: media, reading, journaling, habits |
| The cobra effect | Horst Siebert, *Der Kobra-Effekt* (2001); the same pattern as Goodhart's law and Campbell's law | The term holds; the colonial Delhi bounty has no primary record, so it is told as a story ([summary](https://en.wikipedia.org/wiki/Perverse_incentive)) | measures what matters rather than what is easy to count: analytics, management, incentives |
| Semmelweis and handwashing | Ignaz Semmelweis, Vienna General Hospital, 1847 | The history holds: about 18% of mothers in his first clinic died in April 1847, under 2% after chlorine handwashing, and he lost his post ([summary](https://en.wikipedia.org/wiki/Ignaz_Semmelweis)). "The Semmelweis reflex" was coined in popular writing, so it is not introduced as psychology's term | asks people to change a habit for evidence: hygiene, safety, health, change at work |
| Epistemic curiosity; the information gap | Daniel Berlyne (1954); George Loewenstein (1994) | Holds under these names ([review](https://pmc.ncbi.nlm.nih.gov/articles/PMC4635443)); "epistemic drive" is not a standard term | feeds curiosity: learning, reading, documentaries, puzzles |
| Inoculation against manipulation (prebunking) | Sander van der Linden, Jon Roozenbeek, and colleagues | Supported; have `research` name the paper the script leans on | teaches people to spot a trick before it works: security training, media literacy, negotiation |

## Not to use

Each was found in the ads this format comes from:

- "The baseline trap", "the Velvet Cage", "epistemic drive" as a psychology term: invented or
  loose labels. Use the field's term from the list, or none.
- The rat in a jar of rice as an experiment: it is a fable passed around online. It may be told
  as a fable, said to be one, with no name invented for it.
- "If you can't explain it simply, you don't understand it" as Feynman's or Einstein's: no
  record of either saying it.
- Any team, credential, user count, or test result for the product that the person did not
  give and cannot show.
