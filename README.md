# LlamaIndex Tools Integration: JobSweep

This tool spec connects agents to [JobSweep](https://jobsweep.works): an index of open jobs collected directly from 100,000+ company career sites on ~99 applicant tracking platforms (3.6M jobs). Duplicates are merged into one job, and every job links to the original posting.

## Installation

```bash
pip install llama-index-tools-jobsweep
```

## Credentials

The API works without a key (50 requests a day and 10 a minute per IP address). A free key raises the limit to 200 requests a day: <https://jobsweep.works/api/key>. Paid plans: <https://jobsweep.works/pricing>.

Pass the key as `JobSweepToolSpec(api_key="...")` or set `JOBSWEEP_API_KEY`.

## Tools

| Function | What it does |
| --- | --- |
| `search_jobs` | Full-text search with company, location, work mode, salary, age and platform filters; cursor pagination |
| `get_job` | One job with its description and source postings |
| `check_job_link` | Posting history for a job URL: how long it has been open, whether it looks like a ghost job |
| `search_companies` | Company name autocomplete with active job counts |
| `index_stats` | How recently postings were verified, overall and per platform |

Every function has an async twin, so the tools work with `await agent.run(...)`. Errors (rate limit, bad key, invalid arguments) carry a readable message with the next step.

## Usage

```python
import asyncio

from llama_index.core.agent.workflow import FunctionAgent
from llama_index.llms.openai import OpenAI
from llama_index.tools.jobsweep import JobSweepToolSpec

tool_spec = JobSweepToolSpec()

agent = FunctionAgent(
    tools=tool_spec.to_tool_list(),
    llm=OpenAI(model="gpt-4.1"),
    system_prompt="You help people find jobs. Always link the apply_url of each job you mention.",
)


async def main() -> None:
    response = await agent.run(
        "Find 5 remote data engineer jobs paying over 120k USD posted in the last 30 days."
    )
    print(response)


asyncio.run(main())
```

Calling a function directly:

```python
print(tool_spec.search_jobs(q="python backend", remote="remote", has_salary=True, limit=5))
```

## Links

- Website: <https://jobsweep.works>
- REST API: <https://jobsweep.works/api>
- For agents: <https://jobsweep.works/agents>
- MCP server: <https://github.com/ltrix07/jobsweep-mcp>

## License

MIT
