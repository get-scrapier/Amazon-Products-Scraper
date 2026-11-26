# Contributing

Thanks for helping. Bug reports about a missing or wrong field are the most
useful thing you can send: include the product URL, the marketplace
(`location`) and what you expected.

## Development

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e . pytest pytest-asyncio respx
pytest -q
```

Tests never call the live API; they mock HTTP with `respx`. Please keep new
tests that way so they cost no credits.

## Pull requests

- One change per PR, with a test.
- Never commit an API key. Use `.env` (gitignored) or `SCRAPIER_API_KEY`.
