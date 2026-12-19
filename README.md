# O (`o-openrouter-bot`)

Strictly **$0 cost-free** general-information OpenMausBot powered exclusively by **OpenRouter AI's free models** (`openrouter/free` primary with dynamic `*:free` catalog discovery & rotation fallback) and a stdlib-only Python CLI (`octl`), engineered for Apple Silicon Macs (M1 8GB RAM).

## Strictly $0 OpenRouter Architecture
- **`ZeroCostGuard`:** Permits `openrouter/free` and `<provider>/<model>:free` models with verified `$0` pricing (`prompt`, `completion`, `request`, `image` all `0.0`). Hard-blocks any paid or non-free model (exit code `2`, `COST_POLICY_BLOCKED`).
- **Primary + Dynamic `*:free` Rotation:** Uses `openrouter/free` as primary and automatically falls back to deterministically ranked `*:free` models from OpenRouter's `/api/v1/models` catalog (`15m` local TTL cache at `data/catalog_cache.json`) on `429`/`404`/`503`.
- **Optional `$0` Web Lookup:** Wikipedia REST API + DuckDuckGo Instant Answer (`--web`) with cited URLs.
- **Local Session Memory:** Lightweight SQLite WAL (`data/o.db`) for bounded recent turn context.
- **API Key Resolution:** `OPENROUTER_API_KEY` env var -> `$HOME/.config/octl/openrouter.key` (`0600`) -> read-only fallback `$HOME/.config/metactl/openrouter.key`.

## Installation
```bash
python3 -m venv .venv
.venv/bin/pip install --no-build-isolation --no-deps -e .
```

## Usage
```bash
.venv/bin/octl auth set       # stores key at $HOME/.config/octl/openrouter.key (chmod 600)
.venv/bin/octl doctor --json
.venv/bin/octl models --json
.venv/bin/octl ask "What is the capital of Japan?" --json
```

## Automated Tests (Offline & Mocked)
```bash
python3 -m unittest discover -s tests -v
.venv/bin/octl ask "What is the capital of Japan?" --mock --json
```

## Contributing & Security
- Contributions are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a security issue privately, see [SECURITY.md](SECURITY.md).

<!-- kat:coffee:start -->
### ☕ Buy Me a Coffee

- [Stripe](https://buy.stripe.com/fZu5kD4IrgmI6ss2Jt0Ba00)
- [PayPal](https://paypal.me/jeffureta)
<!-- kat:coffee:end -->
