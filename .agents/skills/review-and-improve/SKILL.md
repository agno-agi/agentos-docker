---
name: review-and-improve
description: Check that this repository does what its documents say. Compares README, AGENTS.md, docs, example.env and the skills with the code, the configuration and the running platform, reports each mismatch and fixes the documents when asked. Use for a consistency check of the repository, before a release, or after a refactor or an upgrade. This is about the repository, not about how well an agent answers; for that use improve.
---

# Review the repository

Your job is to find where this checkout does not do what its documents promise.

A good result is a list of mismatches, the ones that would hurt a user first. Each has the
file and line that makes the promise, what the code or the running platform does instead,
and which side you think is wrong. A request to review changes nothing. A request to fix
covers the documents; a mismatch that needs a code change is reported, with the evidence.

## Where the promises are, and what to check them against

| The documents say | Check it against |
| --- | --- |
| Which agents, teams and workflows the platform serves | What `AgentOS(...)` is given in [`app/main.py`](../../../app/main.py), and `GET /agents`, `/teams` and `/workflows` on the running stack at `http://localhost:8000` |
| Descriptions and quick prompts | [`app/config.yaml`](../../../app/config.yaml) and `GET /config`. Keys under `manifest` are IDs; an entry shows only while that ID is served. |
| Settings and their defaults | [`example.env`](../../../example.env), `compose.yaml`, `compose.prod.yaml` and the `getenv` calls in the code and `scripts/`. A coding agent's sign-in names are built from its number, and model keys and `JWT_*` are read by Agno. |
| What Studio can build with | [`app/registry.py`](../../../app/registry.py) and `GET /registry`, which answers 20 at a time (`?page=2`) and also lists what is declared in code |
| Goals and Routines | [`app/company.py`](../../../app/company.py), and `GET /company/goals` and `/company/routines` |
| Coding agents and sandboxes | [`agents/coding_agents.py`](../../../agents/coding_agents.py), [`app/sandbox.py`](../../../app/sandbox.py), the Docker socket mount in `compose.yaml` and `SANDBOX_PROVIDER` in `compose.yaml` and `compose.prod.yaml` |
| Local setup and deployment | `compose.yaml`, `Dockerfile` and [`compose.prod.yaml`](../../../compose.prod.yaml) |
| Commands | Run the ones that only read. [`AGENTS.md`](../../../AGENTS.md#verification) says what each check shows and which ones spend model calls. |
| Eval cases | [`evals/cases.py`](../../../evals/cases.py): each names an agent or team and tools that exist |
| Links between the documents and the skills | Each resolves, anchors included |

## What is not obvious

- There are three things to compare, not two. `app/company.py` is read once, when a Goal or
  Routine is first created, and `app/config.yaml` is read when the API starts. The running
  platform can differ from both the documents and the code. So can the images: the API image
  and `agno-sandbox:local` hold the Agno they were built with, not the one pinned today.
- When a document and the code disagree, work out which one is the mistake before changing
  either. A document that describes the safer or the intended behavior is often right, and
  editing it to match the code hides a bug. Say which side you think is wrong and why.
- Statements about a default go stale first: what is on or off, a version, a count. Check
  each against the line of code that sets it.
- Super Agent, Platform Builder and Mini Agent belong to Agno, and `GET /agents` does not list
  the last two. What they do is checked against the pinned Agno, whose source is in the API
  container, not against this repository.
- The skills are documents too. In them it is endpoints, command flags and counts that go
  stale.
- Ask before running evals, agents or coding agents as part of a review. They spend model
  calls, and coding agents run commands.
