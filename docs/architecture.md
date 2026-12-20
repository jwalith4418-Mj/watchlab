# Architecture

```
cli.py        table or JSON, exit codes, no policy
  |
client.py   validation gate, provider order, cache, per-address results
  |
providers/  bitcoin.py, ethereum.py, solana.py: parse one endpoint's answer
  |
http.py     timeouts, retries, per-host rate limit, JSON decoding
  |
guard.py / addresses.py / base58.py / bech32.py / keccak.py
```

Everything below `client.py` is a pure function of its inputs and an injected
transport. That is what lets the whole suite run with sockets blocked.

## The refusal gate

`guard.assert_no_key_material` runs before validation in `Client.address`, which
is the only entry point both the CLI and the library use. A seed phrase is
refused there, so it never reaches a validator, a cache key or a provider.

The CLI never prints a refused input: `Lookup.to_dict` omits it and the table
shows `<refused>`. A pasted seed phrase must not end up in a terminal
scrollback, a CI log or a JSON file.

## Injectable seams

| Seam | Why |
| --- | --- |
| `Transport` | tests answer from recorded bytes; no network |
| `clock` and `sleep` | cache expiry and rate limiting tested without waiting |
| `endpoints` | a test or a user can point at another Esplora or RPC endpoint |
| `cli._client` | the CLI is tested with a recorded-response client |

## No runtime dependencies

The package uses the standard library only: `urllib` for HTTP, `hashlib` for
SHA-256, `decimal` for amounts. Base58, bech32/bech32m and Keccak-256 are
implemented in the package because no stdlib module provides them and adding a
dependency to a balance viewer is a supply-chain cost with no upside.

## Tests

- Published vectors: BIP-173 and BIP-350 for SegWit addresses, the EIP-55
  specification examples, and the address set from `hd-wallet-lab` for the
  Bitcoin kinds.
- Recorded endpoint responses in `tests/fixtures/`, captured from real
  providers, for every provider and every error shape.
- An autouse fixture blocks `socket.connect`, so a test that reaches for the
  network fails instead of passing slowly.
- `tests/test_readme.py` runs every command in the README's console blocks and
  compares the output byte for byte, so the documentation cannot drift.
