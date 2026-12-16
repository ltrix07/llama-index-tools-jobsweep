"""JobSweep tool spec."""

import json
from typing import Any, Literal

import httpx
from llama_index.core.tools.tool_spec.base import BaseToolSpec

from llama_index.tools.jobsweep import _client

EmploymentType = Literal["full_time", "part_time", "contract", "temporary", "internship", "other"]
RemoteMode = Literal["remote", "hybrid", "onsite", "unknown"]


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class JobSweepToolSpec(BaseToolSpec):
    """Search open jobs collected from 100,000+ company career sites."""

    spec_functions = [
        ("search_jobs", "asearch_jobs"),
        ("get_job", "aget_job"),
        ("check_job_link", "acheck_job_link"),
        ("search_companies", "asearch_companies"),
        ("index_stats", "aindex_stats"),
    ]

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = _client.DEFAULT_BASE_URL,
        transport: httpx.BaseTransport | httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """
        Initialize with parameters.

        Args:
            api_key: JobSweep API key; falls back to the JOBSWEEP_API_KEY environment
                variable, and works without a key at 50 requests a day per IP.
            base_url: API host, https://jobsweep.works by default.
            transport: httpx transport override, mainly for tests.

        """
        self.api_key = api_key
        self.base_url = base_url
        self.transport = transport

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return _client.get(
            path, params, api_key=self.api_key, base_url=self.base_url, transport=self.transport
        )

    async def _aget(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return await _client.aget(
            path, params, api_key=self.api_key, base_url=self.base_url, transport=self.transport
        )

    @staticmethod
    def _search_params(**kwargs: Any) -> dict[str, Any]:
        for flag in ("has_salary", "include_closed"):
            kwargs[flag] = kwargs.get(flag) or None
        return kwargs

    def search_jobs(
        self,
        q: str | None = None,
        company: str | None = None,
        location: str | None = None,
        remote: RemoteMode | None = None,
        employment_type: EmploymentType | None = None,
        platform: str | None = None,
        posted_after: str | None = None,
        max_age_days: int | None = None,
        has_salary: bool = False,
        min_salary: int | None = None,
        salary_currency: str | None = None,
        include_closed: bool = False,
        cursor: str | None = None,
        limit: int = 20,
    ) -> str:
        """
        Search canonical (deduplicated) open jobs. Returns a page of jobs and a next_cursor; link users to the apply_url field.

        Args:
            q: Full-text query (web search syntax): "quoted phrases", OR, -exclude and (parentheses). `-word` excludes it from the whole query, or from the parentheses it stands in; unbalanced parentheses are an error. Empty means no text filter and ordering by recency. Max 200 characters.
            company: Company name contains (case-insensitive).
            location: Comma-separated parts, all must match: a country name matches the parsed country, a US state its name or code, any other part the raw location (case-insensitive contains).
            remote: Work mode: `remote`, `hybrid` or `onsite` as stated by the employer, or `unknown` for jobs that state none (about two in three).
            employment_type: Exact employment type.
            platform: Platform key, e.g. `greenhouse`.
            posted_after: ISO 8601 timestamp with timezone; matches posted_at, or the time JobSweep first saw the job when the platform gives no posting date.
            max_age_days: Only jobs at most this many days old (1-3650), by posted_at or, without one, first_seen_at. Employers often leave postings up for months: max_age_days=90 hides those.
            has_salary: Only jobs whose posting states a salary.
            min_salary: Only jobs whose posted range reaches this yearly amount in `salary_currency` (USD unless given). Hourly, daily, weekly and monthly pay is converted; a salary without a stated period never matches.
            salary_currency: ISO 4217 code such as `EUR`; only jobs with a salary in it.
            include_closed: Include closed jobs.
            cursor: `next_cursor` from the previous page.
            limit: Page size, 1-100: up to 100 with an API key, 25 without.

        """
        params = self._search_params(
            q=q, company=company, location=location, remote=remote, employment_type=employment_type,
            platform=platform, posted_after=posted_after, max_age_days=max_age_days,
            has_salary=has_salary, min_salary=min_salary, salary_currency=salary_currency,
            include_closed=include_closed, cursor=cursor, limit=limit,
        )
        return _dump(_client.compact_page(self._get("/jobs", params)))

    async def asearch_jobs(self, **kwargs: Any) -> str:
        """Search canonical (deduplicated) open jobs. Returns a page of jobs and a next_cursor; link users to the apply_url field."""
        return _dump(_client.compact_page(await self._aget("/jobs", self._search_params(**kwargs))))

    def get_job(self, job_id: int) -> str:
        """
        Get one canonical job with its full description and the source postings it was merged from.

        Args:
            job_id: Job id from search_jobs.

        """
        return _dump(_client.compact_job_detail(self._get(f"/jobs/{job_id}")))

    async def aget_job(self, job_id: int) -> str:
        """Get one canonical job with its full description and the source postings it was merged from."""
        return _dump(_client.compact_job_detail(await self._aget(f"/jobs/{job_id}")))

    def check_job_link(self, url: str) -> str:
        """
        Posting history for a job link: how long it has been open and whether the same title at the company appeared before. `report` is null when the link is not in the index. `status` is `unverified` when the posting's source was not re-checked for over 3 days, so JobSweep cannot confirm it is still open.

        Args:
            url: Link to a job posting (apply or source link, or a JobSweep job link).

        """
        return _dump(self._get("/ghost-check", {"url": url}))

    async def acheck_job_link(self, url: str) -> str:
        """Posting history for a job link: how long it has been open and whether the same title at the company appeared before."""
        return _dump(await self._aget("/ghost-check", {"url": url}))

    def search_companies(self, q: str | None = None, limit: int = 10) -> str:
        """
        Company autocomplete: find companies by name, with their number of active jobs.

        Args:
            q: Company name contains.
            limit: Number of companies, 1-50.

        """
        return _dump(self._get("/companies", {"q": q, "limit": limit}))

    async def asearch_companies(self, q: str | None = None, limit: int = 10) -> str:
        """Company autocomplete: find companies by name."""
        return _dump(await self._aget("/companies", {"q": q, "limit": limit}))

    def index_stats(self) -> str:
        """How recently open postings were verified: the share of open postings last seen open at the source within 24 hours, 3 days and 7 days, overall and per platform (`seen_*` counts out of `postings`). Rebuilt about every two hours; `as_of` says when."""
        return _dump(self._get("/platforms/freshness"))

    async def aindex_stats(self) -> str:
        """How recently open postings were verified, overall and per platform."""
        return _dump(await self._aget("/platforms/freshness"))
