"""
CompanyOS
=========
"""

from pathlib import Path

from agno.company import Goal, Routine, Source

# The upstream template for this AgentOS.
UPSTREAM = "https://github.com/agno-agi/agentos-docker"
UPSTREAM_PIN = "https://raw.githubusercontent.com/agno-agi/agentos-docker/main/pyproject.toml"

# These instructions are saved when the Routine is first created.
# After that, edit the Routine in the Company page.
MAINTENANCE = f"""\
Check whether the upstream template for this AgentOS is on a newer Agno version.

Compare the Agno version pinned in this repository's pyproject.toml with the one pinned
in upstream's pyproject.toml. If upstream's is not newer, stop: propose nothing.

If it is newer, propose one Task, "Upgrade to Agno <version>", with this brief:
clone {UPSTREAM}, list what changed since this repository's Agno version, take the
changes that are useful, and open a pull request that mentions the updates, what was
left out and why. Follow "Upgrading Agno" in AGENTS.md. This work changes a repository,
so it needs a coding agent.

Propose nothing else. Every run, write the date and both versions to the Goal's status.
"""

goals = [
    Goal(
        id="this-agentos",
        name="AgentOS maintenance",
        objective="Keep this AgentOS up to date with its upstream template.",
        sources=[
            Source(type="website", reference=UPSTREAM_PIN),
            Source(type="git", reference=str(Path(__file__).resolve().parents[1])),
        ],
        routines=[
            # This routine runs on Agno's default routine executor: `miniagent`.
            Routine(
                enabled=True,
                auto_accept=False,
                # Mondays at 9am UTC.
                cron_expr="0 9 * * 1",
                instructions=MAINTENANCE,
                name="agentos-maintenance",
            ),
        ],
    ),
]
