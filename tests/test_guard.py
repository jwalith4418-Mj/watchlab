from __future__ import annotations

import pytest

from watchlab.client import Client
from watchlab.guard import KeyMaterialRefused, refusal_reason

SEED_PHRASE = (
    "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
)
WIF = "5HueCGU8rMjxEXxiPuD5BDku4MkFqeZyd4dZ1jvhTVqvbTLvyTJ"
XPRV = (
    "xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5"
    "kejMRNNU3TGtRBeJgk33yuGBxrMPHi"
)
XPUB = (
    "xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGq"
    "sefD265TMg7usUDFdp6W1EGMcet8"
)


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        (SEED_PHRASE, "12-word seed phrase"),
        (" ".join(["zoo"] * 24), "24-word seed phrase"),
        (WIF, "WIF"),
        (XPRV, "extended key"),
        (XPUB, "extended key"),
        ("0x" + "ab" * 32, "raw private key"),
        ("ab" * 32, "raw private key"),
        ('{"version":3,"crypto":{"cipher":"aes-128-ctr"}}', "keystore"),
        ("-----BEGIN PRIVATE KEY-----\nMIIE", "PEM"),
    ],
)
def test_key_material_is_refused(text: str, fragment: str) -> None:
    reason = refusal_reason(text)
    assert reason is not None
    assert fragment in reason


@pytest.mark.parametrize(
    "text",
    [
        "1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA",
        "0x9858EfFD232B4033E47d90003D41EC34EcaEda94",
        "HAgk14JpMQLgt6rVgv7cBQFJWFto5Dqxi472uT3DKpqk",
        "hello world",
    ],
)
def test_ordinary_input_is_not_flagged(text: str) -> None:
    assert refusal_reason(text) is None


def test_refusal_happens_before_any_request() -> None:
    def explode(method: str, url: str, body: bytes | None) -> None:
        raise AssertionError("a refused input must never reach a provider")

    from support import FakeTransport

    client = Client(transport=FakeTransport(explode), min_request_interval=0)
    with pytest.raises(KeyMaterialRefused):
        client.balance(SEED_PHRASE)


def test_batch_lookup_marks_refusal_and_hides_the_input() -> None:
    from support import FakeTransport

    client = Client(
        transport=FakeTransport(lambda method, url, body: None),  # type: ignore[arg-type,return-value]
        min_request_interval=0,
    )
    lookups = client.balances([SEED_PHRASE])
    assert lookups[0].refused is True
    assert lookups[0].ok is False
    payload = lookups[0].to_dict()
    assert "input" not in payload
    assert payload["refused"] is True
    assert SEED_PHRASE.split()[0] not in str(payload)
