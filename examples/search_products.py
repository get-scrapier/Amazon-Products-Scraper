"""Search Amazon by keyword (product cards with badges, stock and delivery info).

    export SCRAPIER_API_KEY=sk_live_...
    python examples/search_products.py "usb-c hub"
"""
import sys

from scrapier_amazon_product import AmazonProduct

query = sys.argv[1] if len(sys.argv) > 1 else "usb-c hub"

with AmazonProduct() as client:
    for card in client.product_search(query, max_items=20):
        print(card.get("data_asin"), "|", card.get("title"))
