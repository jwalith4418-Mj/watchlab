from __future__ import annotations

import pytest

from watchlab import base58


def test_round_trip_preserves_leading_zero_bytes() -> None:
    raw = b"\x00\x00\x01\x02\x03"
    encoded = base58.encode(raw)
    assert encoded.startswith("11")
    assert base58.decode(encoded) == raw


def test_encode_matches_published_address_payload() -> None:
    payload = bytes.fromhex("00d986ed01b7a22225a70edbf2ba7cfb63a15cb3aa")
    assert base58.check_encode(payload) == "1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA"


def test_check_decode_returns_payload_without_checksum() -> None:
    payload = base58.check_decode("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA")
    assert len(payload) == 21
    assert payload[0] == 0x00


@pytest.mark.parametrize(
    "text",
    [
        "1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabB",  # last character changed
        "1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeab",  # truncated
        "1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeab0",  # 0 is not in the alphabet
        "",
    ],
)
def test_bad_text_is_rejected(text: str) -> None:
    with pytest.raises(base58.Base58Error):
        base58.check_decode(text)


def test_decode_rejects_non_alphabet_characters() -> None:
    for character in "0OIl+":
        with pytest.raises(base58.Base58Error):
            base58.decode(f"abc{character}")
