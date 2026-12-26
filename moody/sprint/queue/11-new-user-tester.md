<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: New-user tester

Checked at hour 0 against `main` (944046e) and pull requests #146, #148, and #149. Best first; order is the
Showrunner's, and a card keeps its id when it moves.

No test account has been supplied, so everything after sign-in is seen in demo mode only.

## T01 · The first minute on the live site

Laptop and phone, signed out, from a search page and from the home page: what is Moody, what does it cost, how do I
start? Time each answer.

## T02 · From sign-in to a first film, in demo mode

Everything a person meets until a film exists. Say what demo mode cannot show.

## T03 · The same on a phone

At 390 by 844, with touch.

## T04 · Every link and form a stranger can reach

The 57 pages of the sitemap: broken links, wrong prices or credits against `moody/catalog.json`, pictures that do not
load, text cut off. One slow pass, a second or more between pages. The false price promises are known (P06): do not
list them again.
