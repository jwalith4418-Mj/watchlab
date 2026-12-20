from __future__ import annotations

import pytest

from watchlab import bech32

# BIP-173 and BIP-350 test vectors.
VALID = [
    (
        "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4",
        0,
        bytes.fromhex("751e76e8199196d454941c45d1b3a323f1433bd6"),
    ),
    (
        "bc1qrp33g0q5c5txsp9arysrx4k6zdkfs4nce4xj0gdcccefvpysxf3qccfmv3",
        0,
        bytes.fromhex("1863143c14c5166804bd19203356da136c985678cd4d27a1b8c6329604903262"),
    ),
    (
        "bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0",
        1,
        bytes.fromhex("79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"),
    ),
    ("BC1SW50QGDZ25J", 16, bytes.fromhex("751e")),
    ("bc1zw508d6qejxtdg4y5r3zarvaryvaxxpcs", 2, bytes.fromhex("751e76e8199196d454941c45d1b3a323")),
]

INVALID = [
    "bc1p38j9r5y49hruaue7wxjce0updqjuyyx0kh56v8s25huc6995vvpql3jow4",  # bad character
    "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T5",  # bad checksum
    "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kw508d6qejxtdg4y5r3zarvary0c5xw7k7grplx",  # bech32m checksum on v0
    "bc1pw508d6qejxtdg4y5r3zarvary0c5xw7kw508d6qejxtdg4y5r3zarvary0c5xw7kemeawh",  # bech32 checksum on v1
    "bc1QW508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4",  # mixed case
    "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t",  # too short
    "1qzzfhee",  # no separator
]


@pytest.mark.parametrize(("address", "version", "program"), VALID)
def test_decode_segwit_accepts_published_vectors(address: str, version: int, program: bytes) -> None:
    assert bech32.decode_segwit("bc", address) == (version, program)


@pytest.mark.parametrize("address", INVALID)
def test_decode_segwit_rejects_invalid_vectors(address: str) -> None:
    with pytest.raises(bech32.Bech32Error):
        bech32.decode_segwit("bc", address)


def test_encode_segwit_round_trips_every_vector() -> None:
    for address, version, program in VALID:
        assert bech32.encode_segwit("bc", version, program).lower() == address.lower()


def test_version_zero_requires_bech32_and_later_versions_require_bech32m() -> None:
    program = bytes(range(32))
    with pytest.raises(bech32.Bech32Error):
        # A version 1 address encoded with the bech32 constant must not decode.
        wrong = bech32.encode("bc", [1, *bech32.convertbits(program, 8, 5)], bech32.BECH32_CONST)
        bech32.decode_segwit("bc", wrong)


def test_witness_version_zero_program_lengths() -> None:
    with pytest.raises(bech32.Bech32Error):
        bech32.decode_segwit("bc", bech32.encode_segwit("bc", 0, bytes(30)))


def test_hrp_must_match() -> None:
    with pytest.raises(bech32.Bech32Error):
        bech32.decode_segwit("tb", "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")


def test_overlong_string_is_rejected() -> None:
    with pytest.raises(bech32.Bech32Error):
        bech32.decode("bc1" + "q" * 100)
