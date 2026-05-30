# Wallet Portfolio Tracker

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Web3](https://img.shields.io/badge/Web3-EVM-Chains-purple?logo=ethereum)

A lightweight CLI tool to inspect **ETH** and **ERC-20 token** holdings across
multiple EVM-compatible blockchains. Point it at any wallet address and get a
clean, terminal-friendly portfolio overview in seconds.

---

## Features

- **Multi-wallet** — query as many addresses as you like in a single run
- **Multi-chain** — Ethereum, BSC (Binance Smart Chain), and Polygon out of the box
- **Native + ERC-20** — shows the chain's native token *and* all ERC-20 holdings
- **Clean output** — powered by [Rich](https://github.com/Textualize/rich) for beautiful terminal tables
- **Dust filter** — zero-balance tokens are automatically excluded
- **Secure** — API key is loaded from `.env`, never hardcoded

## Screenshot

<!-- Replace with an actual screenshot of the CLI output -->
```
  ╭──────── Wallet Portfolio Tracker ────────╮
  │          Powered by Etherscan API        │
  ╰──────────────────────────────────────────╯
  ╭────────────── Ethereum ──────────────────╮
  │  Chain:   Ethereum                       │
  │  Wallet:  0xd8dA6BF26964aF9D7eEd9e03E...│
  │  ETH:     1.234567                       │
  ╰──────────────────────────────────────────╯
  ┌──── ERC-20 Token Holdings ──────────────┐
  │ Token              Symbol  Balance      │
  │ Uniswap            UNI     150.0000     │
  │ Chainlink          LINK    42.5000      │
  │ USD Coin           USDC    1,000.0000   │
  └─────────────────────────────────────────┘
```

## Installation

```bash
# Clone the repo
git clone https://github.com/yourname/wallet-portfolio-tracker.git
cd wallet-portfolio-tracker

# Create & activate a virtualenv (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up your API key
cp .env.example .env
# Edit .env and paste your Etherscan API key
```

> **Get a free API key:** Register at [etherscan.io](https://etherscan.io/register)
> then visit [My API Keys](https://etherscan.io/myapikey).

## Usage

```bash
# Single wallet on Ethereum (default)
python main.py 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045

# Multiple wallets
python main.py 0xABC... 0xDEF...

# Specify chain(s)
python main.py 0xd8dA... --chain eth polygon bsc

# All chains at once
python main.py 0xd8dA... --chain eth bsc polygon
```

### CLI Reference

```
usage: wallet-portfolio-tracker [-h] [--chain {eth,bsc,polygon} [{eth,bsc,polygon} ...]]
                                [--sort {value,name}]
                                addresses [addresses ...]

positional arguments:
  addresses             One or more EVM wallet addresses to query.

options:
  --chain, -c           Chain(s) to query (default: eth).
  --sort, -s            Sort tokens by value or name (default: value).
```

## Supported Chains

| Chain  | Explorer        | API Endpoint          |
|--------|-----------------|-----------------------|
| ETH    | etherscan.io    | api.etherscan.io      |
| BSC    | bscscan.com     | api.bscscan.com       |
| Polygon| polygonscan.com | api.polygonscan.com   |

> All three use the same Etherscan-compatible API interface, so a single API
> key works for Ethereum. BSC and Polygon may require separate keys depending
> on rate limits.

## Project Structure

```
wallet-portfolio-tracker/
├── main.py            # CLI entry-point and core logic
├── requirements.txt   # Python dependencies
├── .env.example       # Template for environment variables
├── .gitignore         # Git ignore rules
└── README.md          # You're reading it
```

## Rate Limits

The free Etherscan API tier allows **5 requests/sec**. When querying multiple
wallets across multiple chains you may hit the limit — the tool will surface
API errors gracefully. Consider upgrading or adding delays between calls for
large batch runs.

## License

MIT — see [LICENSE](LICENSE) for details.

## Disclaimer

This tool is for **informational purposes only**. Always verify balances
directly on-chain before making financial decisions.

## Changelog

- v1.0.0: Initial release with core features
