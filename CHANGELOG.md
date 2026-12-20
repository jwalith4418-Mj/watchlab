# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[semantic versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-20

### Added

- Address validation with no third-party dependencies:
  - Bitcoin P2PKH and P2SH (Base58Check, versions 0x00 and 0x05), P2WPKH and
    P2WSH (bech32, witness version 0), and P2TR (bech32m, witness version 1).
  - Ethereum account addresses, including EIP-55 checksum verification against
    a Keccak-256 implementation that ships in the package.
  - Solana ed25519 public keys in Base58, checked for exactly 32 bytes.
- A refusal gate that runs before validation and before any network call:
  seed phrases (12/15/18/21/24 words), WIF keys, extended keys (xprv/xpub and
  friends), 64-character hex private keys, encrypted keystores and PEM blocks
  are refused with a reason. Refused input is never echoed by the CLI.
- Read-only balance providers: Blockstream Esplora and mempool.space for
  Bitcoin, public JSON-RPC endpoints for Ethereum (`eth_getBalance`) and Solana
  (`getBalance`), with per-host rate limiting, request timeouts, bounded
  retries, `Retry-After` handling, and provider fallback.
- A 60-second TTL cache so a repeated lookup does not hammer a public endpoint.
- `watchlab` CLI with a table and `--json` output, plus `watchlab validate` and
  `watchlab providers`.
- A library API: `Client.balance`, `Client.balances`, `validate`, `detect`.
- Tests that run entirely offline against recorded endpoint responses, with
  sockets blocked by an autouse fixture.
- CI on Python 3.10 through 3.13: ruff, mypy (strict), pytest with branch
  coverage, build, `twine check`, and a wheel install checked in a clean venv.

### Notes

- A balance is not a value in money. This package does no price conversion.
- Public endpoints can be stale or wrong; a failed lookup is reported as an
  error, never as a zero balance.
