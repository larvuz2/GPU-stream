<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Is a plain last line understood? (K33): the rule, written before any reader was asked

**What is shown.** V114, V115, V116, and V121, each with three last lines (`lines.json`):

- **A**: the film's own line ("Chat its wait into a cartoon.");
- **B**: a plain sentence with "describe" or "type", and "in a chat";
- **C**: B with "to Moody" in it.

The voice says the line, then "Open moody.tools." The caption lies under one plain panel in all three, so that only the words differ (`make.py`).

**Who reads.** Twelve fresh agents (`sonnet`), each all four films, each film with **one** line: sixteen answers for each version, and each version of a film stands once in each place of the order (`readers.json`). They are not told what this is
for (`reader.md`).

**Who judges.** One more fresh agent gets the answers shuffled, without film, version, or this page, and says yes or no to four things:

- *do*: the reader knows that they are to tell, type, or describe something of their own, in words, to a chat;
- *where*: the reader takes it as settled that this happens at moody.tools or with Moody. A doubt, or "which chat?", is a no;
- *back*: the reader knows that a cartoon, film, or video about what they told comes back;
- *once*: the reader did not have to read the line twice, and calls no part of it odd, broken, or meaningless.

**What counts.** An answer is **clear** when all four are yes. Out of sixteen:

- **The plain sentence holds** if B has at least five more clear answers than A. **It is refuted** if B has no more than A. Between the two, the test **says nothing**.
- **Naming Moody holds** if C has at least five more than B, and is refuted if it has no more than B.
- If A alone has thirteen or more, there is nothing here to repair, and the test says so.
- Each of the four is also counted by itself. A difference of five in one of them is named beside the result; smaller ones are not read as anything.

**Known beforehand.** One model reads stills and written words, and nobody hears a voice. B and C also open with a slightly shorter question in V115 and V121, and end on the clipped ", get a cartoon", since a line may have sixteen words at most: so A
against B compares whole lines, and only B against C compares one thing. In V116, A promises a film and B and C a cartoon. Asking whether they read it twice invites a yes. A reader's second film comes after an address
already seen, so the first films are also counted alone. Would they go? Not asked: 0 of 48 said yes in K29.

# The result

By the rule: **it says nothing about the plain sentence, and naming Moody is refuted.** Clear answers, all four yes: A 0 of 16, B 1, C 0. *Once* decided it: nearly every reader called some words of every line odd.

| Of 16 answers each | A, the film's own | B, plain | C, plain, to Moody |
| --- | --- | --- | --- |
| **clear**, which decides | 0 | 1 | 0 |
| *do*: tell a chat something of your own | 12 | 16 | 16 |
| *where*: at moody.tools, or with Moody | 5 | 3 | **11** |
| *back*: a cartoon or film about it | 14 | 16 | 16 |
| *once*: read once, nothing odd | 0 | 3 | 0 |

- **One difference reaches five**: *where*, C over B by eight. The other three stay below it. First films alone, of four each, *where*: 1, 0, 2.
- **It has a price**, and that is why C fails: fifteen of its sixteen readers ask who or what Moody is, a bot, a person, or an app.
- **By film**, in A, B, C of four each: *do* is 4 everywhere but V115's own line, 0 ("Dare a chat to film them": nobody saw that one tells it something). *Once* is 0 everywhere but V114 in B, 3.

What follows was read out of the answers afterward, by me, and no rule was set for it:

- **In A all sixteen stumble over what is done with the chat**: "chat its wait into", "message a chat", "dare a chat". "Broken" is their word for it again and again. T43 saw the same.
- **In B the stumbling moves to the other words**: "What wobbles in your week?", "fool us too", "describe its wait" (heard as "weight"). V114's question, "Where's your old shirt now?", is the only one in everyday words, and three of its four readers had nothing to object to.
- So a plain second half does not save an odd first half. That is a guess from one film of four.
- Several ask what to do if it never happened to them: a bag that landed first, wheels that fool.

`answers.csv` has every answer and what the judge said of it. The judge could tell the versions apart where a reader quotes the line. Each reader found the text of `reader.md` as a file in their folder.
