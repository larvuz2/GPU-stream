# ChatGPT account connection for cinematic guides

The guide planner requests `gpt-6.3-astra` through the account's authorized Sign in with ChatGPT model source. It uses the same `providers.Request` and streamed `providers.Step` protocol as the Moody loop. The Cinematic Guide tool calls it from either agent loop.

The Sign in with ChatGPT integration is maintained separately. Once its model source is available, pass an account-scoped resolver to `Sessions` in the control worker that runs turns. The resolver looks up the live allowed model for the supplied Moody user ID, takes care of token refresh, and returns a fresh provider bound to that user's connection. Return `None` if the account is disconnected or the model is unavailable. Both the returned model's `provider` and the client's `name` use `openai`.

```python
# The Sign in with ChatGPT integration supplies chatgpt_source.
async def resolve_guide_model(user_id: str, model_id: str) -> tuple[Model, Provider] | None:
    return await chatgpt_source.open_allowed_model(user_id, model_id)

sessions = Sessions(
    settings, catalog, store, launcher, jobs,
    guide_openai_connection=resolve_guide_model,
)
```

The source owns authorization and credential storage. Keep the account ID and provider credentials server-side. Resolve model access from the authenticated account and make a new provider for each guide request, since the planner closes it when finished. Its stream must honor the requested model and output token limit, preserve the provider's terminal stop reason, and stay on the account's connection. The planner asks once, with no tools, and validates the completed reply against the same scene contract used by Cut Room.

With the source unavailable, the tool reports that GPT-6.3 Astra needs an authorized account connection. An explicitly requested local guide can still use an authored plan. Guide planning uses the user's ChatGPT entitlement and a preview render carries no video-model charge.
