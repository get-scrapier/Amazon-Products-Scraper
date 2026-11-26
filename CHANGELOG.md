# Changelog

All notable changes to `scrapier-amazon-product` are recorded here. This
project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `amazon-product` endpoint.

### Added

- `AmazonProduct` and `AsyncAmazonProduct`, with identical surfaces.
- `product` and `product_page`.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- Accepted values exported as `LOCATION_VALUES`, so a caller can validate before spending a request.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-amazon-product` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `url` for the wire's `urls`.
- `location` for the wire's `location_name`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **This slug serves two shapes**, and which one you get depends on the
input. A full product URL returns one product; a keyword returns SERP
cards under a different rows key. Both live in this package, as
``product()`` and ``product_search()``.

- **Pass a full URL to ``product()``, not a bare ASIN.** Measured live:
``https://www.amazon.com/dp/B07FZ8S74R`` returns the product, while the
bare ``B07FZ8S74R`` is treated as a keyword and falls into the search
path, which answered ``500`` with ``RuntimeError: Amazon search page
could not be fetched (blocked or network error)``. Use
``product_search()`` deliberately if you want the keyword shape.

- **``rating`` is a nested object**, not a flat number. Measured shape:
``{"type": "rating_element", "rating_type": "Max5", "value": 4.8,
"votes_count": 1076, "rating_max": 5}``, so read
``detail["rating"]["value"]`` and ``detail["rating"]["votes_count"]``.

- **Do not expect a price from this shape.** Measured live on several
products, every price field came back ``null`` -- ``price``,
``list_price``, ``shipping_price``, ``price_range``, ``price_from`` and
``price_to``. The keys exist, so a schema reading would suggest
otherwise, but the values do not. For a price today, use
``scrapier-amazon-search`` (whose rows carry ``price`` and
``retail_price``) or the ``product_search()`` shape in this package.
When the field starts being populated again it is a nested object, so
read it as ``detail["price"]["value"]`` rather than as a number.

- The ``product_search`` shape returns ``title`` and ``data_asin``,
``badges``, ``in_stock``, ``delivery_info``, ``amazon_choice_text``,
``best_seller_category``, ``bought_past_month`` and ``details_scraped``
-- closer to a card than to the full record.

[0.1.0]: https://github.com/devscraper-007/scrapier-amazon-product/releases/tag/v0.1.0
