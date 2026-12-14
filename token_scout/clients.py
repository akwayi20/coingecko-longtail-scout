"""Read-only data clients: CoinGecko API + Solana JSON-RPC.

No wallet connection, no signing, no transactions. API keys come only from
environment variables and are sent as headers (never in URLs, never logged).
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "LongTailScout/1.0 (+https://github.com/akwayi20)"


class DataError(RuntimeError):
    pass


def _get_json(url: str, headers: dict | None = None, timeout: float = 20.0):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https hosts
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise DataError(f"HTTP {exc.code} from {urllib.parse.urlparse(url).netloc}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise DataError(f"Request failed for {urllib.parse.urlparse(url).netloc}: {exc}") from exc


class CoinGeckoClient:
    """CoinGecko REST client supporting Demo and Pro/Analyst keys.

    COINGECKO_API_KEY   - the key (never hardcoded)
    COINGECKO_API_PLAN  - "demo" (default) or "pro" (Analyst/Lite/Pro keys)
    """

    def __init__(self, api_key: str | None = None, plan: str | None = None):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.plan = (plan or os.environ.get("COINGECKO_API_PLAN", "demo")).lower()
        if self.plan not in {"demo", "pro"}:
            raise DataError("COINGECKO_API_PLAN must be 'demo' or 'pro'")
        self.base = (
            "https://pro-api.coingecko.com/api/v3" if self.plan == "pro"
            else "https://api.coingecko.com/api/v3"
        )
        self.calls: list[str] = []

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict:
        if not self.api_key:
            return {}
        header = "x-cg-pro-api-key" if self.plan == "pro" else "x-cg-demo-api-key"
        return {header: self.api_key}

    def get(self, path: str, params: dict | None = None):
        query = urllib.parse.urlencode(params or {})
        url = f"{self.base}{path}" + (f"?{query}" if query else "")
        self.calls.append(f"GET {path}")
        return _get_json(url, self._headers())

    def search_coin(self, query: str) -> dict | None:
        data = self.get("/search", {"query": query})
        coins = data.get("coins") or []
        if not coins:
            return None
        q = query.strip().lower()
        for coin in coins:
            if coin.get("id") == q or (coin.get("symbol") or "").lower() == q:
                return coin
        return coins[0]

    def coin_detail(self, coin_id: str) -> dict:
        return self.get(f"/coins/{urllib.parse.quote(coin_id)}", {
            "localization": "false", "tickers": "false", "market_data": "true",
            "community_data": "false", "developer_data": "false", "sparkline": "false",
        })

    def market_chart(self, coin_id: str, days: int = 30) -> dict:
        return self.get(f"/coins/{urllib.parse.quote(coin_id)}/market_chart",
                        {"vs_currency": "usd", "days": str(days)})

    def onchain_token(self, mint: str) -> dict:
        return self.get(f"/onchain/networks/solana/tokens/{urllib.parse.quote(mint)}")

    def onchain_pools(self, mint: str) -> dict:
        return self.get(f"/onchain/networks/solana/tokens/{urllib.parse.quote(mint)}/pools")


class SolanaClient:
    """Solana mainnet read-only JSON-RPC. No signing, ever."""

    def __init__(self, rpc_url: str | None = None):
        self.rpc_url = rpc_url or os.environ.get(
            "SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
        self.calls: list[str] = []

    def rpc(self, method: str, params: list | None = None):
        self.calls.append(f"RPC {method}")
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                           "params": params or []}).encode()
        req = urllib.request.Request(self.rpc_url, data=body, headers={
            "Content-Type": "application/json", "User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310
                payload = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # network/parse errors surface as DataError
            raise DataError(f"Solana RPC {method} failed: {exc}") from exc
        if "error" in payload:
            raise DataError(f"Solana RPC {method} error: {payload['error'].get('message', payload['error'])}")
        return payload.get("result")

    def mint_info(self, mint: str) -> dict:
        result = self.rpc("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
        value = (result or {}).get("value") or {}
        parsed = ((value.get("data") or {}).get("parsed") or {}).get("info") or {}
        return {
            "exists": bool(value),
            "owner_program": value.get("owner"),
            "mint_authority": parsed.get("mintAuthority"),
            "freeze_authority": parsed.get("freezeAuthority"),
            "decimals": parsed.get("decimals"),
            "supply_raw": parsed.get("supply"),
            "is_initialized": parsed.get("isInitialized"),
        }

    def largest_accounts(self, mint: str) -> list[dict]:
        result = self.rpc("getTokenLargestAccounts", [mint])
        return (result or {}).get("value") or []

    def slot(self) -> int | None:
        result = self.rpc("getSlot")
        return result if isinstance(result, int) else None
