# AgentOS: The Agent Platform for Your Company

This repository is the configuration of one AgentOS: which agents it serves, what Super
Agent can use, where it stores its data and how it is deployed. People talk to one agent,
Super Agent (`superagent`), and it runs the others. To change the platform, change this
repository, have a person review the change and deploy it.

Super Agent, Platform Builder, Mini Agent, Studio, authorization, the durable queue and
sandbox lifecycle belong to Agno. `CLAUDE.md` links to this file.

## Working rules

- Read the relevant source and `git status` before editing. Keep unrelated changes and stay
  within the requested scope.
- Do not recreate framework components or work around a framework rejection. Check behavior
  against the Agno version pinned in `pyproject.toml`.
- Keep the template lean. Add abstractions, tests and infrastructure only for a concrete need.
- Never print or commit credentials.
- `.mcp.json` connects you to the Agno documentation. Use it to check how Agno behaves
  before you change how this repository uses it.

## Skills

Read the matching skill in `.agents/skills/` before starting; `.claude/skills` links there.

| Task | Skill |
| --- | --- |
| Set the platform up locally | [setup-platform](.agents/skills/setup-platform/SKILL.md) |
| Turn on coding agents and their sandboxes | [setup-coding-agents](.agents/skills/setup-coding-agents/SKILL.md) |
| Add an agent | [create-agent](.agents/skills/create-agent/SKILL.md) |
| Make a named change to an agent, or add something Studio can use | [extend-agent](.agents/skills/extend-agent/SKILL.md) |
| Write eval cases | [create-evals](.agents/skills/create-evals/SKILL.md) |
| Find where an agent lets its users down and fix the cause | [improve](.agents/skills/improve/SKILL.md) |
| Check the repository does what its documents say | [review-and-improve](.agents/skills/review-and-improve/SKILL.md) |
| Deploy to a Docker host or change what is deployed | [deploy-platform](.agents/skills/deploy-platform/SKILL.md) |

## Layout

| Path | What it holds |
| --- | --- |
| `app/main.py` | The AgentOS: database, Super Agent, CompanyOS, queue and registered agents. Super Agent gets `GithubTools(read_only=True)` when a GitHub token is set; keep it read-only. |
| `app/company.py` | Goal, Source and Routine declarations. |
| `app/config.yaml` | Descriptions and quick prompts shown in the UI. |
| `app/registry.py` | What Super Agent and Studio can give the agents they build: web search, GitHub reading, file creation, shared knowledge, learning and notes. |
| `app/settings.py` | Model factories. |
| `app/interfaces.py` | MCP tools and OAuth; optional Slack. |
| `app/sandbox.py` | Sandbox switch, provider, ready repositories and checkpoints. |
| `agents/` | Agents declared in code, including the Claude and Codex coding agents. |
| `db/` | The shared PostgreSQL database and knowledge creation. |
| `evals/` | Eval cases and the CLI entrypoint. |
| `scripts/` | Setup, validation and the AWS sandbox helper. |
| `compose.yaml`, `Dockerfile`, `compose.prod.yaml` | Local stack, API and sandbox images, production override. |

## Develop

Run commands from the repository root.

```sh
cp example.env .env            # only if .env is missing; set OPENAI_API_KEY
docker compose up -d --build   # API on http://localhost:8000, no JWT in development
./scripts/venv_setup.sh && source .venv/bin/activate
./scripts/format.sh
./scripts/validate.sh          # ruff and mypy; CI runs the same script
```

Whenever `requirements.txt` changes, `deactivate` and run `./scripts/venv_setup.sh` again. A venv
behind the pinned Agno fails `validate.sh` and the evals with errors that look like bugs in this
repository.

In a sandbox, skip the `venv_setup.sh` line: the image already has every dependency, `ruff`, `pytest` and
`mypy`, and a sandbox's files count toward its memory limit. Run `format.sh` and `validate.sh` directly.

Python in `agents/`, `app/` and `db/` reloads when saved. `app/config.yaml` is read when the API
loads and saving it does not reload: run `docker compose restart agentos-api`. After editing `.env`,
run `docker compose up -d agentos-api`; a restart does not read `.env` again.

To send an agent a request and read what it did:

