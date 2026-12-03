---
name: setup-coding-agents
description: Turn on the coding agents on this AgentOS, Claude Code (claude-1) and Codex (codex-1). Sign each one in, run them in Docker sandboxes on this computer or on AWS for the deployed platform, give them GitHub access and show each one finishing real work. Use when the person wants coding agents, Claude Code or Codex on the platform, sandboxes, or coding agents that open pull requests. To set up the platform itself use setup-platform; to deploy it use deploy-platform.
---

# Set up coding agents

Your job is to get the person's coding agents working: signed in, running in a sandbox, and
reachable from AgentOS and from the person's own Claude. Do everything you can yourself and
stop only for what needs a person: a sign-in in a browser, a token, a click in a dashboard.

You are done when each coding agent you turned on has finished a small task in its sandbox
and you have read the result back. A platform that starts does not show a coding agent
works; a finished run does.

[docs/coding-agents.md](../../../docs/coding-agents.md) is the reference for everything
below. Follow it rather than guessing.

## Rules

- Never put a token on screen. Do not run `claude setup-token`, do not print `.env` or
  `auth.json`, and do not echo a setting's value. Check that a setting is set by its name
  only (step 1 shows how).
- Each coding agent gets its own sign-in. Never give one sign-in to two coding agents, and
  never use the person's own `~/.codex` sign-in: Codex replaces its tokens as it works, so
  the copy left on their laptop stops working.
- Ask before a run that pushes to GitHub, and before `scripts/aws.py apply`, which creates
  resources AWS charges for.
- The platform must be running locally first. If `http://localhost:8000/health` does not
  answer, run [setup-platform](../setup-platform/SKILL.md) first.

## 1. What is there now

Read, and tell the person in two or three lines what you found:

- The `agents` list in [`app/main.py`](../../../app/main.py): are `create_claude_agent()`
  and `create_codex_agent()` there, or commented out?
- `SANDBOX_ENABLED` and `REPOSITORIES` in [`app/sandbox.py`](../../../app/sandbox.py).
- The Docker socket line under `agentos-api.volumes` in
  [`compose.yaml`](../../../compose.yaml): on or commented out?
- Whether the sandbox image exists: `docker image inspect agno-sandbox:local`.
- Which sign-ins are set, by name only:

  ```sh
  grep -oE '^(CLAUDE_[0-9]+_OAUTH_TOKEN|CODEX_[0-9]+_(AUTH_JSON|ACCESS_TOKEN)|ANTHROPIC_API_KEY|GH_TOKEN|GITHUB_READ_TOKEN)=.' .env | cut -d= -f1
  ```

Then ask which coding agents they want (`claude-1`, `codex-1` or both) and how each signs
in. If they have no preference, recommend both, on the plans they already pay for.

## 2. Sign them in

