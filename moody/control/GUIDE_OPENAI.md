# ChatGPT plans for cinematic guides

Connect an eligible Moody account in Settings using [Sign in with ChatGPT](../STUDIO.md#a-persons-own-chatgpt-plan).
A guide can use that account's Astra entitlement while the conversation stays on its chosen model and agent loop.
The account must list `gpt-6.3-astra`. A display name, another account's model, or a similarly named model from
another provider cannot authorize the request.

## Request path

1. For a new plan or a revision, `cinematic_guide` passes the authenticated turn owner to
   `guide_openai.connection_for` before starting Cut Room. `Sessions.fresh_plan_models` uses the same
   account eligibility and hourly model-list refresh as Settings. A failed refresh can leave a cached
   listing in place. OpenAI still authorizes each request.
2. The planner binds `chatgpt:gpt-6.3-astra` to that account. Moody's provider factory creates a fresh
   `ChatGPTProvider`. Its token callback checks the connection again and renews an expiring grant through
   the existing account refresh lease. The provider strips the Moody prefix for the Responses request.
3. A single streamed request sends the scene schema and brief, timing and any previous plan or feedback.
   The planner requests no tools, media uploads, or reasoning summary. The plan endpoint rejects
   `max_output_tokens`, so the planner relies on a deadline, a response size limit and strict JSON validation.
   It closes the client on completion, cancellation or failure.
4. A valid plan can be saved, reviewed, rendered locally and revised. Only a separate, approved handoff
   prepares video-generation inputs. Reviewing or rendering a saved guide consumes no ChatGPT allowance.

A missing grant or model, a usage limit, or an incomplete reply stops planning. Moody can author a local
plan when the person chooses that option. The planner never substitutes another subscription or a paid API.
ChatGPT counts planning requests against the signed-in person's allowance. Workspace compute and any
subsequent media generation keep their normal charges.

The optional `Sessions.guide_openai_connection` resolver is a server-side injection point for tests.
Production uses the account's regular provider factory without additional configuration.
