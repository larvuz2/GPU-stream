# Dry run, seat 00: 2026-12-26

## Steps
| Step | Result | Time |
|---|---|---|
| Read `moody/sprint/README.md` | passed | - |
| `python3 moody/sprint/tools/setup.py` | passed (`ready`) | 22.6 s |
| `say.py`, two-line script (4.1 s, 15 words) | passed | 2.9 s |
| `shade.ts` still of `closer/c02.glsl`, 1080x1920 | passed | 1.8 s |
| `cutroom codefilm extract 503` | passed | 0.2 s |
| `cutroom codefilm proof`, frame 72, 512x288 | passed | 9.7 s |
| Cycles sphere, 270x480, 32 samples, `bpy` | passed (deprecation warnings only) | 2.4 s |
| ffmpeg join, `out/test.mp4` (540x960, 30 fps, 3.0 s, H.264 + AAC) | passed | 1.8 s |

No step raised an error. The three stills were looked at and are lit and correct.

- `test.mp4` uses the shader still. The voice is cut at 3 s of its 4.1 s, and is unmixed: -22.2 LUFS, peak -7.9 dBFS.
- The codefilm proof and the Cycles sphere were rendered outside the repository and are not committed.

## Environment variables with KEY, TOKEN, or SECRET in the name (names only; no value was read)
They exist: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `BUN_TLS_EXTRA_DISTRUSTED_KEYS`,
`CCR_AUTO_MODE_USER_ENV_KEYS_FACT`, `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_SESSION_INGRESS_TOKEN_FILE`,
`CLOUDSDK_AUTH_ACCESS_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN`, `GIT_CONFIG_KEY_0`, `GIT_CONFIG_KEY_1`, `GIT_CONFIG_KEY_2`.

## HTTP
- `https://moody.tools`: 200.
- `https://queue.fal.run`: no status from the site. The proxy refused the tunnel with 403
  (`curl: (56) CONNECT tunnel failed, response 403`): the network settings do not allow the host.

## MCP servers whose tools are visible (no connector was called)
- `claude-artifacts`
- `claude-code-remote`
- `1a59c906-04da-521d-bda7-7f71b9f9e01c` (Claude Docs)
- `2a6b8786-5a42-4817-ad66-b8f3df90b5e9` (Supabase)
- `dcddb728-fcbb-4b91-a4f5-62ee7474c39d` (Google Drive)
- `2084869c-424d-4210-958c-cab6476bbee0` (Lovable)
- `264facf3-90e0-454f-97a1-651c0577f531` (Higgsfield)
- `b95ae637-9af0-4f6f-a82f-f702ebef52d6` (Pipeboard)
- `plugin:lovable:lovable` failed to connect (`ERR_PROXY_TUNNEL`): no tools.

Publishing tools are there: `claude-artifacts` has `publish_version`, `publish_files`, and `edit_version`.
The Higgsfield and Lovable servers also list publish or deploy tools.

## For Gus
- `git add` skips every `work/<seat>/out/` (ignore rule `.gitignore:8:out/`), so finished media needs `git add -f` or an
  exception in `.gitignore`. The first push of this shift left `test.mp4` out for that reason.
- The connectors the sprint bans are visible in this session. The session's deny rules are written by name
  (`mcp__Supabase`, `mcp__Higgsfield`, ...), while these servers appear under ids, so the rules may not match them.
  Not tested. Detach the connectors from the sprint environment or task, or deny them by id.
- The README says the environment has no keys, yet the variables above exist. Check what the AWS and token ones hold.
