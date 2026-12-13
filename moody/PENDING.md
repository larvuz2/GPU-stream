# Moody: pending

What is built but waits on something outside the code. Each item says what it waits on and what happens when that
arrives. Remove an item when it is done.

## Ads through Pipeboard

Meta Ads and Google Ads in the Socials panel's Ads group, the control plane behind them (`control/pipeboard.py`),
and the agent's `ads` tool are deployed switched off: without `PIPEBOARD_PARTNER_KEY` the tiles read "Soon" and
the agent has no `ads` tool.

- **Waits on:** Pipeboard accepting the Partner Program application.
- **When accepted:**
  1. Read the partner integration guide and correct what `control/pipeboard.py` assumes of the partner API (its
     docblock lists every assumption: the answers' field names, whether the connect link takes a return address,
     how a user or an account is removed, the tools that list ad accounts).
  2. Put the partner key in the Modal Secret `moody` as `PIPEBOARD_PARTNER_KEY` and restart the service.
  3. Connect one real Meta Ads and one real Google Ads account from a project, read its campaigns, and make one
     paused change through the approval card.
- **Open decision:** what a connected ad account costs a client. Pipeboard charges about $10 a month for each;
  nothing is charged in credits yet (`ads_charge` in `control/agent.py` is where a charge goes).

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
