# adgen

adgen turns a campaign idea into live-ready Meta ads for any business that sells through Instagram/Messenger DMs: brief → ad copy → creative brief → generated creatives (single image, carousel, video) → ads set up in Meta (paused) → reports. UBS (Albanian sneaker store, @ubs.al) is client #1; every other business is added by config only, never by code changes.

The full product brief is `docs/BRIEF.md`. Read it before starting a new phase.

## Distribution (decided — don't revisit without asking)

- **One Python package, three entry points**: library (`adgen/`), CLI (`adgen ...`), local MCP server (`adgen mcp`, stdio). All three call the same core functions.
- **Shipped as a Claude Code plugin** from a GitHub marketplace repo: `skills/adgen/SKILL.md` (steps 1–3 of the workflow) + `.mcp.json` that runs `uvx --from git+https://github.com/FrensiMusai/adgen@vX.Y.Z adgen mcp` + `userConfig` fields marked `sensitive: true` for secrets.
- **Later (phase 5, only when asked)**: the same MCP entry point over Streamable HTTP, packaged as a Docker image (with ffmpeg) and hosted on **Google Cloud Run within the free tier** (scales to zero; commercial use allowed). Add OAuth, object storage for uploads/outputs, and per-client encrypted tokens. No paid hosting plans (no Vercel Pro). Keep the core free of anything that assumes a local disk outside `clients/` and `out/` so this stays possible.
- Not doing: skill-only, Docker for end users, `.mcpb`.

## Commands

- Install dev env: `uv sync`
- Tests: `uv run pytest`
- Lint/format: `uv run ruff check . && uv run ruff format .`
- Plugin check: `claude plugin validate --strict`
- Run: `uv run adgen <command>` — see table below

| Command | Does |
|---|---|
| `adgen setup <client> [--windsor]` | Stores Meta app id/secret/token (or Windsor key) in the OS keychain |
| `adgen doctor <client>` | Checks token validity/expiry/scopes, app is Live, ad account/Page/IG visible, Windsor link |
| `adgen build <client> <campaign> [--ad M1]` | Generates creatives + contact sheet + ZIP into `out/<client>_<campaign>/` |
| `adgen publish <client> <campaign> [--dry-run] [--ad M1]` | Uploads creatives, creates campaigns/ad sets/ads/rules — always PAUSED; prints IDs |
| `adgen enable <client> <campaign> --yes` | Turns campaigns on. Without `--yes` only prints what it would enable |
| `adgen report <client> --from --to` | Spend, DMs, sales, cost per sale per ad |
| `adgen inbox <client> --since` | Read-only DM analysis: models asked about, non-buyers list |
| `adgen token check \| extend` | Days left; exchange for a fresh 60-day token |

## Workflow (every step ends with a human approval)

1. Idea → `clients/<c>/campaigns/<name>/brief.md` (goal, campaigns, audience, budget, dates, ad codes + formats). Claude via the skill, using the last `report` output.
2. Ad copy → `campaign.yaml` (primary text, headline, description, welcome message, ice breakers). Claude.
3. Creative brief → `campaign.yaml` (per ad: format, card order, models, on-image text, video scenes). Claude.
4. `adgen build` → creatives. Code.
5. `adgen publish` → Meta objects, paused. Code.
6. `adgen enable --yes`. Code, only after explicit OK.
7. `adgen report` → feeds step 1 of the next campaign.

Steps 1–3 write files; they are never "chat only". A change re-runs only what it touches (one ad rebuilt and updated, not the whole campaign).

## Architecture

```
adgen/
  config.py          # load + validate brand.yaml, meta.yaml, campaign.yaml, catalog.csv (pydantic)
  creative/
    normalize.py     # crop, background removal by bg colour (no AI), 1600×760 transparent PNG
    layout.py        # fixed positions from brand.yaml; titles laid out bottom-up
    carousel.py  single.py
    video.py         # scenes on music beats, imageio-ffmpeg, ≤ 10 s, 1080×1920 30 fps
    qa.py            # banned words, Reels safe zones, duration, copy-vs-creative check
    export.py        # ZIP by ad code
  meta/
    auth.py          # keyring, debug_token, appsecret_proof, extend
    graph.py         # thin Graph API v21 client (requests)
    windsor.py       # fallback publisher + reports
    publish.py  report.py  inbox.py
  mcp_server.py      # exposes build/publish/report/inbox as MCP tools
  cli.py             # Typer
clients/<name>/
  brand.yaml  meta.yaml  catalog/  catalog.csv  music/  footage/  fonts/
  campaigns/<name>/brief.md  campaign.yaml
out/                 # generated, gitignored
skills/adgen/SKILL.md
```

`meta.yaml` holds ids and choices only: `ad_account_id`, `page_id`, `instagram_user_id`, `instagram_direct_userid`, `publisher: graph | windsor`, welcome messages per gender, `rule_impressions`. Never secrets.

## Conventions

