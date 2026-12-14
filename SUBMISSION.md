# Superteam submission pack — Long Tail, AI Agents track

Deadline verified from official listing/builder kit: **15 Dec 2026, 23:59 UTC**
(= 16 Dec 2026, 00:59 WAT). Results 22 Dec 2026. Submit through:
https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/

## Fields ready to paste

- **Project name:** LongTail Scout — token due-diligence agent
- **Track:** AI Agents
- **Live app / demo link:** [GitHub repo URL — agent has no hosted UI; brief allows repo link]
- **Public GitHub repo:** https://github.com/akwayi20/coingecko-longtail-scout
  [NOT YET CREATED — Muse GitHub App returned 403 "Resource not accessible by
  integration" on create_repository, 14 Dec 2026. Daba/parent: create the empty
  public repo with this exact name, select it for the Muse GitHub App, then
  snapshot-push the 20 text files (PNG/MP4 are binary and stay local).
- **Demo video (≤3 min, public):** https://youtu.be/l0PO5toXL3E (32s, Akwayi AI Studios, published 14 Dec 2026, checks: no issues found)
- **Team / X:** Akwayi Mpah (solo, Cameroon) — X: @MpahGilles [confirm handle before submit]

**Description:**
LongTail Scout is a token due-diligence agent for long-tail Solana tokens.
Give it a ticker or mint: it pulls CoinGecko market and onchain data plus
Solana mainnet facts, then writes a plain-English or French risk memo where
every flag cites the metric and threshold behind it — thin liquidity vs
market cap, top-10 holder concentration, FDV overhang, live mint/freeze
authorities, 30-day drawdown and volatility, wash-trading-shaped volume.
The agent shows its trace (every API/RPC call), a confidence score based on
data completeness, and names missing data instead of guessing. Read-only by
design: no wallet connection, no signing, no trading, no financial advice.
Built for users — including francophone African users — who get marketing
instead of evidence. Runs with zero dependencies (Python stdlib), labelled
offline demo mode for judges without a key, live mode with a CoinGecko
Demo or Analyst key from the environment.

**How CoinGecko API is used:** /search to resolve the coin; /coins/{id} for
price, market cap, FDV, volume, Solana mint and genesis date;
/coins/{id}/market_chart for 30-day volatility/drawdown;
 /onchain/networks/solana/tokens/{mint} and /pools for pool liquidity and
holders. Demo and Pro/Analyst key support, header auth, attribution
"Data by CoinGecko API" on every live report.

**How Solana is used:** read-only mainnet JSON-RPC — getAccountInfo on the
mint for mint/freeze authorities, decimals and supply;
getTokenLargestAccounts for holder concentration; getSlot to stamp the
report. No wallet, signing or transactions.

**Built during hackathon:** entire project built 14 Dec 2026 for Long Tail;
no pre-existing codebase. AI assistance disclosed in README.

## Remaining gates before submit (parent/Daba)
1. Public GitHub repo URL (publish step).
2. Public demo video link (record per docs/DEMO-SCRIPT.md or upload assets/demo.mp4).
3. Superteam Earn sign-in + submission through the track listing.
4. Public Solana receiving address for USDC payout — do NOT use the Base/EVM address.
5. Optional but recommended: live-mode run with a real CoinGecko key
   (free Demo key via CoinGecko account, or Analyst claim — claim form
   closed 12 Dec 23:59 UTC) and build-in-public X post tagging
   @coingecko_api and @superteam.
