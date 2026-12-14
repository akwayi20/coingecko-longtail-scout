# Demo video script (≤3 minutes)

Record screen + voice. A silent 32-second slideshow cut is generated at
`assets/demo.mp4` by `python3 scripts/make_assets.py`; replace with the
narrated recording below for submission (YouTube/Loom/X, public link).

1. **0:00–0:25 Problem.** "Long-tail Solana tokens launch every minute. New
   users in Cameroon and francophone Africa get marketing, not evidence.
   LongTail Scout is a due-diligence agent: every flag cites its data."
2. **0:25–1:10 Demo, high-risk token.** Run `python3 -m token_scout demo meme`
   (say clearly: labelled sample data) or live `analyze` with your key.
   Walk the flags: thin liquidity, top-10 concentration, live mint authority.
3. **1:10–1:45 Demo, lower-risk + French.** `demo solana --lang fr`; show the
   web UI (`serve`) and the agent trace listing CoinGecko + Solana calls.
4. **1:45–2:30 How it works.** CoinGecko search/coins/market_chart/onchain
   endpoints; Solana `getAccountInfo` mint/freeze authorities and largest
   accounts; deterministic thresholds; confidence + missing-data honesty.
5. **2:30–3:00 Close.** "Read-only, no wallet, no advice — evidence first.
   Built by Akwayi Mpah, Cameroon. Data by CoinGecko API."