Each coding agent uses a plan when it has a plan sign-in, and an API key otherwise. The
table in [the coding agents guide](../../../docs/coding-agents.md#sign-a-coding-agent-in-a-plan-or-an-api-key) says
which one wins.

**`claude-1` on a Claude plan.** The person runs this in their own terminal, not through
you, because it prints the token:

```sh
claude setup-token
```

They approve it in the browser and get a token starting `sk-ant-oat01-`. Open `.env` in
their editor (`code .env`, `cursor .env`, or `open -t .env` on a Mac) and ask them to paste it
into `CLAUDE_1_OAUTH_TOKEN`. A terminal editor opened from your shell hangs the session.

**`codex-1` on a ChatGPT plan.** The person runs this in their own terminal and signs in
in the browser with the account whose plan Codex should use:

```sh
mkdir -p ~/.codex-1
printf 'cli_auth_credentials_store = "file"\n' > ~/.codex-1/config.toml
CODEX_HOME=~/.codex-1 codex login
```

When they say it is done, write the sign-in into `.env` without printing it, then delete the
folder:

```sh
python3 - <<'EOF'
import json, pathlib
auth = json.dumps(json.loads((pathlib.Path.home() / ".codex-1" / "auth.json").read_text()), separators=(",", ":"))
env = pathlib.Path(".env")
lines = [line for line in env.read_text().splitlines() if not line.startswith("CODEX_1_AUTH_JSON=")]
env.write_text("\n".join([*lines, f"CODEX_1_AUTH_JSON='{auth}'"]) + "\n")
print("CODEX_1_AUTH_JSON is set.")
EOF
rm -rf ~/.codex-1
```

On a ChatGPT sign-in, `codex-1` does one piece of work at a time. On ChatGPT Enterprise, a
Codex access token in `CODEX_1_ACCESS_TOKEN` has no such limit; set that or
`CODEX_1_AUTH_JSON`, never both, or AgentOS does not start.

**On an API key instead.** `claude-1` uses `ANTHROPIC_API_KEY`, which the person pastes into
`.env` in their editor. `codex-1` uses `OPENAI_API_KEY`, which is already set. Work is billed
at API prices.

## 3. Turn them on

In [`app/main.py`](../../../app/main.py), import `create_claude_agent` and
`create_codex_agent` from `agents.coding_agents` and call them in the `agents` list. If the
lines are there but commented out, uncomment them. Keep the person's other agents. For a
second coding agent of the same kind, add `create_claude_agent(2)` with its own
`CLAUDE_2_OAUTH_TOKEN`.

## 4. Give them a sandbox

A sandbox gives each conversation and each Task its own container, so a coding agent cannot
touch this computer's files. Recommend it. Without one, coding agents run inside the API
container on this repository's files; that is only for one trusted person, and they must
choose it knowingly.

1. In [`app/sandbox.py`](../../../app/sandbox.py), set `SANDBOX_ENABLED = True`.
2. In [`compose.yaml`](../../../compose.yaml), uncomment the
   `/var/run/docker.sock:/var/run/docker.sock` line. The API uses it to start sandboxes; the
   sandboxes themselves never get it.
3. Build the sandbox image. The first build takes several minutes:

   ```sh
   docker build --target sandbox --load -t agno-sandbox:local .
   ```

4. Start the platform again: `docker compose up -d --build`, then wait for `/health`.

A sandbox starts empty, and the coding agent clones what the work names. `REPOSITORIES` lists
repositories to have cloned and ready in every sandbox. Suggest the person's main repository,
or leave it empty. It does not limit what a coding agent can clone; the GitHub token does.

Rebuild the sandbox image after an Agno upgrade or a Dockerfile change. It keeps the Agno it
was built with.

## 5. GitHub access

Without a token, coding agents can clone public repositories but cannot push. To work on
private repositories and open pull requests, the person creates a fine-grained token limited
to the repositories they mean, as in
[Publish changes to GitHub](../../../docs/coding-agents.md#publish-changes-to-github), and
pastes it into `GH_TOKEN` in their editor. Every coding agent run pushes as that token, so
the repositories it can reach are the limit on what coding agents can change.

After any change to `.env`, run `docker compose up -d agentos-api`; a restart does not read
the file again.

## 6. Show each one working

Send each coding agent you turned on this request, with the command in
[`AGENTS.md`](../../../AGENTS.md#develop) (`/agents/claude-1/runs`, then
`/agents/codex-1/runs`):

> Create sandbox-check.txt containing "The sandbox is working", then read it back. Do not
> commit or push anything.

The first run starts a sandbox and takes a minute or more. Check that `status` is
`COMPLETED` and the answer reads the file back. If it fails:

- A sign-in error means the setting in `.env` is wrong, expired or empty. A coding agent with
  a plan sign-in never falls back to the API key; make a new sign-in the same way.
- An error about the image means step 4.3 did not finish. One about the Docker socket means
  the line in `compose.yaml` is still commented out.
- For anything else, read `docker compose logs agentos-api`.

With `GH_TOKEN` set, offer one real task on a repository the person names, and ask first,
because it pushes a branch:

> In YOUR-ORG/YOUR-REPO, make one small improvement on a new branch, run the checks and open
> a draft pull request. Do not merge it.

## 7. From the person's own Claude

The coding agents are now reachable over MCP, so the person can hand work to them from the
Claude or ChatGPT they already use. Locally, MCP has no sign-in unless `MCP_CONNECT_SECRET`
is set. For Claude Code:

```sh
claude mcp add --transport http agentos http://localhost:8000/mcp
```

Then, in a new Claude Code session: "Ask claude-1 on AgentOS to review the open pull
requests in YOUR-ORG/YOUR-REPO." For the deployed platform, deploy-platform sets up
`MCP_CONNECT_SECRET` and the client connects to `<AGENTOS_URL>/mcp`.

## On the deployed platform

On the Docker host, `compose.prod.yaml` runs sandboxes on AWS AgentCore instead of Docker, and
checkpoints are kept in S3.
Do this once the platform is deployed with [deploy-platform](../deploy-platform/SKILL.md).
Follow [AWS AgentCore sandbox](../../../docs/coding-agents.md#aws-agentcore-sandbox) in
order:

1. **AWS profile.** Activate `.venv` (`./scripts/venv_setup.sh` if it is missing). Add
   `AWS_PROFILE` and `AWS_REGION` to `.env`. For SSO the person runs
   `aws sso login --profile <profile>` in their own terminal.
2. **Plan.** Run `scripts/aws.py plan` and show the person the account, region and resource
   names. Nothing changes.
3. **Apply.** Ask first: it creates billable resources. Then `scripts/aws.py apply` and wait
   for "Sandbox resources are ready". `scripts/aws.py status` prints the settings again later.
4. **The API's own key.** The person creates an access key for the printed `ApplicationUser`
   in the AWS console. It never passes through you.
5. **Host settings first, code second.** The person sets the variables in the docs' table,
   plus each coding agent's sign-in and `GH_TOKEN`, in `.env` on the host. Only then deploy
   the `app/main.py` and `app/sandbox.py` changes: with sandboxes on and no AWS settings, the
   API does not start.
6. **Check.** Once deployed, send each coding agent the request in step 6 from the AgentOS UI,
   in a new conversation. A healthy API alone does not show that sandboxes work.
