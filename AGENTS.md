# Notes for AI coding agents

This repo is a Python client for the Scrapier `amazon-product` endpoint.

- Import: `from scrapier_amazon_product import AmazonProduct, AsyncAmazonProduct`.
- Auth: `SCRAPIER_API_KEY` env var or `AmazonProduct(api_key=...)`. Never hard-code or commit a key.
- `client.product(url)` needs a **full product URL** (`https://www.amazon.com/dp/<ASIN>`). A bare ASIN is treated as a keyword.
- `rating` is nested: `detail["rating"]["value"]`, `detail["rating"]["votes_count"]`.
- Price fields on `product()` currently come back `null`; use `product_search()` for card-level data.
- Many inputs: `client.bulk(urls).wait()` instead of a loop.
- Every live call spends API credits. Tests mock HTTP with `respx`; keep it that way.
- Run tests: `pip install -e . pytest pytest-asyncio respx && pytest -q`.