```sh
curl -sS -X POST http://localhost:8000/agents/<agent-id>/runs \
  --form-string "message=<the request>" --form-string "user_id=<a test user>" \
  --form-string "stream=false" | jq '{status, session_id, content, tools: [.tools[]?.tool_name]}'
```

Super Agent is `/teams/superagent/runs`; what its members did is under `.member_responses[].tools`.
Add `--form-string "session_id=<id>"` to continue a conversation. Runs are real: they spend model
calls, are saved in the database, and do what the request asks.

Dependencies are declared in `pyproject.toml`. After changing them, run
`./scripts/generate_requirements.sh` and rebuild both Dockerfile targets. Do not add `uv.lock`.

## Upgrading Agno

A passing `validate.sh` does not show that an upgrade works. AgentOS has to start on the new version
against a database the old version made, and that database may need a migration. In a sandbox the
image holds the Agno this branch pins and PostgreSQL with pgvector; nothing is running.

First work out whether the target is newer than the Agno pinned in `pyproject.toml`. When the pin is
a commit, the target must contain it: `git merge-base --is-ancestor <pinned> <target>` in a clone of
Agno succeeds. The head of Agno's `main` can be older than the pin. If the target is not newer, stop,
change nothing and say there is nothing to upgrade to. Never remove a setting from this repository to
make an older version start.

Then do these steps in this order and report each command with what it answered.

1. **Start a database**, outside the checkout. The defaults in `db/url.py` reach it with no settings.
   ```sh
   initdb -D /workspace/pg -U ai --auth=trust
   pg_ctl -D /workspace/pg -o "-k /tmp" -l /workspace/pg.log -w start && createdb -h localhost -U ai ai
   ```
2. **Let the current version create its tables, before you change anything.** Run
   `RUNTIME_ENV=dev uvicorn app.main:app --port 8000`, wait for `GET /health`, then stop it. This is
   the database a deployment has when the new version first starts. A new version started on an
   empty database creates its own tables, and no migration is tested.
3. **Change the pin** in `pyproject.toml`, then
   `mkdir -p /workspace/tmp && TMPDIR=/workspace/tmp ./scripts/generate_requirements.sh agno`.
4. **Install only what changed**, beside the image's packages. The image is read-only and a second
   full environment does not fit in memory.
   ```sh
   git diff -U0 requirements.txt | sed -n 's/^+\([A-Za-z]\)/\1/p' > /workspace/tmp/changed.txt
   TMPDIR=/workspace/tmp uv pip install --no-cache --no-deps --target /workspace/upgrade -r /workspace/tmp/changed.txt
   ```
   Start every later command with `PYTHONPATH=/workspace/upgrade`; without it Python uses the old version.
5. **Run `PYTHONPATH=/workspace/upgrade ./scripts/validate.sh`** and fix what the new version breaks
   in this repository. mypy takes about 1 GB, so run it while the app is stopped.
6. **Start the app on the new version** against the same database, as in step 2 with the
   `PYTHONPATH`. Check `GET /health` and `GET /company/goals`. If the answer says to apply pending
   migrations, `POST /databases/all/migrate` and ask again: it must now answer 200 with the Goal the
   old version saved, with no restart. Run `./scripts/mcp_check.sh`. If `OPENAI_API_KEY` is set,
   send Super Agent one message:
   `curl -X POST localhost:8000/teams/superagent/runs -F message=Hello -F stream=false`.
7. **Stop the app and the database** (`pg_ctl -D /workspace/pg stop`). Commit the pin,
   `requirements.txt` and your fixes, nothing else.

A sandbox has 2 GB of memory and its files count toward it. `/tmp` holds 128 MB and the home
directory 256 MB, and filling either ends the session, so keep anything large under `/workspace`
as above: set `TMPDIR=/workspace/tmp` for any other `uv`, `pytest` or `git clone`, give `uv`
`--no-cache`, and do not build a second environment (`uv venv`, `uv run --with-requirements`).

This shows the new version starts, migrates and answers on an empty copy of today's tables. It does
not show the deploy or your real data; say so in the pull request.

## Agents and storage

- Follow the agent shape in `create-agent`. Register code agents in `app/main.py` and describe
  them in `app/config.yaml`.
- Everything shares one database: call `get_postgres_db()` with no arguments. Create a
  knowledge base with `create_knowledge()` so it gets its own contents store.
