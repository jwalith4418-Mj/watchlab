# Address validation

Each chain has its own rules, and watchlab applies them rather than checking
the shape of the string. A Base58 string that starts with `1` is not a Bitcoin
address unless its checksum verifies; a 32-byte Solana key is a Solana address
even if it starts with `1`.

## Bitcoin

| Kind | Encoding | Rule |
| --- | --- | --- |
| `p2pkh` | Base58Check | 21-byte payload, version `0x00` |
| `p2sh` | Base58Check | 21-byte payload, version `0x05` |
| `p2wpkh` | bech32, witness version 0 | 20-byte program |
| `p2wsh` | bech32, witness version 0 | 32-byte program |
| `p2tr` | bech32m, witness version 1 | 32-byte program |

Base58Check is Base58 of `payload || SHA256(SHA256(payload))[:4]`. The checksum
is recomputed, not assumed.

SegWit addresses follow BIP-173 and BIP-350:

- Maximum 90 characters, printable ASCII, no mixed case.
- The human-readable part must be `bc` for mainnet.
- The checksum constant must match the witness version: bech32 for version 0,
  bech32m for version 1 and later. A version 1 address carrying a bech32
  checksum is rejected, and so is the reverse. This matters: a wallet that
  accepted the wrong pairing would produce an address nobody can spend from.
- Witness version 0 programs must be 20 or 32 bytes. Version 1 programs must be
  32 bytes, which is the only taproot output type that exists.

Addresses with witness versions 2 through 16 are decoded correctly and then
refused with an explicit message, because no such output type exists on Bitcoin
today and Esplora cannot report a balance for one. The decoder itself
(`watchlab.bech32.decode_segwit`) accepts any version 0..16 with a 2..40 byte
program, which is what BIP-350 defines.

Testnet (`tb1`, version `0x6f`) and regtest (`bcrt1`, version `0xc4`) addresses
are refused with a message naming the network. Silently looking up a testnet
address on mainnet would produce a confident zero for an address that may hold
coins elsewhere.

## Ethereum

An address is 40 hex characters, with or without a `0x` prefix.

- All lowercase or all uppercase: accepted, and displayed in EIP-55 form.
- Mixed case: the EIP-55 checksum must verify. If it does not, the error names
  the correct checksummed form, which is what a user with a typo needs.

EIP-55 is defined over Keccak-256, not the SHA3-256 that ships with Python's
standard library: the two use different padding and produce different digests.
`watchlab.keccak` implements Keccak-256 so the package has no runtime
dependencies. It is not constant-time and is not used for anything secret.

## Solana

A Solana address is a 32-byte ed25519 public key in Base58. There is no
checksum, so any 32-byte Base58 string is a valid address, including one that
was mistyped. This is a property of Solana, not a gap in validation; the README
says so, and the tool cannot do better.

Base58 strings that decode to any other length are rejected.

## Why detection order matters

`detect` tries Base58Check Bitcoin before Solana, because a Solana key can begin
with `1` or `3`. The Base58Check checksum decides: a random Solana key passes a
Bitcoin checksum with probability 2^-32. A string that fails Base58Check and
decodes to 32 bytes is reported as Solana.

Input containing whitespace is refused rather than split, so a pasted list never
turns into one surprising lookup.
