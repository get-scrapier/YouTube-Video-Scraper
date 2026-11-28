"""Asynchronous client for ``youtube-video-details``.

A mirror of :mod:`scrapier_youtube_video_details.client`: same method
names, same arguments, same return shapes, awaited. The two send
byte-identical payloads because both build them through
:mod:`scrapier_youtube_video_details._params`, and a test asserts the
two surfaces stay in step.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import AsyncJob
from .models import Page

__all__ = ["AsyncYoutubeVideoDetails"]


class AsyncYoutubeVideoDetails:
    """YouTube Video Details from the Scrapier API.

    Scrape one YouTube video's stats, tags, transcript and engagement
    rate.

    Reads one video in full: the description, the view, like and comment
    counts, the tags, the resolution, the transcript, and a computed
    engagement rate.

    The endpoint to reach for when you have a video id and want everything
    about it.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        async with AsyncYoutubeVideoDetails() as client:
            video = await client.video_details("dQw4w9WgXcQ")[0]
            print(video["views"], video["likes"], video["engagement_rate"])
            print(video["tags"])        # often empty - see the quirks

    Worth knowing before you parse the output:

    * **``tags`` is the uploader's keyword list and it is often empty.**
      YouTube stopped showing tags publicly years ago; they are still in the
      page source when set, but many channels no longer bother. An empty
      ``tags`` is not a scrape failure.

    * **``engagement_rate`` is computed server-side**, so it is consistent
      across videos without you deciding whether to divide by views or by
      subscribers. ``views``, ``likes`` and ``comment_count`` are all present
      if you want your own measure.

    * **It does not paginate.** One row per video and ``next_cursor`` ``None``,
      so there is no ``iter_`` method -- use ``bulk()`` for many videos.

    * ``transcript`` here is whatever captions exist. For language selection
      and SRT output use ``scrapier-youtube-subtitles``.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 100s for this endpoint.
        max_retries: Retries for 429/503/5xx and transport failures, with
            jittered backoff that honours ``Retry-After``.
        http_client: An ``httpx.AsyncClient`` to reuse.
            When given, the caller owns closing it; otherwise this client
            manages its own.

    Raises:
        ConfigurationError: No API key was found.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 160.0,
        max_retries: int = 3,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = _http.Config.build(api_key, base_url, timeout, max_retries)
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            timeout=self._config.http_timeout()
        )

    # ── lifecycle ─────────────────────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._config.base_url

    async def aclose(self) -> None:
        """Close the underlying connection pool, if this client owns it."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncYoutubeVideoDetails":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.aclose()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AsyncYoutubeVideoDetails base_url={self._config.base_url!r}>"

    # ── transport ─────────────────────────────────────────────────────────
    async def _send(self, endpoint: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send one request, retrying what is worth retrying."""
        headers = dict(self._config.headers())
        headers.update(request.pop("headers", None) or {})
        attempt = 0
        while True:
            response: Optional[httpx.Response] = None
            try:
                response = await self._client.request(
                    headers=headers, timeout=self._config.http_timeout(), **request
                )
            except httpx.HTTPError as exc:
                if not _http.should_retry(None, attempt, self._config.max_retries):
                    raise _http.wrap_transport_error(exc, endpoint) from exc
            else:
                if not _http.should_retry(response, attempt, self._config.max_retries):
                    return _http.raise_for_response(response, endpoint)
            await asyncio.sleep(_http.backoff_delay(attempt, response))
            attempt += 1

    # ── account ───────────────────────────────────────────────────────────
    async def account(self) -> Dict[str, Any]:
        """Who your Scrapier key belongs to, and what it has left. Free."""
        return await self._send("me", _http.account_request(self._config))

    async def credits(self) -> Optional[int]:
        """Credit balance on this key, or ``None`` if the API did not report one."""
        return ((await self.account()).get("credits") or {}).get("balance")

    # ── generic access ────────────────────────────────────────────────────
    async def fetch(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        method: str = "POST",
    ) -> Page:
        """Call the endpoint with a raw payload and return one :class:`Page`."""
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params or {}, method)
        )
        return _http.to_page(body, ep.SLUG, ep.ITEMS_KEY)

    async def _page(
        self, params: Dict[str, Any], method: str, items_key: Optional[str] = None
    ) -> Page:
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params, method)
        )
        return _http.to_page(body, ep.SLUG, items_key or ep.ITEMS_KEY)

    # ── bulk jobs ─────────────────────────────────────────────────────────
    async def _poll(self, job_id: str) -> Dict[str, Any]:
        return await self._send(
            f"jobs/{job_id}", _http.job_request(self._config, job_id)
        )

    async def job(self, job_id: str) -> AsyncJob:
        """Re-attach to a job submitted earlier, by id, and poll it once."""
        handle = AsyncJob({"job": {"job_id": job_id}}, self._poll)
        return await handle.refresh()

    async def video_details_page(
        self,
        url: Any,
        *,
        use_proxy: Optional[bool] = None,
        raw_data: Optional[bool] = None,
        method: str = "POST",
    ) -> Page:
        """One record from ``youtube-video-details`` - 1 row, envelope included.

        Most callers want the plain record instead - see
        :meth:`video_details`.

        Args:
            url: A YouTube video URL, or a bare eleven-character video id
                    (``dQw4w9WgXcQ``).
        """
        p.require(url, None, "video_details_page")
        return await self._page(
            p.build(url, use_proxy, raw_data),
            method,
        )

    async def video_details(
        self,
        url: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Scrape one YouTube video's stats, tags, transcript and engagement rate.

        One request, and all the rows it returns. This endpoint does not
        paginate, so there is no cursor to follow and no ``iter_`` method
        -- what you get here is everything.
        """
        page = await self.video_details_page(url, **kwargs)
        return page.items

    async def bulk(
        self,
        urls: Union[Any, Sequence[Any]],
        *,
        max_items: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
    ) -> AsyncJob:
        """Submit many inputs as one background job.

        Where :meth:`video_details` runs one scrape inside the HTTP
        request, this queues the work and hands back a
        :class:`~scrapier_youtube_video_details.jobs.AsyncJob` to poll -
        the right shape for hundreds of inputs.

        ::

            job = await client.bulk([...], max_items=1000)
            rows = await job.wait(timeout=1800)

        Args:
            urls: One input or a sequence of them.
            max_items: Rows per input, up to 10,000.
            idempotency_key: Sent as an ``Idempotency-Key`` header for
                first-party callers that honour it. Measured against
                ``proxy.scrapier.io`` it makes no difference, because
                dedupe there is already keyed on the parameters.

        Submits are deduplicated server-side on the request's own
        parameters, so an identical request returns the job the first
        one created - **including when that job failed**. Vary a
        parameter to force a fresh attempt.
        """
        body = await self._send(
            ep.SLUG,
            _http.v1_request(
                self._config,
                ep.SLUG,
                p.bulk_build(
                    urls,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return AsyncJob(body, self._poll)
