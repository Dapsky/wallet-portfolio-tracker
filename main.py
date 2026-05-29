#!/usr/bin/env python3
"""
Wallet Portfolio Tracker
========================
CLI tool to fetch and display ETH & ERC-20 token balances for one or more
wallets across multiple EVM-compatible chains (Ethereum, BSC, Polygon).

Usage:
    python main.py <address> [address ...] [--chain eth bsc polygon] [--sort value]

Requires a .env file with ETHERSCAN_API_KEY set (or the env var exported).
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()

console = Console()

API_KEY: Optional[str] = os.getenv("ETHERSCAN_API_KEY")

# Chain configs: (base_url, native_symbol, explorer_name)
CHAIN_CONFIG: Dict[str, dict] = {
    "eth": {
        "base_url": "https://api.etherscan.io/api",
        "symbol": "ETH",
        "name": "Ethereum",
    },
    "bsc": {
        "base_url": "https://api.bscscan.com/api",
        "symbol": "BNB",
        "name": "Binance Smart Chain",
    },
    "polygon": {
        "base_url": "https://api.polygonscan.com/api",
        "symbol": "MATIC",
        "name": "Polygon",
    },
}

# Minimum USD value to display a token (avoids dust spam)
MIN_DISPLAY_VALUE: float = 0.01


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class TokenBalance:
    """Represents a single token holding for a wallet."""
    name: str
    symbol: str
    balance: float
    contract_address: str
    decimals: int

    def formatted_balance(self) -> str:
        """Human-readable balance string."""
        if self.balance >= 1_000_000:
            return f"{self.balance:,.2f}"
        if self.balance >= 1:
            return f"{self.balance:,.4f}"
        # Very small balances — show enough sig-figs to be useful
        return f"{self.balance:.8f}".rstrip("0").rstrip(".")


@dataclass
class WalletPortfolio:
    """Aggregated portfolio for one wallet on one chain."""
    address: str
    chain: str
    native_balance: float = 0.0
    tokens: List[TokenBalance] = field(default_factory=list)
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------

def _api_get(base_url: str, params: dict) -> dict:
    """Make an Etherscan-compatible API request and return the JSON body.

    Raises requests.RequestException on network errors and ValueError if the
    response body is not valid JSON.
    """
    params["apikey"] = API_KEY
    resp = requests.get(base_url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") == "0" and data.get("message") == "NOTOK":
        raise ValueError(f"API error: {data.get('result', 'unknown error')}")
    return data


def fetch_eth_balance(chain_cfg: dict, address: str) -> float:
    """Return the native token balance (in human units, e.g. ETH not wei)."""
    data = _api_get(chain_cfg["base_url"], {
        "module": "account",
        "action": "balance",
        "address": address,
        "tag": "latest",
    })
    # Result is in wei (or equivalent smallest unit)
    wei = int(data["result"])
    return wei / 1e18


def fetch_erc20_balances(chain_cfg: dict, address: str) -> List[TokenBalance]:
    """Return a list of ERC-20 token balances for *address*.

    Uses the tokentx endpoint to discover which tokens the wallet has
    interacted with, then queries the tokenbalance endpoint for each.
    A faster alternative is the `tokenbalance` multi-contract endpoint,
    but the `tokentx` approach works without knowing contract addresses
    ahead of time.
    """
    # Step 1 — get a list of tokens this address has transacted with
    data = _api_get(chain_cfg["base_url"], {
        "module": "account",
        "action": "tokentx",
        "address": address,
        "page": "1",
        "offset": "500",  # last 500 token-txns — enough for most wallets
        "sort": "desc",
    })

    results = data.get("result", [])
    if not isinstance(results, list):
        return []

    # Deduplicate by contract address (only need the latest metadata)
    seen: Dict[str, dict] = {}
    for tx in results:
        contract = tx.get("contractAddress", "").lower()
        if contract and contract not in seen:
            seen[contract] = tx

    # Step 2 — fetch current balance for each unique token
    tokens: List[TokenBalance] = []
    for contract, tx in seen.items():
        bal_data = _api_get(chain_cfg["base_url"], {
            "module": "account",
            "action": "tokenbalance",
            "address": address,
            "contractaddress": contract,
            "tag": "latest",
        })

        raw = int(bal_data.get("result", "0"))
        decimals = int(tx.get("tokenDecimal", "18"))
        human = raw / (10 ** decimals)

        if human <= 0:
            continue

        tokens.append(TokenBalance(
            name=tx.get("tokenName", "Unknown"),
            symbol=tx.get("tokenSymbol", "???"),
            balance=human,
            contract_address=contract,
            decimals=decimals,
        ))

    # Sort largest holdings first
    tokens.sort(key=lambda t: t.balance, reverse=True)
    return tokens


def build_portfolio(address: str, chain: str) -> WalletPortfolio:
    """Fetch the full portfolio for *address* on *chain*."""
    cfg = CHAIN_CONFIG.get(chain)
    if cfg is None:
        return WalletPortfolio(address=address, chain=chain,
                               error=f"Unknown chain: {chain}")

    portfolio = WalletPortfolio(address=address, chain=chain)

    try:
        portfolio.native_balance = fetch_eth_balance(cfg, address)
    except Exception as exc:
        portfolio.error = f"Failed to fetch native balance: {exc}"
        return portfolio

    try:
        portfolio.tokens = fetch_erc20_balances(cfg, address)
    except Exception as exc:
        # Non-fatal — we still have the native balance
        console.print(f"[yellow]⚠ Could not fetch token list: {exc}[/]")

    return portfolio


# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------

def render_portfolio(portfolio: WalletPortfolio) -> None:
    """Print a rich-formatted table for a single wallet + chain combo."""
    cfg = CHAIN_CONFIG.get(portfolio.chain, {})
    chain_name = cfg.get("name", portfolio.chain.upper())

    if portfolio.error:
        console.print(Panel(
            f"[red]{portfolio.error}[/]",
            title=f"{chain_name} — {portfolio.address[:10]}…",
            border_style="red",
        ))
        return

    # Header panel
    header = Text()
    header.append(f"  Chain:  ", style="dim")
    header.append(f"{chain_name}\n")
    header.append(f"  Wallet: ", style="dim")
    header.append(f"{portfolio.address}\n")
    header.append(f"  {cfg.get('symbol', 'NATIVE')}: ", style="dim")
    header.append(f"{portfolio.native_balance:,.6f}")

    console.print(Panel(header, border_style="cyan"))

    # Token table
    table = Table(
        title="ERC-20 Token Holdings",
        title_style="bold",
        show_lines=False,
        pad_edge=False,
    )
    table.add_column("Token", style="white", no_wrap=True)
    table.add_column("Symbol", style="cyan", no_wrap=True)
    table.add_column("Balance", justify="right", style="green")
    table.add_column("Contract", style="dim", max_width=20, no_wrap=True)

    if not portfolio.tokens:
        table.add_row("[dim]No ERC-20 tokens found[/]", "", "", "")
    else:
        for tok in portfolio.tokens:
            table.add_row(
                tok.name[:30],
                tok.symbol,
                tok.formatted_balance(),
                tok.contract_address[:18] + "…",
            )

    console.print(table)
    console.print()


def render_summary(portfolios: List[WalletPortfolio]) -> None:
    """Optional one-line summary across all wallets/chains."""
    console.print("[dim]" + "─" * 60 + "[/]")
    total_tokens = sum(len(p.tokens) for p in portfolios)
    ok = sum(1 for p in portfolios if p.error is None)
    console.print(
        f"  Scanned [bold]{len(portfolios)}[/] wallet(s) — "
        f"[green]{ok}[/] succeeded, "
        f"[red]{len(portfolios) - ok}[/] failed — "
        f"[cyan]{total_tokens}[/] token type(s) discovered\n"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="wallet-portfolio-tracker",
        description="Fetch and display ETH & ERC-20 token holdings for one or more wallets.",
    )
    parser.add_argument(
        "addresses",
        nargs="+",
        help="One or more EVM wallet addresses to query.",
    )
    parser.add_argument(
        "--chain", "-c",
        nargs="+",
        choices=list(CHAIN_CONFIG.keys()),
        default=["eth"],
        help="Chain(s) to query (default: eth).",
    )
    parser.add_argument(
        "--sort", "-s",
        choices=["value", "name"],
        default="value",
        help="Sort tokens by value or name (default: value).",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Entry point."""
    if not API_KEY:
        console.print(
            "[bold red]Error:[/] ETHERSCAN_API_KEY is not set.\n"
            "  Copy .env.example → .env and add your free API key from "
            "https://etherscan.io/myapikey"
        )
        return 1

    args = parse_args(argv)

    # Validate addresses (basic check — 0x + 40 hex chars)
    import re
    addr_re = re.compile(r"^0x[0-9a-fA-F]{40}$")
    for addr in args.addresses:
        if not addr_re.match(addr):
            console.print(f"[red]Invalid address:[/] {addr}")
            return 1

    console.print(
        Panel(
            "[bold]Wallet Portfolio Tracker[/]",
            subtitle="Powered by Etherscan API",
            border_style="blue",
        )
    )

    portfolios: List[WalletPortfolio] = []

    for address in args.addresses:
        for chain in args.chain:
            with console.status(
                f"[bold cyan]Fetching {chain.upper()} data for {address[:10]}…[/]",
                spinner="dots",
            ):
                pf = build_portfolio(address, chain)
            portfolios.append(pf)
            render_portfolio(pf)

    render_summary(portfolios)
    return 0


if __name__ == "__main__":
    sys.exit(main())
