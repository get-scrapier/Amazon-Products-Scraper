[![Amazon Product Scraper API by Scrapier](assets/banner.png)](https://scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper)

# Amazon Product Scraper for Python

Scrape any Amazon product page to clean JSON: title, rating and review count,
brand, attribute table, bestseller ranks, A+ content, Q&A and Amazon's AI review
summary. Built on the [Scrapier Amazon Scraper API](https://scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper) —
no Amazon login, no Product Advertising API key, no headless browser to run.

[![tests](https://github.com/get-scrapier/Amazon-Products-Scraper/actions/workflows/test.yml/badge.svg)](https://github.com/get-scrapier/Amazon-Products-Scraper/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Quickstart](#how-to-scrape-amazon-product-data-with-python) ·
[Fields](#fields-you-actually-get-back) ·
[Bulk](#bulk-jobs) ·
[CLI](#command-line) ·
[FAQ](#faq) ·
[Get an API key](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper)

## How to scrape Amazon product data with Python

1. Get a free API key from the
   [Scrapier dashboard](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper).
2. Install:

   ```bash
   pip install git+https://github.com/get-scrapier/Amazon-Products-Scraper
   ```

3. Scrape:

   ```python
   from scrapier_amazon_product import AmazonProduct

   client = AmazonProduct(api_key="sk_live_...")   # or set SCRAPIER_API_KEY

   detail = client.product("https://www.amazon.com/dp/B0CX23V2ZK")
   print(detail["title"])
   print(detail["rating"]["value"], detail["rating"]["votes_count"])
   print(detail["bestseller_ranks"])
   ```

More in [`examples/`](examples/).

## Use cases

- **Product research** — compare attributes, ratings and ranks across competitors.
- **Catalog enrichment** — fill your own product database with specs and A+ content.
- **Brand monitoring** — track bestseller rank and review count over time.
- **Review analysis** — pull Amazon's AI review summary and the Q&A for NLP.
- **Marketplace coverage** — 21 Amazon marketplaces, from the US to Japan.

## What it does

Reads one Amazon product in full -- far more than a search row carries:
the attribute table, the bestseller ranks, the A+ content, the answered
questions and Amazon's own AI review summary.

Wraps the Scrapier `amazon-product` endpoint.

## Calling it

```python
record = client.product(url)   # a plain dict
page = client.product_page(url)
page.item           # the same record
page.data           # the whole envelope
```

One request, one record. An input the API has no record for comes back
as an empty dict rather than raising.

## Two shapes, one endpoint

`amazon-product` answers with a different payload depending on what you
ask it for, so this package carries all of them:

```python
client.product(url)   # rows under 'product'
client.product_search(query)   # rows under 'products'
```

**`product_search()`** — SERP cards for a keyword, from the same slug. Lighter than a full product record but richer than a plain search row: these carry the badges, the stock state and the delivery info.

## Fields you actually get back

Observed on live responses, not copied from a schema.

| Field | Notes |
|---|---|
| `asin`, `title` | identity -- and yes, this shape has a ``title`` |
| `price`, `list_price`, `shipping_price`, `price_range`, `price_from`, `price_to` | **all measured ``null``** -- see the quirks |
| `rating` | **nested** -- ``value``, ``votes_count``, ``rating_max``, ``rating_type`` |
| `brand`, `author` | who made or wrote it |
| `attributes` | the specification table |
| `categories`, `bread_crumbs` | where it sits in the catalog |
| `bestseller_ranks` | its rank in each category |
| `a_plus_content` | the rich marketing section |
| `ai_reviews_summary` | Amazon's own generated review summary |
| `answered_questions` | the Q&A |
| `bought_past_month` | recent demand |
| `book_description` | for books |

## Options

| Argument | What it does |
|---|---|
| `location` | Which Amazon marketplace to read, by country name. Defaults to the United States. One of: `United States`, `Australia`, `Belgium`, `Brazil`, `Canada`, `France`, `Germany`, `India`, `Italy`, `Japan`, `Mexico`, `Netherlands`, `Poland`, `Saudi Arabia`, `Singapore`, `Spain`, `Sweden`, `United Arab Emirates`, `Turkiye`, `Egypt`, `United Kingdom`. |

## Quirks worth knowing

**This slug serves two shapes**, and which one you get depends on the
input. A full product URL returns one product; a keyword returns SERP
cards under a different rows key. Both live in this package, as
``product()`` and ``product_search()``.

**Pass a full URL to ``product()``, not a bare ASIN.** Measured live:
``https://www.amazon.com/dp/B07FZ8S74R`` returns the product, while the
bare ``B07FZ8S74R`` is treated as a keyword and falls into the search
path, which answered ``500`` with ``RuntimeError: Amazon search page
could not be fetched (blocked or network error)``. Use
``product_search()`` deliberately if you want the keyword shape.

**``rating`` is a nested object**, not a flat number. Measured shape:
``{"type": "rating_element", "rating_type": "Max5", "value": 4.8,
"votes_count": 1076, "rating_max": 5}``, so read
``detail["rating"]["value"]`` and ``detail["rating"]["votes_count"]``.

**Do not expect a price from this shape.** Measured live on several
products, every price field came back ``null`` -- ``price``,
``list_price``, ``shipping_price``, ``price_range``, ``price_from`` and
``price_to``. The keys exist, so a schema reading would suggest
otherwise, but the values do not. For a price today, use
``scrapier-amazon-search`` (whose rows carry ``price`` and
``retail_price``) or the ``product_search()`` shape in this package.
When the field starts being populated again it is a nested object, so
read it as ``detail["price"]["value"]`` rather than as a number.

The ``product_search`` shape returns ``title`` and ``data_asin``,
``badges``, ``in_stock``, ``delivery_info``, ``amazon_choice_text``,
``best_seller_category``, ``bought_past_month`` and ``details_scraped``
-- closer to a card than to the full record.

## Async

`AsyncAmazonProduct` exposes every method `AmazonProduct` does, with
identical arguments.

```python
import asyncio
from scrapier_amazon_product import AsyncAmazonProduct

async def main():
    async with AsyncAmazonProduct() as client:
        rows = await client.product(url)

asyncio.run(main())
```

## Bulk jobs

For hundreds of inputs, submit one background job instead of paging:

```python
job = client.bulk([...], max_items=1000)   # up to 10,000 per input
print(job.job_id, job.status)

rows = job.wait(timeout=1800, poll_interval=5)
```

Reattach from another process with `client.job(job_id)`, then read
`job.data`.

Submits are deduplicated server-side on the request parameters, so an
identical submit returns the job the first one created — including when
that job **failed**. Vary a parameter to force a fresh attempt.

## Errors

Everything derives from `ScrapierError`, so one `except` can catch the
lot while you still get to be specific when it matters.

```python
from scrapier_amazon_product import InsufficientCreditsError, RateLimitError, ScrapierError

try:
    rows = client.product(url)
except InsufficientCreditsError as exc:
    print(f"out of credits: {exc.balance} left, {exc.required} needed")
except RateLimitError as exc:
    print(f"slow down for {exc.retry_after}s")
except ScrapierError as exc:
    print(f"something else: {exc}")
```

| Exception | When |
|---|---|
| `ConfigurationError` | no API key, or a reserved parameter was passed |
| `TransportError` | the request never got a response |
| `BadRequestError` | 400 — bad input |
| `AuthenticationError` | 401 — bad or missing key |
| `InsufficientCreditsError` | 402 with a balance — carries `.balance` and `.required` |
| `NotFoundError` | 404 |
| `RateLimitError` | 429 — carries `.retry_after` |
| `ScrapeTimeoutError` | 504 — the scrape itself ran out of time |
| `ServiceUnavailableError` | 503 |
| `ServerError` | 5xx |
| `JobFailedError` | a bulk job finished in `failed` — carries `.errors` |
| `APIError` | the base for anything with a status code |

429, 503, 5xx and transport failures are retried automatically with
jittered backoff that honours `Retry-After`. 400, 401, 404 and a 402
about your balance are not — retrying those only wastes time.

## Command line

```bash
export SCRAPIER_API_KEY=sk_live_...

scrapier-amazon-product "https://www.amazon.com/dp/B0CX23V2ZK"
```

JSON on stdout and nothing else, so it pipes. Global flags (`--api-key`,
`--base-url`, `--timeout`, `--jsonl`, `--indent`) work anywhere on the
line. Exit codes: `0` success, `2` usage or configuration, `3` API
error.

## Client reference

```python
AmazonProduct(
    api_key=None,        # falls back to $SCRAPIER_API_KEY
    base_url=None,       # falls back to $SCRAPIER_BASE_URL, then the default
    timeout=120.0,
    max_retries=3,       # for 429/503/5xx and transport failures
    http_client=None,    # bring your own httpx.Client
)
```

The key is sent in the `X-API-Key` header only — never in a URL or a
request body, so it will not end up in a proxy log.

Every call also accepts `method="GET"` if you would rather the
parameters went in the query string, `use_proxy=True` to route the
scrape through Scrapier's proxy pool, and `raw_data=True` to get the
upstream payloads instead of parsed rows.

Python 3.9+. The only dependency is `httpx`. Ships `py.typed`.

## FAQ

### Is this Amazon scraper free?
The code is free and MIT-licensed. Requests go through the Scrapier API, which
bills in credits — each product lookup is one request. See
[pricing](https://scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper). Failed requests are not billed.

### Do I need an Amazon account or the Product Advertising API?
No. You only need a Scrapier API key. No Amazon login, no PA-API approval,
no affiliate account.

### Can I scrape by ASIN?
Pass a full product URL such as `https://www.amazon.com/dp/<ASIN>`. A bare ASIN
is treated as a search keyword — see [Quirks](#quirks-worth-knowing).

### How do I scrape thousands of products?
Use [bulk jobs](#bulk-jobs): one background job, up to 10,000 inputs, then
`job.wait()`.

### Which Amazon countries are supported?
21 marketplaces, set with `location=` — see [Options](#options).

### Do I need my own proxies?
No. The scrape runs on Scrapier's servers; pass `use_proxy=True` to route it
through Scrapier's proxy pool. Rate limits and server errors are retried
automatically, and failed requests are not billed.

## Use it from an AI coding agent

[`AGENTS.md`](AGENTS.md) tells Claude Code, Cursor and Copilot how to use this
package. Scrapier also has an MCP server so agents can run scrapes directly — see
[scrapier.io](https://scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper).

## More Scrapier scrapers

Scrapier covers 190 endpoints across 38 platforms — Amazon search, reviews,
bestsellers and deals, plus Google, TikTok, Instagram, YouTube, LinkedIn and more.
Browse them at [scrapier.io](https://scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper).

## Support

Questions or a broken field? [Open an issue](https://github.com/get-scrapier/Amazon-Products-Scraper/issues), or see the
[docs](https://docs.scrapier.io/?utm_source=github&utm_medium=referral&utm_content=amazon-products-scraper).

## License

MIT — see [LICENSE](LICENSE).
