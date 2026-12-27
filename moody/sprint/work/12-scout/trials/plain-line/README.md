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
