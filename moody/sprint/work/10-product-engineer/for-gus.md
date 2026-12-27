<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus

Eight lists, and three answers for the launch after the fourth. None of the lists has been tried by an agent: no agent here can reach fal, Stripe, Resend, Modal, or the database.
Do 1 first: while the fal account is locked, nobody gets a picture or a video.

## 1. The fal account

fal's documentation says an account whose balance falls below its threshold is locked and its requests refused.

1. In Moody, signed in as yourself, ask for one picture. Note the minute.
   *You should see* a picture. If the tool line speaks of fal denying access, the account is locked or its key is bad.
2. On fal.ai, open the dashboard with the team or account you think is Moody's, and look at its recent requests or usage.
   *You should see* that request at that minute. If not, switch to your other fal team and look again: the one that shows
   it is the one the live service uses. No key has to be copied or shown. A refused request may not be listed, so if step
   1 failed, compare the balances instead: the negative one is the likely one.
3. In that account's billing page, add credits.
   *You should see* a positive balance, and step 1 working. If fal still says locked a while later, write to its support.
4. On the same page, turn on automatic top-up. fal's credits FAQ gives a threshold of at least $5 and an amount from $10.
   Pick a threshold above one busy day's spend. fal turns this off, and emails you, after repeated failed charges.
   *You should see* the threshold, the amount, and the card.

fal's pages could not be opened from here; these limits come from search results of them, so trust the page over this list.

## 2. One real purchase

Two things are not as the card put it. A plan adds **no credits to the balance**: it opens a weekly allowance (Lite is 462
a week). And a refund in Stripe **takes nothing back in Moody and does not end the plan**; canceling does.

Before you start: the live service holds live keys, and the plans are on sale.

1. Open the admin page, Pricing strategy, and under Stripe press "Sync to Stripe".
   *You should see* "N in place" and no "failed". It also reports webhook events that are missing.
2. In Moody, open Settings, then Billing. Note the credits shown, and buy the cheapest plan with your own card. The
   catalog lists Lite at $20 a month; the page shows any newer price or promotion, and Checkout must show the same.
   *You should see* Checkout, then Moody again with the plan named and a weekly usage bar. Extra credits have not moved.
3. Check it settled once. In Stripe, open the subscription: one subscription, one paid invoice. In Workbench, under
   Webhooks, open the endpoint, choose the `checkout.session.completed` event, and resend it.
   *You should see* a 200 answer, and nothing change in Billing: same plan, same allowance, same credits.
4. Ask the agent for something small.
   *You should see* the weekly bar move and the extra credits stay.
5. Undo it, in this order. In Stripe, cancel the subscription **immediately**; then refund the invoice's payment in full.
   *You should see* Billing without a plan and your credits as they were in step 2, and in Modal's logs a WARNING that the
   charge "reverses invoice ...; no credits move". That warning is expected.

## 3. A renewal, in test mode

Do not put a test key in the live Modal Secret: live customers' events would then be refused until it is changed back,
and test customers would be written into the live database. It needs its own Modal environment with a Secret `moody`
holding the sandbox's key and webhook secret, its own Supabase project with every migration, and the site built against
both. That is real setup work; the scripted Stripe tests already cover a renewal, so you may prefer to watch your first
real subscriber's renewal instead. If you do set it up:

1. Buy the cheapest plan there with Stripe's test card 4242 4242 4242 4242.
2. In the Stripe sandbox, open that subscription, press "Run simulation", and advance to just past the renewal date.
   *You should see* a second paid invoice, and `invoice.paid` and `customer.subscription.updated` answered 200.
3. Reload Billing. *You should see* the same plan with a renewal date a month later, and the extra credits unchanged: a
   renewal grants none. With mail on, one more receipt arrives.

Ending a simulation deletes its customer and subscription from the sandbox.

## 4. Turn mail on

About ten minutes of work, plus the wait for DNS. The steps in the README's Mail section match the code.

1. **Database.** Apply `moody/supabase/migrations/20270101000000_mail_sends.sql` if it is not applied yet.
   *You should see* an empty table `mail_sends`. Without it no mail goes out, only a WARNING in the log.
2. **Resend.** Make an account, open Domains, add `moody.tools`.
   *You should see* a list of DNS records.
3. **DNS.** Add exactly those records where `moody.tools` is managed. If there is no `_dmarc` record, add a TXT record
   `_dmarc` with `v=DMARC1; p=none;`. *You should see* the domain turn "Verified", in minutes or hours.
4. **Key.** In Resend, API Keys, make one with sending access only, for that domain. In Modal, Secrets, `moody`, add it as
   `RESEND_API_KEY`, and add `MOODY_MAIL_FROM` as `Moody <hello@moody.tools>`. Replies go to that address, so make sure
   someone receives it. `MOODY_SITE_URL` must be there too; it is if payments are on.