- Python 3.12, type hints, pydantic models for every config file. Code and comments in English; all user-facing ad text comes from client config (UBS writes Albanian).
- Pure functions in `creative/`: inputs in, file paths out. No network there.
- All Meta calls go through `meta/graph.py`; it adds `appsecret_proof`, retries on rate-limit headers (`X-Ad-Account-Usage`), and redacts tokens in errors.
- MCP tools pass file **paths**, never file bytes.
- Deterministic output: same config → same files (fixed seeds, sorted inputs).
- Tests use recorded Graph/Windsor responses (fixtures), never live calls. A live smoke test exists behind `ADGEN_LIVE=1`.

## Meta API facts (verified on UBS, Dec 2026)

- Purchases-via-DM optimisation needs objective **OUTCOME_ENGAGEMENT**, `optimization_goal=MESSAGING_PURCHASE_CONVERSION`, `destination_type=MESSAGING_INSTAGRAM_DIRECT_MESSENGER`, `promoted_object={"page_id": ...}`. OUTCOME_SALES rejects it.
- Cost-per-result bid goal (`COST_CAP`) is rejected with this optimisation. Use `LOWEST_COST_WITHOUT_CAP`.
- Ads need `asset_feed_spec` with `optimization_type: DOF_MESSAGING_DESTINATION`, two CTAs (MESSAGE_PAGE→MESSENGER, INSTAGRAM_MESSAGE→INSTAGRAM_DIRECT with `app_link instagram://direct?userid=<id>`), `additional_data.is_click_to_message: true`.
- `page_welcome_message` is a JSON string (VISUAL_EDITOR v2) with ice breakers; set `auto_follow_up_disabled` and `reengagement_disabled` to true unless the client approved those texts.
- Opt out of Advantage+ creative features in `degrees_of_freedom_spec` (text/image/video enhancements) — the client designs the creatives.
- Upload videos to `graph.facebook.com/.../advideos`; `graph-video.facebook.com` was unreachable here. Meta copies uploaded videos to new IDs when the ad is created — that's normal.
- An app in **Development mode** can upload media and create campaigns/ad sets but creating ad creatives fails with subcode **1885183**. Fix: switch the app to Live (Standard Access is enough for own assets). Until then `publish` falls back to Windsor `create_ad`.
- Ad account timezone may differ from the client's (UBS account is America/Los_Angeles). Always send `start_time`/`end_time` with an explicit offset in the client's timezone.
- Interest + behaviour targeting: use `flexible_spec` groups (AND between groups, OR inside) and `targeting_automation.advantage_audience: 0` to keep gender/age strict.
- Automated rule "pause ad after N impressions": `adrules_library`, filters `entity_type=AD`, `campaign.id IN [...]`, `time_preset=LIFETIME`, `impressions GREATER_THAN N`, `schedule_type=SEMI_HOURLY`. Windsor cannot create rules.
- Sales = `onsite_conversion.purchase` (Windsor field `actions_onsite_conversion_purchase`); DMs = `messaging_conversation_started_7d`.

## Secrets

- Stored only in the OS keychain via `keyring`, namespaced per client (`adgen/<client>/meta_token` ...). `.env` is allowed for local dev only and is gitignored.
- Preferred token: a **System User** token from the client's own Business Manager, 60-day expiry. `doctor`/every Meta command calls `debug_token`; warn under 14 days, refuse when expired.
- Each business uses its own Meta app and its own Windsor account. Never share an app or token across clients.

## Never

- Never put a token, app secret or Windsor key in code, YAML, logs, test fixtures or MCP tool output. A test greps the repo and outputs for `EAA` and fails if found.
- Never create anything in Meta as ACTIVE. Never enable without `--yes` (CLI) or an explicit `confirm=True` the user gave (MCP).
- Never edit a running ad that is performing (it resets learning). Create a new ad or ask.
- Never send DMs to customers. `inbox` is read-only; no message tags.
- Never write banned client words into creatives or copy (UBS: prices before 25.12, "origjinale", "e verifikuar", "dërgesë falas", em dash). `qa.py` blocks export.
- Never use a model in a creative unless its photo is in `clients/<c>/catalog/` (proof it's in stock) and its gender tag matches the ad.
- No top-level `bin/` in the plugin (claude.ai refuses plugins with it); executables live in `scripts/`.

## Gotchas

- librosa pulls numba/llvmlite and breaks installs; beat detection uses ffmpeg-decoded audio + numpy. Only add librosa behind an optional extra.
- ffmpeg comes from `imageio-ffmpeg`; don't call a system ffmpeg.
- Copy must match the creative: a video made of catalogue photos must not promise "what you see is what you get".
- Carousel card headlines aren't shown on Instagram feed — model name and sizes must also be on the image.
- Windsor free plan: 1 data source, 1 ad account; write actions may need enabling — run `publish --dry-run` with `publisher: windsor` before relying on it.

## Build order

1. Config + validation + catalogue (UBS).
2. Carousel + single — must reproduce UBS M1, M3, F1 (Dec 2026).
3. Videos — must reproduce M2, M4, F2.
4. QA + ZIP.
5. `meta/auth` + `doctor`.
6. `publish --dry-run`, then paused publish on a test campaign.
7. `report` (acceptance: BF Carousel 20–30.11.2026 = $59.01, 58 DMs, 12 sales) + `inbox`.
8. MCP server + plugin packaging + marketplace repo.
9. Second client (Cibus or xo.wears) with zero code changes.

When Claude repeats a mistake in this repo, add one line under Gotchas or Never.
