import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from token_scout.agent import build_report, render_markdown
from token_scout.clients import CoinGeckoClient, DataError
from token_scout.risk import assess, price_stats


class RiskEngineTests(unittest.TestCase):
    def test_price_stats(self):
        stats = price_stats([100, 110, 55, 60])
        self.assertEqual(stats["points"], 4)
        self.assertAlmostEqual(stats["max_drawdown_pct"], -50.0)
        self.assertLess(stats["change_pct"], 0)

    def test_thin_new_concentrated_token_scores_high(self):
        result = assess({
            "market_cap_usd": 1_000_000, "fdv_usd": 9_000_000,
            "volume_24h_usd": 1_000, "liquidity_usd": 5_000,
            "holders": 120, "top10_holder_pct": 80, "age_days": 5,
            "price_stats": price_stats([1, 3, 0.2, 0.4]),
            "solana_mint": {"exists": True, "mint_authority": "Auth111",
                            "freeze_authority": "Auth222"},
        })
        self.assertGreaterEqual(result.score, 70)
        self.assertEqual(result.level, "high")
        codes = {f.code for f in result.flags}
        self.assertTrue({"thin-liquidity", "holder-concentration",
                         "mint-authority-live", "very-new"} <= codes)
        self.assertEqual(result.confidence, 1.0)

    def test_missing_data_lowers_confidence_not_score(self):
        result = assess({})
        self.assertEqual(result.score, 0)
        self.assertLess(result.confidence, 0.5)
        self.assertTrue(result.missing)


class DemoReportTests(unittest.TestCase):
    def test_demo_is_labelled_sample(self):
        report = build_report("meme")
        self.assertTrue(report["sample_data"])
        self.assertIn("SAMPLE", render_markdown(report))
        self.assertIn("Not financial advice", report["disclaimer"])

    def test_french_summary(self):
        report = build_report("solana", lang="fr")
        self.assertIn("risque", report["summary"])

    def test_unknown_sample_errors(self):
        with self.assertRaises(DataError):
            build_report("does-not-exist")


class LiveGateTests(unittest.TestCase):
    def test_live_without_key_is_explicit_gate(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(DataError) as ctx:
                build_report("solana", live=True)
        self.assertIn("COINGECKO_API_KEY", str(ctx.exception))

    def test_key_header_by_plan_and_never_in_url(self):
        demo = CoinGeckoClient(api_key="dummy", plan="demo")
        pro = CoinGeckoClient(api_key="dummy", plan="pro")
        self.assertEqual(demo._headers(), {"x-cg-demo-api-key": "dummy"})
        self.assertEqual(pro._headers(), {"x-cg-pro-api-key": "dummy"})
        self.assertIn("pro-api.coingecko.com", pro.base)

    def test_live_flow_with_mocked_clients(self):
        class FakeCG:
            has_key, plan, calls = True, "pro", []
            def search_coin(self, q): return {"id": "solana"}
            def coin_detail(self, cid):
                return {"id": "solana", "name": "Solana", "symbol": "sol",
                        "platforms": {"solana": "So11111111111111111111111111111111111111112"},
                        "genesis_date": "2020-03-16",
                        "market_data": {"current_price": {"usd": 180},
                                        "market_cap": {"usd": 9e10},
                                        "fully_diluted_valuation": {"usd": 1e11},
                                        "total_volume": {"usd": 3e9}}}
            def market_chart(self, cid, days=30):
                return {"prices": [[0, 170], [1, 175], [2, 180]]}
            def onchain_token(self, mint):
                return {"data": {"attributes": {"total_reserve_in_usd": "8000000000",
                                                "holders": 4000000}}}
            def onchain_pools(self, mint): return {"data": []}

        class FakeSol:
            calls = []
            def mint_info(self, mint):
                return {"exists": True, "mint_authority": None,
                        "freeze_authority": None, "supply_raw": "1000"}
            def largest_accounts(self, mint):
                return [{"amount": "10"}] * 10
            def slot(self): return 123

        report = build_report("solana", live=True, cg=FakeCG(), sol=FakeSol())
        self.assertEqual(report["mode"], "live")
        self.assertFalse(report["sample_data"])
        self.assertIn("CoinGecko", report["attribution"])
        json.dumps(report)  # must stay JSON-serialisable


if __name__ == "__main__":
    unittest.main()
