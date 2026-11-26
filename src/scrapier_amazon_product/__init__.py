"""Official Python client for the Scrapier ``amazon-product`` endpoint.

Scrape one Amazon product in full: attributes, ranks, A+ content and
review summary.

Reads one Amazon product in full -- far more than a search row carries:
the attribute table, the bestseller ranks, the A+ content, the answered
questions and Amazon's own AI review summary.

::

    from scrapier_amazon_product import AmazonProduct

    client = AmazonProduct(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    # a full URL, not a bare ASIN - see the quirks
    detail = client.product("https://www.amazon.com/dp/B0CX23V2ZK")
    print(detail["title"])
    print(detail["rating"]["value"], detail["rating"]["votes_count"])
    print(detail["bestseller_ranks"], detail["attributes"])

    # the same slug, keyword shape - and where a price does show up
    cards = client.product_search("usb-c hub", max_items=40)

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncAmazonProduct` is the same surface, awaited.

One package per endpoint: this one wraps ``amazon-product`` and nothing
else. See the README for the other Scrapier endpoint packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY, LOCATION_VALUES
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncAmazonProduct
from .client import AmazonProduct
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "AmazonProduct",
    "AsyncAmazonProduct",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
    "LOCATION_VALUES",
]
