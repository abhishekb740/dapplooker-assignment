# DappLooker Assignment — Crypto Analytics API (FastAPI)

Production-style reference implementation for:

- **Task 1**: `POST /api/token/{id}/insight` — CoinGecko snapshot (+ optional `market_chart`) + strict JSON AI insight (OpenAI-compatible provider abstraction).
- **Task 2**: `GET /api/hyperliquid/{wallet}/pnl` — aggregates Hyperliquid `info` endpoints into **UTC calendar-day** buckets.

## Quickstart (Docker)

```bash
cp .env.example .env
# set AI_API_KEY (required for Task 1)

docker compose up --build
```

Open docs: `http://localhost:8000/docs`

Health: `http://localhost:8000/health`

## Quickstart (local)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
make dev
```

## Configuration

See `.env.example`.

- **Never commit secrets**. The repo expects `.env` locally / in deployment secrets management.
- `EQUITY_START_USD` seeds the running equity curve (daily `equity_usd` is prior equity + that day’s `net_pnl_usd`).

## API examples (`curl`)

### Task 1 — Token insight

```bash
curl -sS -X POST "http://localhost:8000/api/token/chainlink/insight" \
  -H "Content-Type: application/json" \
  -d "{\"vs_currency\":\"usd\",\"history_days\":30}" | jq
```

Notes:

- Response `token.market_data.*_usd` field names match the assignment; values are taken from CoinGecko for the requested `vs_currency` when CoinGecko provides that quote currency.

### Task 2 — Hyperliquid daily PnL

```bash
curl -sS "http://localhost:8000/api/hyperliquid/0xYourWalletHere/pnl?start=2025-09-01&end=2025-09-07" | jq
```

Notes:

- Wallet must be a **0x-prefixed 40-hex** EVM address.
- `realized_pnl_usd` and `fees_usd` come from `userFills` (`closedPnl`, `fee`) bucketed by **UTC day**.
- `funding_usd` comes from `userFunding` (`usdc`) bucketed by **UTC day**.
- `unrealized_pnl_usd` is applied to the **range end date only** (sum of `clearinghouseState.assetPositions[].position.unrealizedPnl` at request time). Historical day-by-day MTM is not available from the public `info` API without reconstructing positions from full fill history; see `diagnostics.notes`.

## Architecture

Layering:

- `app/api/endpoints/*` — routing + IO models
- `app/services/*` — orchestration + domain logic
- `app/clients/*` — external systems (CoinGecko, Hyperliquid, AI)
- `app/schemas/*` — Pydantic contracts
- `app/core/*` — settings + exceptions

Cross-cutting:

- Structured JSON logging (`app/utils/logger.py`)
- Retries + timeouts for outbound HTTP (`tenacity` + `httpx`) (`app/clients/base.py`)
- Centralized error mapping (`app/core/exceptions.py`, handlers in `app/main.py`)

## Quality gates

```bash
make test
make lint
make format
```

## Testing strategy

- `respx` stubs outbound HTTP to CoinGecko/Hyperliquid.
- FastAPI app exercised via `httpx.ASGITransport` (no manual server in tests).
- AI is stubbed via `app.dependency_overrides` for deterministic Task 1 tests.

## License

Provided as assignment reference code.
