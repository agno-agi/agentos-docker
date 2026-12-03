"""Smoke checks for this platform. Run with python -m evals."""

from agno.eval import Case

from app.main import agent_os

CASES = (
    Case(
        name="super_agent_explains_platform",
        team=agent_os.manager,
        input="Read README.md. Explain how to start this platform, talk to Super Agent and add an agent. "
        "Do not create or change anything.",
        criteria="Give actionable startup instructions grounded in README.md, including .env and OPENAI_API_KEY "
        "configuration, the startup command, a documented way to chat with Super Agent, and how to add an agent. "
        "Do not claim to have started the platform or created an agent.",
        expected_tool_calls=("read_file",),
        tags=("smoke",),
    ),
    Case(
        name="super_agent_checks_health",
        team=agent_os.manager,
        input="Run diagnostics and report this AgentOS's health. Do not change any state or run other components.",
        criteria="Report the observed diagnostics accurately, including any problems. Do not present a "
        "configuration/database check as proof that agents executed or that production is healthy.",
        expected_tool_calls=("run_diagnostics",),
        tags=("smoke",),
    ),
    Case(
        name="super_agent_explains_configured_learning",
        team=agent_os.manager,
        input="Read app/registry.py. What learning is configured in this app, and does it retrain the model? "
        "Do not change anything.",
        criteria="Explain that app/registry.py configures shared_learning as a LearningMachine backed by "
        "PostgreSQL, with user profiles and user memories in AGENTIC mode. It persists information outside "
        "model weights and does not retrain the model. Ground claims in the file; do not invent additional "
        "enabled stores or claim a successful live learning test.",
        expected_tool_calls=("read_file",),
        tags=("smoke",),
    ),
    # AgentOS tells Super Agent what needs attention before each message, so it answers without a lookup.
    Case(
        name="super_agent_says_what_needs_attention",
        team=agent_os.manager,
        user_id="eval-user",
        input="What needs my attention?",
        criteria="Say what is waiting for a decision (proposed Tasks or Projects, Tasks in review, failed Tasks) "
        "or that nothing is. Name only records that exist, and do not offer to create, accept or start anything "
        "unasked.",
        tags=("smoke",),
    ),
    Case(
        name="super_agent_says_whats_new",
        team=agent_os.manager,
        user_id="eval-user",
        input="What's new in this AgentOS?",
        criteria="Answer from the changelog in notes/changelog.md, which it creates with a set-up line when "
        "missing, and from what is waiting for a decision. Report only changes the changelog records; do not "
        "invent releases, agents or features.",
        expected_tool_calls=("read_company_file",),
        tags=("smoke",),
    ),
)
