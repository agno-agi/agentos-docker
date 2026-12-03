"""
AgentOS Registry
================

What Super Agent can give the agents it builds: tools, models, functions, knowledge and memory.
Add here what your agents should be able to use.
"""

from os import getenv

from agno.fs import FileSystem
from agno.learn import LearningMachine, LearningMode, UserMemoryConfig, UserProfileConfig
from agno.registry import Registry
from agno.tools.file import FileGenerationTools
from agno.tools.github import GithubTools
from agno.tools.mcp import MCPTools
from agno.tools.parallel import ParallelTools
from agno.workflow.functions import content_to_file, csv_to_markdown_table, extract_json, extract_urls, json_to_csv

from app.settings import default_model
from db import create_knowledge, get_postgres_db


def get_web_tools() -> list[ParallelTools | MCPTools]:
    if getenv("PARALLEL_API_KEY"):
        return [ParallelTools()]
    # Without a key, Parallel's free hosted search. It is rate limited: set PARALLEL_API_KEY for real use.
    return [
        MCPTools(
            url="https://mcp.parallel.ai/mcp",
            transport="streamable-http",
            name="parallel_tools",
            timeout_seconds=30,
        )
    ]


def get_github_tools() -> list[GithubTools]:
    # With a token set, agents can read GitHub: repositories, issues and pull requests. Read only.
    token = getenv("GITHUB_READ_TOKEN") or getenv("GH_TOKEN")
    return [GithubTools(access_token=token, read_only=True)] if token else []


shared_knowledge = create_knowledge(name="shared-knowledge", table_name="shared_knowledge")

shared_learning = LearningMachine(
    db=get_postgres_db(),
    name="shared-learning",
    user_profile=UserProfileConfig(mode=LearningMode.AGENTIC),
    user_memory=UserMemoryConfig(mode=LearningMode.AGENTIC),
)

shared_notes = FileSystem(
    db=get_postgres_db(),
    namespace="shared-notes",
)

registry = Registry(
    name="AgentOS Registry",
    tools=[
        *get_web_tools(),
        *get_github_tools(),
        shared_notes.tools(add_instructions=True),
        # Agents can create these files and hand them over in the chat.
        FileGenerationTools(
            enable_pdf_generation=True,
            enable_docx_generation=True,
            enable_html_generation=True,
            enable_csv_generation=True,
            enable_json_generation=True,
            enable_txt_generation=True,
            enable_code_generation=True,
        ),
    ],
    models=[default_model()],
    functions=[
        extract_json,
        extract_urls,
        json_to_csv,
        csv_to_markdown_table,
        content_to_file,
    ],
    dbs=[get_postgres_db()],
    learning=[shared_learning],
    knowledge=[shared_knowledge],
)
