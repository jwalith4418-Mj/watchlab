"""Refuse key material before anything else happens.

watchlab reads public addresses. It is not a wallet, and the one thing that
would turn it into a drainer is accepting a seed phrase, a private key or an
extended key and deriving from it. So the refusal is the first gate: it runs
before validation and long before any network call, and the message says what
was refused and that nothing left the machine.
"""

from __future__ import annotations

from . import base58

REFUSAL_TAIL = (
    "watchlab only reads balances of public addresses. It never accepts seed "
    "phrases, private keys or extended keys, and nothing was sent anywhere."
)

SEED_WORD_COUNTS = (12, 15, 18, 21, 24)

EXTENDED_KEY_PREFIXES = (
    "xprv", "yprv", "zprv", "tprv", "uprv", "vprv",
    "xpub", "ypub", "zpub", "tpub", "upub", "vpub",
)

_HEX = set("0123456789abcdefABCDEF")


class KeyMaterialRefused(ValueError):
    """Raised when input looks like a seed phrase, private key or extended key."""


def _looks_like_seed_phrase(text: str) -> bool:
    words = text.split()
    if len(words) not in SEED_WORD_COUNTS:
        return False
    return all(word.isalpha() and word.isascii() for word in words)


def _looks_like_wif(text: str) -> bool:
    try:
        payload = base58.check_decode(text)
    except base58.Base58Error:
        return False
    # 0x80 || 32-byte key, optionally with a trailing 0x01 compression flag.
    return len(payload) in (33, 34) and payload[0] == 0x80


def refusal_reason(text: str) -> str | None:
    """Return why ``text`` must be refused, or None if it is not key material."""
    stripped = text.strip()
    if not stripped:
        return None

    if _looks_like_seed_phrase(stripped):
        return f"this looks like a {len(stripped.split())}-word seed phrase"
    if stripped.startswith("-----BEGIN"):
        return "this is a PEM or OpenSSH key block"
    if stripped.startswith("{") and ('"cipher"' in stripped.lower() or '"crypto"' in stripped.lower()):
        return "this is an encrypted keystore file"

    lowered = stripped.lower()
    if len(lowered) >= 100 and lowered.startswith(EXTENDED_KEY_PREFIXES):
        return f"this is an extended key ({lowered[:4]}...)"

    body = stripped[2:] if stripped[:2].lower() == "0x" else stripped
    if len(body) == 64 and set(body) <= _HEX:
        return "this is a 64-character raw private key"

    if _looks_like_wif(stripped):
        return "this is a Wallet Import Format (WIF) private key"

    return None


def assert_no_key_material(text: str) -> None:
    """Raise :class:`KeyMaterialRefused` if ``text`` looks like key material."""
    reason = refusal_reason(text)
    if reason is not None:
        raise KeyMaterialRefused(f"Refused: {reason}. {REFUSAL_TAIL}")
