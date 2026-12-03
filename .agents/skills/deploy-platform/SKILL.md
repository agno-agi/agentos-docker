---
name: deploy-platform
description: Deploy this AgentOS to a Docker host with its production Compose override, turn on sign-in and check the live platform. Use when the person wants the platform live or in production, wants to redeploy or update what is deployed, or wants a production setting or credential changed.
---

# Deploy the platform on a Docker host

Your job is to get this repository running on the person's Docker host with sign-in on, and
to show that it works. The host builds and runs this checkout with
[compose.yaml](../../../compose.yaml) and [compose.prod.yaml](../../../compose.prod.yaml).
The person enters the secrets in the host's `.env`; you prepare the repository, tell them
what to set and check each result.

You are done when the deployed platform runs with `RUNTIME_ENV=prd`, `/health` answers,
`/agents` refuses a request with no token, and the AgentOS UI connects and gets an answer
from Super Agent. Say which of these you checked yourself and which the person told you.

The order matters. With `prd` and no verification key the API refuses to start, so do
steps 2 and 3 before step 4.

## 1. The repository and the host

The host deploys a checkout of a repository the person owns. If `origin` is still the public
template, [Make this platform yours](../../../README.md#make-this-platform-yours) in the
README has the commands; use a private repository unless they want it public. The host needs
Docker Compose 2.24.4 or newer and a public HTTPS reverse proxy or tunnel to port 8000,
which Compose publishes on loopback only.

Before deploying, read [`app/sandbox.py`](../../../app/sandbox.py) and the `agents` list in
[`app/main.py`](../../../app/main.py). With a coding agent listed and `SANDBOX_ENABLED = True`,
the override's `SANDBOX_PROVIDER=agentcore` stops the API from starting until the AWS
settings in [docs/coding-agents.md](../../../docs/coding-agents.md#aws-agentcore-sandbox) are
in the host's `.env`. Do that setup first, or deploy with sandboxes off and add them later with
[setup-coding-agents](../setup-coding-agents/SKILL.md).

If the person already has this deployed, reuse its checkout, `.env` and database volume and
go to "Updating" below.

## 2. Sign-in

In [AgentOS](https://os.agno.com/?ref=docker-template), the person creates a **Live**
connection with the public HTTPS URL, enables JWT authorization for it (when connecting, or
later from the OS Settings page) and copies the public verification key.

## 3. Production settings

In `.env` on the host (`cp example.env .env` if it is missing), the person sets:

| Variable | Value |
| --- | --- |
| `OPENAI_API_KEY` | The real key, in place of the placeholder. Compose passes `.env` through unchanged. |
| `DB_PASS` | A strong password, before the first start. Changing it later does not change an existing database's password. |
| `AGENTOS_URL` | The public HTTPS URL, with no trailing slash. Scheduling and MCP sign-in use it. |
| `JWT_VERIFICATION_KEY` | The whole public PEM, in quotes, with real line breaks. |
| What the agents need | For example `ANTHROPIC_API_KEY` or `CLAUDE_1_OAUTH_TOKEN` for `claude-1`. [example.env](../../../example.env) lists them. |

Secrets go into `.env` by the person's hand, never through you. Leave settings that already
work as they are.

For Claude and ChatGPT to connect over MCP, also set `MCP_CONNECT_SECRET` to a long random
value; the client connects to `<AGENTOS_URL>/mcp` and the person enters the secret on the
consent page. Coding clients use `uvx agno connect --url <AGENTOS_URL>`.

## 4. Start it

```sh
docker compose -f compose.yaml -f compose.prod.yaml up -d --build
```

The override sets `RUNTIME_ENV=prd`, removes the development bind mount and hot reload, and
keeps PostgreSQL on loopback. If the API does not come up, the reason is in
`docker compose logs agentos-api`.

## 5. Check it

- `/health` answers and `/docs` loads.
- `/agents` with no token is refused.
- The AgentOS UI connects and Super Agent answers the person. With sign-in on, a new person
  has the `member` role, which runs agents but not Super Agent; Super Agent needs the
  `platform` role. Give it to the people who should have it in the AgentOS UI's user
  management, or through the `/authz` API.
- With MCP set up: a POST to `/mcp` with no token is refused and the person's client
  connects. A plain `GET /mcp` shows nothing either way.

Production has its own database. Agents built by Super Agent locally, documents and CompanyOS
records are not there until they are added there.

## Updating

On the host, pull the branch and run the command in step 4 again; it rebuilds the image and
replaces the API. After a change to `.env`, run the same command: a restart does not read
the file again. Keep the database volume: every conversation, agent built in Studio and
CompanyOS record is in it, and `docker compose down -v` deletes it.

Coding agents and their sandboxes on the deployed platform are set up with
[setup-coding-agents](../setup-coding-agents/SKILL.md), and more than one API instance in
[docs/scaling.md](../../../docs/scaling.md).
