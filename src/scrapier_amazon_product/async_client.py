"""Asynchronous client for ``amazon-product``.

A mirror of :mod:`scrapier_amazon_product.client`: same method names,
same arguments, same return shapes, awaited. The two send byte-identical
payloads because both build them through
:mod:`scrapier_amazon_product._params`, and a test asserts the two
surfaces stay in step.
"""
from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator, Dict, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import AsyncJob
from .models import Page
from .client import _UNLOCKED

__all__ = ["AsyncAmazonProduct"]


class AsyncAmazonProduct:
    """Amazon Product from the Scrapier API.

    Scrape one Amazon product in full: attributes, ranks, A+ content and
    review summary.

    Reads one Amazon product in full -- far more than a search row
    carries: the attribute table, the bestseller ranks, the A+ content,
    the answered questions and Amazon's own AI review summary.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        async with AsyncAmazonProduct() as client:
            # a full URL, not a bare ASIN - see the quirks
            detail = await client.product("https://www.amazon.com/dp/B0CX23V2ZK")
            print(detail["title"])
            print(detail["rating"]["value"], detail["rating"]["votes_count"])
            print(detail["bestseller_ranks"], detail["attributes"])

            # the same slug, keyword shape - and where a price does show up
            cards = await client.product_search("usb-c hub", max_items=40)

    Worth knowing before you parse the output:

    * **This slug serves two shapes**, and which one you get depends on the
      input. A full product URL returns one product; a keyword returns SERP
      cards under a different rows key. Both live in this package, as
      ``product()`` and ``product_search()``.

    * **Pass a full URL to ``product()``, not a bare ASIN.** Measured live:
      ``https://www.amazon.com/dp/B07FZ8S74R`` returns the product, while the
      bare ``B07FZ8S74R`` is treated as a keyword and falls into the search
      path, which answered ``500`` with ``RuntimeError: Amazon search page
      could not be fetched (blocked or network error)``. Use
      ``product_search()`` deliberately if you want the keyword shape.

    * **``rating`` is a nested object**, not a flat number. Measured shape:
      ``{"type": "rating_element", "rating_type": "Max5", "value": 4.8,
      "votes_count": 1076, "rating_max": 5}``, so read
      ``detail["rating"]["value"]`` and ``detail["rating"]["votes_count"]``.

    * **Do not expect a price from this shape.** Measured live on several
      products, every price field came back ``null`` -- ``price``,
      ``list_price``, ``shipping_price``, ``price_range``, ``price_from`` and
      ``price_to``. The keys exist, so a schema reading would suggest
      otherwise, but the values do not. For a price today, use
      ``scrapier-amazon-search`` (whose rows carry ``price`` and
      ``retail_price``) or the ``product_search()`` shape in this package. When
      the field starts being populated again it is a nested object, so read it
      as ``detail["price"]["value"]`` rather than as a number.

    * The ``product_search`` shape returns ``title`` and ``data_asin``,
      ``badges``, ``in_stock``, ``delivery_info``, ``amazon_choice_text``,
      ``best_seller_category``, ``bought_past_month`` and ``details_scraped``
      -- closer to a card than to the full record.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 60s for this endpoint.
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
        timeout: float = 120.0,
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

    async def __aenter__(self) -> "AsyncAmazonProduct":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.aclose()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AsyncAmazonProduct base_url={self._config.base_url!r}>"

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

    async def _walk(
        self,
        params: Dict[str, Any],
        *,
        max_items: Optional[int],
        max_pages: Optional[int],
        method: str,
        items_key: Optional[str] = None,
        carry: Sequence[str] = (),
    ) -> AsyncIterator[Dict[str, Any]]:
        """Yield rows across pages until the cursor runs out."""
        if max_items is not None and max_items <= 0:
            return
        keep = tuple(_UNLOCKED) + tuple(carry)
        carried = {k: params[k] for k in keep if params.get(k) is not None}
        taken, pages, seen_cursors = 0, 0, set()
        while True:
            page = await self._page(params, method, items_key)
            pages += 1
            rows, hit_limit = _http.truncate(page.items, max_items, taken)
            for row in rows:
                yield row
            taken += len(rows)
            if hit_limit or not page.has_more:
                return
            if max_pages is not None and pages >= max_pages:
                return
            cursor = page.next_cursor
            if cursor in seen_cursors:
                return
            seen_cursors.add(cursor)
            params = dict(carried, cursor=cursor)

    @staticmethod
    async def _collect(rows: AsyncIterator[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [row async for row in rows]

    # ── bulk jobs ─────────────────────────────────────────────────────────
    async def _poll(self, job_id: str) -> Dict[str, Any]:
        return await self._send(
            f"jobs/{job_id}", _http.job_request(self._config, job_id)
        )

    async def job(self, job_id: str) -> AsyncJob:
        """Re-attach to a job submitted earlier, by id, and poll it once."""
        handle = AsyncJob({"job": {"job_id": job_id}}, self._poll)
        return await handle.refresh()

    async def product_page(
        self,
        url: Any,
        *,
        location: Optional[str] = None,
        use_proxy: Optional[bool] = None,
        raw_data: Optional[bool] = None,
        method: str = "POST",
    ) -> Page:
        """One record from ``amazon-product`` - 1 row, envelope included.

        Most callers want the plain record instead - see :meth:`product`.

        Args:
            url: A full Amazon product URL. **Not a bare ASIN** -- a bare
                    ASIN is routed into the keyword shape instead, which is not
                    what you want here and was failing when this was measured.
            location: Which Amazon marketplace to read, by country name.
                    Defaults to the United States.
                One of :data:`LOCATION_VALUES` -- United States, Australia, Belgium, Brazil, ....
        """
        p.require(url, None, "product_page")
        return await self._page(
            p.build(url, location, use_proxy, raw_data),
            method,
        )

    async def product(
        self,
        url: Any,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Scrape one Amazon product in full: attributes, ranks, A+ content and review summary.

        One request, one record. Returns an empty dict when the API
        reports no record rather than raising.
        """
        page = await self.product_page(url, **kwargs)
        return page.item or {}

    async def product_search_page(
        self,
        query: Any = None,
        *,
        location: Optional[str] = None,
        cursor: Optional[str] = None,
        use_proxy: Optional[bool] = None,
        raw_data: Optional[bool] = None,
        method: str = "POST",
    ) -> Page:
        """SERP cards for a keyword, from the same slug. Lighter than a full product record but richer than a plain search row: these carry the badges, the stock state and the delivery info.

        The same slug as the rest of this package, answering with a
        different payload: the rows come back under ``products`` for this
        shape.
        """
        p.require(query, cursor, "product_search_page")
        return await self._page(
            p.build_product_search(query, location, cursor, use_proxy, raw_data),
            method,
            items_key="products",
        )

    def iter_product_search(
        self,
        query: Any,
        *,
        location: Optional[str] = None,
        max_items: Optional[int] = None,
        max_pages: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        method: str = "POST",
    ) -> AsyncIterator[Dict[str, Any]]:
        """Walk the product_search shape, yielding one row at a time."""
        return self._walk(
            p.build_product_search(query, location, None, use_proxy),
            max_items=max_items,
            max_pages=max_pages,
            method=method,
            items_key="products",
        )

    async def product_search(
        self,
        query: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """:meth:`iter_product_search` collected into a list."""
        return await self._collect(self.iter_product_search(query, **kwargs))

    async def bulk(
        self,
        urls: Union[Any, Sequence[Any]],
        *,
        location: Optional[str] = None,
        max_items: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
    ) -> AsyncJob:
        """Submit many inputs as one background job.

        Where :meth:`product` runs one scrape inside the HTTP request,
        this queues the work and hands back a
        :class:`~scrapier_amazon_product.jobs.AsyncJob` to poll - the
        right shape for hundreds of inputs.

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
                    location,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return AsyncJob(body, self._poll)
