from __future__ import annotations

import pytest

from watchlab import base58
from watchlab.addresses import InvalidAddress, detect, eip55, validate

BITCOIN_VECTORS = [
    ("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA", "p2pkh"),
    ("37VucYSaXLCAsxYyAPfbSi9eh4iEcbShgf", "p2sh"),
    ("bc1qcr8te4kr609gcawutmrza0j4xv80jy8z306fyu", "p2wpkh"),
    ("bc1qrp33g0q5c5txsp9arysrx4k6zdkfs4nce4xj0gdcccefvpysxf3qccfmv3", "p2wsh"),
    ("bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0", "p2tr"),
    ("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", "p2pkh"),
]

EIP55_VECTORS = [
    "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed",
    "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359",
    "0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB",
    "0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb",
    "0x9858EfFD232B4033E47d90003D41EC34EcaEda94",
]


@pytest.mark.parametrize(("address", "kind"), BITCOIN_VECTORS)
def test_bitcoin_kinds(address: str, kind: str) -> None:
    parsed = validate(address)
    assert parsed.chain == "bitcoin"
    assert parsed.kind == kind
    assert parsed.network == "mainnet"


@pytest.mark.parametrize("address", EIP55_VECTORS)
def test_ethereum_checksummed_addresses_are_accepted(address: str) -> None:
    parsed = validate(address)
    assert parsed.chain == "ethereum"
    assert parsed.value == address


def test_ethereum_lowercase_is_accepted_and_displayed_checksummed() -> None:
    parsed = validate("0x9858effd232b4033e47d90003d41ec34ecaeda94")
    assert parsed.value == "0x9858EfFD232B4033E47d90003D41EC34EcaEda94"


def test_ethereum_without_prefix_is_accepted() -> None:
    parsed = validate("9858effd232b4033e47d90003d41ec34ecaeda94")
    assert parsed.value == "0x9858EfFD232B4033E47d90003D41EC34EcaEda94"


def test_ethereum_bad_checksum_names_the_correct_form() -> None:
    with pytest.raises(InvalidAddress) as caught:
        validate("0x5aaeb6053F3E94C9b9A09f33669435E7Ef1BeAed")
    assert "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed" in str(caught.value)


@pytest.mark.parametrize(
    "address",
    [
        "0x9858EfFD232B4033E47d90003D41EC34EcaEda9",  # 39 characters
        "0x9858EfFD232B4033E47d90003D41EC34EcaEda944",  # 41 characters
        "0xzz58EfFD232B4033E47d90003D41EC34EcaEda94",  # not hex
        "",
    ],
)
def test_ethereum_shape_is_enforced(address: str) -> None:
    with pytest.raises(InvalidAddress):
        validate(address)


def test_eip55_matches_the_specification_example() -> None:
    assert eip55("5aaeb6053f3e94c9b9a09f33669435e7ef1beaed") == "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"


@pytest.mark.parametrize(
    "address",
    [
        "HAgk14JpMQLgt6rVgv7cBQFJWFto5Dqxi472uT3DKpqk",
        "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM",
    ],
)
def test_solana_addresses_are_accepted(address: str) -> None:
    parsed = validate(address)
    assert parsed.chain == "solana"
    assert parsed.kind == "ed25519"


@pytest.mark.parametrize(
    "address",
    [
        base58.encode(b"\x11" * 31),
        base58.encode(b"\x11" * 33),
        "0OIl",  # characters outside the Base58 alphabet
    ],
)
def test_solana_length_and_alphabet_are_enforced(address: str) -> None:
    with pytest.raises(InvalidAddress):
        validate(address)


def test_testnet_addresses_are_refused_with_a_reason() -> None:
    for address in (
        "tb1qrp33g0q5c5txsp9arysrx4k6zdkfs4nce4xj0gdcccefvpysxf3q0sl5k7",
        "mipcBbFg9gMiCh81Kj8tqqdgoZub1ZJRfn",
    ):
        with pytest.raises(InvalidAddress) as caught:
            validate(address)
        assert "testnet" in str(caught.value)


def test_unknown_witness_versions_are_refused() -> None:
    with pytest.raises(InvalidAddress) as caught:
        validate("BC1SW50QGDZ25J")  # a valid BIP-350 address with witness version 16
    assert "version 16" in str(caught.value)


def test_chain_can_be_required() -> None:
    with pytest.raises(InvalidAddress):
        validate("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA", chain="solana")
    with pytest.raises(InvalidAddress):
        validate("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA", chain="dogecoin")


def test_whitespace_is_rejected_rather_than_trimmed_into_a_list() -> None:
    with pytest.raises(InvalidAddress):
        detect("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA 37VucYSaXLCAsxYyAPfbSi9eh4iEcbShgf")


def test_detect_reports_why_nothing_matched() -> None:
    with pytest.raises(InvalidAddress) as caught:
        detect("not-an-address")
    assert "Bitcoin" in str(caught.value) and "Solana" in str(caught.value)


def test_a_base58_testnet_address_is_reported_as_testnet() -> None:
    with pytest.raises(InvalidAddress) as caught:
        detect("mipcBbFg9gMiCh81Kj8tqqdgoZub1ZJRfn")
    assert "testnet" in str(caught.value)
    assert "Solana" not in str(caught.value)


def test_unknown_base58_version_is_named() -> None:
    payload = bytes([0x30]) + bytes(20)
    with pytest.raises(InvalidAddress) as caught:
        validate(base58.check_encode(payload))
    assert "0x30" in str(caught.value)


def test_wrong_payload_length_is_rejected() -> None:
    with pytest.raises(InvalidAddress) as caught:
        validate(base58.check_encode(bytes([0x00]) + bytes(19)))
    assert "21 bytes" in str(caught.value)
