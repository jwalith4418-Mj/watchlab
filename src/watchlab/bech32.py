"""Bech32 and Bech32m (BIP-173, BIP-350), implemented on the standard library.

Only what a balance viewer needs: decoding and encoding SegWit addresses. The
checksum constant is not interchangeable: version 0 witness programs use
Bech32, version 1 and later use Bech32m, and a decoder that accepts either
constant for either version will accept addresses that no wallet will ever
spend from.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
_CHARSET_INDEX = {char: value for value, char in enumerate(CHARSET)}

BECH32_CONST = 1
BECH32M_CONST = 0x2BC830A3

MAX_LENGTH = 90


class Bech32Error(ValueError):
    """Raised when text is not valid Bech32 or Bech32m."""


def polymod(values: Iterable[int]) -> int:
    generator = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1FFFFFF) << 5) ^ value
        for bit in range(5):
            if (top >> bit) & 1:
                checksum ^= generator[bit]
    return checksum


def hrp_expand(hrp: str) -> list[int]:
    return [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp]


def verify_checksum(hrp: str, data: Sequence[int]) -> int | None:
    """Return the spec constant the checksum matches, or None if it matches neither."""
    residue = polymod(hrp_expand(hrp) + list(data))
    if residue == BECH32_CONST:
        return BECH32_CONST
    if residue == BECH32M_CONST:
        return BECH32M_CONST
    return None


def create_checksum(hrp: str, data: Sequence[int], spec: int) -> list[int]:
    values = hrp_expand(hrp) + list(data) + [0] * 6
    residue = polymod(values) ^ spec
    return [(residue >> 5 * (5 - index)) & 31 for index in range(6)]


def encode(hrp: str, data: Sequence[int], spec: int = BECH32_CONST) -> str:
    combined = list(data) + create_checksum(hrp, data, spec)
    return hrp + "1" + "".join(CHARSET[value] for value in combined)


def decode(text: str) -> tuple[str, list[int], int]:
    """Decode Bech32/Bech32m text into ``(hrp, data, spec)``.

    ``data`` excludes the six checksum characters. ``spec`` is the checksum
    constant that verified, so the caller can reject a version/constant mix.
    """
    if not isinstance(text, str):
        raise TypeError("decode() expects str")
    if len(text) > MAX_LENGTH:
        raise Bech32Error(f"longer than {MAX_LENGTH} characters")
    if text.lower() != text and text.upper() != text:
        raise Bech32Error("mixed upper and lower case")
    lowered = text.lower()
    if any(ord(char) < 33 or ord(char) > 126 for char in lowered):
        raise Bech32Error("character outside the printable ASCII range")
    position = lowered.rfind("1")
    if position < 1:
        raise Bech32Error("missing separator or empty human-readable part")
    if position + 7 > len(lowered):
        raise Bech32Error("data part is shorter than the checksum")
    hrp = lowered[:position]
    data = []
    for char in lowered[position + 1 :]:
        try:
            data.append(_CHARSET_INDEX[char])
        except KeyError:
            raise Bech32Error(f"invalid Bech32 character {char!r}") from None
    spec = verify_checksum(hrp, data)
    if spec is None:
        raise Bech32Error("checksum does not verify")
    return hrp, data[:-6], spec


def convertbits(data: Iterable[int], frombits: int, tobits: int, pad: bool = True) -> list[int]:
    accumulator = 0
    bits = 0
    result: list[int] = []
    max_value = (1 << tobits) - 1
    max_accumulator = (1 << (frombits + tobits - 1)) - 1
    for value in data:
        if value < 0 or (value >> frombits):
            raise Bech32Error("value out of range for the source bit width")
        accumulator = ((accumulator << frombits) | value) & max_accumulator
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            result.append((accumulator >> bits) & max_value)
    if pad:
        if bits:
            result.append((accumulator << (tobits - bits)) & max_value)
    elif bits >= frombits or ((accumulator << (tobits - bits)) & max_value):
        raise Bech32Error("non-zero padding")
    return result


def encode_segwit(hrp: str, witness_version: int, program: bytes) -> str:
    """Encode a SegWit address with the checksum constant its version requires."""
    if not 0 <= witness_version <= 16:
        raise Bech32Error("witness version must be 0..16")
    spec = BECH32_CONST if witness_version == 0 else BECH32M_CONST
    data = [witness_version, *convertbits(program, 8, 5)]
    return encode(hrp, data, spec)


def decode_segwit(hrp: str, address: str) -> tuple[int, bytes]:
    """Decode a SegWit address, enforcing the version/length/checksum rules."""
    got_hrp, data, spec = decode(address)
    if got_hrp != hrp.lower():
        raise Bech32Error(f"expected human-readable part {hrp!r}, got {got_hrp!r}")
    if not data:
        raise Bech32Error("empty data part")
    witness_version = data[0]
    if witness_version > 16:
        raise Bech32Error("witness version must be 0..16")
    program = bytes(convertbits(data[1:], 5, 8, pad=False))
    if not 2 <= len(program) <= 40:
        raise Bech32Error(f"witness program must be 2..40 bytes, got {len(program)}")
    if witness_version == 0 and len(program) not in (20, 32):
        raise Bech32Error(f"version 0 program must be 20 or 32 bytes, got {len(program)}")
    expected = BECH32_CONST if witness_version == 0 else BECH32M_CONST
    if spec != expected:
        name = "bech32m" if expected == BECH32M_CONST else "bech32"
        raise Bech32Error(f"witness version {witness_version} requires a {name} checksum")
    return witness_version, program
