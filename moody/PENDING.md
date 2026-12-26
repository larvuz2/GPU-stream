# Moody: pending

What is built but waits on something outside the code. Each item says what it waits on and what happens when that
arrives. Remove an item when it is done.

## Ads through Pipeboard

Meta Ads and Google Ads in the Socials panel's Ads group, the control plane behind them (`control/pipeboard.py`),
and the agent's `ads` tool are deployed switched off: without `PIPEBOARD_PARTNER_KEY` the tiles read "Soon" and
the agent has no `ads` tool. The key can be set now: with it, ads are open to the team's accounts alone
(`MOODY_TEAM_EMAILS`), and stay as without it for everyone else until `MOODY_ADS_FOR` is `everyone`.

The partner key is in hand, and the control plane speaks the Partner API as it answers (`control/pipeboard.py`'s
docblock, which also lists what is not yet observed).

- **Opening to everyone waits on:**
  - A paid slot: the partner pool has 0, so a project's Pipeboard user is on the free plan, with 30 commands a week.
    Buying one through the API is refused until Pipeboard turns that on (`api_slot_purchase_not_enabled`).
  - The owner's decisions: what a connected ad account costs a client, and who may connect one (every account, or those
    on a plan). Pipeboard charges about $10 a month for each.
- **Now, for the team:**
  1. Deploy the site and the control plane, apply `20270102000000_ads_forgotten.sql`,
     `20270105000000_ads_department.sql`, and `20270106000000_ads_empty_reading.sql` (before the control plane, which
     reads and writes what they add), see that `MOODY_TEAM_EMAILS`
     names the owner's account, put the partner key in the Modal Secret `moody` as `PIPEBOARD_PARTNER_KEY`, leave
     `MOODY_ADS_FOR` unset, and restart the service.
  2. From a team account, connect one real Meta Ads and one real Google Ads account from a project. See where the person lands after
     signing in, what each listing tool answers, and whether the partner key opens the MCP servers, and settle those
     entries of the docblock.
  3. Read a campaign, and make one paused change through the approval card.
  4. Set an ads plan, ask for the ads specialist's report, and see that the figures it keeps are the platform's: the
     campaign, the span, and the unit are its word (`control/ads_plan.py`).
- **Built with the plan:** the project's ads plan, the ads specialist, the log of changes with their reasons, and the
  figures behind the overview. The person approves every change.
- **Waits on the owner's decision:**
  - Changes Moody decides alone, and within which limits (`ads_decisions.decided_by` has the word `moody` for them,
    which nothing writes).
  - Reviews on a clock: no turn about ads starts without the person's message.
- **When ready for everyone:** set `MOODY_ADS_FOR` to `everyone` and restart the service.
- **Not built:** giving an account a slot and taking it back, and charging for one. An ad account's row has a `state`
  that takes another word for an account found and not yet switched on; nothing is charged in credits (`ads_charge` in
  `control/agent.py` is where a call's charge goes).

## Growth

A channel run toward a goal (`STUDIO.md`, Growth): the plan, the posts and their readings, theories, and the reviews
`auto` starts. It works where `UPLOAD_POST_API_KEY` is set; `auto` is for the team's accounts until
`MOODY_GROWTH_AUTO_FOR` is `everyone`.

- **Waits on:**
  1. Apply `20270108000000_growth.sql`, then deploy the control plane and the site.
  2. From a team account, post to a connected TikTok, Instagram, and YouTube, and see what Upload-Post's post
     analytics answers for each: which metrics arrive, the curve's shape, and how soon (`control/uploadpost.py`,
     `control/growth.py`, written from its documentation; no real reading has been observed). X's metric names
     are the least certain.
  3. Set a plan to `auto` with a small week, and watch one review start, post, and close.
- **Not built:** paid promotion of a post from a review (every ad change asks), and Discord, which gives no numbers.

## Mail through Resend

The welcome, the receipt, and the failed payment's note (`control/mail.py`) are deployed switched off: without
`RESEND_API_KEY` and `MOODY_MAIL_FROM` no mail is sent.

- **Waits on:** a Resend account with Moody's sending domain verified, the send log's migration, and the Stripe
  endpoint sending the invoice events.
- **When ready:** the steps under Mail in the README: the domain's DNS records, the key and the sender in the Modal
  Secret `moody`, `20270101000000_mail_sends.sql` applied, and `invoice.paid` and `invoice.payment_failed` added to
  the Stripe endpoint. Then sign up with a new address, pay for a plan in test mode, and see one welcome and one
  receipt arrive, and nothing more when Stripe resends the event; then buy a top-up and see its one receipt.

## Unreal Engine without a GPU

- **Not yet tried by a person:** the hand-over between the Builder machine and the Unreal Editor's GPU machine,
  end to end from the studio, and the Game view against the live service.
- **`play.moody.tools`:** waits on the domain being added in Modal and its DNS record. Then: deploy with
  `MOODY_PLAY_DOMAIN=play.moody.tools`, and set `MOODY_PLAY_URL` to it once `/healthz` answers there
  (the `MOODY_PLAY_URL` row of the README).
- **Before Unreal is promoted publicly:** Epic's Release Form and the royalty question (`UNREAL.md`).

## Clean-up

- The "CPU headless test" project and its play link, the `spikes/` folders of the workspace Volume, and the
  `skills-probe` Modal app are test leftovers.
