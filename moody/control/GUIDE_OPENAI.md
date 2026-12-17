# ChatGPT account connection for cinematic guides

The guide planner asks `gpt-6.3-astra` on the ChatGPT plan of the account whose turn it is: `chatgpt:gpt-6.3-astra`, as [a person's own ChatGPT plan](../STUDIO.md#a-persons-own-chatgpt-plan) names a plan's models. It uses the same `providers.Request` and streamed `providers.Step` protocol as the Moody loop. The Cinematic Guide tool calls it from either agent loop, whatever model the turn itself runs on.

The planner reaches the plan through `Sessions.guide_openai_connection`, a resolver it calls with the Moody user ID and the model's ID. The deployment's is `agent.guide_source`, which `Agent.for_deployment` installs in the control worker that runs turns wherever the deployment can keep a plan's tokens (`MOODY_SECRET_KEY`). It answers with the model and a fresh provider only where the account may use a plan, has one connected, and the plan's own list of models holds the model; the list is read from OpenAI again where the copy is over an hour old. The provider asks on that account's tokens and no other's, and refreshes them as a turn's does. Otherwise the resolver answers `None`. Both the returned model's `provider` and the client's `name` are `chatgpt`.

```python
sessions = Sessions(settings, catalog, store, launcher, jobs)
agent = Agent.for_deployment(sessions)  # sessions.guide_openai_connection is guide_source(sessions)
```

A resolver passed to `Sessions(..., guide_openai_connection=...)` is left in place, which is how a test stands in for the plan.

The connection owns authorization and credential storage, and keeps the account ID and the provider's credentials server-side. The planner closes the provider when finished, so the resolver makes a new one for each guide request. The stream asks for the requested model, preserves the provider's terminal stop reason, and stays on the account's connection. A plan's route takes no output token limit, so the planner bounds the reply itself: it stops reading past `guide_plan.MAX_PLAN_BYTES` and at its deadline. The planner asks once, with no tools, and validates the completed reply against the same scene contract used by Cut Room.

With no plan connected, or one whose list lacks the model, the tool tells the agent to write the complete guide plan itself and pass it as `plan`; an account with no connection is told before a workspace machine starts. Guide planning uses the user's ChatGPT entitlement and a preview render carries no video-model charge.