5. **Stripe.** In Workbench, Webhooks, the live endpoint, add `invoice.paid` and `invoice.payment_failed`.
6. **Restart** by deploying `main`: `addons/modal/selkies-modal modal deploy moody/control/app.py`.
7. **Check.** Sign up with an address Moody has never seen. *You should see* one welcome, and `Mail welcome sent to
   account` in Modal's logs. Accounts that already exist get no welcome. The purchase in list 2 then sends one receipt, and
   resending `invoice.paid` from Stripe sends no second one. If a log line says a mail "was refused", it names the reason.

Doing this before list 2 lets one purchase check both.

## Three answers for the launch

**Stopping the free credits in a hurry.** In Modal, Secrets, `moody`, set `MOODY_SIGNUP_GRANTS_PER_NETWORK` to `0`, and
deploy `main` (`addons/modal/selkies-modal modal deploy moody/control/app.py`) so that running servers read it. New accounts
then get none. *You should see* a new sign-up with 0 credits. Four things to know: it is decided once per person, so someone
who signs up meanwhile gets none later either; credits already given stay; the site goes on promising 300 until it is
changed and built again; and the replies a visitor gets before signing up are a separate cost, capped by
`MOODY_GUEST_DAY_USD`. To give credits again, remove the variable and deploy. Read from the code, not tried.

**Unsubscribing from marketing mail.** There is none, because Moody sends no marketing mail. It has three mails: the
welcome, the receipt, and the failed payment. None has an unsubscribe link, and nothing records who agreed to marketing or
who left. So do not send the launch email to Moody's accounts from this system. Use a mailing service with its own
unsubscribe, and only people who agreed to hear from you.

**The public address of the MCP server.** There is one: the API's address with `/mcp` at the end. Going by the README it is
`https://gus-65846--moody-control-api.us-east.modal.run/mcp`; it was not opened from here. The exact one is in Moody, in
Settings, Connections, in the command for Claude Code. It needs a key from Settings, API keys. For a directory listing you
may prefer an address on moody.tools: that one names your Modal account and changes if the service moves.

## 5. What #155 needs before its promises hold

The live pages now offer a free account one short video. By #155's own notes none opens until its database step has run.

1. **Database.** In Supabase's SQL editor, run `moody/supabase/migrations/20270109000000_free_taste.sql`, if it was not run with the merge.
   *You should see* an empty table `free_clips` in the table editor.
2. **Images.** Rebuild the workspace and Blender images as `addons/modal/README.md` describes. Blender without a machine needs them.
3. **Check.** Sign up with an address Moody has never seen and ask for a five-second video.
   *You should see* a video with sound, and no word of a plan. If a plan is asked for, step 1 is not done.
4. **Scheduled tasks (#154).** In the same editor, run `moody/supabase/migrations/20270109120000_scheduled_tasks.sql`, if it was not run with the
   merge; then deploy the control plane and the site. *You should see* "Scheduled" in a project's right column, and a task set for a few minutes
   ahead run at its time. Without the step, #154's notes say, its pages answer with an error and the rest works as before.
5. **Sketches (#159).** In the same editor, run `moody/supabase/migrations/20270110000000_sketches.sql`, if it was not run with the merge, and rebuild
   the workspace and Blender images once more if step 2 was done before #159: its kits are in them. *You should see* a drawing beside a new message
   within seconds. Without the step, `moody/README.md` says, no sketch is drawn and the rest works.

## 6. The terms page

It still says that video needs a paid plan. `terms.patch` corrects that one sentence and the page's date; read it, change the date to the day you
publish, and apply it with `git apply`. Best together with the pull request.

## 7. The first screen of two pages, on a phone

Our films lead to `/text-to-animation/`, and its first screen on a phone does not say what a first try costs. `cost-line-box.patch` adds that sentence, and puts the prompt box right
under it, above the long paragraph; `/ai-film-maker/` gets the same order. Look at `shots/s20-cost-line.jpg`: left is now, right is with the patch. I recommend yes.

After the pull request is merged: `git apply moody/sprint/work/10-product-engineer/cost-line-box.patch` (from this branch), instead of `p31-box.patch`, never both.
*You should see*, on a phone at `/text-to-animation/`, the heading, the sentence about the free video, and the box with its button.

## 8. The home page, for whoever comes from a film

Every film ends on moody.tools and asks the viewer to chat, and its first screen has no word "chat". `film-visitors.patch` puts an example in the empty box: "Chat it here: a
short cartoon of my cat falling off the table". Look at `shots/s23-film-visitors.jpg`: left is now, right is with the patch. I recommend yes, once you have sent
that prompt from a new account and seen a cartoon come back.

Before or after the pull request: `git apply moody/sprint/work/10-product-engineer/film-visitors.patch` (from this branch).
*You should see* the example in the box on the home page, and the button where it was.