- Shared resources come from `app/registry.py`: `shared_knowledge` (operator documents),
  `shared_learning` (per-user profiles and memories) and `shared_notes.tools()` (a notebook in
  PostgreSQL). Company knowledge belongs in the CompanyOS wiki.

## CompanyOS

- `app/company.py` declares the `AgentOS maintenance` Goal (id `this-agentos`) and its
  `agentos-maintenance` Routine: Mondays at 09:00 UTC, enabled by default. It compares the Agno
  version pinned in this repository's `pyproject.toml` with the one the template pins and, when
  the template's is newer, proposes one Task, "Upgrade to Agno X". It proposes nothing else and
  accepts nothing.
- Declarations seed the database once. Saved Goals, Sources and Routines keep later edits,
  so change saved records through the UI or API, not only in code.
- Leave Routine executors unset to use Agno's default. Explicit executors must be registered
  agents, teams or workflows.
- Assign sandboxed coding Tasks explicitly to `claude-1` or `codex-1`.

## Coding agents and sandboxes

To set them up, follow the [setup-coding-agents](.agents/skills/setup-coding-agents/SKILL.md)
skill; [docs/coding-agents.md](docs/coding-agents.md) is the reference. When changing this code:

- The coding agents `claude-1` and `codex-1` are declared in `agents/coding_agents.py`. One is on when
  its factory is in the `agents` list in `app/main.py`. Keep their IDs. Each is one worker with one
  sign-in: `CLAUDE_1_OAUTH_TOKEN` and `CODEX_1_AUTH_JSON` (or `CODEX_1_ACCESS_TOKEN`) put them on plans; with none
  set they use `ANTHROPIC_API_KEY` and `OPENAI_API_KEY`, which is a supported choice. A coding agent on
  a plan must never be given the API key. `codex-1` on a plan runs one piece of work at a time.
- Without a sandbox they run in the project root on the API host. With `SANDBOX_ENABLED = True`
  in `app/sandbox.py` each conversation or Task gets a sandbox of its own. It starts empty and
  the coding agent clones what the work names with git. `REPOSITORIES` lists repositories to
  have cloned and ready; it is not a limit, and nothing has to be set. The GitHub token is the
  limit on what a coding agent can reach.
- `SANDBOX_PROVIDER` selects `docker` (local) or `agentcore` (hosted). A wrong provider or
  missing AgentCore settings must stop startup, never fall back to running on the host.
- Mount the Docker socket only for local Docker sandboxes, and only into the API container;
  sandboxes must not receive it.
- Runtime ARNs, buckets and tokens come from the environment and are never committed.
  Checkpoints go to `tmp/checkpoints` locally and S3 when hosted, not PostgreSQL.
- A Task for a coding agent needs no Goal and no Source. Its brief names the repository, and the
  branch or pull request when there is one.

## Production

The deployment target is self-hosted Docker, through `compose.prod.yaml` and the
[deploy-platform](.agents/skills/deploy-platform/SKILL.md) skill. Follow the
[production setup](README.md#deploy-in-production). Run one API instance with persistent
PostgreSQL; read [docs/scaling.md](docs/scaling.md) before adding replicas.
Keep production authorization enabled (`RUNTIME_ENV=prd`); the verification key must be
configured before the API can start. Preserve provider settings and existing database data.

Removing a declaration does not remove saved records. Before renaming or removing a
component, check saved schedules and Studio references, and keep existing sessions, notes and
CompanyOS work.

## Verification

| Check | What it shows |
| --- | --- |
| `./scripts/validate.sh` and `git diff --check` | Formatting, lint and types. |
| `./scripts/mcp_check.sh` | MCP handshake and required tools, without a model call. It checks the local stack unless `AGENTOS_URL` is exported. |
| `python -m evals --tag smoke` | The cases tagged `smoke` in `evals/cases.py`. Spends model calls, needs PostgreSQL and saves results. |

A running API does not show that agents, coding agents or CompanyOS Tasks work; run them.
Local checks do not show that a deployment works. Record what you checked in `tmp/VERIFY.md`.
Keep evals in `evals/cases.py` with Agno's `criteria` and `expected_tool_calls`; do not add
custom scoring or cleanup machinery.
