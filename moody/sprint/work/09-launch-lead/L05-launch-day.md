# L05 · Launch day by the hour

Times are US Pacific, because Product Hunt's day starts at 00:01 PT (check on the site). "Gus" presses every button;
agents only prepare. One maker can't watch two launches well: **Product Hunt on day 1, Show HN on a later day.**

## Before (do not set a date until these are done)
Letters are pull requests in the Product engineer's `ready.md`; lists are in their `for-gus.md`. Both are on
`claude/sprint-10-product-engineer`. Nothing there is live until you merge and deploy it.

- [ ] First-day answers read and the marked choices made (`support.md`).
- [ ] Live: the free credits' line (A), and the pricing page with plan buttons (B). Until B is live, send launch links to
      `/#pricing`, not `/pricing/`.
- [ ] Live: "Create account" in view (F, M) and the page corrections (C, E, K).
- [ ] Lists 1 (pictures and video), 2 (one real purchase), and 4 (mail) done. List 3 (renewal) if you want it.
- [ ] A stranger signs up on a phone and a laptop, makes a picture and the free glimpse, opens the free Blender window,
      then hits the plan wall once; every message is true.
- [ ] Live: the home page says what the pricing page says about the free glimpse and Blender (`free-account.md`, end; `free-lines.patch`, `ready.md`, 24).
- [ ] Live: every page that names a cloud machine says it needs a plan (`first-hour.md`, "Before a date", 4).
- [ ] Spending caps looked at: the model and generation accounts, Modal. Decide the most a launch day may cost in free
      credits (300 credits = $3 of charged use per account, the free glimpse and Blender minutes included; 1,000 accounts = $3,000
      at most, less than that in real cost).
- [ ] Decide the two limits a crowd will meet: free-credit accounts per network per day (3 by default), and the daily
      spend on replies to visitors not signed in ($25 by default). Past the second, a visitor is told to sign in.
- [ ] Gallery slides rendered and uploaded in order (`L10-gallery.md`). Show HN text written by Gus. MCP and directory entries ready.
- [ ] Who answers hello@moody.tools that day.

## The day
| PT | Who | What |
| --- | --- | --- |
| 00:01 | Gus | Publish on Product Hunt, post the first comment |
| 00:15 | Gus | Open the page signed out; click through sign-up once |
| 07:00–12:00 | Gus | Answer every comment; note each bug |
| every hour | Gus | Look at: admin page (sign-ups, spend), Modal dashboard, Supabase, Netlify, Stripe, the inbox |
| 12:00 | Gus | Post on own accounts that Moody is on Product Hunt, asking for feedback, not votes |
| 14:00 | Product engineer (agent, if a session is running) | Turn the day's bugs into cards |
| 18:00 | Gus | Thank commenters, say what was fixed |
| next morning | Gus | Write what broke and what people asked for |

## If something goes wrong
| Symptom | First look | Do |
| --- | --- | --- |
| Site slow or down | Netlify status | The site is static; if the API is the problem, see below. Say so in the thread |
| Studio loads, nothing happens | Modal logs for `control` | Redeploy the last good version (Gus). Post one honest line |
| Sign-up fails | Supabase Auth logs, rate limits, email sending | Raise the limit, or ask people to use Google sign-in |
| Machines queue | Modal capacity | Say there is a queue; in-tab apps and pictures still work |
| Generation fails | The provider's status and account | Top up, or say video and images are delayed |
| Spend climbs too fast | admin page | Stop the free credits (below), keep paying users |
| "I got no free credits" | The network's daily limit, or the inbox had them before | Answer 16 in `support.md` |
| A claim is wrong | — | Correct it in the thread and on the page, the same hour |

## Stopping the free credits in a hurry
1. In Modal, Secrets, `moody`, set `MOODY_SIGNUP_GRANTS_PER_NETWORK` to `0`.
2. Deploy `main`: `addons/modal/selkies-modal modal deploy moody/control/app.py`.
3. Check: a new sign-up shows 0 credits. To give credits again, remove the variable and deploy.

Before you do it, know that whoever signs up meanwhile gets none later either, credits already given stay, and the site
goes on saying 300 until it is changed and built again. Say so in the thread. Read from the code, not tried.

## No launch email
The plan sends none. Moody records no one's consent to marketing and has no unsubscribe (`email.md` says what it would
need). Post on your own accounts instead.
