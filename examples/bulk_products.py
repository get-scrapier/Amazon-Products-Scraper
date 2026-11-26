"""Scrape many Amazon products in one background job and save them as JSON Lines.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/bulk_products.py urls.txt products.jsonl
"""
import json
import sys

from scrapier_amazon_product import AmazonProduct

src, dest = sys.argv[1], sys.argv[2]
urls = [line.strip() for line in open(src, encoding="utf-8") if line.strip()]

with AmazonProduct() as client:
    job = client.bulk(urls)
    print("job", job.job_id, "submitted; waiting...")
    rows = job.wait(timeout=1800, poll_interval=5)

with open(dest, "w", encoding="utf-8") as out:
    for row in rows:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"saved {len(rows)} products to {dest}")
