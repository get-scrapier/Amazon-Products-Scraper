"""Scrape one Amazon product and print the highlights.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/scrape_product.py https://www.amazon.com/dp/B0CX23V2ZK
"""
import json
import sys

from scrapier_amazon_product import AmazonProduct

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.amazon.com/dp/B0CX23V2ZK"

with AmazonProduct() as client:
    detail = client.product(url)

print("Title:  ", detail.get("title"))
print("Brand:  ", detail.get("brand"))
rating = detail.get("rating") or {}
print("Rating: ", rating.get("value"), f"({rating.get('votes_count')} ratings)")
print("Ranks:  ", json.dumps(detail.get("bestseller_ranks"), ensure_ascii=False))
