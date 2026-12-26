# L09 · Answers for the first day's mail

Paste, fill `[name]`, send. Read from `main` at `d0bf100` on 2026-12-26. Nothing here was tried on a live account.
Answers 16 to 18 are the ones a stranger is likely to need on a launch day.
**Do not promise a refund, credits back, or a date** unless you have decided to. Lines marked CHOOSE are yours.
"Terms" and "Privacy" are moody.tools/terms/ and /privacy/ (`moody/web/src/site/content/legal.ts`).

### 1. I have 300 free credits. Why can't I make a video?
> The free credits pay for talking with the agent, writing, pictures, and sound. Video from a video model, and the apps
> that run on cloud machines, need a plan (from $20 a month) or credits you have bought. Pricing:
> https://moody.tools/pricing/

Source: `Sessions.paid_for` in `moody/control/service.py`; `moody/catalog.json`.

### 2. Blender (or another app) will not start.
> Apps on cloud machines need a plan or bought credits; the free credits do not start them. If you have either, send me
> the project's name and the message you see.

Source: `paid_for`, as above.

### 3. What do credits pay for?
> The agent's work, what it generates, and the machines apps run on, charged by the minute. A video shows its price
> on a card first, and nothing is made until you press Generate, unless you turned that question off in Settings.

Source: the home page's "How is it billed?" (`landing/Faq.tsx`); the video card and billing by the minute (moody.tools/pricing/).

### 4. A generation failed. Did I pay for it?
> A generation that failed, timed out, or that you stopped before it answered should not be charged. The agent's own
> work in that turn still uses credits. If your usage looks wrong, send me the project's name and roughly when, and I
> will check.

Source: `fal_charged` and `release` in `moody/control/agent.py`. Read for the video tools, not every picture path.

### 5. I don't like the result. Can I have the credits back?
> A generation that finished is charged, because it was made. Tell me what you asked for and what came out: it helps us,
> and often a changed prompt or a reference picture gets closer.

CHOOSE: whether to ever grant credits as goodwill. The admin page can add credits to one account
(`Reports.grant_credits`). Granted credits also open video and cloud machines, which the free 300 do not.

### 6. I ran out of credits.
> With a plan, you can buy extra credits under Settings, Billing ($10, $25, or $100), or wait for the next week's
> credits. Without a plan, choose one there first: top-ups come with a plan.

Source: `settings/Billing.tsx`; `credit_packs` in `moody/catalog.json`.

### 7. Do unused credits carry over?
> A plan's weekly credits do not: each week starts fresh. The week's credits are used first, then any others you have.

Source: Terms, "Plans, credits, and billing".

### 8. How do I cancel?
> Settings, Billing, then Manage. Canceling stops the next renewal; your plan and its weekly credits run to the end of
> what you paid for.

Source: Terms, "Changing or canceling a plan"; `settings/Billing.tsx`.

### 9. Can I get a refund?
> Under our terms, payments are not refundable except where the law requires it (for example a right of withdrawal in
> the EU or UK) or where we said otherwise when you bought. Tell me what happened and when you paid, and I will look.

Source: Terms, "Refunds" and "Right of withdrawal". CHOOSE each case. A refund made in Stripe moves no credits
(`moody/control/billing.py`).

### 10. My payment did not go through.
> Settings, Billing, then Update payment. Top-ups are paused until the plan's payment succeeds.

Source: `settings/Billing.tsx`.

### 11. Please delete my account.
> I can do that. Please write from the address on the account. It removes the account and what is tied to it, except what
> we must keep by law. Download anything you want to keep first, and cancel your plan under Settings, Billing.

Source: Privacy, "How long we keep information". I found no delete button in Settings, so this is by hand. CHOOSE who
does it, and write down the steps before launch (subscription in Stripe first).

### 12. How do I delete a project, or what Moody remembers about me?
> A project: its menu in the sidebar, Delete. Its conversation, plan, and library go with it, and this cannot be undone.
> Memory: Settings, Memory, where you can read, change, delete, download, or turn it off.

Source: `Sidebar.tsx`; Privacy, "AI models and your content".

### 13. Who owns what I make?
> Under our terms you keep whatever rights you have in what you put in and in what Moody makes for you. AI results may
> resemble other people's, and may not be protected by copyright where you live. You are responsible for having the
> rights to what you upload. Full text: https://moody.tools/terms/

Source: Terms, "Your content". Do not add anything about commercial use.

### 14. Do you train on my work? Who sees it?
> We do not train AI models of our own on your projects, and we do not sell your content. To make what you ask for, your
> prompts and the files the work needs go to the AI providers that produce it. Details: https://moody.tools/privacy/

Source: Privacy, "AI models and your content".

### 15. Do I need to install anything? Which browser?
> Nothing to install. Use a current Chrome, Edge, Firefox, or Safari. To play a page from a MIDI keyboard, use Chrome or
> Edge.

Source: the home page's FAQ (`landing/Faq.tsx`); `moody/skills/studio/SKILL.md`.

### 16. I signed up and I have no free credits.
> Free credits are given once per person, and there is a daily limit on new accounts from one network, so a shared
> office, school, or mobile network can reach it. Your account works all the same. Send me the address you signed up
> with and I will look.

Source: `Sessions.profile` in `moody/control/service.py`. No message tells the person. The choice is made once, so
waiting a day does not change it. CHOOSE whether to add the credits by hand; granted credits also open video (see 5).
If you have stopped the free credits (the launch-day plan), say that instead.

### 17. Can I stop your emails?
> Moody sends account mail only: a welcome, a receipt for a payment, and a notice if a payment fails. There is no
> newsletter. If you got something else that says it is from us, please forward it to me.

Source: `moody/control/mail.py`. These three have no unsubscribe link. Mail is sent only once it is switched on (the
Product engineer's `for-gus.md`, list 4).

### 18. How do I connect Claude Code or another MCP client?
> In Moody, open Settings, then Connections: it shows the address and the command for Claude Code. You need a key from
> Settings, API keys. Starting an app on a cloud machine needs a plan or bought credits, from there too.

Source: `settings/Connections.tsx`; `Sessions.paid_for`. Not tried against the live server.

### Sign-off
> [name], Moody
