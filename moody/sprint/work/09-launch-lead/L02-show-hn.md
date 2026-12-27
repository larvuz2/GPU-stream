# L02 · Show HN

**Read first.** Guides to HN's rules say generated text in HN posts and comments is not allowed, along with asking
friends to vote or comment, and posting a sign-up page (secondary sources; this session could not open
news.ycombinator.com). So treat what follows as notes: **Gus writes the post and every reply in their own words.**
A Show HN must be something people can try: confirm that a reader can try something meaningful without paying
(`free-account.md`: pictures, sound, one glimpse of up to 5 seconds, 15 Blender minutes, and the in-tab apps need no plan).

**Title** (under 80): Show HN: Moody – an agent that works inside Blender and a video editor, in a tab
**URL:** https://moody.tools

## Notes for the text
- What: you describe a film, scene, or design; an agent plans it and then does the work in real apps, not only by
  calling a generator. You can take over the app at any moment.
- How: each cloud machine is a container on Modal running one creative app, streamed to the browser with Selkies
  (open source). Some apps run in the tab itself. The agent loop is the Claude Agent SDK; it hands jobs to subagents and
  opens a written "skill" when the work calls for one. Video, pictures, and sound come from other
  companies' models. Accounts and files are on Supabase.
  Machines are billed by the minute and stop after 10 idle minutes. (`moody/README.md`)
- There is an MCP endpoint: Claude or another client can open a session, run Python in its Blender, and take
  screenshots, with a key from the studio.
- Honest limits: the free 300 credits cover one glimpse in motion (up to 5 seconds at 480p, with sound) and 15 minutes
  of live Blender, and no other cloud app; an MCP client with an API key needs a plan or added credits to open a machine; a video clip is under a minute, and models
  drift between shots, which reference sheets reduce but do not remove; streamed apps feel the distance to the machine,
  and we publish no latency number; the models are other companies'.
- Ask for: where the agent fails in an app you know well.

## Ten hard questions (facts for each; answer in your own words)
1. **Why not run Blender locally with an MCP server?** If you have the GPU and like the setup, do. Moody is for not
   installing or owning either, and it keeps the project's library and plan around the app.
2. **How do you sandbox agent-run Python?** It runs in the session's own machine, with only that user's workspace
   directory mounted (`moody/README.md`). [Gus: confirm before saying more.]
3. **What is your latency?** We have no number to publish. Don't invent one.
4. **What does the agent actually do in the app?** Commands and scripts it sends to the app, then it reads the result
   back (screenshots in Blender, the timeline in FilmCraft).
5. **Which model, and can I change it?** Claude Opus 5.6 by default on a plan, with other Claude models and several other labs'; Claude Sonnet on free
   credits.
6. **What does a turn cost?** Tokens at the provider's price plus a margin; you can cap a turn; Settings shows prices.
7. **Is it open source?** Several apps it runs are. [Gus: say what of Moody is, if anything.]
8. **What happens to my files if I leave?** You can delete projects and ask for account deletion (privacy page).
   [Gus: confirm how bulk export works before claiming it.]
9. **Who is behind it?** [Gus.]
10. **Why should this exist when models improve every month?** A better model still leaves the editing, the continuity
    between shots, and the file you need to change. That is a view, not a fact; say it as one.
