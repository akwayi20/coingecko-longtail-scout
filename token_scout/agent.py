"""Agent orchestration: plan -> gather (CoinGecko + Solana) -> assess -> report."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .clients import CoinGeckoClient, DataError, SolanaClient
from .risk import assess, price_stats

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _f(value):
    return float(value) if isinstance(value, (int, float)) else None


def load_sample(query: str) -> dict:
    payload = json.loads((DATA_DIR / "sample_tokens.json").read_text())
    q = query.strip().lower()
    for token in payload["tokens"]:
        if q in {token["id"], token["symbol"].lower(), token["name"].lower()} or q in token["name"].lower():
            token = dict(token)
            token["price_stats"] = price_stats(token.pop("price_history_30d", []))
            return token
    raise DataError(f"No sample token matches '{query}'. Try: solana, meme")


def _normalise_live(detail: dict, chart: dict, onchain: dict, pools: dict,
                    mint_info: dict, largest: list[dict]) -> dict:
    market = detail.get("market_data") or {}
    platforms = detail.get("platforms") or {}
    mint = platforms.get("solana")
    genesis = detail.get("genesis_date")
    age_days = None
    if genesis:
        try:
            born = datetime.fromisoformat(genesis).replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - born).days
        except ValueError:
            pass
    # Onchain token payload (GeckoTerminal-shaped, defensive parsing)
    attrs = (((onchain or {}).get("data") or {}).get("attributes") or {})
    pool_rows = (pools or {}).get("data") or []
    liquidity = _f(attrs.get("total_reserve_in_usd"))
    if liquidity is None and pool_rows:
        liquidity = sum(_f((p.get("attributes") or {}).get("reserve_in_usd")) or 0 for p in pool_rows) or None
    holders = attrs.get("holders")
    top10 = None
    supply_raw = _f(mint_info.get("supply_raw")) if mint_info else None
    if largest and supply_raw:
        top = sum(_f(row.get("amount")) or 0 for row in largest[:10])
        top10 = round(top / supply_raw * 100, 2) if supply_raw else None
    prices = [p[1] for p in (chart or {}).get("prices", []) if isinstance(p, list) and len(p) > 1]
    return {
        "id": detail.get("id"), "name": detail.get("name"),
        "symbol": (detail.get("symbol") or "").upper(), "mint": mint,
        "price_usd": _f((market.get("current_price") or {}).get("usd")),
        "market_cap_usd": _f((market.get("market_cap") or {}).get("usd")),
        "fdv_usd": _f((market.get("fully_diluted_valuation") or {}).get("usd")),
        "volume_24h_usd": _f((market.get("total_volume") or {}).get("usd")),
        "liquidity_usd": liquidity,
        "holders": holders if isinstance(holders, int) else None,
        "top10_holder_pct": top10,
        "age_days": age_days,
        "price_stats": price_stats(prices),
        "solana_mint": mint_info or {},
        "categories": detail.get("categories") or [],
    }


def collect(query: str, mint: str | None = None, live: bool = False,
            cg: CoinGeckoClient | None = None, sol: SolanaClient | None = None) -> dict:
    """Return {token, mode, trace, sources}. Demo mode is explicit and labelled."""
    trace: list[str] = []
    if not live:
        token = load_sample(query)
        trace.append("Mode: DEMO/OFFLINE — labelled sample data, no API calls made.")
        return {"token": token, "mode": "demo", "trace": trace,
                "sources": ["data/sample_tokens.json (sample, not live)"]}

    cg = cg or CoinGeckoClient()
    sol = sol or SolanaClient()
    if not cg.has_key:
        raise DataError(
            "Live mode needs COINGECKO_API_KEY in the environment "
            "(free Demo key or hackathon Analyst key). Run without --live for the labelled demo.")
    trace.append(f"Mode: LIVE — CoinGecko {cg.plan} plan + Solana read-only RPC.")
    coin = cg.search_coin(query)
    if not coin:
        raise DataError(f"CoinGecko search found no coin for '{query}'")
    trace.append(f"CoinGecko /search resolved '{query}' -> {coin.get('id')}")
    detail = cg.coin_detail(coin["id"])
    chart = cg.market_chart(coin["id"], days=30)
    resolved_mint = mint or (detail.get("platforms") or {}).get("solana")
    onchain, pools, mint_info, largest = {}, {}, {}, []
    if resolved_mint:
        try:
            onchain = cg.onchain_token(resolved_mint)
            pools = cg.onchain_pools(resolved_mint)
        except DataError as exc:
            trace.append(f"CoinGecko onchain endpoints unavailable: {exc}")
        mint_info = sol.mint_info(resolved_mint)
        try:
            largest = sol.largest_accounts(resolved_mint)
        except DataError as exc:
            trace.append(f"Solana largest-accounts unavailable: {exc}")
        slot = sol.slot()
        trace.append(f"Solana mint {resolved_mint} checked at slot {slot}.")
    else:
        trace.append("No Solana mint found for this coin; onchain checks skipped (confidence reduced).")
    token = _normalise_live(detail, chart, onchain, pools, mint_info, largest)
    trace.extend(cg.calls + sol.calls)
    return {"token": token, "mode": "live", "trace": trace,
            "sources": ["CoinGecko API (data by CoinGecko)", "Solana mainnet JSON-RPC (read-only)"]}


def build_report(query: str, mint: str | None = None, live: bool = False,
                 lang: str = "en", **kwargs) -> dict:
    gathered = collect(query, mint=mint, live=live, **kwargs)
    token = gathered["token"]
    result = assess(token)
    fr = lang == "fr"
    report = {
        "agent": "LongTail Scout",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": gathered["mode"],
        "sample_data": gathered["mode"] == "demo",
        "token": {k: token.get(k) for k in
                  ("id", "name", "symbol", "mint", "price_usd", "market_cap_usd",
                   "fdv_usd", "volume_24h_usd", "liquidity_usd", "holders")},
        "risk_score_0_100": result.score,
        "risk_level": result.level,
        "confidence_0_1": result.confidence,
        "flags": [{"code": f.code, "severity": f.severity, "points": f.points,
                   "evidence": f.evidence,
                   "explanation": f.explanation_fr if fr else f.explanation_en}
                  for f in result.flags],
        "metrics": result.metrics,
        "missing_data": result.missing,
        "trace": gathered["trace"],
        "sources": gathered["sources"],
        "attribution": "Data by CoinGecko API" if gathered["mode"] == "live"
                       else "Demo sample data — connect a CoinGecko API key for live data by CoinGecko API",
        "disclaimer": ("Due-diligence triage only. Not financial advice, not a safety guarantee. "
                       "Verify contracts, liquidity and team claims independently before any decision."
                       if not fr else
                       "Aide au triage uniquement. Ni conseil financier, ni garantie de sécurité. "
                       "Vérifiez indépendamment contrats, liquidité et affirmations de l'équipe."),
    }
    report["summary"] = summarise(report, lang)
    return report


def summarise(report: dict, lang: str = "en") -> str:
    t = report["token"]
    top = report["flags"][0] if report["flags"] else None
    if lang == "fr":
        base = (f"{t['name']} ({t['symbol']}) : risque {report['risk_level']} "
                f"({report['risk_score_0_100']}/100, confiance {report['confidence_0_1']:.0%}).")
        return base + (f" Signal principal : {top['evidence']}." if top else " Aucun signal majeur détecté.")
    base = (f"{t['name']} ({t['symbol']}): {report['risk_level']} risk "
            f"({report['risk_score_0_100']}/100, confidence {report['confidence_0_1']:.0%}).")
    return base + (f" Top flag: {top['evidence']}." if top else " No major flags detected.")


def render_markdown(report: dict) -> str:
    t = report["token"]
    lines = [
        f"# LongTail Scout — {t['name']} ({t['symbol']})",
        "",
        f"**Mode:** {report['mode']}" + (" — SAMPLE DATA, not live" if report["sample_data"] else ""),
        f"**Summary:** {report['summary']}",
        f"**Attribution:** {report['attribution']}",
        "",
        "## Risk flags (each cites its evidence)",
    ]
    if report["flags"]:
        for flag in report["flags"]:
            lines.append(f"- **[{flag['severity']}] {flag['code']}** (+{flag['points']}): "
                         f"{flag['evidence']}. {flag['explanation']}")
    else:
        lines.append("- No flags triggered by the available data.")
    lines += ["", "## Metrics", "```json",
              json.dumps(report["metrics"], indent=2), "```",
              "", "## Missing data / uncertainty",
              ", ".join(report["missing_data"]) or "None",
              "", "## Agent trace"] + [f"- {step}" for step in report["trace"]] + [
              "", "## Sources"] + [f"- {s}" for s in report["sources"]] + [
              "", f"> {report['disclaimer']}"]
    return "\n".join(lines) + "\n"
