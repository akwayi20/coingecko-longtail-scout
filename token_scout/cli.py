"""CLI + tiny local web UI (stdlib only, no dependencies)."""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .agent import build_report, render_markdown
from .clients import DataError

ROOT = Path(__file__).resolve().parent.parent


def make_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def _send(self, body: bytes, content_type: str, status: int = 200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/index.html"}:
                self._send((ROOT / "static" / "index.html").read_bytes(),
                           "text/html; charset=utf-8")
                return
            if parsed.path == "/api/report":
                params = parse_qs(parsed.query)
                query = (params.get("q") or ["solana"])[0]
                live = (params.get("live") or ["0"])[0] == "1"
                lang = (params.get("lang") or ["en"])[0]
                mint = (params.get("mint") or [None])[0]
                try:
                    report = build_report(query, mint=mint, live=live, lang=lang)
                    self._send(json.dumps(report).encode(), "application/json")
                except DataError as exc:
                    self._send(json.dumps({"error": str(exc)}).encode(),
                               "application/json", status=400)
                return
            self._send(b"not found", "text/plain", status=404)

    return Handler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="longtail-scout",
                                     description="Token due-diligence agent (CoinGecko + Solana)")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="offline labelled-sample report")
    demo.add_argument("query", nargs="?", default="solana")
    demo.add_argument("--lang", choices=["en", "fr"], default="en")
    demo.add_argument("--json", action="store_true")

    analyze = sub.add_parser("analyze", help="live report (needs COINGECKO_API_KEY)")
    analyze.add_argument("query")
    analyze.add_argument("--mint", default=None, help="Solana mint address override")
    analyze.add_argument("--lang", choices=["en", "fr"], default="en")
    analyze.add_argument("--json", action="store_true")

    serve = sub.add_parser("serve", help="local web UI")
    serve.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler())
            print(f"LongTail Scout UI: http://127.0.0.1:{args.port} (Ctrl+C to stop)")
            server.serve_forever()
            return 0
        report = build_report(args.query, mint=getattr(args, "mint", None),
                              live=args.command == "analyze", lang=args.lang)
        print(json.dumps(report, indent=2) if args.json else render_markdown(report))
        return 0
    except DataError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
