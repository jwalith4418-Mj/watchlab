"""Base58 and Base58Check, implemented on the standard library.

Bitcoin and Solana both use the Bitcoin alphabet, but for different things:
Bitcoin wraps a 21-byte payload in a 4-byte double-SHA256 checksum
(Base58Check), while Solana encodes a bare 32-byte ed25519 public key with no
checksum at all. Both are supported here; the caller decides which one it
wants by calling :func:`check_decode` or :func:`decode`.
"""

from __future__ import annotations

import hashlib

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_INDEX = {char: value for value, char in enumerate(ALPHABET)}


class Base58Error(ValueError):
    """Raised when text is not valid Base58 or fails its checksum."""


def encode(raw: bytes) -> str:
    """Encode bytes as Base58, preserving leading zero bytes as leading ``1``."""
    if not isinstance(raw, (bytes, bytearray)):
        raise TypeError("encode() expects bytes")
    number = int.from_bytes(raw, "big")
    digits: list[str] = []
    while number:
        number, remainder = divmod(number, 58)
        digits.append(ALPHABET[remainder])
    leading_zeros = len(raw) - len(raw.lstrip(b"\x00"))
    return ALPHABET[0] * leading_zeros + "".join(reversed(digits))


def decode(text: str) -> bytes:
    """Decode Base58 text to bytes."""
    if not isinstance(text, str):
        raise TypeError("decode() expects str")
    if not text:
        raise Base58Error("empty string is not Base58")
    number = 0
    for char in text:
        try:
            digit = _INDEX[char]
        except KeyError:
            raise Base58Error(f"invalid Base58 character {char!r}") from None
        number = number * 58 + digit
    body = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    leading_zeros = len(text) - len(text.lstrip("1"))
    return b"\x00" * leading_zeros + body


def checksum(payload: bytes) -> bytes:
    """The first four bytes of SHA256(SHA256(payload))."""
    return hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]


def check_encode(payload: bytes) -> str:
    """Encode a payload as Base58Check: payload plus its four-byte checksum."""
    return encode(payload + checksum(payload))


def check_decode(text: str) -> bytes:
    """Decode Base58Check text, verifying the checksum, and return the payload."""
    raw = decode(text)
    if len(raw) < 5:
        raise Base58Error("too short to carry a Base58Check checksum")
    payload, given = raw[:-4], raw[-4:]
    if checksum(payload) != given:
        raise Base58Error("checksum mismatch")
    return payload
