import json

import httpx
import pytest
from llama_index.core.tools.tool_spec.base import BaseToolSpec

from llama_index.tools.jobsweep import JobSweepToolSpec
from llama_index.tools.jobsweep._client import JobSweepError


def test_class():
    assert BaseToolSpec.__name__ in [b.__name__ for b in JobSweepToolSpec.__mro__]


def test_tool_list(transport):
    tools = JobSweepToolSpec(transport=transport).to_tool_list()
    assert [t.metadata.name for t in tools] == [
        "search_jobs", "get_job", "check_job_link", "search_companies", "index_stats",
    ]
    assert all(t.async_fn is not None for t in tools)
    assert "web search syntax" in tools[0].metadata.description
    assert tools[0].metadata.get_parameters_dict()["properties"]["remote"]["anyOf"][0]["enum"] == [
        "remote", "hybrid", "onsite", "unknown",
    ]


def test_search_jobs_sends_only_given_params(transport, requests, monkeypatch):
    monkeypatch.delenv("JOBSWEEP_API_KEY", raising=False)
    result = json.loads(JobSweepToolSpec(transport=transport).search_jobs(q="python", remote="remote", limit=5))
    request = requests[0]
    assert dict(request.url.params) == {"q": "python", "remote": "remote", "limit": "5"}
    assert "authorization" not in request.headers
    assert request.headers["user-agent"].startswith("llama-index-tools-jobsweep/")
    assert result["next_cursor"] == "abc"
    job = result["jobs"][0]
    assert job["apply_url"] == "https://acme.example/jobs/7"
    assert "locations" not in job and "department" not in job


def test_search_flags(transport, requests):
    JobSweepToolSpec(transport=transport).search_jobs(has_salary=True)
    assert dict(requests[0].url.params) == {"has_salary": "true", "limit": "20"}


def test_api_key_param_and_env(transport, requests, monkeypatch):
    JobSweepToolSpec(api_key="k1", transport=transport).search_companies("ac")
    assert requests[0].headers["authorization"] == "Bearer k1"
    monkeypatch.setenv("JOBSWEEP_API_KEY", "k2")
    JobSweepToolSpec(transport=transport).search_companies("ac")
    assert requests[1].headers["authorization"] == "Bearer k2"


def test_get_job_truncates_description(transport):
    result = json.loads(JobSweepToolSpec(transport=transport).get_job(7))
    assert len(result["description"]) == 8000
    assert result["description_truncated"] is True
    assert result["sources"][0]["platform"] == "greenhouse"


def test_check_job_link_and_stats(transport, requests):
    spec = JobSweepToolSpec(transport=transport)
    assert json.loads(spec.check_job_link("https://x.example/1")) == {"report": None, "other_matches": []}
    assert requests[0].url.params["url"] == "https://x.example/1"
    assert json.loads(spec.index_stats())["as_of"]


async def test_async_functions(transport):
    spec = JobSweepToolSpec(transport=transport)
    assert json.loads(await spec.asearch_jobs(q="rust"))["jobs"][0]["id"] == 7
    assert json.loads(await spec.aget_job(7))["id"] == 7
    assert json.loads(await spec.asearch_companies("ac")) == [{"name": "Acme", "active_jobs": 3}]
    assert json.loads(await spec.acheck_job_link("https://x.example/1"))["report"] is None
    assert json.loads(await spec.aindex_stats())["overall"] == {"postings": 1}


async def test_tool_acall(transport):
    tool = JobSweepToolSpec(transport=transport).to_tool_list()[0]
    output = await tool.acall(q="rust", limit=3)
    assert json.loads(output.content)["jobs"][0]["id"] == 7


@pytest.mark.parametrize(
    ("status", "text"),
    [(429, "rate limit reached"), (401, "rejected the API key"), (422, "rejected the arguments")],
)
def test_error_messages(status, text):
    spec = JobSweepToolSpec(transport=httpx.MockTransport(lambda request: httpx.Response(status, text="bad")))
    with pytest.raises(JobSweepError, match=text):
        spec.search_companies("a")


def test_not_found_raises(transport):
    with pytest.raises(httpx.HTTPStatusError):
        JobSweepToolSpec(transport=transport).get_job(999)
