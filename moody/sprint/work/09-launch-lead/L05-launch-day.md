# L05 · Launch day by the hour

Times are US Pacific, because Product Hunt's day starts at 00:01 PT (check on the site). "Gus" presses every button;
agents only prepare. One maker can't watch two launches well: **Product Hunt on day 1, Show HN on a later day.**

## Before (do not set a date until these are done)
- [ ] First-day answers read and the marked choices made (`support.md`).
- [ ] The home page and sign-up dialog say the free credits are for first pictures, not films (tester's bug 1).
- [ ] "Create account" is no longer cut off in the dialog after the first prompt (tester's bug 2).
- [ ] The generation provider's account is checked, and automatic top-up is on.
- [ ] The Product engineer's page corrections are live (some pages still promise what the agent does not do).
- [ ] A stranger signs up on a phone and a laptop, makes one picture, and hits the plan wall once; every message is true.
- [ ] A test card buys Lite and a top-up; the welcome and receipt emails arrive.
- [ ] Spending caps looked at: the model and generation accounts, Modal. Decide the most a launch day may cost in free credits
      (300 credits = $3 of charged use per account; 1,000 accounts = $3,000 at most, less than that in real cost).
- [ ] Signup rate limits checked (the privacy page says free credits are limited by address and email hashes).
- [ ] Gallery recaptured (L02). Show HN text written by Gus. MCP and directory entries ready.
- [ ] Who answers hello@moody.tools that day.

## The day
| PT | Who | What |
| --- | --- | --- |
| 00:01 | Gus | Publish on Product Hunt, post the first comment |
| 00:15 | Gus | Open the page signed out; click through sign-up once |
| 06:00 | Gus | Send the sign-up email (below) if it is ready and compliant. No vote requests |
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
| Sign-up fails | Supabase Auth logs, rate limits, email sending | Raise the limit, or ask people to use Google or GitHub sign-in |
| Machines queue | Modal capacity | Say there is a queue; in-tab apps and pictures still work |
| Generation fails | The provider's status and account | Top up, or say video and images are delayed |
| Spend climbs too fast | admin page | Stop the free grant (find where before launch; Product engineer), keep paying users |
| A claim is wrong | — | Correct it in the thread and on the page, the same hour |
