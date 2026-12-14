"""Deterministic, explainable risk-flag engine.

Every flag cites the metric and threshold behind it. The score is a
due-diligence triage aid, not a safety guarantee and not financial advice.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field


@dataclass
class Flag:
    code: str
    severity: str  # info | watch | high
    points: int
    evidence: str
    explanation_en: str
    explanation_fr: str


@dataclass
class Assessment:
    score: int = 0
    level: str = "unknown"
    confidence: float = 0.0
    flags: list[Flag] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)


def _num(value):
    return float(value) if isinstance(value, (int, float)) and math.isfinite(value) else None


def price_stats(prices: list[float]) -> dict:
    clean = [p for p in prices if _num(p) is not None and p > 0]
    if len(clean) < 2:
        return {}
    returns = [math.log(clean[i] / clean[i - 1]) for i in range(1, len(clean))]
    peak, max_dd = clean[0], 0.0
    for price in clean:
        peak = max(peak, price)
        max_dd = min(max_dd, price / peak - 1)
    return {
        "points": len(clean),
        "change_pct": (clean[-1] / clean[0] - 1) * 100,
        "volatility_pct": (statistics.pstdev(returns) * 100) if len(returns) > 1 else 0.0,
        "max_drawdown_pct": max_dd * 100,
        "min": min(clean), "max": max(clean), "last": clean[-1],
    }


def assess(token: dict) -> Assessment:
    """token: normalised dict assembled by agent.collect()."""
    a = Assessment()
    m = a.metrics
    checks_done = checks_total = 0

    def check(present: bool, name: str) -> bool:
        nonlocal checks_done, checks_total
        checks_total += 1
        if present:
            checks_done += 1
        else:
            a.missing.append(name)
        return present

    mcap = _num(token.get("market_cap_usd"))
    fdv = _num(token.get("fdv_usd"))
    volume = _num(token.get("volume_24h_usd"))
    liquidity = _num(token.get("liquidity_usd"))
    holders = token.get("holders")
    top10 = _num(token.get("top10_holder_pct"))
    age_days = _num(token.get("age_days"))
    stats = token.get("price_stats") or {}
    mint = token.get("solana_mint") or {}

    # Liquidity depth vs market cap
    if check(liquidity is not None and mcap not in (None, 0), "liquidity/market-cap"):
        ratio = liquidity / mcap
        m["liquidity_to_mcap"] = round(ratio, 4)
        if ratio < 0.02:
            a.flags.append(Flag("thin-liquidity", "high", 22,
                f"liquidity ${liquidity:,.0f} is {ratio:.1%} of market cap ${mcap:,.0f}",
                "Very little pool liquidity backs the headline market cap; exits can move the price sharply.",
                "Très peu de liquidité soutient la capitalisation affichée ; sortir peut faire chuter le prix."))
        elif ratio < 0.08:
            a.flags.append(Flag("modest-liquidity", "watch", 10,
                f"liquidity is {ratio:.1%} of market cap",
                "Liquidity is modest relative to market cap; large trades may slip.",
                "Liquidité modeste par rapport à la capitalisation ; les gros échanges peuvent glisser."))

    # Trading activity
    if check(volume is not None and mcap not in (None, 0), "24h volume"):
        ratio = volume / mcap
        m["volume_to_mcap"] = round(ratio, 4)
        if ratio < 0.005:
            a.flags.append(Flag("low-activity", "watch", 8,
                f"24h volume ${volume:,.0f} is {ratio:.2%} of market cap",
                "Barely trading: prices may be stale and hard to exit at the quoted level.",
                "Échanges quasi inexistants : prix possiblement périmé et sortie difficile."))
        elif ratio > 1.5:
            a.flags.append(Flag("hyper-activity", "watch", 8,
                f"24h volume is {ratio:.1f}x market cap",
                "Volume far above market cap can mean wash trading or a speculative frenzy.",
                "Un volume très supérieur à la capitalisation peut signaler du wash trading ou une frénésie spéculative."))

    # FDV overhang
    if check(fdv is not None and mcap not in (None, 0), "FDV"):
        ratio = fdv / mcap
        m["fdv_to_mcap"] = round(ratio, 2)
        if ratio > 5:
            a.flags.append(Flag("fdv-overhang", "high", 14,
                f"FDV is {ratio:.1f}x market cap",
                "Most supply is not yet circulating; future unlocks could dilute holders.",
                "La majorité de l'offre ne circule pas encore ; les déblocages futurs peuvent diluer les détenteurs."))
        elif ratio > 2.5:
            a.flags.append(Flag("fdv-gap", "watch", 7,
                f"FDV is {ratio:.1f}x market cap",
                "A meaningful share of supply is still locked or unissued.",
                "Une part importante de l'offre reste verrouillée ou non émise."))

    # Holder concentration
    if check(top10 is not None, "holder concentration"):
        m["top10_holder_pct"] = top10
        if top10 > 60:
            a.flags.append(Flag("holder-concentration", "high", 18,
                f"top 10 accounts hold {top10:.1f}% of supply",
                "A handful of wallets control most supply; one seller can crash the market.",
                "Quelques portefeuilles contrôlent l'essentiel de l'offre ; un seul vendeur peut effondrer le marché."))
        elif top10 > 35:
            a.flags.append(Flag("holder-concentration", "watch", 9,
                f"top 10 accounts hold {top10:.1f}% of supply",
                "Ownership is concentrated; check whether these are exchanges, pools or insiders.",
                "Détention concentrée ; vérifiez s'il s'agit d'exchanges, de pools ou d'initiés."))
    if check(isinstance(holders, int), "holder count"):
        m["holders"] = holders
        if holders < 500:
            a.flags.append(Flag("few-holders", "watch", 8,
                f"only {holders} holders",
                "A tiny holder base usually means an untested, easily manipulated market.",
                "Très peu de détenteurs : marché non éprouvé et facilement manipulable."))

    # Age
    if check(age_days is not None, "token age"):
        m["age_days"] = age_days
        if age_days < 30:
            a.flags.append(Flag("very-new", "high", 12,
                f"token is about {age_days:.0f} days old",
                "Brand-new tokens have no track record; most long-tail launches fail or are abandoned.",
                "Jeton tout récent sans historique ; la plupart des lancements long-tail échouent ou sont abandonnés."))
        elif age_days < 180:
            a.flags.append(Flag("young", "watch", 5,
                f"token is about {age_days:.0f} days old",
                "Still young: limited history to judge team delivery and liquidity durability.",
                "Encore jeune : historique limité pour juger l'équipe et la durabilité de la liquidité."))

    # Price behaviour
    if check(bool(stats), "30d price history"):
        m["price_30d"] = {k: round(v, 4) if isinstance(v, float) else v for k, v in stats.items()}
        if stats.get("max_drawdown_pct", 0) < -70:
            a.flags.append(Flag("deep-drawdown", "high", 12,
                f"max drawdown {stats['max_drawdown_pct']:.0f}% in window",
                "The token already lost most of its value peak-to-trough in this window.",
                "Le jeton a déjà perdu l'essentiel de sa valeur sommet-creux sur la période."))
        if stats.get("volatility_pct", 0) > 12:
            a.flags.append(Flag("extreme-volatility", "watch", 8,
                f"daily volatility ~{stats['volatility_pct']:.1f}%",
                "Daily swings are extreme; quoted prices may not be executable.",
                "Variations quotidiennes extrêmes ; les prix affichés peuvent être inexécutables."))
        if stats.get("change_pct", 0) > 300:
            a.flags.append(Flag("parabolic", "watch", 8,
                f"+{stats['change_pct']:.0f}% in window",
                "A parabolic run often precedes sharp reversals; verify what actually changed.",
                "Une hausse parabolique précède souvent des retournements brutaux ; vérifiez ce qui a réellement changé."))

    # Solana mint authorities (read-only onchain facts)
    if check(bool(mint), "Solana mint account"):
        if mint.get("exists") is False:
            a.flags.append(Flag("mint-not-found", "high", 20,
                "mint account not found on Solana mainnet",
                "The supplied mint does not exist on mainnet — wrong address or wrong network.",
                "Le mint fourni n'existe pas sur le mainnet — mauvaise adresse ou mauvais réseau."))
        else:
            if mint.get("mint_authority"):
                a.flags.append(Flag("mint-authority-live", "high", 15,
                    f"mint authority still set: {mint['mint_authority']}",
                    "Supply can still be minted by the authority holder; dilution is possible at any time.",
                    "L'autorité d'émission est toujours active ; une dilution reste possible à tout moment."))
            if mint.get("freeze_authority"):
                a.flags.append(Flag("freeze-authority-live", "watch", 8,
                    f"freeze authority still set: {mint['freeze_authority']}",
                    "Accounts can be frozen by the authority holder; verify this is intentional.",
                    "Les comptes peuvent être gelés par le détenteur de l'autorité ; vérifiez que c'est intentionnel."))
            if not mint.get("mint_authority") and not mint.get("freeze_authority"):
                a.flags.append(Flag("authorities-renounced", "info", 0,
                    "mint and freeze authorities are both unset",
                    "Supply cannot be minted and accounts cannot be frozen via these authorities.",
                    "Aucune émission ni gel possible via ces autorités."))

    a.score = min(100, sum(f.points for f in a.flags))
    a.level = ("lower" if a.score < 20 else "moderate" if a.score < 45
               else "elevated" if a.score < 70 else "high")
    a.confidence = round(checks_done / checks_total, 2) if checks_total else 0.0
    a.flags.sort(key=lambda f: -f.points)
    return a
