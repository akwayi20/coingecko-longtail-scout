# 🦎 LongTail Scout — token due-diligence agent

**Long Tail: a CoinGecko API Hackathon on Solana · AI Agents track**
Built during the hackathon window (1–15 Dec 2026) by Akwayi Mpah ([@akwayi20](https://github.com/akwayi20)), Cameroon.

Give the agent a token. It gathers CoinGecko market/onchain data plus Solana
mainnet facts, then writes a plain-English (or French) risk memo in which
**every flag cites the metric and threshold behind it** — thin liquidity,
holder concentration, FDV overhang, live mint/freeze authorities, drawdowns,
wash-trading-shaped volume. No invented numbers, no trading claims, no
financial advice.

![High-risk demo report](assets/01-high-risk-demo.svg)
![Lower-risk demo report](assets/02-lower-risk-demo.svg)
![French report](assets/03-french-report.svg)

*Screenshots use labelled demo-mode sample data. Live mode attributes
"Data by CoinGecko API" on every report.*

## Run it in 60 seconds (no key, no dependencies)

Requires Python 3.10+ only — standard library, zero packages.

```bash
git clone https://github.com/akwayi20/coingecko-longtail-scout.git
cd coingecko-longtail-scout

# Offline demo with clearly labelled sample data
python3 -m token_scout demo meme
python3 -m token_scout demo solana --lang fr

# Local web UI
python3 -m token_scout serve --port 8765   # http://127.0.0.1:8765

# Tests
python3 -m unittest discover -s tests -v
```

## Live mode

```bash
cp .env.example .env        # then fill in your own key; .env is gitignored
export COINGECKO_API_KEY="your-key"
export COINGECKO_API_PLAN=demo   # free Demo key; use "pro" for Analyst/Lite/Pro keys
python3 -m token_scout analyze solana
python3 -m token_scout analyze bonk --mint DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
python3 -m token_scout analyze jupiter-exchange-solana --json
```

A free CoinGecko Demo key is available from the
[CoinGecko API pricing page](https://www.coingecko.com/en/api/pricing)
("Create Free Account" → Developer Dashboard → API Keys). Hackathon Analyst
keys use `COINGECKO_API_PLAN=pro`. Keys are read only from the environment,
sent only as auth headers, and never logged or committed. Without a key the
agent refuses live mode and tells you exactly why — it never fabricates data.

## How CoinGecko API is used

CoinGecko data is the core of the product; the risk engine is useless without it:

| Endpoint | What it drives |
|---|---|
| `GET /search?query=` | Resolves ticker/name to a coin id |
| `GET /coins/{id}` | Price, market cap, FDV, 24h volume, Solana mint (platforms), genesis date, categories |
| `GET /coins/{id}/market_chart?days=30` | 30-day change, volatility, max drawdown flags |
| `GET /onchain/networks/solana/tokens/{mint}` | Pool reserve liquidity, holder count |
| `GET /onchain/networks/solana/tokens/{mint}/pools` | Per-pool liquidity fallback |

Demo keys call `api.coingecko.com` with `x-cg-demo-api-key`; Analyst/Pro keys
call `pro-api.coingecko.com` with `x-cg-pro-api-key`. Reports carry the
attribution **"Data by CoinGecko API"**.

## How Solana is used

Read-only Solana mainnet JSON-RPC (`SOLANA_RPC_URL`, default public mainnet):

- `getAccountInfo` (jsonParsed) on the mint → **mint authority** and
  **freeze authority** still live or renounced, decimals, supply, existence.
- `getTokenLargestAccounts` → top-10 holder concentration vs total supply.
- `getSlot` → the report is stamped with the slot it was checked at.

No wallet connection, no signing, no transactions — the agent only reads.
That is deliberate: a due-diligence tool should never ask for custody.

## Architecture

```
token_scout/
  clients.py   CoinGecko REST (demo/pro) + Solana JSON-RPC, keys from env only
  risk.py      deterministic flag engine: metric + threshold + EN/FR explanation
  agent.py     plan -> gather -> assess -> report (Markdown/JSON), agent trace
  cli.py       demo / analyze / serve commands + stdlib web UI
data/sample_tokens.json   labelled offline sample data (never shown as live)
tests/         9 unit tests incl. mocked live flow and key-gate behaviour
scripts/make_assets.py    regenerates screenshots + demo video from demo mode
```

The agent trace in every report lists each API/RPC call made, the confidence
score reflects how many checks had data, and missing data is named instead of
guessed. Reports are available in English and French (`--lang fr`) — built
for francophone African users who are usually served last by English-only tools.

## Limitations (honest)

- The risk score is a triage heuristic with published thresholds, not a
  safety rating. A low score does not mean a token is safe.
- Holder concentration uses largest token accounts, which include pools and
  exchange wallets; the report says to check who they are.
- Onchain liquidity/holder fields depend on plan entitlements; when absent,
  confidence drops and the gap is reported.
- Demo mode is sample data for judges without a key. It is labelled on every
  screen and must not be quoted as market data.

## AI disclosure

AI assistance was used for research, coding and drafting support during the
hackathon. All claims, code and final text were reviewed and tested by the
builder, who can explain and defend every part of this submission. The agent
itself is deterministic: its numbers come from API/RPC responses, not from a
language model.

## Licence

MIT — see [LICENSE](LICENSE).


## Live-data proof (2026-12-15 19:53 UTC)

![Live report](assets/live-report.svg)

Live CoinGecko Demo API run on BONK. Data by CoinGecko API.
